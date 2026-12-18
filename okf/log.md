---
# Reserved OKF file (log.md): dated change history — no `type`.
title: Activity & Decision Log
description: Chronological history of changes to this bundle, newest first.
tags: [meta, log]
timestamp: 2026-06-15
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
stale_after: 2027-06-15T00:00:00Z
---

# Activity & Decision Log

Newest entries first. One entry per meaningful change or decision. Keep it terse; link
to the notes that hold the detail.

Each heading is `## [YYYY-MM-DD] op | title`, so `grep "^## \[" okf/log.md | head -5` lists the
latest work. `op` is one of `ingest` (a source went in), `query` (an answer was filed back),
`lint` (a health pass), `decision` (an ADR or gate), `verify` (a source or note was checked),
`build` (tooling or structure), `migrate` (a format change). `scripts/lint.py` flags headings
that lack the prefix. ([ADR-0009](decisions/0009-llm-wiki-maintenance-operations.md))

## [2026-12-18] build | Relationship-validity and grounding checks

- From the prior-art review: vendored Archi's ArchiMate 3.2 relationship matrix (MIT) as
  `scripts/data/archimate-relationships.tsv` ([source](sources/0010-archi-relationship-matrix.md));
  `archmodel.py` now warns on a relationship type not allowed between two element types and
  `render_archimate.py` refuses it unless `--skip-invalid`. Added `scripts/ground_model.py`, a
  lexical check that `extracted` and `owner-stated` rows are mentioned in the notes they cite.
- First run on the [self-model](architecture/okf-wiki-model.md): fixed one invalid relationship
  (`r28`), renamed two elements to the cited ADRs' words, and changed two relationships to
  `inferred`. Two C4-nesting rows (`r01`, `r09`) stay and are omitted from ArchiMate output.
- 15 tests in `scripts/test_model_checks.py`. The matrix is Archi's encoding, not compared with the
  specification; the grounding check is lexical, so it finds unmentioned rows, not wrong ones.

## [2026-12-18] build | Upgrade process: manifest, three-way merge, owned-file edits

- `scripts/upgrade.py` now merges a repo's own edits to a template file three ways (base: the
  template at the repo's stamp), edits the repo's folder indexes and log for the notes it
  carries, commits everything plus the stamp as one commit, takes `--all`, and previews an
  uncommitted template in a dry run. `--apply` still needs the template committed.
- What the template hands out moved from code to `template-manifest.txt`. The four architecture
  runbooks and their five sources are in it; their links to the template's ADR, interview runbook
  and worked example are absolute URLs so they resolve in a derived repo.
- 20 upgrade tests (11 new); the merge tests fail when the merge is disabled. Tried only as a
  dry run on one real repo (`iam_roadmap`): not yet applied to any.

## [2026-12-18] build | First self-model, data-model and graph tooling (steps 4 and 5)

- Extracted a first-pass [model of this template](architecture/okf-wiki-model.md) (20 elements,
  28 relationships) and rendered it to `docs/architecture/`: Structurizr DSL, Mermaid, ArchiMate
  XML and CSV, ER diagram and glossary. The XML validates against the Open Group XSD.
  The location `docs/architecture/` is ADR-0010's proposal, not yet accepted.
- Added `scripts/render_datamodel.py`, `scripts/export_graph.py`, `scripts/test_graph_and_datamodel.py`
  (13 tests) and the runbooks [Derive a Data Model](runbooks/derive-a-data-model.md) and
  [Export the Bundle as a Graph](runbooks/export-the-bundle-graph.md).
- What the real run showed: the model format works, but 13 of 28 relationships are `inferred`
  because system-to-container nesting has to be written as `composition` rows; and the model has
  no attribute, cardinality or access-type columns, so data models are boxes and lines only.
- The layer grill has **not** been run, so the thin and absent layers are questions for the
  owner. Nothing here is `verified`.

