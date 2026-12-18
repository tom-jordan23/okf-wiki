---
# --- OKF v0.2 ---
type: architecture
title: ""
description: "Canonical architecture model of this bundle: elements, relationships and layer coverage, each row traced to a note."
tags: [architecture, model]
generated: {by: "<you>", at: YYYY-MM-DDT00:00:00Z}   # who wrote it: human:<id>, or claude/<model id>
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: YYYY-MM-DD
# verified:                 # add an entry only after actually checking the sources:
#   - {by: "<you>", at: YYYY-MM-DDT00:00:00Z, scope: "what you checked"}
stale_after: YYYY-MM-DDT00:00:00Z
sources: []
---

# Architecture model: 

> The single input to every architecture renderer (C4, ArchiMate, data model). Fill it with
> [Extract an Architecture Model](../runbooks/extract-an-architecture-model.md); close the
> gaps with [Grill the Architecture Layers](../runbooks/grill-the-architecture-layers.md).
> **Renderers read only the three tables below.** Keep the column order and header text
> exactly, one row per line, no `|` inside a cell, and no blank lines inside a table.

## Vocabulary

- **layer:** `motivation | strategy | business | application | data | technology | physical | implementation | cross-cutting`
- **kind** (ArchiMate element names, lower-case with hyphens), by layer:
  - motivation: `stakeholder driver assessment goal outcome principle requirement constraint`
  - strategy: `capability value-stream resource course-of-action`
  - business: `business-actor business-role business-process business-service business-object`
  - application: `application-component application-service application-interface application-process`
  - data: `data-object`
  - technology: `node device system-software technology-service artifact communication-network`
  - physical: `facility equipment`
  - implementation: `work-package deliverable plateau gap`
- **c4** (what a C4 diagram draws: the people who use the system, the system, its containers and components, and external systems; `-` for everything else): `person | system | container | component | external | -`
- **relationship type:** `composition aggregation assignment realization serving access influence triggering flow specialization association`
- **state:** `extracted` (the note says so) `inferred` (follows from notes; say how in `claim`) `owner-stated` (interview answer, Weak until corroborated) `assumed` (a guess, listed on purpose)
- **confidence:** `low | medium | high`: how well the cited claim supports the row.
- **source:** a relative path to the note the row came from, e.g. `../decisions/0003-x.md`. `assumed` rows may use `-`.

## Elements

| id | name | layer | kind | c4 | description | source | claim | state | confidence |
|----|------|-------|------|----|-------------|--------|-------|-------|------------|

## Relationships

| id | from | type | to | label | source | claim | state | confidence |
|----|------|------|----|-------|--------|-------|-------|------------|

## Layer coverage

`coverage`: `present | thin | absent | n/a-confirmed`. `n/a-confirmed` means the owner said the
layer does not apply; it is not a gap. Anything `thin` or `absent` needs a finding or a
ledger row.

| layer | coverage | evidence | note |
|-------|----------|----------|------|

## Gaps and assumptions

Prose or links to `finding` notes: what the bundle does not say, and each `assumed` row.

## Sources

- [source](../sources/the-source.md)
