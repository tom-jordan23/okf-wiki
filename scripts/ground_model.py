#!/usr/bin/env python3
"""Check that an architecture model's rows are grounded in the notes they cite (ADR-0010).

A cheap lexical grounding check, in the spirit of documentation-to-model trace-link recovery
(for instance KIT's ARDoCo; this is our own few lines, not that tool). For each row whose
state is `extracted` or `owner-stated`, the cited source note must mention the thing the row
names:

  element       the name (parenthetical notes like "(proposed)" dropped) appears in the note, or
                every significant word of it does
  relationship  the same, for the name of each end

`inferred` and `assumed` rows are not checked: they claim no direct mention, and are counted.

It finds rows whose citation does not mention them (a wrong source, a rename, an invented
element). It cannot find a row that is mentioned and still wrong, a synonym it does not
recognise (a false alarm), or an element the model should have and does not. Every finding is a
warning for a person to judge; exit 0 unless --strict.

Usage:
    python3 scripts/ground_model.py MODEL.md [--strict]
"""
from __future__ import annotations

import os
import re
import sys

import archmodel

STOP = {"the", "and", "for", "with", "from", "that", "this", "are", "its", "into", "one", "any", "all",
        "not", "but", "per", "via", "has", "have", "who", "how", "what", "our", "their", "than"}
CHECKED = ("extracted", "owner-stated")


def _stem(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


def tokens(text: str) -> list:
    found = re.findall(r"[a-z0-9][a-z0-9._+-]*", text.lower().replace("`", "").replace("*", ""))
    return [_stem(w.rstrip("._+-")) for w in found]  # "chat." at the end of a sentence is the word `chat`


def grounded(name: str, note_text: str) -> str | None:
    """How `name` is found in the note ('name' or 'words'), or None."""
    clean = re.sub(r"\([^)]*\)", " ", name).strip().lower()
    if not clean:
        return "name"
    body = " ".join(tokens(note_text))
    own = " ".join(tokens(clean))
    if own and re.search(rf"(?<![a-z0-9._+-]){re.escape(own)}(?![a-z0-9._+-])", body):
        return "name"
    significant = [w for w in tokens(clean) if len(w) >= 3 and w not in STOP]
    seen = set(body.split())
    if significant and all(w in seen for w in significant):
        return "words"
    return None


def check(model: dict, base_dir: str):
    """(warnings, counts). counts: rows checked, ungrounded, skipped (inferred or assumed)."""
    names = {e["id"]: e["name"] for e in model["elements"]}
    cache: dict = {}

    def note(src: str):
        if src in ("", "-"):
            return None
        if src not in cache:
            path = os.path.normpath(os.path.join(base_dir, src))
            cache[src] = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        return cache[src]

    warnings, checked, skipped = [], 0, 0
    for e in model["elements"]:
        if e["state"] not in CHECKED:
            skipped += 1
            continue
        text = note(e["source"])
        if text is None:
            continue
        checked += 1
        if grounded(e["name"], text) is None:
            warnings.append(f"line {e['_line']}: element {e['id']!r} ({e['name']}): "
                            f"{e['source']} does not mention it; wrong source, a rename, or `inferred`?")
    for r in model["relationships"]:
        if r["state"] not in CHECKED:
            skipped += 1
            continue
        text = note(r["source"])
        if text is None:
            continue
        checked += 1
        missing = [names[x] for x in (r["from"], r["to"]) if x in names and grounded(names[x], text) is None]
        if missing:
            warnings.append(f"line {r['_line']}: relationship {r['id']!r}: {r['source']} does not mention "
                            f"{' or '.join(repr(m) for m in missing)}")
    return warnings, {"checked": checked, "ungrounded": len(warnings), "skipped": skipped}


def main(argv: list) -> int:
    args = [a for a in argv[1:] if a != "--strict"]
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        model = archmodel.load(args[0])
    except (archmodel.ModelError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    warnings, n = check(model, os.path.dirname(os.path.abspath(args[0])))
    for w in warnings:
        print(f"warning: {w}")
    print(f"{n['checked']} rows checked, {n['ungrounded']} not grounded in their source, "
          f"{n['skipped']} inferred or assumed rows not checked")
    return 1 if warnings and "--strict" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
