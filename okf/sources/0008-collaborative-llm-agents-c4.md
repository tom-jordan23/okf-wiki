---
# --- OKF v0.2 ---
type: source
title: "Collaborative LLM Agents for C4 Software Architecture Design Automation"
description: arXiv 2510.22787; a multi-agent workflow that generates C4 context, container and component views through a YAML intermediate rendered to PlantUML.
tags: [source, llm, c4, paper]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
resource: https://arxiv.org/html/2510.22787v1
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
# --- source evidence fields ---
source_type: paper
read_depth: summary-tool   # known only from a web-search summary; the paper was not opened. Authors unconfirmed.
url: https://arxiv.org/html/2510.22787v1
published: 2025-10
accessed: 2026-12-17
credibility: medium
---

# Collaborative LLM Agents for C4 Software Architecture Design Automation

> arXiv 2510.22787v1 (October 2025). Authors **not captured**. Known from a search summary
> only; likely a preprint.

## What it supports

The two-stage design of the planned runbooks: extract to a structured intermediate (YAML),
then render deterministically.

## Summary (from the search summary, to be confirmed by reading)

- A multi-agent system generates the C4 Context, Container and Component views by
  simulating a dialogue between role-specific experts.
- Per level it outputs a textual analysis, a **YAML structure**, and a **PlantUML**
  diagram.
- Evaluation combines deterministic checks with LLM-as-a-Judge scoring.
- Reported on **five system briefs**, with high compilation success and semantic fidelity.
  The sample is small, and the inputs are briefs, not existing knowledge bases.

## Assessment

Supports the intermediate-then-render pattern, not the quality of any particular output.
Small evaluation, preprint, summary only. Confidence low.
