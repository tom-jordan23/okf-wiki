---
# --- OKF v0.2 ---
type: runbook
title: "Add and Verify a Note"
description: How to add a note and move it honestly from draft to verified.
tags: [runbook, meta]
timestamp: 2026-06-15
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
confidence: high
created: 2026-06-15
verified:
  - {by: "claude/unrecorded", at: 2026-06-15T00:00:00Z}
stale_after: 2027-06-15T00:00:00Z
sources: []
---

# Add and Verify a Note

> How to add a note and move it honestly from `draft` to `verified`.

## Prerequisites

- You know which [note type](../architecture/knowledge-base-layout.md) you are writing.
- You have the evidence on hand for any factual claims.

## Steps

1. Copy the matching template from `okf/templates/` into the right folder.
2. Fill `type` (non-empty — required by OKF), `title`, `description`, and `generated`
   (`{by: <you>, at: <now>}`: `human:<id>`, or `claude/<model id>`). Quote any value
   containing `: `.
   Do **not** add an `id`; the file path is the note's identity.
3. Write the body. For each factual claim, link the supporting source inline with a
   relative Markdown link, e.g. `... rose 12% in 2025 ([source](../sources/the-source.md))`.
4. For each source, create or update a note in `okf/sources/` (copy
   `templates/source.md`) and add it to the note's `sources:` list as
   `{id: <file stem>, resource: ../sources/<file>.md}`.
5. Set `status: draft`, with no `verified` entry yet.
6. **Verify:** actually read each source and confirm it supports the claim it is
   attached to. Only then add a `verified` entry `{by: <you>, at: <now>, scope: <what you
   checked>}` and, once the note is ready, set `status: stable`.
7. Set `stale_after` to the instant the note should be re-checked by.
8. Add the note to its folder `index.md` and, if meaningful, a line to `okf/log.md`.

## Verification

- Every non-reserved note has a non-empty `type`; reserved `index.md`/`log.md` have no
  `type`.
- Every claim-bearing note has at least one entry in `sources:`.
- No note has a `verified` entry without a real, checked source; every entry names who
  checked and when.
- All relative Markdown links resolve to an existing file.

## Rollback / recovery

If you cannot verify a claim, add no `verified` entry. Leave it `draft`, and if the evidence
conflicts add `disputed: true` and explain the conflict in the body. Honesty over
completeness.

## Sources

- None. This procedure documents this template's own workflow; self-sourced.
