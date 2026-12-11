#!/usr/bin/env python3
"""Read-only navigation tools scoped to an OKF bundle checkout.

This is the *bundle-navigation capability* from ADR-0003 decision 6, packaged as a
standalone module so it can later be exposed as an MCP server (or called directly from
the phase-1 POC loop) without being welded into any app. It exposes exactly three
read-only tools -- ``read_file``, ``list_dir``, ``grep`` -- every one of them confined
to a single root directory (the ``okf/`` checkout). Nothing here writes.

Design constraints it honors:
- **Read-only.** No tool mutates the filesystem.
- **Scoped.** Every path argument is resolved and rejected if it escapes the root, so
  the model cannot read outside the bundle (no ``../../etc/passwd``, no symlink escape).
- **Provider-agnostic.** ``tool_specs()`` emits OpenAI-format function schemas, which is
  the shape LiteLLM (internal or the platform gateway) proxies to any approved model.

No third-party dependencies -- stdlib only, same as ``scripts/validate.py``.
"""
from __future__ import annotations

import json
import math
import os
import re
import stat

# Hard caps so a single tool call can never flood the context window.
_MAX_FILE_BYTES = 120_000
_MAX_GREP_MATCHES = 200
_MAX_GREP_FILE_BYTES = 2_000_000
_MAX_RANKED = 8


def _tokens(text: str) -> list:
    """Lower-case words of two or more characters, for ranked search."""
    return [w for w in re.findall(r"[a-z0-9]+", (text or "").casefold()) if len(w) > 1]


def _fm_value(text: str, key: str) -> str:
    """One top-level frontmatter value as plain text ('' when absent). Not a YAML parser."""
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    m = re.search(rf"(?m)^{key}:[ \t]*(.*)$", text[3:end if end > 0 else 0])
    return m.group(1).strip().strip("\"'") if m else ""


