---
# --- OKF v0.2 ---
type: decision
title: "Adopt the LLM-wiki maintenance operations: ingest, file-back, lint, ranked search"
description: Close the gaps between this template and Karpathy's LLM-wiki pattern without weakening the integrity rules.
tags: [adr, llm-wiki, ingest, lint, search]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-11T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-11
stale_after: 2027-06-11T00:00:00Z
sources:
  - {id: 0004-karpathy-llm-wiki, resource: ../sources/0004-karpathy-llm-wiki.md}
---

# ADR-0009: Adopt the LLM-wiki maintenance operations

- **Status:** proposed (the owner chose the scope in conversation on 2026-12-11; this record has not been reviewed)
- **Date:** 2026-12-11
- **Deciders:** Tom Jordan (template owner)

## Context

Compared with [Karpathy's LLM-wiki pattern](../sources/0004-karpathy-llm-wiki.md), this template is
stronger on provenance, intent and role separation, and weaker on keeping the wiki alive. Checked
against the repo on 2026-12-11: [add-and-verify](../runbooks/add-and-verify-a-note.md) adds one
note at a time; nothing files a good answer back into the bundle; `validate.py` checks form, not
whether notes are woven together; `log.md` headings had no operation prefix; and the navigator only
greps.

## Decision

1. **Ingest** is a runbook, [Ingest a Source](../runbooks/ingest-a-source.md): one source updates
   every note it touches, then the folder indexes and the log.
2. **Filing an answer back** is a runbook, [File an Answer Back](../runbooks/file-an-answer-back.md).
   A filed answer is `status: draft` with no `verified` entry, even when the agent re-read its
   sources. The owner chose this stance; it keeps "machine-confirmed" meaning a check made by someone
   who did not write the claim.
3. **Lint** is [`scripts/lint.py`](../../scripts/lint.py) (orphans, titles named but not linked, open
   disputes, log prefix; warnings only) plus a runbook, [Lint the Wiki](../runbooks/lint-the-wiki.md),
   for the part no script can do: contradictions and superseded claims.
4. **Log headings** are `## [YYYY-MM-DD] op | title`; the existing entries were converted.
5. **Ranked search**: the navigator gains a `search` tool (BM25, standard library only) beside `grep`.

## Consequences

- Maintenance becomes a named procedure with a defined output, not something the curator improvises.
- `lint.py` reports; it fixes nothing and never fails a build, because each finding needs judgment.
- Search ranks notes by relevance but is lexical: it will not match a synonym.
- The MCP server (`chat/mcp_server.py`) is **not** changed: its `search` tool still uses literal
  matching. The `mcp` package is not installed in the environment this was built in, so a change there
  could not be tested.

## Alternatives considered

- **Hybrid vector search (qmd or similar).** Deferred: it adds a model or embedding dependency, and the
  index plus BM25 should hold at the bundle's current size. Revisit at a few hundred notes.
- **Fold lint into `validate.py`.** Rejected: `validate.py` answers "is this note well-formed and
  honest"; lint answers "is the wiki healthy". Mixing them would blur which findings are conformance.
- **Let filed answers carry a machine `verified` entry.** Rejected by the owner; see decision 2.

## Sources

- [Karpathy: LLM Wiki](../sources/0004-karpathy-llm-wiki.md), the pattern compared against.
