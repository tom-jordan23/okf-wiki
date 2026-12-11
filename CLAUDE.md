# CLAUDE.md

## What this repository is

This is an **LLM-wiki**: a durable, inspectable knowledge base for a single effort,
kept as plain Markdown with YAML frontmatter under version control.

The knowledge base in `okf/` is an **[Open Knowledge Format (OKF) v0.2]** bundle. OKF is
the vendor-neutral spec from Google Cloud for representing knowledge as a directory of
Markdown files that agents can read and exchange without translation. v0.2's provenance,
trust and lifecycle fields (`sources`, `verified`, `status`, `stale_after`) carry our
**academic-integrity rules**, so every claim carries its provenance and verification state
in a form any OKF v0.2 tool reads.

This repo is itself a **clonable template**. To start a new effort: clone it, rewrite
the "Project" section below, empty the worked examples in `okf/*/` (keep the reserved
`index.md` files and `templates/`), and start writing notes.

[Open Knowledge Format (OKF) v0.2]: okf/sources/okf-v0-2-spec.md

## Claude's role

You are the curator and implementation assistant for this knowledge base. You help
capture, structure, verify, and maintain notes, and you treat knowledge artifacts as
project memory to be reviewed alongside code or project changes.

You maintain the wiki **when explicitly asked**, not automatically on every change.

