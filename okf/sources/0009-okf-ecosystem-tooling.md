---
# --- OKF v0.2 ---
type: source
title: "OKF ecosystem tooling and frontmatter-to-RDF exporters"
description: Survey of community tools that validate OKF bundles or export Markdown frontmatter to RDF/JSON-LD; none builds architecture models.
tags: [source, okf, tooling, knowledge-graph]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
resource: https://pypi.org/project/okflib/
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
# --- source evidence fields ---
source_type: web
read_depth: summary-tool   # known only from web-search summaries; no package page was opened. Capabilities are unverified.
publisher: PyPI; GitHub; docs.rs; Hackage
url: https://pypi.org/project/okflib/
accessed: 2026-12-17
credibility: low
---

# OKF ecosystem tooling and frontmatter-to-RDF exporters

> A grouped note on several small projects, from two search summaries, accessed 2026-12-17.
> **No page was opened**; each claim is a search-summary claim about the tool.

## What it supports

The "nothing off the shelf" claim behind the planned runbooks, and the choice to write
small stdlib-only renderers instead of adopting a dependency.

## Summary (from the search summaries, to be confirmed by reading)

- **OKF validators and libraries:** [okflib](https://pypi.org/project/okflib/) (Python API,
  CLI, trust signals, LLM-powered ingestion), a [Rust crate](https://docs.rs/crate/okf/0.2.5),
  and a [Haskell CLI](https://hackage-content.haskell.org/package/okf-cli) that validates
  bundles and inspects the concept graph.
- **Frontmatter to RDF:** [wazootech wiki](https://github.com/wazootech/wiki) exports
  frontmatter to JSON-LD, Turtle and other RDF syntaxes; [LOKF](https://pypi.org/project/lokf/)
  maps provenance fields to PROV-O. The summary found no PROV-O or SKOS in the first and no
  wiki-link handling in the second.
- **OKF versions:** the summaries mention an OKF **v0.3** announcement
  (<https://cloud.google.com/blog/products/data-analytics/introducing-okf-v0-3>) with little
  detail. This bundle pins v0.2; whether v0.3 changes anything relevant is **unchecked**.
- No result extracted architecture models (C4, ArchiMate) from a bundle.

## Assessment

Community projects of unknown maturity, described by search summaries. Useful as a map of
the space, not as evidence any tool works. Absence of an architecture-extraction tool is
"not found in two searches", which is weaker than "none exists".
