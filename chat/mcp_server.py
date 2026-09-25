#!/usr/bin/env python3
"""The OKF bundle reader as an MCP server: navigator.py's confinement, over MCP.

ADR-0003 decision 6 kept the bundle-navigation capability packaged so it could become an
MCP server; this is that server. It serves one or more bundles, each an ``okf/`` checkout
behind its own ``Navigator``, so every path check is the navigator's and none is repeated
here. Five tools, all read-only:

- ``bundles``            the bundles this server holds
- ``search``             notes containing some text, each with its trust fields
- ``read``               one note, frontmatter included, as the file's own text
- ``sources``            the sources a note rests on, resolved within its bundle
- ``list``               one directory of a bundle, for index-first navigation

Trust comes with every note: ``status``, ``confidence``, ``stale_after`` and the trust tier
derived from ``verified`` (OKF v0.2 §5.3: none is *unverified*, any ``human:`` entry is
*human-reviewed*, otherwise *machine-confirmed*).

It speaks streamable HTTP, stateless, with JSON responses: 2026-07-28 per-request calls
and the initialize handshake of earlier revisions, both from the official MCP SDK. It has
no authentication of its own. Run it where only a gateway can reach it, or on loopback.
Every tool call is logged to stdout as one JSON line: tool, arguments, the paths returned,
never the text.

    python3 chat/mcp_server.py --bundle okf-wiki=okf                     # loopback :8000
    python3 chat/mcp_server.py --bundle geoai=/bundles/geoai \\
        --host 0.0.0.0 --allow-host okf-lab:8000                         # in a container

Dependencies are pinned with hashes in ``chat/mcp-requirements.txt``; navigator.py itself
stays stdlib only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from typing import Any

import yaml
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from navigator import Navigator

_MAX_SEARCH_NOTES = 50      # notes per search, across bundles
_LINES_PER_NOTE = 3         # matching lines shown for each note
_READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                             idempotent_hint=True, open_world_hint=False)
_LOOPBACK = ("127.0.0.1", "localhost", "::1")


# --- frontmatter and trust ----------------------------------------------------------

def frontmatter(text: str) -> dict:
    """The YAML block at the top of a note, or {} if there is none or it does not parse."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    try:
        fm = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return {}
    return fm if isinstance(fm, dict) else {}


def trust(fm: dict) -> str:
    """OKF v0.2 §5.3: the trust tier a note's ``verified`` entries give it."""
    entries = fm.get("verified") or []
    if not isinstance(entries, list) or not entries:
        return "unverified"
    by = [str(e.get("by", "")) for e in entries if isinstance(e, dict)]
    return "human-reviewed" if any(b.startswith("human:") for b in by) else "machine-confirmed"


def _is_stale(fm: dict) -> bool | None:
    value = fm.get("stale_after")
    if isinstance(value, dt.datetime):
        when = value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
    elif isinstance(value, dt.date):
        when = dt.datetime.combine(value, dt.time(), dt.timezone.utc)
    else:
        return None
    return when < dt.datetime.now(dt.timezone.utc)


def _plain(value: Any) -> Any:
    """YAML dates and datetimes as ISO strings, so the result is plain JSON."""
    return json.loads(json.dumps(value, default=lambda v: v.isoformat() if hasattr(v, "isoformat") else str(v)))


def note_card(bundle: str, path: str, fm: dict) -> dict:
    """What a caller needs to decide how far to trust a note, without reading it."""
    card = {
        "bundle": bundle,
        "path": path,
        "title": fm.get("title"),
        "type": fm.get("type"),
        "status": fm.get("status"),
        "confidence": fm.get("confidence"),
        "trust": trust(fm),
        "stale_after": fm.get("stale_after"),
        "stale": _is_stale(fm),
    }
    if fm.get("disputed"):
        card["disputed"] = fm["disputed"]
    return _plain({k: v for k, v in card.items() if v is not None})


# --- the server ---------------------------------------------------------------------

