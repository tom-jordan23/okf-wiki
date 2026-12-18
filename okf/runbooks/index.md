
# Runbooks

Repeatable procedures. New note: copy `../templates/runbook.md`.

- [Add and Verify a Note](add-and-verify-a-note.md) — how to add a note and take it from draft to verified.
- [Run a Decision-Support Effort](run-a-decision-support-effort.md) — options→criteria→matrix→phased-recommendation, kept inside OKF; part of the optional [decision-support extension](../architecture/decision-support-extension.md).
- [Stand Up the Leadership-Chat Proof of Concept (Phase 1)](leadership-chat-poc.md) — prove the agentic-navigation loop keeps the integrity chain, per ADR-0003.
- [Stand Up the Voice-Chat Proof of Concept (Phase 1)](voice-chat-poc.md) — prove the integrity chain survives an audio channel (STT → loop → TTS), per ADR-0004.
- [Deploy the Self-Hosted Knowledge Assistant (Phase 1)](deploy-self-hosted.md) — one Compose environment (dataset + gateway + chat/voice), no-egress or hosted, per ADR-0005.
- [Interview the Owner and Confirm the Frame](interview-the-owner.md) — Stage 0 and the checkpoints: ask before assuming, play intent back, record answers and assumptions, per ADR-0008.
- [Ingest a Source](ingest-a-source.md) — one source updates every note it touches, then indexes and log, per ADR-0009.
- [File an Answer Back](file-an-answer-back.md) — turn a good answer into a draft note, never pre-verified, per ADR-0009.
- [Lint the Wiki](lint-the-wiki.md) — run `scripts/lint.py`, then read for contradictions and superseded claims, per ADR-0009.
- [Extract an Architecture Model](extract-an-architecture-model.md) — read the bundle into one canonical, row-sourced model that every architecture renderer uses, per ADR-0010.
- [Grill the Architecture Layers](grill-the-architecture-layers.md) — interview the owner on the layers the bundle covers thinly or not at all, per ADR-0010.
- [Derive a Data Model and Glossary](derive-a-data-model.md) — render the model's data layer as an ER diagram and glossary, and ask for what it cannot hold, per ADR-0010.
- [Export the Bundle as a Graph](export-the-bundle-graph.md) — notes, citations and links as JSON or PROV-O JSON-LD, plus dependents and unreviewed reports, per ADR-0010.