## [2026-12-18] build | ArchiMate renderer (step 3, part 2)

- Added `scripts/render_archimate.py` (Open Exchange XML and Archi CSV) and
  `scripts/test_render_archimate.py` (18 tests). Documented the render commands in the
  [extract runbook](runbooks/extract-an-architecture-model.md).
- Checked against primary material: generated XML validates against the Open Group
  `archimate3_Model.xsd` (3.1) with `xmllint`, and the CSV headers match the Archi User Guide's
  import section. Both were read in full on 2026-12-18; the sources' notes are still
  summary-only and have no `verified` entry.
- Not checked: a real import into Archi; ArchiMate's permitted-relationship table (not
  enforced, so Archi may warn); the DSL against Structurizr. No diagrams are generated.

## [2026-12-17] build | Model parser and C4 renderer (step 3, part 1)

- Added `scripts/archmodel.py` (parse and check the [architecture-model](templates/architecture-model.md)
  tables), `scripts/render_c4.py` (Structurizr DSL and Mermaid C4) and `scripts/test_render_c4.py`
  (26 tests, including a guard that the template vocabulary matches the code).
- Clarified the template's `c4` column: it marks what a C4 diagram draws, on any layer.
- Not yet checked: the DSL against a real Structurizr parser (no local tool; a Docker run was
  not permitted), and Mermaid against its renderer. `render_archimate.py` is not built.

## [2026-12-17] build | Keystone runbooks for architecture-artifact generation

- Proposed [ADR-0010](decisions/0010-architecture-artifacts-from-the-bundle.md): one canonical
  model, agent extraction, deterministic renderers. Status `proposed`; owner has not accepted it.
- Added the [architecture-model template](templates/architecture-model.md) (elements,
  relationships, layer coverage tables), plus the runbooks
  [Extract an Architecture Model](runbooks/extract-an-architecture-model.md) and
  [Grill the Architecture Layers](runbooks/grill-the-architecture-layers.md).
- All `draft`, confidence low, no `verified` entry. Not yet tried on a real bundle; renderers
  (C4, ArchiMate) are not built.

## [2026-12-17] ingest | Research sources for architecture-artifact runbooks

- Added five `source` notes ([0005](sources/0005-archimate-exchange-file-format.md) to
  [0009](sources/0009-okf-ecosystem-tooling.md)): ArchiMate Exchange File Format, Structurizr
  DSL/LikeC4, two arXiv papers on LLM architecture generation, and OKF ecosystem tooling.
- All are `draft`, `read_depth: summary-tool`, confidence low: known from web-search
  summaries only, no page opened, no `verified` entry. Paper titles and authors not captured.
- Basis for the planned architecture-extraction and layer-grilling runbooks. OKF v0.3 was
  noticed in results and not checked; this bundle still pins v0.2.

## [2026-12-11] decision | ADR-0009: LLM-wiki maintenance operations (accepted)

