---
# --- OKF v0.2 ---
type: concept
title: "Frontmatter Schema Reference"
description: The canonical field list every note copies — OKF core plus integrity extension.
tags: [meta, schema, okf]
timestamp: 2026-07-23
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
confidence: high
created: 2026-06-15
verified:
  - {by: "claude/unrecorded", at: 2026-07-23T00:00:00Z}
stale_after: 2026-12-15T00:00:00Z
sources:
  - {id: okf-v0-1-spec, resource: ../sources/okf-v0-1-spec.md}
---

# Frontmatter Schema Reference

The canonical field list every note copies: the **OKF v0.2** fields (from the
[spec](../sources/okf-v0-2-spec.md)), whose provenance, trust and lifecycle families carry
our integrity rules, plus a few **extension keys** of ours (OKF permits them). See
`CLAUDE.md` for the rules these fields serve, and
[okf-wiki's ADR-0007](https://github.com/tom-jordan23/okf-wiki/blob/main/okf/decisions/0007-adopt-okf-v0-2.md)
(the template's decision, not this bundle's) for how the v0.1 fields map.

Frontmatter must be real YAML: quote any value that contains `: `.

## OKF v0.2 core fields

| Field        | Required | Format        | Meaning |
|--------------|----------|---------------|---------|
| `type`       | **yes**  | string        | Note type, non-empty. The only field OKF requires. Omitted on reserved `index.md`/`log.md`. |
| `title`      | rec.     | string        | Human-readable title. |
| `description`| rec.     | string        | One-line summary. |
| `resource`   | opt.     | string/URL    | The underlying resource a concept describes (e.g. a source note's cited URL). |
| `tags`       | opt.     | list          | Free-form tags. |
| `generated`  | new notes | `{by: <actor>, at: <instant>}` | Who wrote the content, and when (v0.2 §5.2). Older notes carry `timestamp: YYYY-MM-DD` instead; v0.2 readers fall back to it. |

## Provenance, trust and lifecycle (OKF v0.2 §5), as we use them

| Field         | Required | Values / format | Meaning |
|---------------|----------|-----------------|---------|
| `status`      | yes      | `draft \| stable \| deprecated` | Lifecycle. `draft` = not ready. |
| `verified`    | when checked | list of `{by, at, scope}` | One entry per check of the claims against the sources. `by` is an actor: `human:tom-jordan23`, `claude/<model id>` (`claude/unrecorded` for old checks). `at` is an instant. `scope` (ours) says what was checked. |
| `stale_after` | yes      | instant, e.g. `2027-03-25T00:00:00Z` | On or after this, the note is stale until re-verified. |
| `sources`     | if it makes claims | list of `{id, resource}` | `resource` = relative path to an `okf/sources/*` note; `id` = its file stem, usable as a footnote label. |

**Trust tier** (derived, v0.2 §5.3): no `verified` = *unverified*; only agent/process
entries = *machine-confirmed*; any `human:` entry = *human-reviewed*.

## Our extension keys (not OKF)

| Field        | Required | Values / format | Meaning |
|--------------|----------|-----------------|---------|
| `confidence` | yes      | `low \| medium \| high` | How well the evidence supports the claims. |
| `created`    | yes      | `YYYY-MM-DD`    | First written. |
| `disputed`   | when true | `true`         | Evidence conflicts or a source proved unreliable; explain in the body, keep `status: draft`. |

Source notes add evidence fields (`source_type`, `author`, `publisher`, `url`,
`published`, `accessed`, `credibility`, and `read_depth`) — see `source.md`.
`read_depth` says how much of the source was actually read: `full-text` (raw text read in
full), `abstract`, `summary-tool` (read through a summarising fetch tool), `landing-page`
or `not-read`. It lets a method cap claims resting on a partial read; `validate.py` warns
on any other value. An owner's answers are a source with `source_type: interview`.

## Interview-gate fields (extension, optional)

The `frame` type (ADR-0008) records the owner's confirmed intent. Warnings, never errors.

| Field              | Types | Values / format | Meaning |
|--------------------|-------|-----------------|---------|
| `id`               | frame | `FRAME-1`       | Stable handle. |
| `intent_confirmed` | frame | list of `{by, at, scope}` | The owner read the `## Understanding` paragraph and agreed. `by` must be a person (`human:<id>`): an agent never writes this entry. Absent until it actually happened. |

A frame also needs the sections `The decision`, `Who decides`, `Scope`,
`What a good answer looks like`, `Constraints`, `Leanings` and `Question ledger`. Ledger
rows are `| Q-n | question | blocking yes/no | state | answer or assumption | source |`, with
`state` one of `open | answered | deferred | assumed`.

## Decision-support fields (extension, optional)

The [decision-support types](../architecture/decision-support-extension.md) (`option`,
`criterion`, `gate`, `finding`, `risk`, `recommendation`) add the fields below. `validate.py`
checks each enum and emits a **warning** (never an error — OKF permits any `type:`) when one
is missing or invalid. Ignore this whole table if you do pure knowledge capture.

| Field        | Types                     | Values / format                                   | Meaning |
|--------------|---------------------------|---------------------------------------------------|---------|
| `id`         | all six                   | `OPT-1`, `CRIT-3`, `GATE-1`, `FND-1`, `RISK-1`, `REC-1` | Stable cross-reference handle. **Not** OKF identity (still the file path) — a citable label for matrices, decks, and links. |
| `decision`   | option, criterion, recommendation | link or one-line              | The decision this note serves. |
| `viable`     | option                    | `yes \| no`                                        | `no` ⇒ it's in the ruled-out set; pair with `ruled_out_by`. |
| `ruled_out_by`| option                   | constraint name                                    | The constraint that kills a `viable: no` option. |
| `weight`     | criterion                 | `high \| medium \| low`                            | Optional: how much the criterion counts. |
| `state`      | gate, finding, risk       | per-type enum (below)                              | Append-only register lifecycle — distinct from `status` (the note's lifecycle). |
| `severity`   | finding                   | `low \| medium \| high \| critical`                | How bad the finding is. |
| `lens`       | finding                   | `standards \| security \| red-team \| integrity \| …` | Which review lens raised it. |
| `likelihood` | risk                      | `low \| medium \| high`                            | Chance the risk is realized. |
| `impact`     | risk                      | `low \| medium \| high`                            | Cost if it is. |
| `options`    | recommendation            | list of option ids/links                           | The options weighed. |

**Register `state` enums** (append-only — never rewrite a closed row, append a dated line):

- `gate`: `open \| closed \| closed-alternate`
- `finding`: `open \| resolved \| closed-alternate \| wontfix`
- `risk`: `open \| mitigated \| accepted \| realized \| closed`

A `recommendation` must also contain an `## Open decisions` section (the "for reaction, not
decision" convention) — `validate.py` warns if it's missing.

## Identity & links

- **No `id` field.** In OKF the file path is the concept's identity.
- **Cross-link with relative Markdown links** (`../concepts/x.md`, `sibling.md`):
  navigable in Obsidian and supported by OKF v0.2 (§6.1). Avoid `[[wikilinks]]` and
  leading-slash paths (Obsidian does not resolve them).
- **`index.md` files carry no frontmatter** (v0.2 §8); the bundle root's has only
  `okf_version: "0.2"`.

## The life of a note

```text
draft ──(written)──> stable ──(superseded)──> deprecated
  │                    │
  │  verified: + {by, at, scope}  each time the claims are checked against the sources
  │  stale once stale_after passes; re-verify and move stale_after on
  └── disputed: true  while the evidence conflicts (keep status: draft)
```

- **Verification is an event, not a state:** each check adds a `verified` entry naming
  who checked. A note can be stable and unverified; the trust tier says which.
- **Staleness is derived** from `stale_after`; there is no `stale` status to set.
