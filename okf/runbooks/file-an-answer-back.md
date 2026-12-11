---
# --- OKF v0.2 ---
type: runbook
title: "File an Answer Back"
description: "Turn a good question-and-answer into a draft note so the exploration compounds instead of staying in chat history."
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

# File an Answer Back

> Run when an answer (from the chat, the navigator or a working session) is worth keeping: a
> comparison, a synthesis, a connection between notes. Per
> [ADR-0009](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0009-llm-wiki-maintenance-operations.md) the result is a **draft**.

## Prerequisites

- The answer is saved: a `chat/transcripts/` file or text in this session.
- You can name the bundle notes the answer drew on. If it drew on none, it is not a wiki claim; stop.
- The owner agrees it is worth keeping.

## Steps

1. **List the evidence.** Every claim in the answer must trace to a note in the bundle. Drop or mark any that do not.
2. **Pick the type.** A reusable idea is a `concept`; a comparison is an `architecture` note or, inside a decision effort, an `option` or `finding`. Copy the template.
3. **Write the note.** Inline-link each claim to the note that supports it. Say it was filed from a question, and quote the question.
4. **Cite the evidence:** list the notes in `sources:`. A note that rests on other wiki notes rests on their sources too; link through to them.
5. **Set `status: draft`, with `generated: {by: <who wrote it>, at: <now>}` and no `verified` entry.** Not even if you re-read the sources while filing: the writer does not verify their own note.
6. **Add it to the folder `index.md`** and link it from the notes it draws on.
7. **Log it:** `## [YYYY-MM-DD] query | <title>`.
8. **Run** `python3 scripts/validate.py`.

## Verification

- The note has no `verified` key.
- Every factual sentence links to a bundle note.
- It is linked from at least one other note, so lint does not call it an orphan.

## Rollback / recovery

Delete the note and its index line, or leave it `draft` and say so in the body. A later checker (a different agent, or the owner) can add the `verified` entry after reading the sources.

## Sources

- [Karpathy: LLM Wiki](../sources/0004-karpathy-llm-wiki.md), the query operation: good answers filed back as pages.