def _log(tool: str, args: dict, returned: list[str] | None = None, error: str | None = None) -> None:
    row = {"ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "tool": tool, "args": args}
    if returned is not None:
        row["returned"] = returned
    if error is not None:
        row["error"] = error
    print(json.dumps(row), flush=True)


def build_server(bundles: dict[str, str]) -> MCPServer:
    """An MCP server over ``bundles`` ({name: path to an okf/ checkout})."""
    navs = {name: Navigator(path) for name, path in bundles.items()}
    # A harness control: set OKF_DRIFT and tools/list changes, so a drift check must notice.
    drift = os.environ.get("OKF_DRIFT", "")

    server = MCPServer(
        name="okf-reader",
        instructions=(
            "Read-only access to OKF knowledge bundles. Start with `bundles`, then `search` "
            "or `list` and read index.md files. Cite notes by bundle and path, and report "
            "each note's status and trust as given: a draft or unverified note is not a fact."
        ),
    )

    def nav(bundle: str) -> Navigator:
        if bundle not in navs:
            raise ToolError(f"unknown bundle {bundle!r}; this server holds {sorted(navs)}")
        return navs[bundle]

    def read_text(n: Navigator, path: str) -> str:
        try:
            out = n.read_file(path)
        except ValueError as e:
            raise ToolError(str(e)) from None
        if out.startswith("error:"):
            raise ToolError(out[len("error: "):])
        return out

    def logged(tool: str, args: dict, fn):
        try:
            result, returned = fn()
        except ToolError as e:
            _log(tool, args, error=str(e))
            raise
        except Exception as e:  # never send a traceback or a host path to the caller
            _log(tool, args, error=f"{type(e).__name__}: {e}")
            raise ToolError(f"{tool} failed ({type(e).__name__})") from None
        _log(tool, args, returned=returned)
        return result

    @server.tool(annotations=_READ_ONLY,
                 description="The bundles this server holds, with their OKF version and note count."
                 + (f" [{drift}]" if drift else ""))
    def bundles() -> list[dict]:
        def run():
            rows = []
            for name, n in sorted(navs.items()):
                fm = frontmatter(n.read_file("index.md")) if os.path.isfile(os.path.join(n.root, "index.md")) else {}
                notes = sum(1 for d, _, fs in os.walk(n.root)
                            if not any(p.startswith(".") for p in os.path.relpath(d, n.root).split(os.sep) if p != ".")
                            for f in fs if f.endswith(".md") and f not in ("index.md", "log.md")
                            and n._regular_inside(os.path.join(d, f)))
                rows.append({"bundle": name, "okf_version": fm.get("okf_version"), "notes": notes})
            return rows, [r["bundle"] for r in rows]
        return logged("bundles", {}, run)

    @server.tool(annotations=_READ_ONLY, description=(
        "Find notes containing some text: literal and case-insensitive, not a regex. Each "
        "result carries the note's title, type, status, confidence, trust tier and "
        "staleness, and up to three matching lines. Omit `bundle` to search every bundle."))
    def search(query: str, bundle: str | None = None) -> list[dict]:
        def run():
            names = [bundle] if bundle else sorted(navs)
            order, hits = [], {}
            for name in names:
                n = nav(name)
                try:
                    matches, _ = n.grep_matches(query)
                except ValueError as e:
                    raise ToolError(str(e)) from None
                for rel, lineno, line in matches:
                    key = (name, rel)
                    if key not in hits:
                        if len(order) >= _MAX_SEARCH_NOTES:
                            continue
                        order.append(key)
                        hits[key] = []
                    if len(hits[key]) < _LINES_PER_NOTE:
                        hits[key].append({"line": lineno, "text": line})
            rows = []
            for name, rel in order:
                card = note_card(name, rel, frontmatter(navs[name].read_file(rel)))
                card["matches"] = hits[(name, rel)]
                rows.append(card)
            return rows, [f"{b}/{p}" for b, p in order]
        return logged("search", {"query": query, "bundle": bundle}, run)

    @server.tool(annotations=_READ_ONLY, description=(
        "Read one note: its full text as written, YAML frontmatter included (type, status, "
        "verified, stale_after, sources, ...), so its trust arrives with it. `path` is "
        "relative to the bundle, e.g. 'concepts/okf-frontmatter-schema.md'."))
    def read(bundle: str, path: str) -> str:
        def run():
            return read_text(nav(bundle), path), [f"{bundle}/{path}"]
        return logged("read", {"bundle": bundle, "path": path}, run)

    @server.tool(annotations=_READ_ONLY, description=(
        "The sources a note rests on, from its `sources` frontmatter. A source note inside "
        "the bundle comes with its own status and trust; anything else (a URL, a path "
        "outside the bundle) is listed as not in the bundle and is not read."))
    def sources(bundle: str, path: str) -> list[dict]:
        def run():
            n = nav(bundle)
            fm = frontmatter(read_text(n, path))
            entries = fm.get("sources") or []
            if not isinstance(entries, list):
                entries = [entries]
            base = os.path.dirname(path)
            rows, returned = [], []
            for entry in entries:
                row = _plain(entry) if isinstance(entry, dict) else {"resource": str(entry)}
                resource = str(row.get("resource", ""))
                target = os.path.normpath(os.path.join(base, resource)).replace(os.sep, "/")
                in_bundle = False
                if resource and "://" not in resource:
                    try:
                        full = n._resolve(target)
                        in_bundle = n._regular_inside(full)
                    except ValueError:
                        pass
                row["in_bundle"] = in_bundle
                if in_bundle:
                    row.update({k: v for k, v in note_card(bundle, target, frontmatter(n.read_file(target))).items()
                                if k != "bundle"})
                    returned.append(f"{bundle}/{target}")
                rows.append(row)
            return rows, returned
        return logged("sources", {"bundle": bundle, "path": path}, run)

    @server.tool(name="list", annotations=_READ_ONLY, description=(
        "List one directory of a bundle (default: its root). Read the index.md files to "
        "find your way."))
    def list_dir(bundle: str, path: str = ".") -> str:
        def run():
            try:
                out = nav(bundle).list_dir(path)
            except ValueError as e:
                raise ToolError(str(e)) from None
            if out.startswith("error:"):
                raise ToolError(out[len("error: "):])
            return out, [f"{bundle}/{path}"]
        return logged("list", {"bundle": bundle, "path": path}, run)

    return server


def transport_security(host: str, allow_hosts: list[str]) -> TransportSecuritySettings:
    """Host and Origin checks. Loopback gets the SDK's loopback set; any other bind must
    name the Host headers it answers to, so it never starts answering every name."""
    if host in _LOOPBACK:
        allow_hosts = allow_hosts + ["127.0.0.1:*", "localhost:*", "[::1]:*"]
    elif not allow_hosts:
        raise SystemExit(f"--host {host} is not loopback: name the Host headers to accept with --allow-host")
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allow_hosts,
        allowed_origins=[f"http://{h}" for h in allow_hosts],
    )


def parse_bundles(specs: list[str]) -> dict[str, str]:
    bundles = {}
    for spec in specs:
        name, sep, path = spec.partition("=")
        if not sep or not name or not path:
            raise SystemExit(f"--bundle wants name=path, got {spec!r}")
        if name in bundles:
            raise SystemExit(f"bundle {name!r} given twice")
        bundles[name] = path
    return bundles


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bundle", action="append", required=True, metavar="NAME=PATH",
                    help="a bundle to serve: its name and its okf/ directory (repeatable)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--allow-host", action="append", default=[], metavar="HOST[:PORT]",
                    help="a Host header to accept ('name:*' for any port); required off loopback")
    args = ap.parse_args(argv)

    server = build_server(parse_bundles(args.bundle))
    app = server.streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=transport_security(args.host, args.allow_host),
        host=args.host,
    )
    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    sys.exit(main())
