---
# --- OKF v0.2 ---
type: architecture
title: "okf-wiki template: architecture model"
description: "First-pass canonical architecture model of this template, extracted from its own bundle at container level; the owner has not yet been grilled on the thin layers."
tags: [architecture, model, self-description]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-18T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-18
stale_after: 2027-06-18T00:00:00Z
sources:
  - {id: 0003-leadership-chat-interface, resource: ../decisions/0003-leadership-chat-interface.md}
  - {id: 0004-voice-interface, resource: ../decisions/0004-voice-interface.md}
  - {id: 0005-self-deployable-environment, resource: ../decisions/0005-self-deployable-environment.md}
  - {id: 0006-decision-support-extension, resource: ../decisions/0006-decision-support-extension.md}
  - {id: 0009-llm-wiki-maintenance-operations, resource: ../decisions/0009-llm-wiki-maintenance-operations.md}
  - {id: 0010-architecture-artifacts-from-the-bundle, resource: ../decisions/0010-architecture-artifacts-from-the-bundle.md}
  - {id: knowledge-base-layout, resource: knowledge-base-layout.md}
  - {id: decision-support-extension, resource: decision-support-extension.md}
  - {id: ingest-a-source, resource: ../runbooks/ingest-a-source.md}
  - {id: 0001-markdown-frontmatter-project-memory, resource: ../decisions/0001-markdown-frontmatter-project-memory.md}
---

# Architecture model: okf-wiki template

> Scope: the template as a system, down to containers (C4 level 2). Built by the first pass of
> [Extract an Architecture Model](../runbooks/extract-an-architecture-model.md) from this
> bundle's own notes; **the layer grill has not been run**, so every thin or absent layer below
> is a question for the owner, not a finding about the template. Several containers are
> *proposed* designs (ADR-0003, 0004, 0005), not built; their names say so.
> Renderers: `scripts/render_c4.py`, `scripts/render_archimate.py`. Format: [template](../templates/architecture-model.md).

## Elements

| id | name | layer | kind | c4 | description | source | claim | state | confidence |
|----|------|-------|------|----|-------------|--------|-------|-------|------------|
| user.owner | Template owner | business | business-role | person | Decides what enters the wiki and asks for maintenance. | ../decisions/0009-llm-wiki-maintenance-operations.md | Deciders: Tom Jordan (template owner) | extracted | medium |
| user.curator | Curator (Claude or a person) | business | business-role | person | Runs the runbooks that capture, verify and maintain notes. | ../runbooks/ingest-a-source.md | wiki maintained when explicitly asked; the curator runs the procedure | inferred | medium |
| user.leadership | Leadership | business | business-role | person | Non-technical readers who want to query the bundle. | ../decisions/0003-leadership-chat-interface.md | Context: leadership needs to query the knowledge base conversationally | extracted | medium |
| sys.okf-wiki | okf-wiki template | application | application-component | system | A clonable LLM-wiki: an OKF bundle plus the tooling that keeps it honest. | knowledge-base-layout.md | the bundle layout and its parts | inferred | medium |
| data.bundle | OKF bundle (okf/) | data | data-object | container | Markdown notes with YAML frontmatter, indexes and a log; the knowledge store. | knowledge-base-layout.md | okf/ is the OKF bundle root with note-type folders | extracted | high |
| app.validate | validate.py | application | application-component | container | Checks OKF conformance (errors) and integrity (warnings). | ../decisions/0006-decision-support-extension.md | validate.py enforcement of the new note types | extracted | medium |
| app.lint | lint.py | application | application-component | container | Semantic lint: orphans, unlinked titles, disputes. Reports, never fixes. | ../decisions/0009-llm-wiki-maintenance-operations.md | Lint is scripts/lint.py; reports, fixes nothing | extracted | medium |
| app.renderers | Architecture renderers | application | application-component | container | Turn an architecture model note into C4 and ArchiMate artifacts. | ../decisions/0010-architecture-artifacts-from-the-bundle.md | deterministic stdlib scripts render the model | extracted | medium |
| app.preso | preso/ deck builder | application | application-component | container | Builds leadership decks from Markdown; every slide claim traces to a note. | decision-support-extension.md | preso/ deck-from-code tier | extracted | medium |
| app.ds-agents | Decision-support agents | application | application-component | container | Producer, checker and review-lens agents under .claude/agents/. | decision-support-extension.md | producer/checker separation, shipped phase 3 | extracted | medium |
| app.chat | Leadership chat (proposed) | application | application-component | container | Web chat that answers by agentic navigation over the bundle. Not built. | ../decisions/0003-leadership-chat-interface.md | Decision: minimal hosted web chat over agentic navigation; status proposed | extracted | medium |
| app.voice | Voice interface (proposed) | application | application-component | container | Speech in and out around the chat loop. Not built. | ../decisions/0004-voice-interface.md | Voice = STT, the existing text loop, TTS; status proposed | extracted | medium |
| tech.compose | Compose environment (proposed) | technology | node | container | One Compose stack: dataset, gateway and chat or voice. Not built. | ../decisions/0005-self-deployable-environment.md | Compose-first self-deployable environment; status proposed | extracted | medium |
| ext.gateway | AI gateway (LiteLLM) | application | application-service | external | Proxy that routes model calls and governs cost. | ../decisions/0003-leadership-chat-interface.md | model access mediated by a gateway; candidate LiteLLM | extracted | medium |
| ext.llm | Approved LLM | application | application-service | external | The institution-approved model; the choice stays swappable. | ../decisions/0003-leadership-chat-interface.md | the approved set is not yet fixed | extracted | medium |
| data.note | Note | data | data-object | - | One Markdown file with frontmatter; the unit of knowledge. | knowledge-base-layout.md | every non-reserved note has frontmatter and a type | extracted | high |
| data.source-note | Source note | data | data-object | - | Evidence store entry that claims cite. | knowledge-base-layout.md | sources/ is the evidence store | extracted | high |
| data.model | Architecture model note | data | data-object | - | The reviewable tables every renderer reads. | ../decisions/0010-architecture-artifacts-from-the-bundle.md | one canonical model per bundle | extracted | medium |
| data.artifacts | Generated architecture artifacts | data | data-object | - | DSL, Mermaid, XML and CSV outputs; build products, never hand-edited. | ../decisions/0010-architecture-artifacts-from-the-bundle.md | generated files are build outputs | extracted | medium |
| principle.integrity | Every claim traces to evidence | motivation | principle | - | The academic-integrity rule the whole template exists to keep. | ../decisions/0001-markdown-frontmatter-project-memory.md | per the log, ADR-0001 baked in the integrity extension; the ADR body was not re-read for this row | inferred | low |