- Compared the template with [Karpathy's LLM wiki](sources/0004-karpathy-llm-wiki.md) and closed
  the gaps the owner chose: runbooks to [ingest](runbooks/ingest-a-source.md),
  [file an answer back](runbooks/file-an-answer-back.md) and [lint](runbooks/lint-the-wiki.md);
  `scripts/lint.py` (orphans, unlinked titles, disputes, log prefix) with tests; a BM25 `search`
  tool in `chat/navigator.py` with tests; this log's heading prefix, with the 18 older entries converted.
- Not done: the MCP server's `search` is unchanged (the `mcp` package was not installed to test it), and
  no vector search. See [ADR-0009](decisions/0009-llm-wiki-maintenance-operations.md).

## [2026-12-01] build | Interview gate (ADR-0008), validator noise fix, `read_depth`

- Added the **interview gate**: [ADR-0008](decisions/0008-interview-and-confirm-intent.md)
  (proposed), the [interview runbook](runbooks/interview-the-owner.md), the `frame` note type
  with its [template](templates/frame.md) and question ledger, and a worked
  [example frame](frames/EXAMPLE-datastore-frame.md) with an example `interview` source note.
  `intent_confirmed` is a person's event; agents stop and return `## Questions for the owner`.
  `ds-producer` refuses to start options without a confirmed frame; `ds-checker`,
  `review-redteam` and `review-integrity` check intent, leanings and assumptions.
- `validate.py` gained warnings for frames (missing sections, a non-human `intent_confirmed`,
  a blocking question still open, an answered row with no source) and for decision-support notes
  with no confirmed frame. It no longer warns on `templates/` placeholder links, or on a verified
  `source` note with empty `sources` (a source is its own evidence). 12 new tests.
- Source notes gained an optional `read_depth` (`full-text | abstract | summary-tool | landing-page | not-read`),
  validated when present, so a method can cap claims resting on a partial read.
- Motivated by the first large derived effort, where the frame was written from the request,
  owner facts and decision-makers arrived mid-stream, and its criteria were drafted with its options.

## [2026-09-25] migrate | Migrated this bundle to OKF v0.2 (ADR-0007 accepted)

- The owner accepted [ADR-0007](decisions/0007-adopt-okf-v0-2.md) as proposed.
  `scripts/migrate_okf_v02.py` rewrote the frontmatter of 42 notes and 12 index files;
  the bodies are unchanged. The root `index.md` declares `okf_version: "0.2"`, and
  `validate.py` checks v0.2 because of it.
- **Trust is now honest about who checked.** In the six bundles the template has served,
  41 notes are human-reviewed, 310 machine-confirmed and 176 unverified.
- Templates, the [field reference](templates/frontmatter.md), the
  [verify runbook](runbooks/add-and-verify-a-note.md), `CLAUDE.md`, the chat assistant's
  prompts and the review agents now use v0.2's fields. ADR-0002 is `deprecated`, superseded.

## [2026-09-25] migrate | OKF v0.2: the spec, the migration proposal, and propagation

- Added the [OKF v0.2 source note](sources/okf-v0-2-spec.md), pinned to the spec's commit
  `ad30107`. Proposed [ADR-0007](decisions/0007-adopt-okf-v0-2.md): move the integrity
  extension onto v0.2's native `sources`, `verified`, `status` and `stale_after`. It has a
  field-by-field mapping, four owner decisions, and one consequence to accept: agent-verified
  notes become *machine-confirmed*.
- `chat/navigator.py`: `grep` no longer escapes the bundle (links out, devices, regex
  backtracking), and hidden paths are refused. It has confinement tests.
- `scripts/propagate.py` carries a template commit to efforts started from this template, and
  refuses any effort that changed the files locally.

## [2026-07-23] build | Decision-support extension, Phases 2 & 3 (schema + agents/design)

- Built Phases 2–3 of [ADR-0006](decisions/0006-decision-support-extension.md). The layer
  stays optional and deletable; `validate.py` stays stdlib-only; OKF conformance unchanged
  (still `PASS`, and the new checks are **warnings**, never errors — OKF permits any `type:`).
- **Phase 2 — schema.** Promoted the decision-support artifacts from sections-in-a-note to
  six first-class `type:` values, one note per thing, each in its own folder:
  [recommendations](recommendations/index.md), [options](options/index.md),
  [criteria](criteria/index.md), [gates](gates/index.md), [findings](findings/index.md),
  [risks](risks/index.md). Added a [template](templates/frontmatter.md) per type and taught
  `validate.py` the extension fields (`id`, register `state`, `severity`,
  `likelihood`/`impact`) and the `recommendation` `## Open decisions` rule — verified the
  rules both fire on bad input and pass the worked examples. One-note-per-entry (not a prose
  table) is deliberate: it's what makes findings/gates machine-checkable, ADR-0006's stated
  win.
- Added a **deletable worked set** reusing the datastore scenario so both forms coexist:
  [REC-1](recommendations/EXAMPLE-datastore-recommendation.md) tying together a viable
  [option](options/EXAMPLE-datastore-managed-pg.md), a
  [ruled-out option](options/EXAMPLE-datastore-shared-db.md), a
  [criterion](criteria/EXAMPLE-reversibility.md), a [gate](gates/EXAMPLE-datastore-launch-gate.md),
  a [finding](findings/EXAMPLE-lockin-review.md), and a [risk](risks/EXAMPLE-serverless-lockin.md)
  — all illustrative fiction, so they never leave `draft`. Cross-linked to the Phase-1
  [architecture example](architecture/EXAMPLE-datastore-options.md).
- Added **`METHODOLOGY.md`** (repo root, outside the bundle) — the why/how-to-reproduce
  companion to the runbook.
- **Phase 3 — agents + design.** Added `.claude/agents/`: a **producer/checker split**
  (`ds-producer` writes; `ds-checker` is **read-only by design** — it may not edit what it
  checks) plus four concurrent, mutually-blind **review lenses** (`review-standards`,
  `review-security`, `review-redteam`, `review-integrity`) that feed the findings register.
  Added the [`visual-vocabulary`](concepts/visual-vocabulary.md) concept (CVD-safe; colour
  encodes ownership only; fixed shape/line lexicon; Mermaid→SVG→pptx, generated never
  hand-edited).
- Wired it through `CLAUDE.md` (note-types table, schema note, validation + roadmap,
  decision-support section), the [layout note](architecture/knowledge-base-layout.md), the
  [roadmap note](architecture/decision-support-extension.md) phasing, and the bundle/section
  indexes. `interface-memo` (a Tier-3 single-effort idea) intentionally deferred.

## [2026-07-23] build | Decision-support extension, Phase 1 (no schema change)

- Built the Phase-1, no-schema-change part of [ADR-0006](decisions/0006-decision-support-extension.md).
  All additive and deletable; the OKF core and `validate.py` are unchanged and stay
  stdlib-only.
- Added the [Run a Decision-Support Effort](runbooks/run-a-decision-support-effort.md)
  runbook (`draft`): options → criteria → ruled-out set → tradeoff matrix → recommendation
  *for reaction, not decision*, expressed as sections inside ordinary `architecture` notes.
  Conventions baked in: feasibility ≠ desirability, strength-of-evidence per claim,
  absence-of-evidence as an explicit finding.
- Added a deletable worked example, [EXAMPLE: Datastore options](architecture/EXAMPLE-datastore-options.md)
  (`draft`, illustrative fiction — makes no verifiable claims, so it never leaves `draft`).
- Added `preso/` (outside the bundle): a `python-pptx` deck builder driven by Markdown
  speaker-scripts (Markdown = source of record; every slide traces to a note). It is the
  only third-party dependency in the repo, scoped to `preso/requirements.txt`; `build.sh`
  fails helpfully when it's absent. Built and verified the example deck renders (title + 4
  slides + speaker notes); the generated `.pptx` is not committed (regenerable).
