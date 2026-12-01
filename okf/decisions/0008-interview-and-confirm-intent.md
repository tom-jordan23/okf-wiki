---
# --- OKF v0.2 ---
type: decision
title: "Interview the owner and confirm intent before synthesizing"
description: Every effort starts with an interview that produces a confirmed frame and a question ledger; agents stop and ask rather than assume.
tags: [adr, interview, intent, decision-support, integrity]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-01T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-01
stale_after: 2027-06-01T00:00:00Z
sources: []
---

# ADR-0008: Interview the owner and confirm intent before synthesizing

- **Status:** proposed (the owner chose the gate strength in conversation on 2026-12-01; this record has not been reviewed)
- **Date:** 2026-12-01
- **Deciders:** Tom Jordan (template owner)

## Context

The integrity rules ask whether claims were checked against evidence. They say nothing
about whether the work answers the question the owner meant. In the first large effort
built from this template, the decision frame was written from the request, owner facts
arrived in the middle of the second stage, the decision-makers and an undecided scope
question were recorded in later commits, and the frame itself records that its criteria
"were drafted in the same stage as the options." Each is a place where the assistant
assumed something it could have asked. The runbook's step 1 said "frame the decision" but
nothing made the assistant ask, or recorded what it assumed in place of an answer.

## Decision

1. **Stage 0 is an interview**, run in the main session by the
   [interview runbook](../runbooks/interview-the-owner.md): read first, ask in small rounds
   with a recommended default for each question, cover a fixed checklist, play the
   understanding back.
2. **The result is a `frame` note** (`okf/frames/`, [template](../templates/frame.md))
   with required sections and an append-only **question ledger** whose rows are `open`,
   `answered`, `deferred` or `assumed`. Answers are captured as `interview` source notes,
   rated Weak until corroborated.
3. **`intent_confirmed` is a person's event**, like a `human:` `verified` entry: the owner
   has read the one-paragraph understanding and agreed. An agent never writes it.
4. **Three checkpoints** repeat the interview: before options and criteria (confirm
   criteria and weights), before the recommendation (option set, assumptions, how leanings
   were tested), and after review (findings needing judgment and the open decisions).
5. **Agents stop and ask.** A subagent that needs an owner answer returns a
   `## Questions for the owner` section instead of guessing; the main session asks.
   `ds-producer` refuses to start options without a confirmed frame.
6. **Enforcement is a hard stop for agents and a warning in `validate.py`** (consistent
   with how the validator treats every other integrity rule): it warns on a frame
   missing a section, an `intent_confirmed` by a non-human, a blocking question still open
   after confirmation, an answered row with no source, and decision-support notes with no
   confirmed frame.

## Consequences

- Efforts start slower. The cost is a few rounds of questions, paid before synthesis
  rather than as rework after it.
- Owner leanings are declared and become something the red-team lens can test, instead of
  surfacing late.
- Owner statements enter the evidence store as Weak, first-hand sources, so nothing the
  owner said is silently upgraded to fact.
- Existing efforts (started before this ADR) get one warning from the validator until
  they add a frame; nothing fails.
- The gate relies on the assistant following the runbook in the main session. A subagent
  cannot enforce it, which is why the agents' instructions and the validator back it up.

## Alternatives considered

- **Advisory only.** Documented but unenforced. Rejected: it is the status quo, and it is
  the easiest rule to skip under time pressure.
- **Validator errors.** Rejected: OKF permits any `type:`, and the template's principle is
  that leaving the rails is a warning, not a conformance failure.
- **A separate interviewer subagent.** Rejected: subagents cannot ask the user questions.

## Sources

- None. This is the template's own design decision, drawn from the lessons logged in
  derived efforts; self-sourced.