## Relationships

| id | from | type | to | label | source | claim | state | confidence |
|----|------|------|----|-------|--------|-------|-------|------------|
| r01 | sys.okf-wiki | composition | data.bundle | | knowledge-base-layout.md | scope choice: the bundle is part of the template | inferred | medium |
| r02 | sys.okf-wiki | composition | app.validate | | ../decisions/0006-decision-support-extension.md | scope choice: part of the template | inferred | medium |
| r03 | sys.okf-wiki | composition | app.lint | | ../decisions/0009-llm-wiki-maintenance-operations.md | scope choice: part of the template | inferred | medium |
| r04 | sys.okf-wiki | composition | app.renderers | | ../decisions/0010-architecture-artifacts-from-the-bundle.md | scope choice: part of the template | inferred | medium |
| r05 | sys.okf-wiki | composition | app.preso | | decision-support-extension.md | scope choice: part of the template | inferred | medium |
| r06 | sys.okf-wiki | composition | app.ds-agents | | decision-support-extension.md | scope choice: part of the template | inferred | medium |
| r07 | sys.okf-wiki | composition | app.chat | | ../decisions/0003-leadership-chat-interface.md | scope choice: planned part of the template | inferred | medium |
| r08 | sys.okf-wiki | composition | app.voice | | ../decisions/0004-voice-interface.md | scope choice: planned part of the template | inferred | medium |
| r09 | sys.okf-wiki | composition | tech.compose | | ../decisions/0005-self-deployable-environment.md | scope choice: planned part of the template | inferred | medium |
| r10 | user.owner | triggering | user.curator | Asks for maintenance | ../runbooks/ingest-a-source.md | the runbook says you are asked to ingest; it never names a curator, so the role is ours | inferred | medium |
| r11 | user.curator | access | data.bundle | Writes and maintains notes | ../runbooks/ingest-a-source.md | the ingest procedure updates notes, indexes and log; the curator role is ours | inferred | medium |
| r12 | app.validate | access | data.bundle | Checks conformance | ../decisions/0006-decision-support-extension.md | validate.py enforces rules over the bundle | inferred | medium |
| r13 | app.lint | access | data.bundle | Reports orphans and disputes | ../decisions/0009-llm-wiki-maintenance-operations.md | lint.py reports on the wiki | extracted | medium |
| r14 | app.renderers | access | data.model | Reads | ../decisions/0010-architecture-artifacts-from-the-bundle.md | renderers read only the model | extracted | medium |
| r15 | app.renderers | access | data.artifacts | Writes | ../decisions/0010-architecture-artifacts-from-the-bundle.md | renderers write the generated files | extracted | medium |
| r16 | app.preso | access | data.bundle | Mirrors notes into slides | decision-support-extension.md | every slide claim traces back to a note | extracted | medium |
| r17 | app.ds-agents | access | data.bundle | Writes and checks decision notes | decision-support-extension.md | ds-producer writes; ds-checker verifies | extracted | medium |
| r18 | user.leadership | serving | app.chat | Asks questions | ../decisions/0003-leadership-chat-interface.md | leadership queries the bundle through the chat | extracted | medium |
| r19 | user.leadership | serving | app.voice | Asks by voice | ../decisions/0004-voice-interface.md | the voice interface sits over the leadership chat | inferred | medium |
| r20 | app.voice | flow | app.chat | Speech to text loop to speech | ../decisions/0004-voice-interface.md | Voice = STT, the existing text loop, TTS | extracted | medium |
| r21 | app.chat | access | data.bundle | Navigates read-only | ../decisions/0003-leadership-chat-interface.md | agentic navigation over a checkout of okf/ | extracted | medium |
| r22 | app.chat | flow | ext.gateway | Model calls | ../decisions/0003-leadership-chat-interface.md | model access is mediated by a gateway | extracted | medium |
| r23 | ext.gateway | flow | ext.llm | Routes to approved model | ../decisions/0003-leadership-chat-interface.md | the gateway fronts whichever model is approved | extracted | medium |
| r24 | tech.compose | serving | app.chat | Hosts | ../decisions/0005-self-deployable-environment.md | one environment packages dataset, gateway and chat or voice | inferred | medium |
| r25 | data.bundle | aggregation | data.note | | knowledge-base-layout.md | the bundle is a directory of notes | extracted | high |
| r26 | data.bundle | aggregation | data.source-note | | knowledge-base-layout.md | sources/ holds one note per cited source | extracted | high |
| r27 | data.bundle | aggregation | data.model | | ../decisions/0010-architecture-artifacts-from-the-bundle.md | the model is a note kept in the bundle | extracted | medium |
| r28 | principle.integrity | association | app.validate | Motivates the checks | ../decisions/0001-markdown-frontmatter-project-memory.md | integrity rules are why validation exists (not re-read) | inferred | low |

