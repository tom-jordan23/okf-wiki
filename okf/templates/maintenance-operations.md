---
# --- OKF v0.2 ---
type: concept
title: "Maintenance Operations: CLAUDE.md Block"
description: The block an effort pastes into its own CLAUDE.md and runbooks index to adopt the LLM-wiki maintenance operations (ADR-0009).
tags: [meta, template, llm-wiki]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-11T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-11
stale_after: 2027-06-11T00:00:00Z
sources: []
---

# Maintenance Operations: CLAUDE.md Block

An effort's `CLAUDE.md` and `index.md` files are its own, so `scripts/propagate.py` never edits
them. After carrying ADR-0009's files, paste the two blocks below by hand.

## Into `CLAUDE.md` (before "Validation")

```markdown
## LLM-wiki maintenance

When explicitly asked, maintain the wiki with these runbooks (all in `okf/runbooks/`):

- **Ingest a source** (`ingest-a-source.md`): one source updates every note it touches, then the
  folder indexes and the log.
- **File an answer back** (`file-an-answer-back.md`): a good answer becomes a `draft` note, never
  pre-verified, even if you re-read its sources.
- **Lint the wiki** (`lint-the-wiki.md`): `python3 scripts/lint.py`, then read for contradictions
  and superseded claims.

`okf/log.md` headings are `## [YYYY-MM-DD] op | title` (op: ingest, query, lint, decision, verify,
build, migrate). `python3 scripts/migrate_log_prefix.py` converts older headings; it guesses each
op, so review them. Design: okf-wiki ADR-0009.
```

## Into `okf/runbooks/index.md`

```markdown
- [Ingest a Source](ingest-a-source.md) — one source updates every note it touches.
- [File an Answer Back](file-an-answer-back.md) — turn a good answer into a draft note.
- [Lint the Wiki](lint-the-wiki.md) — `scripts/lint.py`, then read for contradictions.
```

And add `[Karpathy: LLM Wiki](0004-karpathy-llm-wiki.md)` to `okf/sources/index.md`.
