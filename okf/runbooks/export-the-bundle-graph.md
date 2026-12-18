---
# --- OKF v0.2 ---
type: runbook
title: "Export the Bundle as a Graph"
description: "Export notes, citations and links as JSON or PROV-O JSON-LD, and answer traceability questions: what rests on this source, what no person has verified."
tags: [runbook, architecture, knowledge-graph, provenance, prov-o]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-18T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-18
stale_after: 2027-06-18T00:00:00Z
sources:
  - {id: 0009-okf-ecosystem-tooling, resource: ../sources/0009-okf-ecosystem-tooling.md}
---

# Export the Bundle as a Graph

> Read the bundle itself (not a model note) and write its notes, citations and links as a
> graph. It gives provenance a queryable shape: the same data the integrity rules already
> record. Part of [ADR-0010](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0010-architecture-artifacts-from-the-bundle.md).
> Other tools export frontmatter to RDF ([survey](../sources/0009-okf-ecosystem-tooling.md),
> from search summaries only); this one is small, stdlib-only and maps our own fields.

## Prerequisites

- A bundle that passes `python3 scripts/validate.py`. The export reads frontmatter with a
  small parser built for this repo's own style: one-line `{...}` entries under `sources:` and
  `verified:`, and a one-line `generated:`. Other YAML shapes are read as empty.

## Steps

1. **Export:**
   ```sh
   python3 scripts/export_graph.py okf -o docs/architecture/bundle-graph.json
   python3 scripts/export_graph.py okf --format jsonld -o docs/architecture/bundle-graph.jsonld
   ```
   Nodes are the typed notes (index, log and `templates/` are skipped). Edges are `cites`
   (frontmatter `sources`) and `links` (body links). `broken` lists targets that do not exist.
2. **Ask the questions the graph exists for:**
   ```sh
   python3 scripts/export_graph.py okf --report dependents sources/0004-karpathy-llm-wiki.md
   python3 scripts/export_graph.py okf --report unreviewed
   ```
   `dependents` is what to re-check when a source changes or is found wrong. `unreviewed` is
   every non-source note with no `human:` verification: unverified, or machine-confirmed only.
3. **Read the JSON-LD mapping before relying on it.** `generated` is `prov:wasAttributedTo`
   and `prov:generatedAtTime`; `sources` is `prov:wasDerivedFrom` (the nearest PROV term for
   "rests on"); body links are `dcterms:references`; each `verified` entry is an
   `okf:Verification` with an agent, a time and a scope. The `okf:` terms use a local
   placeholder namespace (`urn:okf-wiki:vocab#`), not a published vocabulary. The mapping is
   this repo's choice and was not checked against the PROV-O specification.
4. **Do not confuse the graph with trust.** A note citing a source is not a note whose claims
   were checked. `humanReviewed` is true only for a `human:` verification entry, never inferred.
5. **Log it** (`## [YYYY-MM-DD] build | bundle graph`) when you commit the outputs.

## Verification

- Node count equals the number of typed, non-reserved notes outside `templates/`.
- Every `broken` entry matches a warning from `python3 scripts/validate.py` or `lint.py`.
- `unreviewed` never lists a note that has a `human:` entry in its `verified` block.

## Rollback / recovery

Outputs are build artifacts: delete and re-export. A `verified` entry the parser misses (an
unusual YAML shape) shows up as a note wrongly listed as unreviewed; fix the note's shape or
the parser, not the report.

## Sources

- [OKF ecosystem tooling](../sources/0009-okf-ecosystem-tooling.md): what other tools exist; summary only.
