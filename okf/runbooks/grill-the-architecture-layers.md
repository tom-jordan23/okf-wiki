---
# --- OKF v0.2 ---
type: runbook
title: "Grill the Architecture Layers"
description: "Interview the owner on every architecture layer the bundle covers thinly or not at all, and record what they answer, defer or rule out."
tags: [runbook, interview, architecture, gaps]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
sources:
  - {id: 0005-archimate-exchange-file-format, resource: ../sources/0005-archimate-exchange-file-format.md}
---

# Grill the Architecture Layers

> Extraction can only find what a bundle already says. This runbook finds what it does not,
> by asking the owner layer by layer, weakest first, and arguing back where an answer is
> vague. It extends [Interview the Owner](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/runbooks/interview-the-owner.md): same rounds, defaults,
> ledger and play-back. The new input is the **layer-coverage table** from
> [Extract an Architecture Model](extract-an-architecture-model.md). The layers follow
> ArchiMate's, plus `data` and `cross-cutting`; the list is this repo's own working choice,
> and the owner may add or drop layers in round 0.
> Run it in the **main session**: subagents cannot ask the owner.

## Prerequisites

- A first-pass model with a filled layer-coverage table (extract steps 1 to 8).
- The owner is available and has said which effort the model is for.
- A frame, or the short pass of the interview (decision, audience, scope, sensitivity).

## Steps

1. **Round 0: confirm the layer list.** Show the nine layers and the coverage you found. Ask
   which do not apply to this effort, which matter most, and whether the owner uses other
   names for them. Default: all nine, weakest first. A layer the owner rules out is
   `n/a-confirmed`; record their words.
2. **Order the grill.** Weakest first (`absent`, then `thin`), but ask `motivation` before
   `strategy` and `business` before `application` when both are weak: later layers are
   answered better once the earlier ones are named.
3. **One layer per round, three or four questions**, each with a recommended default (the
   question bank below). Start each round with what the bundle already says on that layer, so
   the owner corrects rather than starts over.
4. **Push back once.** If an answer is vague ("the usual stuff"), ask for one concrete
   example, a name, or a document. If it is still vague, record it as `deferred`, not as an
   answer.
5. **Ask where the evidence lives.** For each answer: "Is this written down anywhere?" A
   document goes to [Ingest a Source](ingest-a-source.md), and the row can then become
   `extracted`. Until then it stays `owner-stated`, rated **Weak**.
6. **Record after every round.** Update the ledger (`answered | deferred | assumed |
   n/a-confirmed | open`) in the frame, and add the round to the session's `interview`
   source note, quoting the owner briefly.
7. **Open a finding for each gap that stays.** A `thin` or `absent` layer still after the
   grill becomes a [finding](../templates/finding.md) ("no data-ownership statement exists"),
   not silence.
8. **Play back a layer summary:** per layer, one line: *covered by notes*, *covered by
   owner's word only*, *deferred*, *n/a, owner confirmed*, or *assumed (what)*. Ask for
   corrections until the owner agrees.
9. **Confirm.** Only the owner's agreement lets a `human:` actor write `n/a-confirmed` or a
   confirmation entry. An agent never writes either on its own authority, and silence or
   "go on" is not agreement.
10. **Return to extraction.** Re-run extract steps 4 to 8 with the new material, then update
    the coverage table and `../log.md` (`## [YYYY-MM-DD] query | <layer grill>`).

## Question bank

Each question carries a default. If you are unsure of it, state the default as an
assumption and let the owner correct it.

- **Motivation.** Who are the stakeholders and what does each want? What drove this effort
  now (default: the trigger named in the frame)? What principles or constraints are not up for
  debate (budget, policy, licensing)? How will we know the goals are met?
- **Strategy.** What capabilities does the organisation need that this system supports
  (default: one to three)? What is the value stream, from trigger to value delivered? What
  would you stop doing if this did not exist?
- **Business.** Who performs the work today, and in what role? Which processes does the system
  start, change or end? What business objects (an application, an order, a case) move through
  it? Which of these are manual?
- **Application.** What are the deployable parts and which does the owner call a "system"
  (the C4 scope)? What do they offer and consume (APIs, files, events)? What external
  systems do they depend on, and who owns each? What is the single point of failure?
- **Data.** What are the core entities and where is each one's source of truth? Who owns each,
  and who may see it (classification)? How long is it kept, and how does it get deleted?
  Which data crosses a boundary (organisation, region, vendor)?
- **Technology.** Where does each part run (cloud, region, on-premises)? What platforms and
  versions does it depend on? How is it deployed, monitored and recovered? What is paid for,
  and by whom?
- **Physical.** Are there facilities, devices or sites that matter (field offices, sensors,
  data centres)? Default: ask once; if no, record `n/a-confirmed`.
- **Implementation and migration.** What exists now and what is the target (plateaus)? What
  work packages bridge them, in what order? What must be retired? What has been tried and
  abandoned?
- **Cross-cutting.** What security, privacy, availability and compliance requirements apply
  across layers? Who is on call? What is the audit trail? Which standards are mandatory?

## Verification

- Every layer has a coverage rating in the model, and none of `thin` or `absent` is left
  without a ledger row or finding.
- Every `n/a-confirmed` traces to the owner's words in an `interview` source note.
- Owner answers are `owner-stated`, not `extracted`, until a document is ingested.
- The layer summary played back matches what the owner agreed, not what you inferred.
- `python3 scripts/validate.py` raises no new warnings.

## Rollback / recovery

If the owner cannot be reached, do not mark any layer `n/a-confirmed`. Record the rows as
`open` or `deferred` and keep the findings: a named gap beats a confident guess. If an answer
changes a confirmed frame, follow *Changing the frame* in the interview runbook.

## Sources

- None. This procedure extends the template's own [interview gate](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/runbooks/interview-the-owner.md);
  the layer list is the working choice of this repo, drawing on the layer structure of
  ArchiMate ([Exchange guide](../sources/0005-archimate-exchange-file-format.md), summary
  only; the layer names themselves were not checked against the ArchiMate specification).
