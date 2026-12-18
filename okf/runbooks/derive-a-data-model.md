---
# --- OKF v0.2 ---
type: runbook
title: "Derive a Data Model and Glossary"
description: "Render the data layer of an architecture model as an ER diagram and a glossary, and ask the owner for what the model cannot hold: fields, cardinality, ownership."
tags: [runbook, architecture, data-model, glossary]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-18T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-18
stale_after: 2027-06-18T00:00:00Z
sources: []
---

# Derive a Data Model and Glossary

> Turn the `data` layer of an [architecture model](../templates/architecture-model.md) into a
> Mermaid ER diagram and a glossary table. Part of [ADR-0010](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0010-architecture-artifacts-from-the-bundle.md).
> **Entities and relationships only.** The model has no attribute or cardinality columns, so
> the diagram shows which things relate, not what fields they have or how many. Do not present
> it as a schema.

## Prerequisites

- A model that passes `python3 scripts/archmodel.py MODEL.md`, from
  [Extract an Architecture Model](extract-an-architecture-model.md).
- The `data` layer is rated `present` or `thin` in the coverage table. If it is `absent`, run
  [Grill the Architecture Layers](grill-the-architecture-layers.md) on the data questions first.

## Steps

1. **Render both outputs:**
   ```sh
   python3 scripts/render_datamodel.py MODEL.md -o docs/architecture/<name>-data.mmd
   python3 scripts/render_datamodel.py MODEL.md --format glossary -o docs/architecture/<name>-glossary.md
   ```
   The diagram draws every `data-object` element and each relationship whose two ends are data
   objects (composition and aggregation as one-to-many, everything else as many-to-many).
   The glossary lists every `data-object` and `business-object`, sorted by name, with the
   elements that `access` it.
2. **Read the diagram against the notes.** For each entity: is it a thing the notes treat as a
   record, or a document? An entity with no line to any other is a missed relationship or a
   file, not a table.
3. **List what the model cannot say** and put it to the owner (the data questions in the grill
   runbook): fields and keys, cardinality, who owns each entity, classification, retention,
   and where each one's source of truth lives. Record the answers as `owner-stated` rows or
   findings. They are not in the diagram until the model has somewhere to hold them.
4. **Glossary review.** Each definition should read as the bundle's own usage. Where two notes
   define a term differently, set `disputed: true` on the model note and explain; do not pick.
5. **Log it** (`## [YYYY-MM-DD] build | data model`) and run `python3 scripts/validate.py`.

## Verification

- Every glossary row's `Source` resolves to a note (paths are relative to the model note's
  folder, not to `docs/`; the column is plain text, not a link).
- No entity or relationship appears in the output that is not a row in the model.
- The output says it is generated, and you did not edit it by hand.

## Rollback / recovery

Outputs are build artifacts: delete and re-render. If the data layer is too thin to draw,
that is the result; the layer-coverage table already says so.

## Sources

- None. A procedure over this repo's own model format; the Mermaid `erDiagram` syntax was
  not checked against Mermaid's renderer.