- Added `artifacts/` (git-ignored staging for raw inputs; only sanitized `source` notes
  enter the bundle) and hardened `.gitignore` (raw artifacts, branded deck templates,
  Office lock files, depth-agnostic Obsidian ignores for the vault opened at `okf/`).
- Wired it into `README.md`, `CLAUDE.md` (new "Decision-support extension (optional)"
  section + Phase 2–3 roadmap), and the runbook/architecture indexes. Bundle passes
  `validate.py` with no new warnings.

## [2026-07-23] decision | ADR-0006: decision-support extension (roadmap)

- Reviewed three private efforts built on clones of this template (institution-specific;
  anonymized here, not part of this public template) to synthesize a decision-support
  feature set. Key finding: **two of three abandoned the `okf/` bundle** because the base
  has no vocabulary for options-in-flight, findings, gates, or recommendations; only one
  kept OKF and did the work in ordinary `architecture` notes with **no schema change**.
- Added [ADR-0006](decisions/0006-decision-support-extension.md) (`draft`/proposed): adopt
  a decision-support extension and build it by **extending OKF** (new `type:` values +
  `validate.py` enforcement), not forking to unvalidated prose registers.
- Added the [Decision-Support Extension roadmap](architecture/decision-support-extension.md)
  (`draft`): the convergent features ranked by cross-project signal (Tier 1 = all three
  built it) — a `preso/` deck-from-code tier, the options→criteria→matrix→phased-
  recommendation pattern, findings/review registers, producer/checker agents, a
  `METHODOLOGY.md`, and new note types — plus a three-phase plan that keeps the layer
  optional and deletable.
