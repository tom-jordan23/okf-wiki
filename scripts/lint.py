#!/usr/bin/env python3
"""Semantic lint for the okf/ bundle: the health checks validate.py does not make.

validate.py asks whether a note is well-formed and honest. This asks whether the wiki as a
whole is healthy (ADR-0009). Every finding is a WARNING and the exit code is always 0,
because each one needs a judgment, not a mechanical fix.

Checks:
  orphans      a note no other note links to or cites (index.md and log.md links do not
               count: a note reachable only from a listing is not woven into the wiki)
  unlinked     a note's title appears in another note's body, with no link to it
  disputes     notes with `disputed: true`: the contradictions already on record
  log          log.md entries that lack the `## [YYYY-MM-DD] op | title` prefix

NOT checked, because no script can: whether two notes contradict each other, or whether a
newer source supersedes an older claim. Those are an agent's reading; see
okf/runbooks/lint-the-wiki.md.

Usage:
    python3 scripts/lint.py [bundle_dir]
"""
from __future__ import annotations

import os
import re
import sys

LOG_ENTRY = re.compile(r"^## \[\d{4}-\d{2}-\d{2}\] [a-z-]+ \| \S")
RESERVED = {"index.md", "log.md"}
MIN_TITLE_LEN = 8  # shorter titles match too much prose to mean anything


def frontmatter_and_body(text: str):
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end < 0:
        return "", text
    return text[3:end], text[end + 4:]


def scalar(fm: str, key: str) -> str:
    m = re.search(rf"(?m)^{key}:[ \t]*(.*)$", fm)
    return re.sub(r"\s+#.*$", "", m.group(1)).strip().strip("\"'") if m else ""


def load(bundle: str) -> dict:
    notes = {}
    for root, dirs, files in os.walk(bundle):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fn in files:
            if fn.endswith(".md"):
                path = os.path.normpath(os.path.join(root, fn))
                with open(path, encoding="utf-8") as f:
                    fm, body = frontmatter_and_body(f.read())
                notes[path] = {"fm": fm, "body": body, "fn": fn,
                               "rel": os.path.relpath(path, bundle)}
    return notes


def targets(path: str, fm: str, body: str) -> set:
    """Files this note links to in its body or cites in its frontmatter `resource:` values."""
    found = set(re.findall(r"\]\(([^)\s]+)\)", body)) | set(re.findall(r"resource:\s*([^\s,}]+)", fm))
    out = set()
    for t in found:
        t = t.split("#")[0]
        if t.endswith(".md") and "://" not in t:
            out.add(os.path.normpath(os.path.join(os.path.dirname(path), t)))
    return out


def lint(bundle: str) -> dict:
    notes = load(bundle)
    inbound = {p: set() for p in notes}
    for p, n in notes.items():
        if n["fn"] in RESERVED:
            continue
        for t in targets(p, n["fm"], n["body"]):
            if t in inbound and t != p:
                inbound[t].add(p)

    concept_notes = {p: n for p, n in notes.items()
                     if n["fn"] not in RESERVED and "templates" not in n["rel"].split(os.sep)
                     and not n["fn"].startswith("EXAMPLE-")}
    result = {"orphans": [], "unlinked": [], "disputes": [], "log": []}

    for p, n in sorted(concept_notes.items()):
        if not inbound[p]:
            result["orphans"].append(n["rel"])
        if scalar(n["fm"], "disputed") == "true":
            result["disputes"].append(n["rel"])

    titles = {p: scalar(n["fm"], "title") for p, n in concept_notes.items()}
    for p, n in sorted(concept_notes.items()):
        linked = targets(p, n["fm"], n["body"])
        prose = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", n["body"])  # a linked mention is a link
        for q, title in sorted(titles.items()):
            if q == p or q in linked or len(title) < MIN_TITLE_LEN:
                continue
            if title.casefold() in prose.casefold():
                result["unlinked"].append((n["rel"], concept_notes[q]["rel"], title))

    for p, n in notes.items():
        if n["fn"] == "log.md" and os.path.dirname(p) == os.path.normpath(bundle):
            for i, line in enumerate(n["body"].splitlines(), 1):
                if line.startswith("## ") and not LOG_ENTRY.match(line):
                    result["log"].append(f"log.md: `{line[:70]}` is not `## [YYYY-MM-DD] op | title`")
    return result


def main(argv: list) -> int:
    bundle = argv[1] if len(argv) > 1 else "okf"
    if not os.path.isdir(bundle):
        print(f"error: bundle directory not found: {bundle}", file=sys.stderr)
        return 2
    r = lint(bundle)
    print(f"Semantic lint of {bundle}/ (warnings only; each needs a judgment)\n")
    sections = [
        ("Orphans (nothing but a listing points here)", r["orphans"]),
        ("Mentioned but not linked", [f"{a} names \"{t}\" but does not link {b}" for a, b, t in r["unlinked"]]),
        ("Open disputes (disputed: true)", r["disputes"]),
        ("Log entries without the prefix", r["log"]),
    ]
    for head, rows in sections:
        print(f"{head}: {len(rows)}")
        for row in rows:
            print(f"   ! {row}")
    print("\nNot checked by script: contradictions between notes, claims a newer source "
          "supersedes. See okf/runbooks/lint-the-wiki.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
