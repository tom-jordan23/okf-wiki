#!/usr/bin/env python3
"""Validate the okf/ knowledge bundle.

The bundle's declared version picks the rules: a bundle-root `index.md` carrying
`okf_version: "0.2"` is checked against OKF v0.2; any other bundle against v0.1 (ADR-0007).

Checks two layers:

1. OKF conformance (the three spec rules; errors)
   - every non-reserved .md file in the bundle has a parseable YAML frontmatter block
   - every such block has a non-empty `type`
   - reserved files (index.md, log.md) carry NO `type`
   - v0.1: every file, reserved ones included, has frontmatter (this template's reading)
   - v0.2: an `index.md` carries no frontmatter, except `okf_version` at the bundle root (§8)
2. Integrity (warnings)
   - v0.1 extension: claim-bearing notes (`status: verified|disputed`) cite `sources`;
     notes past `review_by` are flagged stale
   - v0.2 families (§5): `status` is draft|stable|deprecated; each `verified` entry has an
     actor `by` (§7) and an `at` instant; `stale_after` is an instant, and a note is stale
     once it has passed; each `sources` entry is a mapping with a `resource`; a verified
     note cites `sources`

3. Interview gate (warnings; ADR-0008): a `frame` note records the confirmed intent of an
   effort. Its human `intent_confirmed` event, required sections and question ledger are
   checked, and decision-support notes with no confirmed frame are reported once.
4. Source `read_depth` (when present) is one of the known values.

Templates (`templates/`) are skeletons: their placeholder links are not reported, and a
`source` note is its own evidence, so an empty `sources` on it is not reported either.

Cross-links are also resolved and reported, but OKF requires consumers to tolerate
broken links, so unresolved links are warnings, never errors.

Usage:
    python3 scripts/validate.py [bundle_dir] [--today YYYY-MM-DD]

Exit code is non-zero if any OKF conformance ERROR is found. Warnings never fail.
No third-party dependencies (frontmatter is parsed with a small built-in reader, so
this runs anywhere Python 3 does).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys

RESERVED = {"index.md", "log.md"}
# Fields whose presence implies the note makes verifiable claims and so should cite sources.
CLAIM_STATUSES = {"verified", "disputed"}

# --- Decision-support extension (NOT part of OKF; all checks below are WARNINGS) ---
# These `type:` values are the decision-support layer (ADR-0006). OKF permits arbitrary
# types, so an unknown type is never an error; we only apply positive per-type field rules
# when the type matches one we know. Every rule here degrades to a warning.
DS_TYPES = {"option", "criterion", "gate", "finding", "risk", "recommendation"}
# Register types carry an append-only lifecycle `state` from a per-type enum.
STATE_ENUMS = {
    "gate": {"open", "closed", "closed-alternate"},
    "finding": {"open", "resolved", "closed-alternate", "wontfix"},
    "risk": {"open", "mitigated", "accepted", "realized", "closed"},
}
SEVERITY_ENUM = {"low", "medium", "high", "critical"}
LEVEL_ENUM = {"low", "medium", "high"}  # likelihood / impact
# The stable-id prefix each type conventionally uses (e.g. FND-3), for the hint message.
ID_PREFIX = {
    "option": "OPT", "criterion": "CRIT", "gate": "GATE",
    "finding": "FND", "risk": "RISK", "recommendation": "REC",
}


# --- Interview gate (ADR-0008; all checks WARNINGS) ---
LEDGER_STATES = {"open", "answered", "deferred", "assumed"}
READ_DEPTHS = {"full-text", "abstract", "summary-tool", "landing-page", "not-read"}
# Sections a frame must carry, matched on the start of an H2 heading (case-insensitive).
FRAME_SECTIONS = ("the decision", "who decides", "scope", "what a good answer looks like",
                  "constraints", "leanings", "question ledger")


def split_frontmatter(text: str):
    """Return (frontmatter_str | None, body_str). Frontmatter is the block between the
    leading '---' and the next '---' line."""
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    return text[3:end], text[end + 4:]


def scalar(fm: str, key: str):
    """Crude single-line scalar extractor. Good enough for our flat frontmatter."""
    m = re.search(rf"(?m)^{re.escape(key)}:\s*(.*)$", fm)
    if not m:
        return None
    return m.group(1).strip().strip('"').strip("'")


def has_nonempty_list(fm: str, key: str) -> bool:
    """True if `key:` is a non-empty inline list ([a, b]) or a block list with items."""
    inline = re.search(rf"(?m)^{re.escape(key)}:\s*\[(.*?)\]\s*$", fm)
    if inline:
        return bool(inline.group(1).strip())
    # block form: key: on its own line, followed by `  - ...` items
    block = re.search(rf"(?m)^{re.escape(key)}:\s*$\n((?:\s*-\s+.*\n?)+)", fm)
    return bool(block)


# --- v0.2 helpers -------------------------------------------------------------------

V02_STATUS = {"draft", "stable", "deprecated"}
INSTANT = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:\d\d)$")
ACTOR = re.compile(r"^(human|process):\S+$|^[^\s/:]+/\S+$")


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def _split_flow(inner: str) -> list[str]:
    """Split the inside of a flow collection on commas that are not inside quotes."""
    parts, cur, q = [], "", None
    for ch in inner:
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "\"'":
            q, cur = ch, cur + ch
        elif ch == ",":
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def _flow_map(text: str) -> dict | None:
    """`{a: b, c: "d"}` -> {"a": "b", "c": "d"}; None if it is not a flow mapping."""
    text = text.strip()
    if not (text.startswith("{") and text.endswith("}")):
        return None
    out = {}
    for part in _split_flow(text[1:-1]):
        if ":" not in part:
            return None
        k, v = part.split(":", 1)
        out[k.strip()] = _unquote(v)
    return out


def list_of_maps(fm: str, key: str):
    """Read `key` as a list of mappings, in the shapes v0.2 uses: `key: []`, a bare flow
    mapping (`key: {by: x, at: y}`, one entry), or a block list whose items are flow
    mappings (`- {a: b}`), block mappings (`- a: b` then indented `c: d`) or scalars.
    Returns None if the key is absent; a scalar item comes back as a str."""
    lines = fm.split("\n")
    for i, line in enumerate(lines):
        m = re.match(rf"^{re.escape(key)}:\s*(.*?)\s*(#.*)?$", line)
        if not m:
            continue
        rest = m.group(1)
        if rest == "[]":
            return []
        if rest:
            fmap = _flow_map(rest)
            if fmap is not None:
                return [fmap]
            if rest.startswith("["):
                return [_unquote(x) for x in _split_flow(rest.strip("[]"))]
            return [_unquote(rest)]
        items, cur = [], None
        for nxt in lines[i + 1:]:
            if not nxt.strip() or nxt.lstrip().startswith("#"):
                continue
            if not nxt.startswith((" ", "\t", "-")):
                break
            body = nxt.strip()
            if body.startswith("- "):
                val = body[2:].strip()
                fmap = _flow_map(val)
                if fmap is not None:
                    cur = fmap
                elif re.match(r"^[\w-]+:", val):
                    k, v = val.split(":", 1)
                    cur = {k.strip(): _unquote(v)}
                else:
                    cur = _unquote(val)
                items.append(cur)
            elif isinstance(cur, dict) and re.match(r"^[\w-]+:", body):
                k, v = body.split(":", 1)
                cur[k.strip()] = _unquote(v)
        return items
    return None


def declared_version(bundle: str) -> str:
    """The OKF version the bundle declares in its root index.md, or "0.1"."""
    try:
        with open(os.path.join(bundle, "index.md"), encoding="utf-8") as f:
            fm, _ = split_frontmatter(f.read())
    except OSError:
        return "0.1"
    return (scalar(fm, "okf_version") if fm else None) or "0.1"


def frontmatter_keys(fm: str) -> list[str]:
    return re.findall(r"(?m)^([A-Za-z_][\w-]*):", fm)


def parse_date(value: str | None):
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate the OKF knowledge bundle.")
    ap.add_argument("bundle", nargs="?", default="okf", help="bundle directory (default: okf)")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD) for staleness checks")
    args = ap.parse_args()

    today = parse_date(args.today) or dt.date.today()
    now = dt.datetime.combine(today, dt.time.max, tzinfo=dt.timezone.utc) if args.today \
        else dt.datetime.now(dt.timezone.utc)
    bundle = args.bundle

    if not os.path.isdir(bundle):
        print(f"error: bundle directory not found: {bundle}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    checked = 0
    ds_notes: list[str] = []      # decision-support notes that are not worked examples
    confirmed_frames = 0          # real (non-example) frames with a human intent_confirmed
    version = declared_version(bundle)
    v02 = version == "0.2"
    if version not in ("0.1", "0.2"):
        errors.append(f"{bundle}/index.md: okf_version {version!r} is not one this validator knows (0.1, 0.2)")

    md_files = []
    for root, _, files in os.walk(bundle):
        for fn in files:
            if fn.endswith(".md"):
                md_files.append(os.path.join(root, fn))

    for path in sorted(md_files):
        checked += 1
        fn = os.path.basename(path)
        reserved = fn in RESERVED
        with open(path, encoding="utf-8") as f:
            text = f.read()
        fm, body = split_frontmatter(text)

        # --- v0.2 §8: index files carry no frontmatter, but the root may declare okf_version ---
        if v02 and fn == "index.md":
            if fm is not None:
                root = os.path.normpath(os.path.dirname(path)) == os.path.normpath(bundle)
                extra = [k for k in frontmatter_keys(fm) if not (root and k == "okf_version")]
                if extra:
                    errors.append(f"{path}: an index.md carries no frontmatter in v0.2 "
                                  f"(§8; only the bundle root may declare okf_version): {', '.join(extra)}")
            continue
        if v02 and fn == "log.md" and fm is None:
            continue

        # --- OKF rule 1: parseable frontmatter present ---
        if fm is None:
            errors.append(f"{path}: no parseable YAML frontmatter block")
            continue

        # --- v0.2 rule 1, the common way to break it: `title: A: B` is not valid YAML ---
        if v02:
            for k, v in re.findall(r"(?m)^([A-Za-z_][\w-]*):[ \t]+(.*)$", fm):
                v = re.sub(r"(^|\s+)#.*$", "", v).strip()  # a comment is not the value
                if v and v[0] not in "\"'[{|>&*!" and ": " in v:
                    errors.append(f"{path}: `{k}` holds an unquoted ': ', so the frontmatter is not "
                                  f"parseable YAML; quote the value")

        type_val = scalar(fm, "type")
        has_type = bool(type_val)

        # --- OKF rule 2 + reserved-file exemption ---
        if reserved:
            if has_type:
                errors.append(f"{path}: reserved file (index.md/log.md) must NOT carry a `type`")
        else:
            if not has_type:
                errors.append(f"{path}: non-reserved file missing a non-empty `type`")

        status = scalar(fm, "status")
        status = status.split("#")[0].strip() if status else status
        is_tpl = "templates" in os.path.relpath(path, bundle).split(os.sep)
        is_example = fn.startswith("EXAMPLE-")
        if v02:
            warnings.extend(check_v02(path, fm, reserved, status, now, type_val))
        else:
            # --- Integrity: claim-bearing notes should cite sources ---
            if not reserved and status in CLAIM_STATUSES and not has_nonempty_list(fm, "sources"):
                # self-sourced meta notes legitimately have empty sources; flag as warning, not error
                warnings.append(f"{path}: status '{status}' but `sources` is empty (ok only if self-sourced)")

            # --- Integrity: staleness ---
            review_by = parse_date(scalar(fm, "review_by"))
            if review_by and review_by < today and status != "stale":
                warnings.append(f"{path}: review_by {review_by} has passed; mark `stale` and re-verify")

        # --- Decision-support extension: per-type field rules (warnings only) ---
        if not reserved and type_val in DS_TYPES:
            # Every decision-support note needs a stable cross-reference handle.
            if not scalar(fm, "id"):
                warnings.append(f"{path}: type '{type_val}' should carry a stable `id` (e.g. {ID_PREFIX[type_val]}-1)")
            # Register types: append-only `state` from a per-type enum.
            if type_val in STATE_ENUMS:
                state = scalar(fm, "state")
                allowed = STATE_ENUMS[type_val]
                if not state:
                    warnings.append(f"{path}: type '{type_val}' should carry a `state` ({' | '.join(sorted(allowed))})")
                elif state not in allowed:
                    warnings.append(f"{path}: `state: {state}` not valid for '{type_val}' (expected {' | '.join(sorted(allowed))})")
            if type_val == "finding":
                sev = scalar(fm, "severity")
                if sev and sev not in SEVERITY_ENUM:
                    warnings.append(f"{path}: `severity: {sev}` not in {' | '.join(sorted(SEVERITY_ENUM))}")
            if type_val == "risk":
                for field in ("likelihood", "impact"):
                    val = scalar(fm, field)
                    if val and val not in LEVEL_ENUM:
                        warnings.append(f"{path}: `{field}: {val}` not in {' | '.join(sorted(LEVEL_ENUM))}")
            if type_val == "recommendation" and not re.search(r"(?mi)^#{1,6}\s+open decisions\b", body):
                warnings.append(f"{path}: recommendation is missing an `## Open decisions` section "
                                f"(the 'for reaction, not decision' convention)")

        # --- Interview gate: frames, source read depth, decision-support notes without a frame ---
        if not reserved and not is_tpl:
            if type_val == "frame":
                frame_warnings, confirmed = check_frame(path, fm, body)
                warnings.extend(frame_warnings)
                if confirmed and not is_example:
                    confirmed_frames += 1
            elif type_val in DS_TYPES and not is_example:
                ds_notes.append(path)
            if type_val == "source":
                depth = scalar(fm, "read_depth")
                depth = depth.split("#")[0].strip() if depth else depth
                if depth and depth not in READ_DEPTHS:
                    warnings.append(f"{path}: `read_depth: {depth}` not in {' | '.join(sorted(READ_DEPTHS))}")

        # --- Link resolution (warnings only; OKF tolerates broken links) ---
        for target in ([] if is_tpl else re.findall(r"\]\(([^)]+)\)", body)):
            t = target.split("#")[0].strip()
            if not t or t.startswith(("http://", "https://", "mailto:")):
                continue
            if t.endswith(".md"):
                resolved = os.path.normpath(os.path.join(os.path.dirname(path), t))
                if not os.path.exists(resolved):
                    warnings.append(f"{path}: unresolved link -> {target}")

    if ds_notes and not confirmed_frames:
        warnings.append(f"{len(ds_notes)} decision-support note(s) but no `frame` note with a human "
                        f"`intent_confirmed` (ADR-0008): interview the owner and confirm the frame before "
                        f"options, criteria or a recommendation (e.g. {ds_notes[0]})")

    print(f"Checked {checked} markdown files in {bundle}/ (declares OKF v{version})\n")
    print(f"OKF v{version} conformance:")
    print(f"  [{'FAIL' if errors else 'PASS'}] frontmatter parseable; non-empty `type` on "
          f"non-reserved files; no `type` on reserved files"
          + ("; no frontmatter in index files" if v02 else ""))
    for e in errors:
        print(f"   x {e}")

    print("\nIntegrity + links (warnings, non-fatal):")
    if warnings:
        for w in warnings:
            print(f"   ! {w}")
    else:
        print("   none")

    return 1 if errors else 0


def check_frame(path: str, fm: str, body: str) -> tuple[list[str], bool]:
    """Warnings for a `frame` note (ADR-0008) and whether a human has confirmed its intent.

    `intent_confirmed` is an event like `verified`, but only a person can make it: an agent
    entry is flagged. Ledger rows are `| Q-n | question | blocking | state | answer | source |`."""
    out = []
    if not scalar(fm, "id"):
        out.append(f"{path}: type 'frame' should carry a stable `id` (e.g. FRAME-1)")
    for h in FRAME_SECTIONS:
        if not re.search(rf"(?mi)^##\s+{re.escape(h)}", body):
            out.append(f"{path}: frame is missing its `## {h.capitalize()}` section")
    entries = list_of_maps(fm, "intent_confirmed") or []
    human = False
    for e in entries:
        if not isinstance(e, dict):
            out.append(f"{path}: an `intent_confirmed` entry must be a mapping {{by, at, scope}}, not {e!r}")
            continue
        if not e.get("by", "").startswith("human:"):
            out.append(f"{path}: `intent_confirmed` by {e.get('by')!r}: only a person confirms intent (human:<id>)")
            continue
        if not INSTANT.match(e.get("at", "")):
            out.append(f"{path}: `intent_confirmed` at {e.get('at')!r} is not an ISO 8601 instant with an offset")
            continue
        human = True
    for line in body.split("\n"):
        if not re.match(r"^\|\s*Q-\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        qid = cells[0]
        if len(cells) < 6:
            out.append(f"{path}: ledger row {qid} needs 6 columns (#, question, blocking, state, answer, source)")
            continue
        blocking, state, answer, source = cells[2].lower(), cells[3].lower(), cells[4], cells[5]
        if state not in LEDGER_STATES:
            out.append(f"{path}: ledger row {qid} `{state}` is not a state ({' | '.join(sorted(LEDGER_STATES))})")
        elif state == "answered" and not source.strip("-— "):
            out.append(f"{path}: ledger row {qid} is answered but names no source (link the interview note)")
        elif state == "assumed" and not answer.strip("-— "):
            out.append(f"{path}: ledger row {qid} is assumed but states no assumption")
        elif state == "open" and blocking == "yes" and human:
            out.append(f"{path}: intent is confirmed but blocking question {qid} is still open")
    return out, human


def check_v02(path: str, fm: str, reserved: bool, status: str | None, now: dt.datetime,
              type_val: str | None = None) -> list[str]:
    """The v0.2 provenance, trust and lifecycle families (§5, §7). Warnings only: OKF
    consumers must not reject a concept over them (§11)."""
    out = []
    if status is not None and status not in V02_STATUS:
        out.append(f"{path}: `status: {status}` is not a v0.2 lifecycle state ({' | '.join(sorted(V02_STATUS))})")
    verified = list_of_maps(fm, "verified")
    for e in verified or []:
        if not isinstance(e, dict):
            out.append(f"{path}: a `verified` entry must be a mapping {{by, at}}, not {e!r}")
            continue
        if not ACTOR.match(e.get("by", "")):
            out.append(f"{path}: `verified` by {e.get('by')!r} is not an actor (human:<id>, process:<id>, <producer>/<version>)")
        if "YYYY" not in e.get("at", "") and not INSTANT.match(e.get("at", "")):
            out.append(f"{path}: `verified` at {e.get('at')!r} is not an ISO 8601 instant with an offset")
    stale_after = scalar(fm, "stale_after")
    if stale_after and "YYYY" not in stale_after:  # templates carry a placeholder
        stale_after = stale_after.split("#")[0].strip()
        if not INSTANT.match(stale_after):
            out.append(f"{path}: `stale_after: {stale_after}` is not an ISO 8601 instant with an offset")
        else:
            when = dt.datetime.fromisoformat(stale_after.replace("Z", "+00:00"))
            if now >= when:
                out.append(f"{path}: stale since {stale_after}; re-verify and move `stale_after` on")
    sources = list_of_maps(fm, "sources")
    for e in sources or []:
        if not isinstance(e, dict) or not e.get("resource"):
            out.append(f"{path}: a `sources` entry needs a `resource` (v0.2 §5.1): {e!r}")
    if not reserved and verified and not sources and type_val != "source":
        out.append(f"{path}: verified but `sources` is empty (ok only if self-sourced)")
    return out


if __name__ == "__main__":
    raise SystemExit(main())
