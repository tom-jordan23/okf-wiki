---
# --- OKF v0.2 ---
type: decision
title: "Generate architecture artifacts from the bundle through a canonical model"
description: Extract one reviewable architecture model from an OKF bundle, then render C4, ArchiMate, data-model and graph artifacts from it with deterministic scripts.
tags: [adr, architecture, c4, archimate, generation]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
sources:
  - {id: 0005-archimate-exchange-file-format, resource: ../sources/0005-archimate-exchange-file-format.md}
  - {id: 0006-structurizr-dsl, resource: ../sources/0006-structurizr-dsl.md}
  - {id: 0007-llm-architecture-views-340-repos, resource: ../sources/0007-llm-architecture-views-340-repos.md}
  - {id: 0008-collaborative-llm-agents-c4, resource: ../sources/0008-collaborative-llm-agents-c4.md}
  - {id: 0009-okf-ecosystem-tooling, resource: ../sources/0009-okf-ecosystem-tooling.md}
  - {id: 0010-archi-relationship-matrix, resource: ../sources/0010-archi-relationship-matrix.md}
---

# ADR-0010: Generate architecture artifacts from the bundle through a canonical model

- **Status:** proposed. The owner has agreed the scope in conversation (generic runbooks for any bundle; ArchiMate and C4 both first-class; agent extraction plus deterministic renderers) but has not yet accepted this record.
- **Date:** 2026-12-17
- **Deciders:** Tom Jordan (template owner)

## Context

The bundle holds typed, sourced notes, so an architecture can in principle be read out of it.
A search found no tool that does this: OKF tools validate and inspect bundles, and RDF
exporters map frontmatter to graphs, but none builds C4 or ArchiMate from prose
([ecosystem survey](../sources/0009-okf-ecosystem-tooling.md); two searches, so "not found" and
not "does not exist"). Two papers point the same way on method:

- LLMs given source code produce valid views at the wrong granularity, and more prompting
  helps little ([340-repo study](../sources/0007-llm-architecture-views-340-repos.md)), so the
  level of abstraction must be set and reviewed by a person.
- A multi-agent C4 workflow works through a YAML structure that is then rendered to
  PlantUML ([C4 agents paper](../sources/0008-collaborative-llm-agents-c4.md)), which supports
  separating extraction from rendering. Its evidence is five briefs, so this is a design
  precedent, not proof.

Both target formats are plain text with published definitions: Structurizr DSL for C4
([source](../sources/0006-structurizr-dsl.md)) and the Open Group Exchange XML for ArchiMate,
which is a transfer format and not round-trip safe ([source](../sources/0005-archimate-exchange-file-format.md)).
All five sources are known from search summaries only.

## Decision

1. **One canonical model per bundle**, kept as a reviewable `architecture` note built from
   the [architecture-model template](../templates/architecture-model.md): an elements table,
   a relationships table and a layer-coverage table. Every row cites the note and claim it
   came from, and carries a `state` (`extracted`, `inferred`, `owner-stated`, `assumed`).
2. **Extraction is an agent procedure** ([Extract an Architecture Model](../runbooks/extract-an-architecture-model.md)),
   because it needs reading. **Rendering is deterministic**: stdlib-only scripts turn the
   model into artifacts, with tests. No renderer reads the bundle directly.
3. **Gaps are found by asking.** [Grill the Architecture Layers](../runbooks/grill-the-architecture-layers.md)
   interviews the owner on every layer the coverage table shows as thin or absent.
4. **Integrity rules carry through.** The model and every generated artifact are `draft`.
   Nothing generated is marked `verified` by the generator. Absence is recorded as a gap or
   an owner-confirmed `n/a`, never filled by a guess.
5. **Generated files are build outputs**, stamped with the model note and commit they came
   from, and never edited by hand. Proposed location: `docs/architecture/` (the optional
   publish surface). **Open decision for the owner.**

6. **Two deterministic checks sit between extraction and rendering.** `archmodel.py` rejects a
   relationship type ArchiMate 3.2 does not allow between two element types, using
   [Archi's matrix](../sources/0010-archi-relationship-matrix.md); `ground_model.py` flags a row
   whose cited note does not mention it. Both warn and a person judges; the ArchiMate renderer
   refuses invalid relationships unless told to skip them. The first run on this repo's own
   [model](../architecture/okf-wiki-model.md) found one invalid relationship, two names the cited
   notes do not use, and two rows that were really inferred.

## Consequences

- One place to review and correct; every output follows from it, so fixes do not fork.
- Provenance reaches the diagram: an element can be traced to a note and a claim.
- Cost: a model-note format to maintain, and renderers to test. The model can lag the
  bundle; re-extraction is the fix, and `stale_after` makes the lag visible.
- The renderers only cover what the model can express. ArchiMate import fidelity is
  unproven until a generated file is opened in Archi and validated against the XSD.

## Alternatives considered

- **Render straight from notes with an LLM each time.** Cheaper to start, but outputs are
  not reproducible or reviewable and drift between formats.
- **Add new `type:` values (`component`, `entity`, ...) as notes.** One note per element is
  heavy for a model with dozens of rows. Tables can be promoted to notes later if needed.
- **Adopt an existing OKF-to-graph tool.** None found that builds architecture models.
  RDF export is still worth a separate runbook.

## Open decisions

- Accept this record (owner).
- Where generated files live (`docs/architecture/` proposed).
- Whether to move to OKF v0.3 first; unchecked, see the [tooling survey](../sources/0009-okf-ecosystem-tooling.md).

## Sources

- [ArchiMate Exchange File Format guide](../sources/0005-archimate-exchange-file-format.md)
- [Structurizr DSL (and LikeC4)](../sources/0006-structurizr-dsl.md)
- [LLM-generated architecture views, 340 repos](../sources/0007-llm-architecture-views-340-repos.md)
- [Collaborative LLM agents for C4](../sources/0008-collaborative-llm-agents-c4.md)
- [OKF ecosystem tooling](../sources/0009-okf-ecosystem-tooling.md)
- [Archi relationship matrix](../sources/0010-archi-relationship-matrix.md)
