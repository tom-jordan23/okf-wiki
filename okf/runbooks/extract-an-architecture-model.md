---
# --- OKF v0.2 ---
type: runbook
title: "Extract an Architecture Model"
description: "Read an OKF bundle and write one canonical architecture model, every row traced to a note, with gaps recorded and never guessed."
tags: [runbook, architecture, extraction, c4, archimate]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
sources:
  - {id: 0007-llm-architecture-views-340-repos, resource: ../sources/0007-llm-architecture-views-340-repos.md}
  - {id: 0008-collaborative-llm-agents-c4, resource: ../sources/0008-collaborative-llm-agents-c4.md}
  - {id: 0010-archi-relationship-matrix, resource: ../sources/0010-archi-relationship-matrix.md}
---

# Extract an Architecture Model

> Turn what a bundle says into a reviewable table of elements and relationships, the one input
> to every architecture renderer. Decided in [ADR-0010](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0010-architecture-artifacts-from-the-bundle.md).
> Extraction goes through an intermediate structure because LLM views read straight from
> material tend to land at the wrong level of abstraction
> ([study](../sources/0007-llm-architecture-views-340-repos.md)), and because a structured
> intermediate is the pattern the [C4 agents paper](../sources/0008-collaborative-llm-agents-c4.md)
> used. Both sources are known from summaries only.

## Prerequisites

- You are asked to run it. The wiki is maintained when explicitly asked.
- A bundle that passes `python3 scripts/validate.py`.
- The owner has said which **effort** and **abstraction level** the model is for (for example
  "the system this bundle describes, down to containers"). If not, ask: the 340-repo study's
  main failure was the wrong level.
- Run in the **main session**: you may need to ask the owner, and subagents cannot.

## Steps

1. **Fix the scope.** Write one line: the system or domain in the model, and the deepest level
   you will go (C4: context, container or component). Elements below it are not extracted.
2. **Read the bundle, cheapest first.** Folder `index.md` files, then `architecture/`,
   `decisions/`, `concepts/`, `runbooks/`, `sources/`. Use `python3 scripts/lint.py` and
   `grep` for key terms. Read a note fully before extracting from it.
3. **Copy the [template](../templates/architecture-model.md)** to `okf/architecture/<name>-model.md`.
4. **Extract elements.** One row per thing the notes name as part of the system or its
   environment. Give it a stable `id` (`app.gateway`, `data.customer`) that is never reused.
   Choose `layer` and `kind` from the template's vocabulary, not your own.
5. **Cite every row.** `source` is the note it came from, `claim` is the claim in a few words.
   - Stated in a note: `state: extracted`.
   - Follows from several notes: `inferred`, and say how in `claim`.
   - Neither: do **not** add the row. Put it under *Gaps and assumptions*. If the model cannot
     continue without it, add it as `assumed` with `source: -` and say why.
6. **Extract relationships.** One row per stated connection, with a `type` from the vocabulary.
   A relationship whose `from` or `to` has no element row is an error. Add the element or
   drop the relationship.
7. **Set `c4`** on what a C4 diagram would draw: who uses the system (`person`, usually a
   business actor), the system in scope (`system`), what it is built from (`container`,
   `component`), and what lies outside (`external`). Use `-` elsewhere. Hierarchy is a
   `composition` relationship from system to container, or container to component; a lone
   container may omit it when there is exactly one `system`.
8. **Fill the layer-coverage table.** For each layer count its elements and rate it `present`
   (a reader could draw it), `thin`, or `absent`, citing the evidence. Never write
   `n/a-confirmed` yourself: only the owner can say a layer does not apply.
9. **Hand off to the grill.** If any layer is `thin` or `absent`, run
   [Grill the Architecture Layers](grill-the-architecture-layers.md), then **repeat steps 4 to
   8** for the answers (rows from interviews are `owner-stated`).
10. **Run the two checks, then read the model against itself.**
    `python3 scripts/archmodel.py MODEL.md` checks the tables and, from Archi's matrix
    ([source](../sources/0010-archi-relationship-matrix.md)), whether each relationship type is
    allowed between its two element types in ArchiMate 3.2. `python3 scripts/ground_model.py MODEL.md`
    checks that every `extracted` or `owner-stated` row is mentioned in the note it cites. Both
    only warn. A grounding warning means a wrong source, a rename, or a row that is really
    `inferred`: fix the row, do not silence the check. Then:
    - every `id` is unique, and every `from`/`to` exists;
    - every `extracted` or `inferred` row has a `source` that resolves to a real note;
    - no element has zero relationships unless the row says why (an orphan is often a missed
      link);
    - the model reads at the level chosen in step 1.
11. **Record it.** Set `status: draft`, no `verified` entry, `confidence` honest (low if many
    rows are `inferred` or `assumed`). Add the note to `../architecture/index.md` and an
    `## [YYYY-MM-DD] build | <model title>` entry to `../log.md`.
12. **Run** `python3 scripts/validate.py` and `python3 scripts/lint.py`.

## Render

Once the model passes `python3 scripts/archmodel.py okf/architecture/<name>-model.md`
(errors stop a render; warnings are for you to read):

```sh
python3 scripts/render_c4.py MODEL.md -o docs/architecture/<name>.dsl                # Structurizr DSL
python3 scripts/render_c4.py MODEL.md --format mermaid -o docs/architecture/<name>.mmd
python3 scripts/render_archimate.py MODEL.md -o docs/architecture/<name>.archimate.xml
python3 scripts/render_archimate.py MODEL.md --format csv -o docs/architecture/<name>-csv
```

The ArchiMate renderer refuses a relationship ArchiMate 3.2 does not allow. A row that exists only
to nest C4 containers (a system "composing" a data store) is not a real ArchiMate relationship:
add `--skip-invalid` to leave such rows out. The output's documentation names what was omitted.

Then [Derive a Data Model and Glossary](derive-a-data-model.md) for the data layer, and
[Export the Bundle as a Graph](export-the-bundle-graph.md) for provenance queries.
A worked example, first pass only and not yet grilled, is
[the okf-wiki template's own model](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/architecture/okf-wiki-model.md).

Outputs are build artifacts: re-render, never hand-edit. Where they live is an open decision in
[ADR-0010](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0010-architecture-artifacts-from-the-bundle.md).

## Verification

- `archmodel.py` reports no errors, and every relationship warning is either fixed or a known
  C4-nesting row; `ground_model.py` flags nothing you have not looked at.
- A person can pick any row and reach the sentence that supports it in under a minute.
- Counts: `assumed` rows are listed in *Gaps and assumptions*, and none is hidden in a table.
- The layer-coverage table agrees with the element rows.
- Nothing here says `verified` unless someone checked the rows against the cited notes. A
  check by the agent that extracted them is `machine-confirmed`, recorded as
  `claude/<model id>`, and does not replace the owner's review.

## Rollback / recovery

The model is one note and one commit, so `git revert` it. If a re-run changes many rows, diff
the two tables before accepting it. Never delete a row silently: change `state`, or log why.
A bundle too thin to model is a valid result; say so in the layer table.

## Sources

- [LLM-generated architecture views, 340 repos](../sources/0007-llm-architecture-views-340-repos.md)
- [Collaborative LLM agents for C4](../sources/0008-collaborative-llm-agents-c4.md)
- [Archi relationship matrix](../sources/0010-archi-relationship-matrix.md)
