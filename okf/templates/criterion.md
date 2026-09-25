---
# --- OKF v0.2 ---
type: criterion           # decision-support type (extension); one evaluation criterion per note
title: ""
description: ""
tags: [criterion, decision-support]
generated: {by: "<you>", at: YYYY-MM-DDT00:00:00Z}   # who wrote it: human:<id>, or claude/<model id>
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: YYYY-MM-DD
# verified:                 # add an entry only after actually checking the sources:
#   - {by: "<you>", at: YYYY-MM-DDT00:00:00Z, scope: "what you checked"}
stale_after: YYYY-MM-DDT00:00:00Z
sources: []
# --- decision-support fields ---
id: CRIT-N               # stable cross-reference handle (OKF identity is still the path)
decision:                # relative link to the recommendation / frame note this criterion serves
weight: medium           # optional: high | medium | low — how much this criterion counts
---

# 

> One line: what this criterion measures.

## What "good" means

Define the criterion so two people would score an option the same way — e.g.
*reversibility: how cheaply can we back out later?* State the scale you score on and
what the top and bottom of it look like.

## Why it matters here

Tie the criterion to the decision it serves. A criterion nobody would trade on is noise;
say what it discriminates between.

## Sources

- Self-sourced (a framing choice for this decision), or link the [source](../sources/the-source.md)
  that makes this a real constraint.
