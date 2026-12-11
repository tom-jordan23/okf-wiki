#!/usr/bin/env python3
"""Rewrite okf/log.md headings from `## YYYY-MM-DD — title` to `## [YYYY-MM-DD] op | title`.

The `op` is a GUESS from the title's words, because the old heading did not record one. The
default run only prints each heading with the op it would use, so the owner can correct them;
--apply writes the file. Headings already in the new form are left alone, and nothing but
the heading lines changes. ADR-0009.

    python3 scripts/migrate_log_prefix.py [bundle_dir]            # report
    python3 scripts/migrate_log_prefix.py [bundle_dir] --apply    # write log.md

Ops: ingest | query | lint | decision | verify | build | migrate. No third-party dependencies.
"""
from __future__ import annotations

import os
import re
import sys

OLD = re.compile(r"^## (\d{4}-\d{2}-\d{2})\s+[—–-]+\s+(.+)$")
# First match wins. Keyword guesses only; a wrong op is cosmetic and the report lets the owner fix it.
GUESSES = (
    ("migrate", r"migrat|upgrad|convert"),
    ("verify", r"verif|re-?check"),
    ("lint", r"\blint|health pass|audit"),
    ("decision", r"\badr\b|adr-\d|decid|decision|accept"),
    ("ingest", r"ingest|intake|intaken|evidence pass|added (the )?source|new source"),
)


def guess_op(title: str) -> str:
    for op, pattern in GUESSES:
        if re.search(pattern, title, re.I):
            return op
    return "build"


def rewrite(text: str):
    """(new text, [(old heading, new heading), ...])."""
    changes, out = [], []
    for line in text.split("\n"):
        m = OLD.match(line)
        if m:
            new = f"## [{m.group(1)}] {guess_op(m.group(2))} | {m.group(2)}"
            changes.append((line, new))
            line = new
        out.append(line)
    return "\n".join(out), changes


def main(argv: list) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    bundle = args[0] if args else "okf"
    path = os.path.join(bundle, "log.md")
    if not os.path.isfile(path):
        print(f"error: {path} not found", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new, changes = rewrite(text)
    for old, n in changes:
        print(f"{old}\n  -> {n}")
    if not changes:
        print("nothing to change: no old-style headings")
        return 0
    if "--apply" in argv:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"\nrewrote {len(changes)} headings in {path}; check the guessed ops")
    else:
        print(f"\n{len(changes)} headings would change; re-run with --apply to write them")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
