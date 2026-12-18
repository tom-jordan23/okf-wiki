#!/usr/bin/env python3
"""Parse and check an architecture-model note (okf/templates/architecture-model.md).

The model note is the single input to every architecture renderer (ADR-0010). This module
reads its three tables (Elements, Relationships, Layer coverage) and checks them. Renderers
import `load` and `check`; they never read the bundle directly.

Stdlib only. Run on its own to check a model:

    python3 scripts/archmodel.py okf/architecture/<name>-model.md

Exit 1 if there are errors; warnings never change the exit code.
"""
from __future__ import annotations

import os
import re
import sys

COLUMNS = {
    "Elements": ["id", "name", "layer", "kind", "c4", "description", "source", "claim", "state", "confidence"],
    "Relationships": ["id", "from", "type", "to", "label", "source", "claim", "state", "confidence"],
    "Layer coverage": ["layer", "coverage", "evidence", "note"],
}

# Keep in step with the template's "Vocabulary" section; test_archmodel.py fails on drift.
LAYERS = ("motivation", "strategy", "business", "application", "data", "technology",
          "physical", "implementation", "cross-cutting")
KINDS = {
    "motivation": ("stakeholder", "driver", "assessment", "goal", "outcome", "principle", "requirement", "constraint"),
    "strategy": ("capability", "value-stream", "resource", "course-of-action"),
    "business": ("business-actor", "business-role", "business-process", "business-service", "business-object"),
    "application": ("application-component", "application-service", "application-interface", "application-process"),
    "data": ("data-object",),
    "technology": ("node", "device", "system-software", "technology-service", "artifact", "communication-network"),
    "physical": ("facility", "equipment"),
    "implementation": ("work-package", "deliverable", "plateau", "gap"),
}
C4 = ("person", "system", "container", "component", "external", "-")
REL_TYPES = ("composition", "aggregation", "assignment", "realization", "serving", "access",
             "influence", "triggering", "flow", "specialization", "association")
STATES = ("extracted", "inferred", "owner-stated", "assumed")
CONFIDENCE = ("low", "medium", "high")
COVERAGE = ("present", "thin", "absent", "n/a-confirmed")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")

# Which relationship types ArchiMate 3.2 allows between two element types: Archi's matrix, vendored
# by scripts/vendor_archi_matrix.py (MIT, see data/ARCHI-LICENSE.txt). Not compared with the spec.
MATRIX_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "archimate-relationships.tsv")
REL_LETTER = {"composition": "c", "aggregation": "g", "assignment": "i", "realization": "r", "serving": "v",
              "access": "a", "influence": "n", "triggering": "t", "flow": "f", "specialization": "s",
              "association": "o"}
_matrix: dict | None = None


def camel(kind: str) -> str:
    return "".join(w.capitalize() for w in kind.split("-"))


def matrix() -> dict:
    """{(SourceType, TargetType): letters}, or {} when the data file is missing (the check is then skipped)."""
    global _matrix
    if _matrix is None:
        _matrix = {}
        if os.path.isfile(MATRIX_FILE):
            with open(MATRIX_FILE, encoding="utf-8") as f:
                for line in f:
                    if line.strip() and not line.startswith("#"):
                        src, dst, letters = line.rstrip("\n").split("\t")
                        _matrix[(src, dst)] = letters
    return _matrix


def allowed_relationships(from_kind: str, to_kind: str):
    """The relationship types ArchiMate allows from one element kind to another, or None if unknown."""
    letters = matrix().get((camel(from_kind), camel(to_kind)))
    return None if letters is None else [t for t, c in REL_LETTER.items() if c in letters]


def invalid_relationships(model: dict) -> list:
    """Rows whose type ArchiMate 3.2 does not allow between the two element kinds (per Archi's matrix)."""
    kinds = {e["id"]: e["kind"] for e in model["elements"]}
    bad = []
    for r in model["relationships"]:
        if r["from"] in kinds and r["to"] in kinds and r["type"] in REL_LETTER:
            allowed = allowed_relationships(kinds[r["from"]], kinds[r["to"]])
            if allowed is not None and r["type"] not in allowed:
                bad.append((r, kinds[r["from"]], kinds[r["to"]], allowed))
    return bad


class ModelError(Exception):
    """The note cannot be read as a model (missing table, wrong columns, ragged row)."""


