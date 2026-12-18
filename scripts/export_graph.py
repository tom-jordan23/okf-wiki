#!/usr/bin/env python3
"""Export an OKF bundle as a graph: plain JSON, or JSON-LD using W3C PROV-O terms (ADR-0010).

Unlike the architecture renderers, this reads the bundle itself (frontmatter and links), not a
model note. It answers traceability questions: which notes rest on this source, which notes
no person has verified.

  --format json     {"nodes": [...], "edges": [...], "broken": [...]}
  --format jsonld   one JSON-LD document; notes are prov:Entity, `generated` is
                    prov:wasAttributedTo + prov:generatedAtTime, `sources` is
                    prov:wasDerivedFrom, body links are dcterms:references, and each
                    `verified` entry is an okf:Verification with an agent, a time and a scope.
  --report dependents SOURCE   notes that cite SOURCE (a path under the bundle)
  --report unreviewed          notes with no `human:` verification (machine-confirmed or unverified)

The PROV-O mapping is this repo's choice (a note "derived from" its sources is the nearest PROV
term for "rests on"), and the `okf:` vocabulary is a local placeholder namespace, not a
published one. Deterministic output. Stdlib only.

Usage:
    python3 scripts/export_graph.py [BUNDLE] [--format json|jsonld] [-o FILE]
    python3 scripts/export_graph.py [BUNDLE] --report dependents sources/0004-karpathy-llm-wiki.md
    python3 scripts/export_graph.py [BUNDLE] --report unreviewed
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

RESERVED = {"index.md", "log.md"}
EXEMPT_DIRS = {"templates"}
ISO_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NOTE_NS = "urn:okf:note:"
AGENT_NS = "urn:okf:agent:"


def split_note(text: str):
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    return (text[3:end], text[end + 4:]) if end >= 0 else ("", text)


def scalar(fm: str, key: str) -> str:
    m = re.search(rf"(?m)^{re.escape(key)}:[ \t]*(.*)$", fm)
    return re.sub(r"\s+#.*$", "", m.group(1)).strip().strip("\"'") if m else ""


def flow_mapping(s: str) -> dict:
    """Parse `{a: x, b: "y, z"}`: one level, quotes respected, no nesting."""
    s = s.strip()
    if not (s.startswith("{") and s.endswith("}")):
        return {}
    parts, cur, quote = [], "", None
    for ch in s[1:-1]:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur += ch
        elif ch == ",":
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = {}
    for p in parts:
        k, sep, v = p.partition(":")
        if sep:
            out[k.strip()] = v.strip().strip("\"'")
    return out


def block_entries(fm: str, key: str) -> list:
    """Entries of a `key:` list whose items are one-line flow mappings (`  - {..}`)."""
    lines, out, inside = fm.split("\n"), [], False
    for line in lines:
        if re.match(rf"^{re.escape(key)}:\s*$", line):
            inside = True
        elif inside and re.match(r"^\s+-\s*\{", line):
            out.append(flow_mapping(line.split("-", 1)[1]))
        elif inside and re.match(r"^\S", line):
            inside = False
    return out


def inline_mapping(fm: str, key: str) -> dict:
    m = re.search(rf"(?m)^{re.escape(key)}:[ \t]*(\{{.*\}})", fm)
    return flow_mapping(m.group(1)) if m else {}


def load(bundle: str) -> dict:
    notes = {}
    for root, dirs, files in os.walk(bundle):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in EXEMPT_DIRS)
        for fn in sorted(files):
            if not fn.endswith(".md") or fn in RESERVED:
                continue
            path = os.path.join(root, fn)
            rel = os.path.relpath(path, bundle).replace(os.sep, "/")
            with open(path, encoding="utf-8") as f:
                fm, body = split_note(f.read())
            if not scalar(fm, "type"):
                continue
            notes[rel] = {"fm": fm, "body": body}
    return notes


def resolve(rel: str, target: str):
    t = target.split("#")[0]
    if not t.endswith(".md") or "://" in t:
        return None
    return os.path.normpath(os.path.join(os.path.dirname(rel), t)).replace(os.sep, "/")


def build(bundle: str) -> dict:
    notes = load(bundle)
    nodes, edges, broken = [], [], []
    for rel, n in notes.items():
        fm = n["fm"]
        ver = block_entries(fm, "verified")
        gen = inline_mapping(fm, "generated")
        nodes.append({
            "id": rel, "type": scalar(fm, "type"), "title": scalar(fm, "title"),
            "status": scalar(fm, "status"), "confidence": scalar(fm, "confidence"),
            "disputed": scalar(fm, "disputed") == "true", "stale_after": scalar(fm, "stale_after"),
            "generated_by": gen.get("by", ""), "generated_at": gen.get("at") or scalar(fm, "timestamp"),
            "verified": ver,
            "human_reviewed": any(v.get("by", "").startswith("human:") for v in ver),
            "machine_confirmed": bool(ver) and not any(v.get("by", "").startswith("human:") for v in ver),
        })
        def add(target, kind):
            if target in notes:
                edges.append({"from": rel, "to": target, "kind": kind})
            elif not os.path.exists(os.path.join(bundle, target)):
                broken.append({"from": rel, "to": target, "kind": kind})  # links to index.md, log.md etc. are fine

        for s in block_entries(fm, "sources"):
            t = resolve(rel, s.get("resource", ""))
            if t and t != rel:
                add(t, "cites")
        for t in sorted({resolve(rel, m) for m in re.findall(r"\]\(([^)\s]+)\)", n["body"])} - {None, rel}):
            add(t, "links")
    key = lambda e: (e["from"], e["to"], e["kind"])
    edges.sort(key=key)
    broken.sort(key=key)
    return {"nodes": nodes, "edges": edges, "broken": broken}


def _when(value: str):
    if ISO_DATETIME.match(value):
        return {"@value": value, "@type": "xsd:dateTime"}
    if ISO_DATE.match(value):
        return {"@value": value, "@type": "xsd:date"}
    return None


def to_jsonld(graph: dict) -> dict:
    context = {
        "prov": "http://www.w3.org/ns/prov#", "dcterms": "http://purl.org/dc/terms/",
        "xsd": "http://www.w3.org/2001/XMLSchema#", "okf": "urn:okf-wiki:vocab#",
    }
    out, agents = [], {}
    by_from: dict = {}
    for e in graph["edges"]:
        by_from.setdefault(e["from"], []).append(e)

    def agent(by: str):
        aid = AGENT_NS + by
        agents[aid] = {"@id": aid, "@type": ["prov:Person" if by.startswith("human:") else "prov:SoftwareAgent"],
                       "dcterms:title": by}
        return {"@id": aid}

    for n in graph["nodes"]:
        node = {"@id": NOTE_NS + n["id"], "@type": ["prov:Entity", "okf:" + n["type"]]}
        if n["title"]:
            node["dcterms:title"] = n["title"]
        for key in ("status", "confidence"):
            if n[key]:
                node["okf:" + key] = n[key]
        node["okf:disputed"] = n["disputed"]
        if n["generated_by"]:
            node["prov:wasAttributedTo"] = agent(n["generated_by"])
        t = _when(n["generated_at"]) if n["generated_at"] else None
        if t:
            node["prov:generatedAtTime"] = t
        node["okf:humanReviewed"] = n["human_reviewed"]
        node["okf:machineConfirmed"] = n["machine_confirmed"]
        if n["stale_after"] and _when(n["stale_after"]):
            node["okf:staleAfter"] = _when(n["stale_after"])
        cites = [{"@id": NOTE_NS + e["to"]} for e in by_from.get(n["id"], []) if e["kind"] == "cites"]
        refs = [{"@id": NOTE_NS + e["to"]} for e in by_from.get(n["id"], []) if e["kind"] == "links"]
        if cites:
            node["prov:wasDerivedFrom"] = cites
        if refs:
            node["dcterms:references"] = refs
        if n["verified"]:
            node["okf:verification"] = []
            for v in n["verified"]:
                item = {"@type": "okf:Verification"}
                if v.get("by"):
                    item["prov:wasAssociatedWith"] = agent(v["by"])
                if v.get("at") and _when(v["at"]):
                    item["prov:atTime"] = _when(v["at"])
                if v.get("scope"):
                    item["okf:scope"] = v["scope"]
                node["okf:verification"].append(item)
        out.append(node)
    return {"@context": context, "@graph": out + [agents[k] for k in sorted(agents)]}


def report_dependents(graph: dict, source: str) -> list:
    return sorted({e["from"] for e in graph["edges"] if e["kind"] == "cites" and e["to"] == source})


def report_unreviewed(graph: dict) -> list:
    return sorted(n["id"] for n in graph["nodes"] if n["type"] != "source" and not n["human_reviewed"])


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="Export an OKF bundle as a graph.")
    ap.add_argument("bundle", nargs="?", default="okf")
    ap.add_argument("--format", choices=("json", "jsonld"), default="json")
    ap.add_argument("--report", nargs="+", metavar=("KIND", "ARG"))
    ap.add_argument("-o", "--output")
    args = ap.parse_args(argv[1:])
    if not os.path.isdir(args.bundle):
        print(f"error: {args.bundle} is not a directory", file=sys.stderr)
        return 1
    graph = build(args.bundle)
    if args.report:
        kind = args.report[0]
        if kind == "dependents" and len(args.report) == 2:
            lines = report_dependents(graph, args.report[1])
        elif kind == "unreviewed" and len(args.report) == 1:
            lines = report_unreviewed(graph)
        else:
            print("error: --report dependents SOURCE | unreviewed", file=sys.stderr)
            return 2
        print("\n".join(lines))
        return 0
    text = json.dumps(to_jsonld(graph) if args.format == "jsonld" else graph, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