## Layer coverage

| layer | coverage | evidence | note |
|-------|----------|----------|------|
| motivation | thin | one principle row; drivers and goals in each ADR's Context are not extracted | grill: why now, whose goals |
| strategy | absent | no capability or value-stream notes in the bundle | grill |
| business | thin | three roles; the runbooks are processes but are not extracted as such | grill: who does what, manual steps |
| application | present | seven containers and two external services | |
| data | thin | note types and the model are named; no ownership, classification or lifecycle | grill |
| technology | thin | only the proposed Compose environment; nothing is deployed from the bundle's own notes | grill |
| physical | absent | no facilities or devices mentioned; likely n/a, but only the owner can say so | ask once |
| implementation | absent | phasing exists in ADR-0006 and the roadmap but is not extracted as work packages or plateaus | extract next |
| cross-cutting | absent | security and sensitivity appear in reviews and ADR-0005 but are not extracted | grill |

## Gaps and assumptions

- No `assumed` rows. Every row cites a note; 15 relationships and 3 elements are `inferred`, with the reason in `claim`.
- `principle.integrity` and `r28` rest on the ADR-0001 title and a log line, not on a re-read of the ADR (confidence low).
- Two checks flagged earlier wording: `scripts/ground_model.py` found two names the cited ADRs do not use (renamed) and two relationships that rest on the curator role, which the runbook never names (now `inferred`). `scripts/archmodel.py` found `r28` invalid in ArchiMate (now `association`) and still warns on `r01` and `r09`: they exist to nest C4 containers, so ArchiMate output needs `--skip-invalid`.
- Scripts (`validate.py`, `lint.py`, renderers) are cited through the ADRs that describe them, not by reading the code.
- The six decision-support note types, the `interface-memo` deferral and the CI roadmap are not modeled.

## Sources

- [ADR-0003](../decisions/0003-leadership-chat-interface.md), [ADR-0004](../decisions/0004-voice-interface.md), [ADR-0005](../decisions/0005-self-deployable-environment.md), [ADR-0006](../decisions/0006-decision-support-extension.md), [ADR-0009](../decisions/0009-llm-wiki-maintenance-operations.md), [ADR-0010](../decisions/0010-architecture-artifacts-from-the-bundle.md)
- [Knowledge Base Layout](knowledge-base-layout.md), [Decision-Support Extension](decision-support-extension.md), [Ingest a Source](../runbooks/ingest-a-source.md)
