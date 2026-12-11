---
# --- OKF v0.2 ---
type: source
title: "Karpathy: LLM Wiki (idea file)"
description: Andrej Karpathy's gist describing a pattern where an LLM incrementally builds and maintains a persistent markdown wiki, with ingest, query and lint operations.
tags: [source, llm-wiki, pattern]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-11T00:00:00Z}
resource: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-11
stale_after: 2027-06-11T00:00:00Z
# --- source evidence fields ---
source_type: web
read_depth: full-text   # read by a fetch subagent, not by the agent that wrote this note; no `verified` entry until someone re-reads it
author: Andrej Karpathy
publisher: GitHub Gist
url: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
published: 2026-04-04
accessed: 2026-12-11
credibility: medium
---

# Karpathy: LLM Wiki (idea file)

> Andrej Karpathy, "llm-wiki.md", GitHub Gist, 2026-04-04. Accessed 2026-12-11. An "idea file":
> it describes a pattern to hand to an LLM agent, not an implementation.

## What it supports

[ADR-0009](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0009-llm-wiki-maintenance-operations.md): the gap analysis between this
template and the pattern, and the three runbooks and the ranked search that came from it.

## Summary

- **Three layers:** raw sources (immutable), a wiki the LLM owns, and a schema file
  (`CLAUDE.md` / `AGENTS.md`) that defines the workflows.
- **Ingest:** one source touches many pages (summary, entities, concepts, index, log); the
  author puts it at 10 to 15.
- **Query:** read the index, then the pages, then synthesize with citations. Good answers are
  filed back into the wiki as pages so explorations compound.
- **Lint:** periodic health check for contradictions, claims a newer source supersedes, orphan
  pages, concepts that lack a page, missing cross-references and data gaps.
- **`index.md`** is a content catalog the LLM updates on every ingest; the gist says it works
  "at moderate scale" (about 100 sources, hundreds of pages) without embedding search.
  **`log.md`** is append-only with a consistent heading prefix, e.g. `## [2026-04-02] ingest | Title`.
- **Optional search tooling** at larger scale: qmd (hybrid BM25 and vector search, CLI and MCP).

## Assessment

A widely shared primary statement of the pattern by its originator, but deliberately abstract and
unreviewed: it names no limitations. The comment thread (not read directly by the author of this
note) reports that a compiled wiki can lose detail and that one benchmark scored it below chunk
retrieval; treat that as unverified.
