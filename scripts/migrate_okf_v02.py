#!/usr/bin/env python3
"""Migrate an okf/ bundle from OKF v0.1 + this template's integrity extension to OKF v0.2,
as ADR-0007 decides. Frontmatter only: every note body stays byte-identical.

Per concept note (and log.md):
- `status`: verified -> stable, draft -> draft, disputed -> draft plus `disputed: true`
- `verified_by` + `last_verified` -> `verified: [{by: <actor>, at: <date>T00:00:00Z}]`
  - the owner's address -> `human:tom-jordan23`
  - `claude ...` -> `claude/unrecorded`, and any words after "claude" become `scope:`
  - anything else is refused: the script never guesses an identity
- `review_by: <date>` -> `stale_after: <date>T00:00:00Z`
- `sources: [<path>, ...]` -> `sources: [{id: <file stem>, resource: <path>}, ...]`
- `timestamp`, `created`, `confidence` and the source-evidence fields are kept

Also, per note: a top-level text value with an unquoted ": " inside it (`title: A: B`) is
not valid YAML, so OKF's first conformance rule fails on it. It is quoted; the text is kept.

Per index.md: its frontmatter is removed (v0.2 §8), except that the bundle root's becomes
just `okf_version: "0.2"`, the declaration validate.py keys off.

It plans the whole bundle first. If any note cannot be mapped, it changes nothing and
lists why. Without --apply it only reports.

Usage:
    python3 scripts/migrate_okf_v02.py [bundle_dir] [--apply]

No third-party dependencies.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

OWNER_ADDRESSES = {"tom.jordan23@gmail.com": "human:tom-jordan23"}
AGENT = "claude/unrecorded"
# v0.2 statuses pass through: a note that already arrived in v0.2 form (e.g. a template
# carried by propagate.py) is left as it is.
STATUS = {"verified": "stable", "draft": "draft", "disputed": "draft", "stable": "stable", "deprecated": "deprecated"}
DATE = re.compile(r"^\d{4}-\d\d-\d\d$|^YYYY-MM-DD$")  # the templates carry the placeholder


class Refused(Exception):
    pass


def split(text: str):
    """(frontmatter lines, body) or (None, text). The body is everything after the closing
    '---' line, byte for byte."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 3)
    if end == -1:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            return None, text
    return text[4:end].split("\n"), text[end + 5:]


def value_and_comment(rest: str):
    """`draft   # note` -> ('draft', '   # note'). A '#' inside quotes is not a comment."""
    m = re.match(r"""^((?:"[^"]*"|'[^']*'|[^#])*?)(\s+#.*)?$""", rest)
    return (m.group(1).strip(), m.group(2) or "") if m else (rest.strip(), "")


def unquote(v: str) -> str:
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v


def q(s: str) -> str:
    """A YAML double-quoted scalar (JSON strings are valid YAML)."""
    return json.dumps(s, ensure_ascii=False)


def actor(verified_by: str, where: str):
    """(actor, scope or None) for a verified_by value, or Refused."""
    v = unquote(verified_by.strip())
    if v in OWNER_ADDRESSES:
        return OWNER_ADDRESSES[v], None
    m = re.match(r"^claude\b\s*(.*)$", v, re.I | re.S)
    if m:
        scope = m.group(1).strip()
        if scope.startswith("(") and scope.endswith(")"):
            scope = scope[1:-1].strip()
        return AGENT, scope or None
    raise Refused(f"{where}: verified_by {v!r} is neither the owner nor claude; map it by hand")


def needs_quotes(rest: str) -> bool:
    """A plain top-level scalar with ': ' inside is a YAML error; quoting fixes it."""
    val = value_and_comment(rest)[0]
    return bool(val) and val[0] not in "\"'[{|>&*!" and ": " in val


def source_entries(items: list[str], where: str) -> list[str]:
    out, seen = [], {}
    for raw in items:
        path = unquote(raw.strip())
        if not path:
            continue
        if path.startswith("{"):
            out.append(f"  - {path}")  # already a mapping
            continue
        stem = os.path.splitext(os.path.basename(path))[0] or "source"
        seen[stem] = seen.get(stem, 0) + 1
        sid = stem if seen[stem] == 1 else f"{stem}-{seen[stem]}"
        res = path if re.match(r"^[\w./~-]+$", path) else q(path)
        out.append(f"  - {{id: {sid}, resource: {res}}}")
    return out


