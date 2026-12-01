---
# --- OKF v0.2 ---
type: frame
id: FRAME-1
title: "EXAMPLE: Frame for the datastore decision"
description: A domain-neutral worked example of an interviewed, confirmed frame — delete when starting a real effort.
tags: [frame, decision-support, example]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-01T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-01
# The actor below is a fictional owner; in a real effort only the owner's own id may appear here.
intent_confirmed:
  - {by: "human:example-owner", at: 2026-12-01T00:00:00Z, scope: "read back ## Understanding; agreed"}
stale_after: 2027-06-01T00:00:00Z
sources:
  - {id: EXAMPLE-owner-interview-datastore, resource: ../sources/EXAMPLE-owner-interview-datastore.md}
---

# EXAMPLE: Frame for the datastore decision

> **Deletable worked example.** The owner, scenario and answers are **illustrative fiction**
> — which is why the note is `draft` with `confidence: low`. It shows the shape of a frame
> the [interview runbook](../runbooks/interview-the-owner.md) produces. The options,
> criteria and recommendation it frames are in
> [EXAMPLE: Datastore recommendation](../recommendations/EXAMPLE-datastore-recommendation.md).

## The decision

Which datastore backs a new internal service at launch, decided before the build starts in
two weeks.

## Who decides

The service's tech lead decides. The platform team reacts first. Security is consulted if
personal data is stored (Q-3).

## Audience and use

The tech lead and platform team read a short recommendation and pick a path in one
meeting. Nobody outside engineering reads it.

## Scope

- **In:** the transactional primary store at launch.
- **Out:** analytics, caching, search.
- **Adjacent, deliberately excluded:** a warehouse for reporting, handed to the data team.

## What a good answer looks like

A phased path the tech lead can accept or amend in one sitting, with the launch choice
reversible within a quarter. A finding that the service will need more than one million
writes a day would change the direction (Q-5).

## Constraints

Two engineers, no dedicated database operator. Budget under a fixed monthly ceiling (Q-4).
Internal data only, no regulated records.

## Leanings

The owner leans toward the managed Postgres option because the team already knows it.
It is evaluated as OPT-1 like any other option, and the red-team lens checks the matrix
for kindness toward it. A shared-database shortcut was ruled out by the owner after a
past incident (see the interview).

## Known unknowns

Expected write volume is unmeasured (Q-5). Whether the service will hold personal data is
undecided (Q-3).

## Understanding

> You are choosing the launch datastore for one internal service, as the tech lead, in a
> two-week window. You want a short, reversible-by-default recommendation the platform team
> can react to. You lean toward managed Postgres and want it tested fairly. Analytics and
> caching are out of scope. Write volume and personal data are still unknown and are the
> two things that could change the answer.

## Question ledger

| # | Question | Blocking | State | Answer or assumption | Source |
|---|---|---|---|---|---|
| Q-1 | Who makes the call? | yes | answered | The tech lead | [interview](../sources/EXAMPLE-owner-interview-datastore.md) |
| Q-2 | Is reporting in scope? | no | answered | No; handed to the data team | [interview](../sources/EXAMPLE-owner-interview-datastore.md) |
| Q-3 | Will the service hold personal data? | no | deferred | - | [interview](../sources/EXAMPLE-owner-interview-datastore.md) |
| Q-4 | What is the monthly budget ceiling? | no | assumed | Assume the current team infrastructure budget; confirm at the criteria checkpoint | - |
| Q-5 | What write volume is expected at launch? | no | open | - | - |

## Changes after confirmation

- None yet.

## Sources

- [EXAMPLE: Owner interview, datastore decision](../sources/EXAMPLE-owner-interview-datastore.md)