- Stays `draft` until the extension is designed and a first artifact is built; the
  reviewed methodology docs should then be captured as `internal-doc` `source` notes so
  the decision's basis is traceable.

## [2026-07-13] decision | ADR-0005: self-deployable environment + thin web/voice app

- Added [ADR-0005](decisions/0005-self-deployable-environment.md) (`draft`/proposed): package
  the whole effort — dataset, gateway, and the chat/voice interface — as a **single
  Compose-first environment** (Helm deferred), with two egress profiles chosen at bootstrap:
  **no-egress** (open-weight LLM via Ollama + self-hosted Whisper + local Kokoro TTS, nothing
  leaves the host) or **hosted** (gateway → approved cloud, BYO key). The gateway abstraction
  makes the choice a config swap, not a code change.
- Built the interface ADR-0003/0004 phase 2 implied and only POCs existed for: a **stdlib web
  + voice server** (`chat/server.py` + `chat/web/index.html`) reusing the unchanged loop and
  the `SPOKEN`/`PROVENANCE` split — text chat + push-to-talk, with the Sources panel shown on
  screen. App holds no keys and talks only to the gateway.
- Packaged it under `deploy/`: `Dockerfile` (stdlib-only, tiny), `docker-compose.yml` (app +
  gateway always on; ollama/whisper/kokoro behind the `no-egress` profile), two gateway
  configs, and `.env.example`. Verified the image references against upstream (LiteLLM
  `ghcr.io/berriai/litellm`; OpenAI-compatible `hwdsl2/whisper-server` + `hwdsl2/kokoro-server`).
- Added a **trust-aware `deploy/bootstrap.py`**: an interview that records — dated — which
  datasets are trusted (validated via `scripts/validate.py`) and who vouches, the
  sensitivity/egress posture (→ profile), and the access boundary (who is "leadership" + an
  access token), then writes `.env` (git-ignored) and a `deployment.manifest.md` provenance
  record. Extends the integrity ethos from notes to the deployment.
- Extended the [LiteLLM source note](sources/0002-litellm.md): it ships official Docker images
  + a Helm chart (verified against the deploy docs, 2026-07-13). Added the
  [self-hosted deploy runbook](runbooks/deploy-self-hosted.md).
- Stays `draft` until a real deployment reaches a working, private, integrity-preserving URL.

## [2026-07-13] decision | ADR-0004: voice interface over the leadership chat

- Added [ADR-0004](decisions/0004-voice-interface.md) (`draft`/proposed): ask the bundle by
  voice, hear grounded answers. Voice is a thin **STT → the unchanged ADR-0003 text loop →
  TTS** pipeline — the proven grounding stays put and voice is a transport shell around it.
- Both STT and TTS route through the **same gateway** as chat (verified: LiteLLM exposes
  `/v1/audio/transcriptions` and `/v1/audio/speech` in OpenAI format — see
  [source note](sources/0002-litellm.md), re-verified 2026-07-13), so audio inherits the
  gateway's spend tracking, approved-provider abstraction, and self-hostable no-egress route.
