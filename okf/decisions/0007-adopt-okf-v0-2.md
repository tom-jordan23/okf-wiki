---
# --- OKF v0.2 ---
type: decision
title: "Adopt OKF v0.2, moving the integrity extension onto its native fields"
description: Migrate the template and its efforts to OKF v0.2; the mapping from our extension fields, and the choices it needs.
tags: [adr, okf, integrity, migration]
timestamp: 2026-09-25
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
confidence: high
created: 2026-09-25
verified:
  - {by: "claude/claude-opus-5-5", at: 2026-09-25T00:00:00Z, scope: "spec citations against SPEC.md at ad30107; counts from the 2026-09-25 inventory of the six bundles"}
stale_after: 2026-12-25T00:00:00Z
sources:
  - {id: okf-v0-2-spec, resource: ../sources/okf-v0-2-spec.md}
  - {id: okf-v0-1-spec, resource: ../sources/okf-v0-1-spec.md}
---

# ADR-0007: Adopt OKF v0.2, Moving the Integrity Extension onto Its Native Fields

- **Status:** accepted 2026-09-25. The owner accepted all four proposals below as written.
- **Date:** 2026-09-25
- **Deciders:** project owner

## Context

[ADR-0002](0002-adopt-okf-v0-1.md) adopted [OKF v0.1](../sources/okf-v0-1-spec.md) and added
an integrity extension for provenance and verification. [OKF v0.2](../sources/okf-v0-2-spec.md)
supersedes v0.1, and it now **specifies most of what our extension invented**: `sources`,
`verified`, `status` and `stale_after`. The names are the same, but the meanings and shapes
are not:

- our `status: verified` means "checked against its sources"; v0.2's `status` is lifecycle
  (`draft | stable | deprecated`), and verification is the separate `verified` list
- our `sources` is a list of paths; v0.2's is a list of mappings with a required `resource`

So a v0.2 consumer reads our bundles wrongly. An example is a reader that derives trust tiers:
it sees no `verified` key, so it calls every note **unverified**, including the ones that
were checked.

**What exists** (an inventory taken 2026-09-25 of this template and five efforts started from
it: 580 notes, excluding `index.md` and `log.md`):
- `status`: `verified` 335, `draft` 244, `disputed` 1
- `verified_by`: an agent in about 300 notes, often with free-text scope ("fetched and read the
  page", or a paragraph fixing what "verified" covers); a person (the owner) in 41; empty in 224
- `timestamp`, `created` and `review_by` are plain dates on every note; `last_verified` is set
  on 356
- `sources`: every entry is a relative path to a `source` note (about 570 entries)
- `confidence` (high/medium/low) on every note; `credibility` and the other evidence fields
  on the 349 `source` notes

## Decision

Move the extension onto v0.2's native fields wherever v0.2 has one, and keep as extension
keys only what v0.2 lacks.

| ours (v0.1 + extension) | v0.2 | how |
|---|---|---|
| `status: verified` | `status: stable` plus a `verified` entry | mechanical |
| `status: draft` | `status: draft` | unchanged |
| `status: disputed` | see decision 1 | — |
| `verified_by` + `last_verified` | `verified: [{by: <actor>, at: <last_verified>T00:00:00Z}]` | the actor, per decision 2 |
| `verified_by` free-text scope | kept in the same entry as `scope:` (an extension key) | mechanical |
| `review_by: YYYY-MM-DD` | `stale_after: YYYY-MM-DDT00:00:00Z` | mechanical; same meaning |
| `timestamp` | see decision 3 | — |
| `sources: [../sources/x.md]` | `sources: [{id: x, resource: ../sources/x.md}]` | mechanical; `id` is the file stem |
| `created`, `confidence` | kept (extension) | v0.2 has no equivalent |
| `source` notes' `credibility`, `source_type`, `publisher`, `url`, `published`, `accessed` | kept (extension) | see consequences |
| body `## Sources` section | kept | harmless; v0.2 readers use the frontmatter |
| — | `okf_version: "0.2"` in the bundle-root `index.md` | added |
| `index.md` frontmatter (title, status, `review_by`, ...) | **none**; the bundle root keeps only `okf_version` | required by v0.2 (see below) |
| `log.md` frontmatter | kept, with the same field mapping | v0.2 is silent on it |

**Index files lose their frontmatter.** This is a requirement, not a choice. v0.2 §8 says
"index files contain no frontmatter, with one exception: a bundle-root `index.md` MAY carry an
`okf_version` key", and conformance (§11, rule 3) requires reserved files to follow §8. Every
`index.md` here carries title and status frontmatter today, so none would conform. For
`log.md`, §9 says nothing about frontmatter, so ours stays. §9's rule that date headings "MUST
use ISO 8601 `YYYY-MM-DD` form" is read as met by headings that begin with that date
(`## 2026-09-25 — title`). A stricter reading would move each title into its first bullet.

**`validate.py` applies the rules the bundle declares.** A bundle whose root `index.md` has
`okf_version: "0.2"` is checked against v0.2; any other bundle against v0.1. So efforts not yet
migrated keep passing, and the declaration is the switch.

Inline links to source notes stay. v0.2's footnote attribution (`[^id]` keyed to `sources[].id`)
is optional and not part of this migration.

## Decisions for the owner (accepted as proposed, 2026-09-25)

1. **`disputed`** (one note today). v0.2 has no such status. Proposal: `status: draft` plus an
   extension key `disputed: true`, so it reads as not ready and keeps the reason.
2. **Actor names.** v0.2 needs `human:<id>` for people and `<producer>/<version>` for agents.
   - Proposal for the owner: `human:tom-jordan23` (a handle, not an email, because this
     template is public).
   - Proposal for past agent verifications: `claude/unrecorded`, since the model version was
     never written down. New verifications record the model id, for example
     `claude/claude-opus-5-5`.
3. **`timestamp`.** v0.2 wants `generated: {by, at}`, but who wrote each note was never
   recorded. Git history only shows the committer.
   - Proposal: keep `timestamp` on existing notes (v0.2 consumers MAY fall back to it) and
     write `generated` on new notes.
   - The alternative, `generated.by: unknown/unrecorded`, adds a claim with no content.
4. **Accept the trust-tier consequence**, below.

## Consequences

- **The trust picture becomes honest, and less flattering.** Under v0.2's tiers, a note an
  agent verified is **machine-confirmed**, not human-reviewed. About 300 notes that read
  "verified" today would read machine-confirmed, and only the 41 the owner verified would read
  human-reviewed. That is the integrity extension's own principle applied consistently:
  verified by whom is now part of the answer.
- **Credibility stays a stored score in our source notes.** v0.2 deliberately does not store
  one; it infers credibility from signals. Keeping `credibility` as an extension is allowed.
  The difference in philosophy is recorded here, not resolved.
- **Tools that read v0.2 read these bundles correctly:** trust tiers, staleness and provenance.
- **`validate.py` changes.** During the migration it accepts both forms, then checks the v0.2
  families: `verified` entries have `by` and `at`, `stale_after` is an instant with an offset,
  `status` is in the enum, and each `sources` entry has a `resource`.
- **The migration is a script, run per bundle.** It reports by default and rewrites only the
  frontmatter keys above, leaving bodies untouched. The template goes first; efforts receive
  it through `scripts/propagate.py`, which runs each effort's checks before committing.

## Sources

- [OKF v0.2 specification](../sources/okf-v0-2-spec.md), §5, §7, §11, §13.
- [OKF v0.1 specification](../sources/okf-v0-1-spec.md).
