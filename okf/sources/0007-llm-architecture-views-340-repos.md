---
# --- OKF v0.2 ---
type: source
title: "Empirical study of LLM-generated architecture views (340 repositories)"
description: arXiv 2603.21178; LLMs produce syntactically valid architecture views but at code granularity, not architectural abstraction.
tags: [source, llm, architecture-recovery, paper]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
resource: https://arxiv.org/pdf/2603.21178
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
# --- source evidence fields ---
source_type: paper
read_depth: summary-tool   # known only from a web-search summary; the paper was not opened. Title and authors unconfirmed.
url: https://arxiv.org/pdf/2603.21178
published: 2026-03
accessed: 2026-12-17
credibility: medium
---

# Empirical study of LLM-generated architecture views (340 repositories)

> arXiv 2603.21178 (March 2026). Title and authors **not captured**; the entry above is a
> descriptive title. Known from a search summary only; likely a preprint, not peer reviewed.

## What it supports

The rule in the planned extraction runbook that the model must work at an explicit level of
abstraction, with human review, rather than trusting a one-shot LLM pass.

## Summary (from the search summary, to be confirmed by reading)

- Studied 340 open-source repositories.
- LLM and agentic approaches generated syntactically valid architecture views.
- They consistently showed **granularity mismatches**: they worked at the code level, not
  at architectural abstractions, and further prompting gave diminishing returns.
- It studies **source code**, not prose knowledge bases. Applying it to OKF bundles is an
  inference by this repo, not a finding of the paper.

## Assessment

Relevant and recent, but a preprint known only through a summary. Confidence low.
