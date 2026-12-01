---
# --- OKF v0.2 ---
type: source
title: "EXAMPLE: Owner interview, datastore decision"
description: A fictional interview record showing how owner answers are captured as a source note — delete when starting a real effort.
tags: [source, interview, example]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-01T00:00:00Z}
resource: "conversation with the owner, fictional"
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-01
stale_after: 2027-06-01T00:00:00Z
# --- source evidence fields ---
source_type: interview
author: "Example owner (fictional)"
publisher: "conversation, not published"
accessed: 2026-12-01
credibility: low
---

# EXAMPLE: Owner interview, datastore decision

> **Deletable worked example; illustrative fiction.** An interview note records what the
> owner said, in the assistant's words with short verbatim quotes, for each session.
> It is first-hand and unverified, so it is rated **Weak** until a document corroborates it.

> Full citation: statements by the owner in conversation, 2026-12-01. Not published.

## What it supports

[EXAMPLE: Frame for the datastore decision](../frames/EXAMPLE-datastore-frame.md): the decider, scope, leanings and unknowns.

## Summary

- **Round 1, the decision and who decides.** The tech lead decides; the platform team reacts first. Quote: "I make the call, but platform has to live with it."
- **Round 2, scope and success.** Reporting belongs to the data team. A good answer is something reversible within a quarter.
- **Round 3, leanings.** "We already run Postgres, so that's my bias." A shared database was ruled out after an earlier incident.
- **Not answered.** Whether personal data is stored (deferred to the security team); expected write volume (unmeasured).

## Assessment

A single first-hand account with no supporting record: **Weak** (owner statement, not
independently verified). Useful for intent and constraints; it cannot support claims about
the world, such as what the datastore costs.