- Provenance survives the audio channel via **dual-channel answering**: a `SPOKEN` track
  (heard, confidence in words, no paths) plus a `PROVENANCE` track (shown/logged, paths +
  `status`). One integrity contract, two renderings — voice is an opt-in prompt addendum, not
  a fork of the text path.
- Built the phase-1 voice POC under `chat/` (`voice.py`, `run_voice_poc.py`,
  `voice_addendum.md`) reusing the phase-1 loop and probe set verbatim, adding an audio
  round-trip and a new gate: **no note path may leak into the spoken channel**. Stdlib only;
  offline `--dry-run` passes the plumbing. See the [voice-chat POC runbook](runbooks/voice-chat-poc.md).
- Stays `draft` until the probes run on a real audio stack and the spoken track is judged
  honest by ear (phase-1 verification); only that can move ADR-0004 toward *accepted*.

## [2026-07-08] build | Built the phase-1 POC for ADR-0003 (leadership chat)

- Implemented the [phase-1 POC runbook](runbooks/leadership-chat-poc.md) as runnable code
  under `chat/` (outside the bundle — implementation, not a note): a provider-agnostic
  OpenAI-format tool-use loop over read-only `read_file`/`list_dir`/`grep` scoped to the
  `okf/` checkout, driven by the integrity system prompt, with a runner that executes the
  four-probe set and auto-flags fabricated citations and missing declines. Stdlib only.
- Gateway (decision 3) built as an **interface** with two interchangeable profiles —
  **internal** self-hosted [LiteLLM](sources/0002-litellm.md) or an **external** shared
  gateway — switchable by env/config alone, no code change. Navigator kept as a standalone
  module so it can later become the MCP server of decision 6.
- Not yet run against a model, so [ADR-0003](decisions/0003-leadership-chat-interface.md)
  and the runbook stay `draft`: the POC de-risks the design but only executing the probes
  on an approved model can move them toward `verified` / *accepted* (phase 4).

## [2026-07-06] build | Added the phase-1 POC runbook for ADR-0003

- Added [leadership-chat POC runbook](runbooks/leadership-chat-poc.md) (`draft`): the
  headless phase-1 procedure to prove the agentic-navigation loop answers from the bundle
  while preserving citations, `status`-awareness, and grounded-vs-inferred separation.
  Includes the four-probe set (verified lookup / draft-only / scenario / unsupported) that
  seeds the phase-4 eval gate. Not yet executed — status stays `draft` until it is run.

## [2026-07-05] decision | ADR-0003: leave the door open to the platform team's AI gateway

- Recorded that a platform team is building a shared AI gateway (LiteLLM + MCP) to proxy
  LLM traffic *(internal roadmap, unverifiable here)*. Reframed the gateway (decision 3)
  as an **interface**, not a specific instance: consume the shared service when available,
  self-host [LiteLLM](sources/0002-litellm.md) only as interim — same OpenAI-format API
  either way, so switching is config, not a rewrite.
- Added decision 6: keep bundle-navigation packageable as an **MCP server** so it can
  register behind the gateway's MCP Gateway and become a reusable capability. Verified
  (LiteLLM MCP docs) and recorded the **MCP Gateway** feature in the LiteLLM source note.
- Added a build-vs-consume coordination open question.

## [2026-07-05] decision | ADR-0003: added the institutionally-approved-LLM constraint

- Recorded that the model must be an institutionally-approved LLM and the approved set is
  not yet fixed, so the design must be **provider-agnostic**. Reframed the agent loop as an
  ordinary tool-use loop over the gateway's OpenAI-format API; the
  [Claude Agent SDK](sources/0003-claude-agent-sdk.md) is demoted from foundation to a
  **Claude-only accelerator** (usable only if Claude is approved).
- Verified (LiteLLM providers docs) and recorded that the gateway fronts the likely
  institutional channels — Azure OpenAI, Bedrock, Vertex, self-hosted (vLLM / Ollama /
  OpenAI-compatible), Anthropic — so an approved model (incl. a self-hosted, no-egress
  one) slots in behind one API. Updated the [LiteLLM source](sources/0002-litellm.md).
