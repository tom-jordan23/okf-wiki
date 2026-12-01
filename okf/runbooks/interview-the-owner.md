---
# --- OKF v0.2 ---
type: runbook
title: "Interview the owner and confirm the frame"
description: "Stage 0 of any effort, and the checkpoints between stages: ask before assuming, play intent back, and record what was answered, deferred or assumed."
tags: [runbook, interview, intent, decision-support]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-01T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: medium
created: 2026-12-01
stale_after: 2027-06-01T00:00:00Z
sources: []
---

# Interview the owner and confirm the frame

> How to get a complete picture of the owner's goals **before** synthesizing, and how to
> keep checking as the work proceeds. It produces a confirmed [frame](../templates/frame.md)
> and one `interview` source note per session. Decision: [ADR-0008](../decisions/0008-interview-and-confirm-intent.md).
> Run it in the **main session**: subagents cannot talk to the owner, so they return
> questions (see [When an agent hits a question](#when-an-agent-hits-a-question)).

## When to run this

- **Stage 0** of any effort, before framing, options, criteria or a recommendation.
- At each **checkpoint** below.
- Whenever the owner's intent changes, or an agent returns a blocking question.

Pure knowledge capture can use a shortened pass (decision, audience, scope, sensitivity).

## Steps

1. **Read before asking.** Check the repo, sibling repos and existing notes. Never ask
   what you could have found. Open the interview with what you already understand, so the
   owner corrects it rather than starts from nothing.
2. **Ask in small rounds**: three or four questions on one theme, then listen. For each
   question give a **recommended default and why**, so "yes, the default" is a cheap
   answer. Use structured choices for closed questions and open prose for intent.
   Never ask more than one round without recording what came back.
3. **Cover the checklist** (one theme per round, in about this order):
   1. *The decision and why now.* What is being decided; what happens if it is not.
   2. *Who decides, who reacts first, who is consulted.*
   3. *Audience and use.* Who reads the output; what they do with it.
   4. *Success.* What done looks like; what finding would change the direction.
   5. *Scope.* In, out, and adjacent questions deliberately excluded.
   6. *Constraints.* Time, budget, policy, data sensitivity, who may see the work,
      licensed or internal-only material, required or forbidden tools.
   7. *Leanings.* Positions already held, options already ruled out and why, what the
      owner hopes the answer is. Say plainly that these will be tested like any option.
   8. *Facts only the owner knows.* Inventories, licences, internal decisions.
   9. *Known unknowns, and where the owner is unsure.*
4. **Record as you go.** After each round: add or update the ledger rows in the frame
   (`answered` with the interview note as source; `deferred`; `open`), and write the
   round into the session's `interview` source note (`source_type: interview`; the
   owner's words quoted briefly, the rest in yours). Rate owner statements **Weak**
   until a document corroborates them.
5. **Make assumptions visible.** If the owner cannot answer and work can continue, record
   the row as `assumed` with the assumption stated, and mark it **non-blocking**. If work
   cannot sensibly continue without it, mark it **blocking** and stop.
6. **Play it back.** Write `## Understanding`: one paragraph, plain words: the decision,
   who decides, success, scope, leanings, what could change the answer. Show it to the
   owner and ask for corrections. Repeat until they say it is right.
7. **Confirm.** Only when the owner has agreed, add an `intent_confirmed` entry
   `{by: "human:<their id>", at, scope}`. **An agent never writes this entry on its own
   authority**, and `validate.py` flags a non-human actor. Silence, "looks fine, go on" to
   a different question, or your own judgement that it is probably right is not
   confirmation. Ask again.
8. **Wire it up.** Add the frame to `../frames/index.md`, the interview note to
   `../sources/index.md`, and a line to `../log.md`.

## Checkpoints

Stop and interview again at each of these. Each ends with the ledger updated and the
owner's agreement recorded.

| Checkpoint | Ask the owner to |
|---|---|
| **A. Before options and criteria** | Confirm the criteria, what each means, and their weights. Criteria drafted alongside the options let the options shape the test they are scored by. |
| **B. Before the recommendation** | Review the option set (anything missing, anything wrongly ruled out), the `assumed` rows, and how their leanings were tested. |
| **C. After review** | Decide the findings that need their judgment, and the open decisions the recommendation hands back. |

## When an agent hits a question

A producer, checker or review lens that needs the owner's answer **must not guess**. It
returns a `## Questions for the owner` section: the question, why it matters, what it
would assume otherwise, and whether it blocks. The main session puts these to the owner,
records them in the ledger, and re-runs the agent with the answer. Triggers: a fact only
the owner knows; scope that has grown past the confirmed frame; a source or result that
contradicts the frame; a choice between options the frame does not decide.

## Changing the frame

After confirmation, append a dated entry under *Changes after confirmation* and get the
owner's agreement. Then re-check the downstream notes against the change; any that no
longer follow from it go back to `draft`.

## Verification

- The frame has all required sections and an `intent_confirmed` entry by a `human:` actor
  the owner actually gave.
- Every ledger row is `answered` (with a source), `deferred`, `assumed` (with the
  assumption) or `open`; none blocking-open once intent is confirmed.
- The `## Understanding` paragraph matches what the owner agreed, not what you inferred.
- `python3 scripts/validate.py` raises no frame warnings.

## Rollback / recovery

If the owner cannot be reached, do not confirm and do not proceed to options. Work that
needs no intent (gathering and summarising sources) may continue, with the open questions
listed in the frame. A named gap beats a confident guess.

## Sources

- None. This procedure documents the template's own interview gate; self-sourced. A worked
  example is [EXAMPLE: Frame for the datastore decision](../frames/EXAMPLE-datastore-frame.md).
