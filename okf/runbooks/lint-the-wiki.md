---
# --- OKF v0.2 ---
type: runbook
title: "Lint the Wiki"
description: "A periodic health pass: run scripts/lint.py, then read for contradictions and superseded claims that no script can find."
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

# Lint the Wiki

> Run on a schedule or after a large ingest. `validate.py` checks that each note is well-formed
> and honest; this checks that the wiki holds together. Decided in
> [ADR-0009](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0009-llm-wiki-maintenance-operations.md).

## Prerequisites

- A clean working tree, so the pass is one reviewable commit.
- You are asked to lint. Findings are proposals; the owner decides.

## Steps

1. **Run the script:** `python3 scripts/validate.py` then `python3 scripts/lint.py`.
2. **Orphans.** For each, either link it from the notes that should point to it, or ask the owner whether it should be deprecated.
3. **Mentioned but not linked.** Add the link where the mention is a real reference; ignore a coincidence.
4. **Open disputes.** For each `disputed: true` note, check whether newer evidence now settles it. If so, say what settled it in the body; leave `status` for a checker to change.
5. **Contradictions (by reading).** For the notes on one topic, read them together and look for two that say different things without being marked `disputed`. Mark both, `status: draft`, and explain.
6. **Superseded claims (by reading).** Compare each source's `published` date with the notes citing it, and look for a newer source on the same question. A superseded claim is flagged in the note, not deleted.
7. **Stale and gaps.** List notes past `stale_after`, and questions the wiki cannot answer. Propose sources the owner might add; do not invent them.
8. **Log it:** `## [YYYY-MM-DD] lint | <what you found and changed>`.

## Verification

- Every finding is fixed, ruled out with a reason, or left for the owner, and the log says which.
- No `verified` entry was added by the agent that made the edits.

## Rollback / recovery

`git revert` the pass. A contradiction you cannot judge stays `disputed: true`.

## Sources

- [Karpathy: LLM Wiki](../sources/0004-karpathy-llm-wiki.md), the lint operation.