def _body(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end >= 0:
            return text[end + 4:]
    return text


def _frontmatter_title(text: str) -> str:
    m = re.search(r"(?m)^title:[ \t]*(.*)$", text.split("\n---", 1)[0])
    return m.group(1).strip().strip("\"'") if m else ""


def _section(body: str, heading: str):
    """(start_line_no, lines) of the section under `## heading`, or None."""
    lines = body.split("\n")
    start = None
    for i, line in enumerate(lines):
        if re.match(rf"^##\s+{re.escape(heading)}\s*$", line):
            start = i + 1
            break
    if start is None:
        return None
    out = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        out.append(line)
    return start, out


def _rows(section_name: str, body: str) -> list:
    sec = _section(body, section_name)
    if sec is None:
        raise ModelError(f"missing section `## {section_name}`")
    start, lines = sec
    table = [(start + i + 1, l) for i, l in enumerate(lines) if l.strip().startswith("|")]
    if len(table) < 2:
        raise ModelError(f"`## {section_name}` has no table")
    cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    want = COLUMNS[section_name]
    head = cells(table[0][1])
    if head != want:
        raise ModelError(f"`## {section_name}` columns are {head}, expected {want}")
    rows = []
    for lineno, line in table[2:]:  # table[1] is the |---| separator
        c = cells(line)
        if len(c) != len(want):
            raise ModelError(f"line {lineno}: {len(c)} cells in `{section_name}`, expected {len(want)} (a `|` inside a cell?)")
        row = dict(zip(want, c))
        row["_line"] = lineno
        rows.append(row)
    return rows


def parse(text: str) -> dict:
    body = _body(text)
    m = re.search(r"(?m)^#\s+(?:Architecture model:\s*)?(.+?)\s*$", body)
    return {
        "title": (m.group(1) if m else "") or _frontmatter_title(text) or "Architecture model",
        "elements": _rows("Elements", body),
        "relationships": _rows("Relationships", body),
        "coverage": _rows("Layer coverage", body),
    }


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        model = parse(f.read())
    model["path"] = path
    return model


def check(model: dict, base_dir: str | None = None):
    """Return (errors, warnings), each a list of strings. A renderer must stop on errors.

    base_dir, when given, is the folder `source` paths are relative to (the model note's own
    folder); a source that does not resolve to a file is then an error.
    """
    errors, warnings = [], []
    ids = {}
    for e in model["elements"]:
        at = f"line {e['_line']}"
        if not ID_RE.match(e["id"]):
            errors.append(f"{at}: element id {e['id']!r} must match {ID_RE.pattern}")
        if e["id"] in ids:
            errors.append(f"{at}: duplicate element id {e['id']!r}")
        ids[e["id"]] = e
        if not e["name"]:
            errors.append(f"{at}: element {e['id']!r} has no name")
        if e["layer"] not in LAYERS:
            errors.append(f"{at}: {e['id']}: layer {e['layer']!r} not one of {', '.join(LAYERS)}")
        else:
            valid = KINDS.get(e["layer"]) or tuple(k for ks in KINDS.values() for k in ks)  # cross-cutting: any
            if e["kind"] not in valid:
                errors.append(f"{at}: {e['id']}: kind {e['kind']!r} is not valid in layer {e['layer']!r}")
        if e["c4"] not in C4:
            errors.append(f"{at}: {e['id']}: c4 {e['c4']!r} not one of {', '.join(C4)}")
        _check_provenance(e, at, e["id"], errors, base_dir)
    rel_ids = set()
    linked = set()
    for r in model["relationships"]:
        at = f"line {r['_line']}"
        if not ID_RE.match(r["id"]):
            errors.append(f"{at}: relationship id {r['id']!r} must match {ID_RE.pattern}")
        if r["id"] in rel_ids:
            errors.append(f"{at}: duplicate relationship id {r['id']!r}")
        rel_ids.add(r["id"])
        if r["type"] not in REL_TYPES:
            errors.append(f"{at}: {r['id']}: type {r['type']!r} not one of {', '.join(REL_TYPES)}")
        for end in ("from", "to"):
            if r[end] not in ids:
                errors.append(f"{at}: {r['id']}: `{end}` {r[end]!r} is not an element id")
            else:
                linked.add(r[end])
        _check_provenance(r, at, r["id"], errors, base_dir)
    for r, fk, tk, allowed in invalid_relationships(model):
        warnings.append(f"line {r['_line']}: {r['id']}: ArchiMate 3.2 does not allow `{r['type']}` from {fk} to {tk}"
                        f" (allowed: {', '.join(allowed) or 'none'}); render_archimate.py will refuse it")
    for e in model["elements"]:
        if e["id"] not in linked:
            warnings.append(f"line {e['_line']}: element {e['id']!r} has no relationships (a missed link?)")
    seen_layers = set()
    for c in model["coverage"]:
        at = f"line {c['_line']}"
        if c["layer"] not in LAYERS:
            errors.append(f"{at}: coverage layer {c['layer']!r} not one of {', '.join(LAYERS)}")
            continue
        seen_layers.add(c["layer"])
        if c["coverage"] not in COVERAGE:
            errors.append(f"{at}: {c['layer']}: coverage {c['coverage']!r} not one of {', '.join(COVERAGE)}")
        n = sum(1 for e in model["elements"] if e["layer"] == c["layer"])
        if c["coverage"] == "present" and n == 0:
            warnings.append(f"{at}: {c['layer']} is `present` but has no elements")
        if c["coverage"] in ("absent", "n/a-confirmed") and n > 0:
            warnings.append(f"{at}: {c['layer']} is `{c['coverage']}` but has {n} element(s)")
    for layer in LAYERS:
        if layer not in seen_layers:
            warnings.append(f"layer {layer!r} has no row in the coverage table")
    return errors, warnings


def _check_provenance(row, at, ident, errors, base_dir):
    if row["state"] not in STATES:
        errors.append(f"{at}: {ident}: state {row['state']!r} not one of {', '.join(STATES)}")
    if row["confidence"] not in CONFIDENCE:
        errors.append(f"{at}: {ident}: confidence {row['confidence']!r} not one of {', '.join(CONFIDENCE)}")
    src = row["source"]
    if row["state"] in ("extracted", "inferred") and src in ("", "-"):
        errors.append(f"{at}: {ident}: `{row['state']}` needs a source note")
    elif src not in ("", "-") and base_dir is not None:
        if not os.path.isfile(os.path.normpath(os.path.join(base_dir, src))):
            errors.append(f"{at}: {ident}: source {src!r} does not resolve to a file")


def main(argv: list) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        model = load(argv[1])
    except (ModelError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    errors, warnings = check(model, os.path.dirname(os.path.abspath(argv[1])))
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"{len(model['elements'])} elements, {len(model['relationships'])} relationships, "
          f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