class Navigator:
    """Read-only file tools confined to ``root`` (an OKF bundle checkout)."""

    def __init__(self, root: str):
        # realpath so symlinks in the checkout are resolved up front; every access is
        # then checked against this canonical root.
        self.root = os.path.realpath(root)
        if not os.path.isdir(self.root):
            raise NotADirectoryError(f"bundle root is not a directory: {root}")

    # --- path safety -----------------------------------------------------------------

    def _resolve(self, rel: str) -> str:
        """Resolve ``rel`` under the root, rejecting any escape.

        Raises ValueError if the resulting path is outside the bundle root, or if any
        part of it is hidden (a dotfile or dot-directory: `.env`, `.obsidian/`, `.git/`),
        which list_dir and grep never show either.
        """
        rel = (rel or ".").strip()
        # Reject absolute inputs outright; everything is relative to the bundle root.
        if os.path.isabs(rel):
            raise ValueError(f"path must be relative to the bundle root: {rel!r}")
        if any(part.startswith(".") and part not in (".", "..") for part in rel.replace("\\", "/").split("/")):
            raise ValueError(f"hidden paths are not readable: {rel!r}")
        resolved = os.path.realpath(os.path.join(self.root, rel))
        if not self._inside(resolved):
            raise ValueError(f"path escapes the bundle root: {rel!r}")
        return resolved

    def _inside(self, path: str) -> bool:
        """True if ``path``, with every link followed, is the root or under it."""
        real = os.path.realpath(path)
        return real == self.root or real.startswith(self.root + os.sep)

    def _regular_inside(self, path: str) -> bool:
        """A regular file under the root once links are followed: not a link out, and not
        a device, FIFO or socket (a device reports size 0 and never ends)."""
        if not self._inside(path):
            return False
        try:
            return stat.S_ISREG(os.stat(path).st_mode)
        except OSError:
            return False

    def _rel(self, absolute: str) -> str:
        """Path relative to the root, using forward slashes, for stable citations."""
        rel = os.path.relpath(absolute, self.root)
        return rel.replace(os.sep, "/")

    # --- tools -----------------------------------------------------------------------

    def read_file(self, path: str) -> str:
        target = self._resolve(path)
        if not os.path.isfile(target):
            return f"error: not a file: {path}"
        with open(target, "rb") as f:
            raw = f.read(_MAX_FILE_BYTES + 1)
        text = raw[:_MAX_FILE_BYTES].decode("utf-8", errors="replace")
        if len(raw) > _MAX_FILE_BYTES:
            text += f"\n\n[... truncated at {_MAX_FILE_BYTES} bytes ...]"
        return text

    def list_dir(self, path: str = ".") -> str:
        target = self._resolve(path)
        if not os.path.isdir(target):
            return f"error: not a directory: {path}"
        entries = []
        for name in sorted(os.listdir(target)):
            if name.startswith("."):
                continue
            full = os.path.join(target, name)
            # Only what can be read: no links out of the bundle, no devices or FIFOs.
            if os.path.isdir(full):
                if not self._inside(full):
                    continue
                kind = "dir "
            elif self._regular_inside(full):
                kind = "file"
            else:
                continue
            entries.append(f"{kind}  {self._rel(full)}")
        listing = "\n".join(entries) if entries else "(empty)"
        return f"{self._rel(target)}/\n{listing}"

    def grep(self, pattern: str, path: str = ".") -> str:
        if not (pattern or ""):
            return "error: empty search text"
        matches, truncated = self.grep_matches(pattern, path)
        rows = [f"{rel}:{lineno}: {line}" for rel, lineno, line in matches]
        if truncated:
            rows.append(f"[... stopped at {_MAX_GREP_MATCHES} matches ...]")
        return "\n".join(rows) if rows else f"(no matches for {pattern!r})"

    def grep_matches(self, pattern: str, path: str = ".") -> tuple[list, bool]:
        """The search behind ``grep``, as data: ``([(rel_path, lineno, line), ...], truncated)``.

        Raises ValueError for an empty pattern or a path outside the bundle.
        """
        # Literal, case-insensitive text, not a regex: a caller's regex can backtrack
        # for minutes ((a+)+$), and Python's re has no timeout.
        needle = (pattern or "").casefold()
        if not needle:
            raise ValueError("empty search text")
        base = self._resolve(path)
        targets = []
        if os.path.isfile(base):
            targets = [base]
        else:
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for fn in sorted(filenames):
                    if fn.endswith(".md"):
                        targets.append(os.path.join(dirpath, fn))
        matches = []
        for tp in sorted(targets):
            # os.walk lists linked files; each is opened only if it is a regular file
            # that is really inside the bundle.
            if not self._regular_inside(tp) or os.path.getsize(tp) > _MAX_GREP_FILE_BYTES:
                continue
            with open(tp, encoding="utf-8", errors="replace") as f:
                for lineno, line in enumerate(f, 1):
                    if needle in line.casefold():
                        matches.append((self._rel(tp), lineno, line.rstrip()))
                        if len(matches) >= _MAX_GREP_MATCHES:
                            return matches, True
        return matches, False

    def search_ranked(self, query: str, path: str = ".", limit: int = _MAX_RANKED) -> list:
        """Rank the notes under ``path`` against ``query`` (BM25 over words; stdlib only).

        Returns ``[(rel_path, score, title, snippet), ...]``, best first. The words of a
        note's ``title``, ``description`` and ``tags`` count three times, so a note *about*
        a term outranks one that mentions it. ``index.md``, ``log.md`` and ``templates/``
        are left out: they mention everything or hold only placeholders. Raises ValueError for a query with no searchable word.
        """
        terms = _tokens(query)
        if not terms:
            raise ValueError("empty search text")
        base = self._resolve(path)
        targets = [base] if os.path.isfile(base) else []
        if not targets:
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                targets += [os.path.join(dirpath, fn) for fn in sorted(filenames)
                            if fn.endswith(".md") and fn not in ("index.md", "log.md")]
        docs = []  # (rel, counts, length, title, lines)
        for tp in sorted(targets):
            if not self._regular_inside(tp) or os.path.getsize(tp) > _MAX_GREP_FILE_BYTES:
                continue
            if "templates" in os.path.relpath(tp, base).split(os.sep)[:-1] or self._rel(tp).startswith("templates/"):
                continue
            with open(tp, encoding="utf-8", errors="replace") as f:
                text = f.read()
            head = {k: _fm_value(text, k) for k in ("title", "description", "tags")}
            words = _tokens(text) + 2 * _tokens(" ".join(head.values()))
            counts = {}
            for w in words:
                counts[w] = counts.get(w, 0) + 1
            end = text.find("\n---", 3) if text.startswith("---") else -1
            body = text[end + 4:] if end > 0 else text
            docs.append((self._rel(tp), counts, len(words), head["title"], body.splitlines()))
        if not docs:
            return []
        avg = sum(d[2] for d in docs) / len(docs) or 1.0
        ranked = []
        for rel, counts, length, title, lines in docs:
            score = 0.0
            for t in set(terms):
                tf = counts.get(t, 0)
                if not tf:
                    continue
                df = sum(1 for d in docs if t in d[1])
                idf = math.log(1 + (len(docs) - df + 0.5) / (df + 0.5))
                score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * length / avg))
            if score > 0:
                snippet = next((ln.strip() for ln in lines
                                if set(_tokens(ln)) & set(terms)), "")
                ranked.append((rel, round(score, 2), title or rel, snippet[:160]))
        ranked.sort(key=lambda r: (-r[1], r[0]))
        return ranked[:limit]

    def search(self, query: str, path: str = ".") -> str:
        rows = self.search_ranked(query, path)
        if not rows:
            return f"(no notes match {query!r})"
        return "\n".join(f"{rel}  [{score}]  {title}\n    {snippet}" for rel, score, title, snippet in rows)

    # --- dispatch + schema -----------------------------------------------------------

    def dispatch(self, name: str, arguments: dict) -> str:
        """Execute a tool call by name. Never raises -- errors are returned as text so
        the model can recover (e.g. retry with a valid path) inside the loop."""
        try:
            if name == "read_file":
                return self.read_file(arguments["path"])
            if name == "list_dir":
                return self.list_dir(arguments.get("path", "."))
            if name == "grep":
                return self.grep(arguments["pattern"], arguments.get("path", "."))
            if name == "search":
                return self.search(arguments["query"], arguments.get("path", "."))
            return f"error: unknown tool {name!r}"
        except KeyError as e:
            return f"error: missing required argument {e} for tool {name!r}"
        except ValueError as e:
            return f"error: {e}"
        except Exception as e:  # defensive: keep the loop alive
            return f"error: {type(e).__name__}: {e}"

    def tool_specs(self) -> list:
        """OpenAI-format function-tool schemas for the chat/completions ``tools`` field."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "list_dir",
                    "description": (
                        "List files and subdirectories inside the OKF bundle. Start at the "
                        "root (path='.') and read index.md files to navigate progressively."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "Bundle-relative directory (default '.').",
                            }
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": (
                        "Read one note's full text, including its YAML frontmatter "
                        "(type, status, verified, stale_after, sources, ...). Cite the note by this "
                        "bundle-relative path."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "Bundle-relative file path, e.g. 'concepts/okf-frontmatter-schema.md'.",
                            }
                        },
                        "required": ["path"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search",
                    "description": (
                        "Rank the notes in the bundle against a few words (BM25). Returns the best "
                        "matches first as 'path [score] title' with one matching line. Use it to find "
                        "WHICH note is about a topic; use grep to find an exact phrase."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "A few words describing the topic.",
                            },
                            "path": {
                                "type": "string",
                                "description": "Bundle-relative directory to search under (default '.').",
                            },
                        },
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "grep",
                    "description": (
                        "Search the .md files in the bundle for a piece of text (literal, "
                        "case-insensitive; not a regex). Returns matching 'path:line: text' "
                        "rows. Use to locate which note discusses a term."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "pattern": {
                                "type": "string",
                                "description": "Text to find, matched literally and case-insensitively.",
                            },
                            "path": {
                                "type": "string",
                                "description": "Bundle-relative directory to search under (default '.').",
                            },
                        },
                        "required": ["pattern"],
                    },
                },
            },
        ]


if __name__ == "__main__":
    # Tiny smoke test: navigate the sibling okf/ bundle.
    here = os.path.dirname(os.path.abspath(__file__))
    nav = Navigator(os.path.join(here, os.pardir, "okf"))
    print(nav.list_dir("."))
    print("\n--- grep 'OKF requires' ---")
    print(nav.grep("OKF requires"))
    print("\n--- path-escape rejected? ---")
    print(nav.dispatch("read_file", {"path": "../CLAUDE.md"}))
    print(json.dumps(nav.tool_specs()[0], indent=2)[:200])