def migrate_note(lines: list[str], where: str) -> list[str]:
    """The new frontmatter lines for a concept note or log.md."""
    get = {}
    for ln in lines:
        m = re.match(r"^([A-Za-z_][\w-]*):(.*)$", ln)
        if m and m.group(1) not in get:
            get[m.group(1)] = m.group(2)
    vb = value_and_comment(get.get("verified_by", ""))[0]
    lv = value_and_comment(get.get("last_verified", ""))[0]
    entry = None
    if vb and lv:
        if not DATE.match(lv):
            raise Refused(f"{where}: last_verified {lv!r} is not a date")
        by, scope = actor(vb, where)
        entry = f"  - {{by: {q(by)}, at: {lv}T00:00:00Z" + (f", scope: {q(scope)}" if scope else "") + "}"
    elif vb and not lv:
        raise Refused(f"{where}: verified_by is set but last_verified is empty, so there is no `at`")

    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        key = re.match(r"^([A-Za-z_][\w-]*):(.*)$", ln)
        if ln.strip() == "# --- OKF v0.1 ---":
            out.append("# --- OKF v0.2 ---")
        elif ln.strip() == "# --- integrity extension (NOT part of OKF) ---":
            out.append("# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---")
        elif key and key.group(1) == "status":
            val, com = value_and_comment(key.group(2))
            if val not in STATUS:
                raise Refused(f"{where}: status {val!r} has no v0.2 mapping")
            out.append(f"status: {STATUS[val]}{com}")
            if val == "disputed":
                out.append("disputed: true")
        elif key and key.group(1) == "verified_by":
            if entry:
                out += ["verified:", entry]
        elif key and key.group(1) == "last_verified":
            pass
        elif key and key.group(1) == "review_by":
            val, com = value_and_comment(key.group(2))
            if val:
                if not DATE.match(val):
                    raise Refused(f"{where}: review_by {val!r} is not a date")
                out.append(f"stale_after: {val}T00:00:00Z{com}")
        elif key and key.group(1) == "sources":
            val, com = value_and_comment(key.group(2))
            items = []
            if val.startswith("[") and val.endswith("]"):
                items = [x for x in val[1:-1].split(",") if x.strip()]
            elif val:
                raise Refused(f"{where}: sources {val!r} is neither a list nor empty")
            # A block list may carry comment lines between its items; they stay in place.
            block, j = [], i + 1
            while j < len(lines) and (re.match(r"^\s+-\s", lines[j]) or re.match(r"^\s+#", lines[j])):
                block.append(lines[j])
                j += 1
            if items or block:
                converted = source_entries(items, where)
                for b in block:
                    if re.match(r"^\s+#", b):
                        converted.append(b)
                    else:
                        converted += source_entries([re.sub(r"^\s+-\s+", "", b)], where)
                out += [f"sources:{com}"] + converted
            else:
                out.append(ln)
            i = j
            continue
        elif key and needs_quotes(key.group(2)):
            val, com = value_and_comment(key.group(2))
            out.append(f"{key.group(1)}: {q(val)}{com}")
        else:
            out.append(ln)
        i += 1
    return out


def plan(bundle: str):
    """[(path, new text)] for every file that changes, or Refused."""
    root = os.path.normpath(bundle)
    root_index = os.path.join(root, "index.md")
    with open(root_index, encoding="utf-8") as f:
        fm, _ = split(f.read())
    if fm and any(re.match(r'^okf_version:\s*"?0\.2"?\s*$', ln) for ln in fm):
        return None  # already migrated
    changes, refusals = [], []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        for fn in sorted(fns):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(dp, fn)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            fm, body = split(text)
            try:
                if fn == "index.md":
                    new = ('---\nokf_version: "0.2"\n---\n' + body) if path == root_index else body
                elif fm is None:
                    continue
                else:
                    new = "---\n" + "\n".join(migrate_note(fm, path)) + "\n---\n" + body
            except Refused as e:
                refusals.append(str(e))
                continue
            if split(new)[1] != body and fn != "index.md":
                refusals.append(f"{path}: the body would change; refusing")
            elif new != text:
                changes.append((path, new))
    if refusals:
        raise Refused("\n".join(refusals))
    return changes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("bundle", nargs="?", default="okf")
    ap.add_argument("--apply", action="store_true", help="rewrite the files (default: report only)")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(a.bundle, "index.md")):
        print(f"no bundle-root index.md in {a.bundle}", file=sys.stderr)
        return 2
    try:
        changes = plan(a.bundle)
    except Refused as e:
        print(f"refused, nothing changed:\n{e}")
        return 1
    if changes is None:
        print(f"{a.bundle}: already declares OKF v0.2; nothing to do")
        return 0
    kinds = {"index": 0, "note": 0}
    for path, new in changes:
        kinds["index" if path.endswith("index.md") else "note"] += 1
        if a.apply:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
    verb = "rewrote" if a.apply else "would rewrite (dry run; --apply to write)"
    print(f"{a.bundle}: {verb} {kinds['note']} notes and {kinds['index']} index files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
