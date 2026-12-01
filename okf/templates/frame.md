---
# --- OKF v0.2 ---
type: frame
id: FRAME-1
title: ""
description: ""
tags: [frame]
generated: {by: "<you>", at: YYYY-MM-DDT00:00:00Z}   # who wrote it: human:<id>, or claude/<model id>
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: YYYY-MM-DD
# intent_confirmed:         # ADR-0008. A PERSON's event, never an agent's: add it only after the owner
#   - {by: "human:<id>", at: YYYY-MM-DDT00:00:00Z, scope: "read back ## Understanding; agreed"}   # has actually read ## Understanding and said yes
# verified:                 # add an entry only after actually checking the sources:
#   - {by: "<you>", at: YYYY-MM-DDT00:00:00Z, scope: "what you checked"}
stale_after: YYYY-MM-DDT00:00:00Z
sources: []
---

# Frame: 

> The owner's intent for this effort, as interviewed and confirmed. Options, criteria and
> recommendations are measured against this note. Procedure:
> [Interview the owner and confirm the frame](../runbooks/interview-the-owner.md).

## The decision

One sentence: what is being decided, and why now.

## Who decides

Who makes the call, who reacts first, who must be consulted. Mark anything not yet known
as a [question](#question-ledger), not a guess.

## Audience and use

Who reads the output and what they do with it (decide, react, fund, audit, onboard).

## Scope

- **In:**
- **Out:**
- **Adjacent, deliberately excluded:** questions that sit next to this one and are handed
  to someone else.

## What a good answer looks like

What the owner will accept as done. Also: what evidence or finding would change the
direction, so a surprise is recognised when it arrives.

## Constraints

Time, budget, policy, data sensitivity, who may see this (licensed or internal-only
material), tools that must or must not be used.

## Leanings

Positions the owner already holds, options already ruled out and why, and anything the
owner hopes the answer will be. Declared here so each is evaluated like any other option
and the red-team lens can test for bias toward it. An undeclared leaning is the failure
this section exists to prevent.

## Known unknowns

Facts only the owner (or someone they name) can supply, and what is not yet known.

## Understanding

> The one-paragraph playback the owner confirmed. Write it after the interview, in plain
> words, and change it only by appending a dated entry under *Changes after confirmation*.

## Question ledger

Append-only. States: `open`, `answered` (name the interview source), `deferred`,
`assumed` (state the assumption; it is the producer's, not the owner's, until confirmed).
`Blocking` = work past the next checkpoint depends on it.

| # | Question | Blocking | State | Answer or assumption | Source |
|---|---|---|---|---|---|
| Q-1 |  | yes | open | - | - |

## Changes after confirmation

Dated, append-only. Anything that alters the decision, scope, success test or leanings
goes here, and the notes downstream are re-checked against it.

## Sources

- Interview notes (`source_type: interview`), one per session: [interview](../sources/the-source.md)
