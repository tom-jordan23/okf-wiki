---
# --- OKF v0.2 ---
type: finding             # decision-support type (extension); one review finding per note
title: ""
description: ""
tags: [finding, decision-support]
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
id: FND-N                # stable cross-reference handle (OKF identity is still the path)
state: open              # open | resolved | closed-alternate | wontfix  (append-only)
severity: medium         # low | medium | high | critical
lens:                    # optional: which review lens raised it — standards | security | red-team | integrity
---

# 

> One line: what the review found.

## Finding

What is wrong or missing, where, and why it matters. Point at the specific note / option /
claim it lands on (link it). A finding with no target is an opinion.

## Recommendation

What would resolve it. Keep it separable from the finding itself so the finding can stand
even if the fix changes.

## Resolution log (append-only)

Never edit or delete an entry — append a new dated line.

- **YYYY-MM-DD** — raised (severity, lens).
- **YYYY-MM-DD** — resolved / closed-alternate / wontfix. <what was done, by whom, or why
  the advice was deliberately not taken — "closed via alternate path" is a legitimate,
  recorded outcome, not a silent drop>.

## Sources

- [source](../sources/the-source.md) — evidence the finding rests on, if any.
