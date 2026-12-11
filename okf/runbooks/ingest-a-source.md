---
# --- OKF v0.2 ---
type: runbook
title: "Ingest a Source"
description: "Take one new source into the wiki: write its source note, update every note it touches, then the indexes and the log."
tags: [runbook, llm-wiki]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-11T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-11
stale_after: 2027-06-11T00:00:00Z
sources:
  - {id: 0004-karpathy-llm-wiki, resource: ../sources/0004-karpathy-llm-wiki.md}
---

# Ingest a Source

> Run when a new document, interview, paper or dataset should enter the wiki. One source often
> touches several notes; this is the procedure that keeps them all current. Pattern from
> [Karpathy's LLM wiki](../sources/0004-karpathy-llm-wiki.md); integrity rules from
> [Add and Verify a Note](add-and-verify-a-note.md). Decided in
> [ADR-0009](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0009-llm-wiki-maintenance-operations.md).

## Prerequisites

- The source is on hand. A raw file stays in `artifacts/` (git-ignored); only the `source` note enters the bundle.
- You are asked to ingest it. The wiki is maintained when explicitly asked.
- One source at a time, with the owner watching, unless the owner agrees to a batch.

## Steps

1. **Read it fully** and set `read_depth` honestly (`full-text`, `abstract`, ...). A partial read caps what the claims may say.
2. **Discuss the takeaways with the owner** in a few lines. If what matters depends on the owner's intent, ask; do not guess.
3. **Write the source note** from `templates/source.md`: citation, what it supports, summary, assessment. Draft, no `verified` entry.
4. **Find the notes it touches.** Run `python3 scripts/lint.py` and use the navigator's `search` / `grep` on the source's key terms. List each note to change.
5. **Update each one.** Add the claim with an inline link to the source note, and add the source to `sources:`. Where the source **contradicts** a note, do not overwrite: set `disputed: true` and `status: draft` on that note and explain the conflict in its body.
6. **Create a note for any concept** the source names that has no page yet, from the matching template.
7. **Reset trust where claims changed.** A note whose claims changed loses its old `verified` entry's force: leave the entry as history, and re-verify it before moving `stale_after` on.
8. **Update the folder `index.md` files** for every note added.
9. **Log it:** add `## [YYYY-MM-DD] ingest | <source title>` to `okf/log.md`, listing the notes created and changed.
10. **Run** `python3 scripts/validate.py` and `python3 scripts/lint.py`.

## Verification

- The source note exists and every note that relies on it lists it in `sources:`.
- No `verified` entry was written for a check that was not made.
- `validate.py` reports no new errors or warnings; `lint.py` reports no new orphan.
- The log entry names every note touched.

## Rollback / recovery

Ingest is one commit. `git revert` it. A contradiction you cannot settle stays `disputed: true`; do not pick a side.

## Sources

- [Karpathy: LLM Wiki](../sources/0004-karpathy-llm-wiki.md), the ingest operation.