**Ask before you assume.** Before synthesizing anything that depends on what the owner
wants (a decision frame, criteria, a recommendation), interview them and get their
confirmation (see [The interview gate](#the-interview-gate)). Never fill a gap in the
owner's intent with a guess: ask, or record the assumption as an assumption.

## OKF alignment (the base format)

The `okf/` directory is the **OKF bundle**; the bundle root is `okf/` itself, and its
`index.md` declares `okf_version: "0.2"`. OKF v0.2 requires exactly three things for
conformance:

1. Every **non-reserved** `.md` file in the bundle has a parseable YAML frontmatter
   block.
2. Every such frontmatter block has a **non-empty `type`** field. (`type` is the only
   field OKF requires.)
3. The **reserved filenames** `index.md` (directory listing / progressive disclosure)
   and `log.md` (chronological change history) follow their prescribed role and are
   **not** used as concept documents. **An `index.md` carries no frontmatter at all**
   (v0.2 §8), except the bundle root's single `okf_version` line. `log.md` may keep a
   small block, with no `type`.

OKF's other fields (`title`, `description`, `resource`, `tags`, and the §5 families) are
optional, and producers may add **extension keys**. Ours are `confidence`, `created`,
`disputed`, the `scope` inside a `verified` entry, and the source-evidence fields.

Frontmatter must be real YAML: **quote any value that contains `: `** (`title: "A: B"`).

See `okf/sources/okf-v0-2-spec.md` for the cited spec, and
`okf/decisions/0007-adopt-okf-v0-2.md` for the move from v0.1 (ADR-0002) and its mapping.

## Academic integrity — the core rule (our OKF extension)

This knowledge base is only as valuable as it is trustworthy. The following are
**baked-in conventions**, enforced by curation and review (not yet by CI):

1. **Sources required.** Any note that asserts a fact cites its evidence in `sources:`
   (entries `{id, resource}`, the resource a relative path to an `okf/sources/*` note) and
   in a `## Sources` section. A claim-bearing note with no sources gets no `verified` entry.
2. **Verification is an event, with an actor.** Add a `verified` entry
   `{by, at, scope}` only when the sources have actually been checked against the claims.
   - `by`: `human:tom-jordan23` when the owner checked it; when you (Claude) checked it,
     `claude/<model id>`, e.g. `claude/claude-opus-5-5`. Past agent checks whose model was
     not recorded read `claude/unrecorded`.
   - `scope`: what was checked, in a few words ("read the cited pages", "§3 only").
   - A note verified only by an agent reads **machine-confirmed**; only a `human:` entry
     makes it **human-reviewed** (v0.2 §5.3). Never write a `human:` entry for someone
     else's check.
3. **Lifecycle is `status`:** `draft` (not ready), `stable` (ready), `deprecated` (kept for
   history). Where evidence conflicts, keep `status: draft`, add `disputed: true`, and
   explain the conflict in the body.
4. **Claim-level provenance.** Where a specific claim rests on a specific source, link
   it inline to that source note so a reader can trace the fact to its evidence — not
   just the document as a whole.
5. **Staleness is derived.** Every note carries `stale_after` (an instant). Once it has
   passed, the note is stale: re-verify it (a new `verified` entry) and move
   `stale_after` on. There is no `stale` status to set.

When you add or edit a note, keep these fields honest. **Never invent a source, a
date, or a verification you did not perform.** If you cannot verify a claim, say so,
add no `verified` entry, and leave it `draft` (with `disputed: true` if the evidence
conflicts). Do not upgrade anything to make a note look finished.

## Frontmatter schema

Standard (non-reserved) note — OKF fields first, then our extension block:

```yaml
---
# --- OKF v0.2 ---
type: concept            # REQUIRED, non-empty. Core: concept | decision | architecture | runbook | source.
                         # Decision-support extension adds: option | criterion | gate | finding | risk | recommendation.
title: Human Readable Title
description: One-line summary.
tags: [example]
generated: {by: "claude/claude-opus-5-5", at: 2026-09-25T00:00:00Z}   # who wrote it, when (new notes)
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft            # draft | stable | deprecated   (+ `disputed: true` when evidence conflicts)
confidence: low          # low | medium | high (ours: how well the evidence supports the claims)
created: YYYY-MM-DD
verified:                # add an entry only for a check actually performed; omit the key until then
  - {by: "human:tom-jordan23", at: 2026-09-25T00:00:00Z, scope: "read the cited sources"}
stale_after: 2027-03-25T00:00:00Z   # re-verify on or after this instant
sources:                 # required if it makes claims
  - {id: the-source, resource: ../sources/the-source.md}
---
```

Older notes carry `timestamp: YYYY-MM-DD` instead of `generated`; v0.2 readers fall back to
it, so leave it. **`index.md` files carry no frontmatter** (the bundle root's has only
`okf_version: "0.2"`); `log.md` may carry a small block with no `type`. Source notes add evidence fields and may use OKF's
`resource` for the cited URL — see `okf/templates/source.md`.

Decision-support notes add a small set of extension fields — `id` (a stable
cross-reference handle like `FND-3`; OKF identity is still the file path), register
`state`, `severity`, `likelihood`/`impact` — each with an enum `validate.py` checks. The `frame` type adds `id`
and `intent_confirmed`; sources add `read_depth`. See
the [field reference](okf/templates/frontmatter.md) and the per-type templates.

## Note types

| Type           | Folder               | Reserved? | Use for                                       |
|----------------|----------------------|-----------|-----------------------------------------------|
| concept        | `okf/concepts/`      | no        | A reusable idea, term, or factual claim.      |
| decision       | `okf/decisions/`     | no        | An ADR: a decision, its context, consequences.|
| architecture   | `okf/architecture/`  | no        | How the system / effort is structured.        |
| runbook        | `okf/runbooks/`      | no        | A repeatable procedure.                        |
| source         | `okf/sources/`       | no        | The evidence store: one note per cited source.|
| frame          | `okf/frames/`        | no        | *(interview gate)* The owner's confirmed intent + question ledger. |
| option         | `okf/options/`       | no        | *(decision-support)* One evaluated option.    |
| criterion      | `okf/criteria/`      | no        | *(decision-support)* One evaluation criterion.|
| gate           | `okf/gates/`         | no        | *(decision-support)* A decision gate; append-only.|
| finding        | `okf/findings/`      | no        | *(decision-support)* A review finding; append-only.|
| risk           | `okf/risks/`         | no        | *(decision-support)* A risk; append-only.     |
| recommendation | `okf/recommendations/`| no       | *(decision-support)* A phased recommendation. |
| (index)        | any folder           | **yes**   | `index.md` — directory listing. No `type`.    |
| (log)          | `okf/log.md`         | **yes**   | Dated change history. No `type`.              |

The six *(decision-support)* types are the optional [decision-support extension](#decision-support-extension-optional)
— an effort doing pure knowledge capture can delete those six folders, their templates, and
`METHODOLOGY.md` and lose nothing else.

## Linking & Obsidian

- **Cross-link with relative Markdown links**: `[Schema](../concepts/okf-frontmatter-schema.md)`
  or `[Sibling](sibling.md)`. These are navigable in Obsidian (graph, backlinks,
  click-through) and resolvable by OKF consumers.
- OKF *recommends* bundle-root-absolute links (`/concepts/x.md`) for move-stability,
  but **Obsidian does not resolve leading-slash paths**, so we deliberately use relative
  links instead. Link style is not an OKF conformance criterion, so this stays
  conformant. See `okf/decisions/0002-adopt-okf-v0-1.md`.
- **Open `okf/` as the Obsidian vault** (not the repo root) so the vault equals the OKF
  bundle. In Settings → *Files and links*, turn **"Use [[Wikilinks]]" off** and set
  **"New link format" → "Relative path to file"** so Obsidian inserts links in the same
  style we use. `CLAUDE.md`/`README.md` live outside the bundle and are referenced in
  prose, not linked from notes.
- OKF consumers must tolerate broken links, so a link to a not-yet-written note is fine.

## Working principles

- Prefer plain Markdown, YAML frontmatter, and Git history before adding tooling.
- Keep notes small and single-purpose; link liberally with relative links.
- Update the relevant `index.md` and add a dated entry to `okf/log.md` for meaningful
  changes.
- Treat `docs/` as the optional publish surface; keep markdown portable.

## The interview gate

The integrity rules ask whether claims match their evidence. They do not ask whether the
work answers the question the owner meant. ADR-0008
(`okf/decisions/0008-interview-and-confirm-intent.md`) adds that:

1. **Stage 0 is an interview**, run in the **main session** (subagents cannot ask the user)
   by `okf/runbooks/interview-the-owner.md`: read first; ask in small rounds of three or
   four questions, each with a recommended default; cover the checklist; play the
   understanding back.
2. **The output is a `frame` note** (`okf/frames/`, template `okf/templates/frame.md`) with a
   question ledger (`open | answered | deferred | assumed`). The owner's answers are
   `interview` source notes, rated Weak until corroborated.
3. **`intent_confirmed` is a person's event** `{by: human:<id>, at, scope}`, added only after
   the owner has read the one-paragraph `## Understanding` and agreed. **Never write it
   yourself, and never treat silence or "go on" as confirmation.**
4. **Checkpoints** re-interview the owner before options and criteria (confirm criteria and
   weights), before the recommendation, and after review.
5. **Subagents stop and ask.** A producer, checker or lens that needs an owner answer returns
   `## Questions for the owner`; you ask them and re-run it with the answer. `ds-producer`
   writes no option, criterion or recommendation until the frame is confirmed.
6. `scripts/validate.py` **warns** on an unconfirmed or incomplete frame and on
   decision-support notes with no confirmed frame. It never errors.

Honesty rule, as for `verified`: **never record a confirmation, an answer or an owner's
name that did not actually happen.** An `assumed` row is your assumption until the owner
says otherwise.

## Decision-support extension (optional)

Beyond static knowledge capture, this template supports **decision-support / recommendation**
work — evaluate options against criteria and produce a phased recommendation — *inside* OKF,
so recommendations carry the same provenance as any other note. It is additive and
**deletable**: an effort doing pure knowledge capture can ignore or remove it.

- **The pattern** is a runbook, not new machinery:
  `okf/runbooks/run-a-decision-support-effort.md`. Options, criteria, the ruled-out set,
  the tradeoff matrix, and the recommendation can live as **sections inside ordinary
  `architecture` notes** (Phase 1 — no schema change; deletable worked example
  `okf/architecture/EXAMPLE-datastore-options.md`), **or** — since Phase 2 — as
  **first-class validated note types** (`option`, `criterion`, `gate`, `finding`, `risk`,
  `recommendation`), one note per thing, in their own folders (all of them framed by the
  confirmed `frame` from the interview gate above). The same datastore example
  in first-class form is `okf/recommendations/EXAMPLE-datastore-recommendation.md` and its
  linked option/criterion/gate/finding/risk notes. Templates for all six are in
  `okf/templates/`; `METHODOLOGY.md` (repo root) is the why/how-to-reproduce companion.
- **Roles are separated** so no one signs off on their own work (`.claude/agents/`):
  `ds-producer` writes; `ds-checker` verifies and is **read-only by design** (it may not
  edit what it checks); and four concurrent review lenses — `review-standards`,
  `review-security`, `review-redteam`, `review-integrity` — feed the findings register.
  Diagrams and decks follow `okf/concepts/visual-vocabulary.md`.
- **Conventions to keep honest:** confidence rates **feasibility, not desirability**;
  recommendations are framed **"for reaction, not decision"** (a phased path + explicit open
  decisions); strength-of-evidence travels with each claim; **absence of evidence is an
  explicit finding**, not a silent omission.
- **`preso/`** builds leadership decks from Markdown (the Markdown is the source of record;
  every slide claim traces to a note). It is the **only** part of the repo needing a
  third-party dependency (`python-pptx`), scoped to `preso/requirements.txt`.
- **`artifacts/`** is git-ignored staging for raw inputs; only sanitized `source` notes ever
  enter the bundle. Never cite a raw artifact — cite the `source` note derived from it.

Design and phasing: `okf/decisions/0006-decision-support-extension.md` and
`okf/architecture/decision-support-extension.md`. **Phases 1–3 are now built:** the runbook
+ `preso/` + `artifacts/` (Phase 1), the six first-class types + templates + `validate.py`
enforcement + `METHODOLOGY.md` (Phase 2), and the `.claude/agents/` producer/checker +
review roster + `visual-vocabulary` concept (Phase 3). The whole layer stays optional and
deletable. The interface-memo type (a Tier-3 single-effort idea) was intentionally deferred.

## LLM-wiki maintenance

When explicitly asked, maintain the wiki with these runbooks (all in `okf/runbooks/`):

- **Ingest a source** (`ingest-a-source.md`): one source updates every note it touches, then the
  folder indexes and the log.
- **File an answer back** (`file-an-answer-back.md`): a good answer becomes a `draft` note, never
  pre-verified, even if you re-read its sources.
- **Lint the wiki** (`lint-the-wiki.md`): `python3 scripts/lint.py`, then read for contradictions
  and superseded claims.

`okf/log.md` headings are `## [YYYY-MM-DD] op | title` (op: ingest, query, lint, decision, verify,
build, migrate). `python3 scripts/migrate_log_prefix.py` converts older headings; it guesses each
op, so review them. Design: okf-wiki ADR-0009.

## Validation

Run the checker before committing changes to the bundle:

```sh
python3 scripts/validate.py                       # checks okf/
python3 scripts/validate.py --today 2026-01-01    # override date for staleness checks
```

It enforces OKF conformance as **errors** (frontmatter parseable, non-empty `type` on
non-reserved files, no `type` on reserved files — non-zero exit on failure) and reports
integrity issues as **warnings** (claim-bearing notes with empty `sources`, overdue
`stale_after`, unresolved links; source notes and `templates/` are exempt from the
empty-`sources` and placeholder-link warnings). The decision-support types add more **warnings** (a missing
`id`; an invalid register `state`/`severity`/`likelihood`/`impact`; a `recommendation` with
no `## Open decisions` section; the interview-gate checks above) — never errors, because OKF permits arbitrary `type:` values,
so leaving the rails stays a warning, not a conformance failure. No third-party
dependencies. Run on demand for now; CI wiring is on the roadmap.

## Roadmap (not built yet)

Deferred by choice, in rough order:

1. CI (GitLab CI / GitHub Actions) that runs `scripts/validate.py` on merge requests.
2. Issue + MR/PR templates wired to the integrity workflow.
3. A docs-site generator config for publishing `docs/`.
4. Decision-support extension **Phases 1–3 shipped** (see
   `okf/architecture/decision-support-extension.md`): the runbook + `preso/` + `artifacts/`
   (Phase 1); the six first-class `type:` values (`option`, `criterion`, `gate`, `finding`,
   `risk`, `recommendation`) with templates + `validate.py` enforcement + `METHODOLOGY.md`
   (Phase 2); and the `.claude/agents/` producer/checker + multi-lens review roster + the
   `visual-vocabulary` concept (Phase 3). Remaining polish: the deferred `interface-memo`
   type, and `validate.py` cross-reference checks (e.g. option `id`s named in a matrix
   resolve to real notes).

## Project

> Rewrite this section per effort when you clone the template.

- **Effort:** _(name and one-line purpose)_
- **Audience:** _(you / team / leadership / auditors / future agents)_
- **Hosting:** GitLab and/or GitHub; optional published docs site.
- **Sensitivity:** _(assume private by default; note any institutional constraints)_

## Agent skills

### Issue tracker

Issues live in GitHub Issues (`gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-label vocabulary. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context; ADRs live in `okf/decisions/`. See `docs/agents/domain.md`.