- Added the caveat that integrity behaviours depend on model capability (the phase-4 eval
  gate certifies a chosen model) and an open question for the undetermined approved model.

## [2026-07-05] verify | Verified the Claude Agent SDK; closed ADR-0003's last load-bearing claim

- Added [Claude Agent SDK source note](sources/0003-claude-agent-sdk.md) (`verified`),
  checked against Anthropic's official Agent SDK docs: built-in `Read`/`Glob`/`Grep`
  tools, an automatic agent loop ("Claude handles tools autonomously" vs the Client SDK's
  manual loop), and `allowed_tools` scoping (docs' own read-only example is exactly
  `Read`/`Glob`/`Grep`).
- Updated [ADR-0003](decisions/0003-leadership-chat-interface.md) to cite it. Both
  load-bearing product claims (gateway + agentic navigation) are now sourced; the ADR
  stays `draft` only because the design is proposed, not built.

## [2026-07-05] verify | Verified LiteLLM as a source; sourced ADR-0003's gateway claim

- Added [LiteLLM source note](sources/0002-litellm.md) (`verified`), checked against the
  official docs and the `BerriAI/litellm` repo/LICENSE: unified OpenAI-format API across
  providers (incl. Anthropic), virtual keys, budgets, per-key/team/user spend tracking,
  MIT-licensed core. Enterprise pricing left out as unverified (secondary-source only).
- Updated [ADR-0003](decisions/0003-leadership-chat-interface.md) to cite it: the
  **gateway** claim is now sourced; the **agent-SDK** claim remains flagged unverified,
  and the ADR stays `draft` (design not yet built).

## [2026-07-05] decision | Proposed a leadership chat interface (ADR-0003)

- Recorded [ADR-0003](decisions/0003-leadership-chat-interface.md): a simple hosted web
  chat for non-technical leadership, backed by **agentic navigation** over a Git checkout
  of `okf/` (not an embedding pipeline at current scale), with answers that preserve
  note-level provenance and `status`, and model access through a **gateway** (candidate:
  LiteLLM) for central token/cost control.
- Status `draft` / *proposed*: design only, not built. LiteLLM and agent-SDK claims are
  flagged as unverified pending `source` notes.

## [2026-06-15] build | Hosted on GitHub; added validator

- Renamed the template `llm-wiki` → `okf-wiki` and published it as a public GitHub
  template repository: https://github.com/tom-jordan23/okf-wiki
- Added `scripts/validate.py`: OKF conformance (errors) + integrity checks (warnings).
  See the Validation section in `CLAUDE.md`. Bundle currently passes.

## [2026-06-15] build | Aligned the bundle to OKF v0.1

- Adopted [OKF v0.1](sources/okf-v0-1-spec.md) as the base format; see
  [ADR-0002](decisions/0002-adopt-okf-v0-1.md).
- Dropped the custom `id` field (OKF identity = file path), replaced `[[wikilinks]]`
  with relative Markdown links, added OKF's `timestamp`, and relabeled the integrity
  fields as OKF extension keys.
- Marked `index.md` / `log.md` as reserved files (no `type`).
- Recorded the relative-vs-absolute link divergence (for Obsidian navigability) in
  ADR-0002.

## [2026-06-15] build | Template scaffolded

- Created the LLM-wiki template: operating manual (`CLAUDE.md`), the `okf/` knowledge
  base, per-type templates, and one worked example per note type.
- Baked in the academic-integrity extension: sources required, verification status,
  claim-level provenance, and `review_by` staleness cadence. See
  [ADR-0001](decisions/0001-markdown-frontmatter-project-memory.md).
- Enforcement is convention + Claude review for now; a validator and CI are on the
  roadmap in `CLAUDE.md`.
