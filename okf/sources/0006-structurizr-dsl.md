---
# --- OKF v0.2 ---
type: source
title: "Structurizr DSL (and LikeC4)"
description: The reference text-based DSL for the C4 model, plus LikeC4 as a more flexible alternative; the target for generated C4 artifacts.
tags: [source, c4, structurizr, architecture-as-code]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
resource: https://docs.structurizr.com/dsl
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
# --- source evidence fields ---
source_type: web
read_depth: summary-tool   # known only from a web-search summary; the pages were not opened. No `verified` entry until someone reads them.
author: Simon Brown (Structurizr); LikeC4 contributors
publisher: structurizr.com; GitHub
url: https://docs.structurizr.com/dsl
accessed: 2026-12-17
credibility: medium
---

# Structurizr DSL (and LikeC4)

> Structurizr documentation, <https://docs.structurizr.com/dsl>, and the LikeC4 repository,
> <https://github.com/likec4/likec4>. Known from a search summary, accessed 2026-12-17;
> **not read in full**. Authorship of the C4 model is stated in the summary only as "the author of
> the C4 model"; confirm before naming anyone.

## What it supports

The design of the planned C4 renderer, which emits Structurizr DSL (and Mermaid) from a
canonical architecture model.

## Summary (from the search summary, to be confirmed by reading)

- Structurizr is described as the reference implementation of the C4 model. The recommended
  workflow keeps the DSL file in source control and uses Structurizr Lite and/or the CLI.
- The DSL can embed documentation and ADRs (`!docs`, `!adrs`).
- Structurizr's own pages argue that text models suit AI-assisted generation. **Vendor
  material: a claim, not independent evidence.**
- LikeC4 is an MIT-licensed modeling language inspired by C4 and Structurizr, with more
  flexibility; per the Structurizr docs it needs a user-defined "specification" rather
  than supporting C4 out of the box.
- Neither source was found to build a model from existing prose documentation. That
  extraction step is this repo's own design, not a feature of either tool.

## Assessment

Official documentation for the tool it describes, so reliable on what the tool does and
weak on comparative claims. Confidence is low pending a read of the pages.
