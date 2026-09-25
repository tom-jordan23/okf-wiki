---
# --- OKF v0.2 ---
type: source
title: "Open Knowledge Format (OKF) v0.2"
description: The current OKF spec; supersedes v0.1 and adds provenance, trust and lifecycle frontmatter families.
tags: [source, okf, standard]
timestamp: 2026-09-25
resource: https://github.com/GoogleCloudPlatform/open-knowledge-format/blob/ad30107c31c06aec8a7d5636e0d1058118604e6f/SPEC.md
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
confidence: high
created: 2026-09-25
verified:
  - {by: "claude/claude-opus-5-5", at: 2026-09-25T00:00:00Z, scope: "read SPEC.md at ad30107 directly; §4, §5, §6, §7, §11, §12, §13"}
stale_after: 2027-03-25T00:00:00Z
# --- source evidence fields ---
source_type: standard
author: "Google Cloud (GoogleCloudPlatform/open-knowledge-format)"
publisher: Google Cloud
url: https://github.com/GoogleCloudPlatform/open-knowledge-format/blob/ad30107c31c06aec8a7d5636e0d1058118604e6f/SPEC.md
published: 2026-08-21
accessed: 2026-09-25
credibility: high
---

# Open Knowledge Format (OKF) v0.2

**What it is.** The current OKF specification, in `SPEC.md` of
`GoogleCloudPlatform/open-knowledge-format` (Apache-2.0). The repo was created 2026-08-11 and
has no tags or releases, so this note pins the commit read: `ad30107` (main, last push
2026-08-21). The copy under `knowledge-catalog/okf/` that [v0.1](okf-v0-1-spec.md) cited is now
marked a frozen snapshot. The raw text is staged, git-ignored, at
`artifacts/okf-v0-2-SPEC-ad30107.md`.

## What it says that matters here

- **Conformance is unchanged from v0.1** (§11): parseable frontmatter on every non-reserved
  `.md`, a non-empty `type`, and reserved `index.md`/`log.md`. Consumers MUST NOT reject a
  bundle for unknown keys, unknown types, missing optional fields or broken links.
- **v0.2 is a minor version with two breaking renames** (§13.1):
  - `timestamp` is superseded by `generated: {by, at}`; consumers MAY fall back to `timestamp`.
  - The body `# Citations` list is superseded by frontmatter `sources`.
- **Provenance, `sources`** (§5.1): a list of mappings, each with a REQUIRED `resource` (a URL,
  a bundle path, or a scope descriptor), an optional `id` used as a footnote label for
  per-claim attribution, `title`, and the credibility signals `author`, `usage_count` and
  `last_modified`. **OKF deliberately stores no credibility score**: credibility is inferred
  from the signals.
- **Trust** (§5.2–5.3): `generated: {by, at}` records who wrote the content. `verified` is a
  list of `{by, at}` confirmation events; a bare mapping counts as one. The trust tier is
  derived: no `verified` means **unverified**, non-human verifiers only means
  **machine-confirmed**, and any `human:<id>` verifier means **human-reviewed**. Tiers are
  advisory, not access control.
- **Lifecycle** (§5.4–5.5): `status: draft | stable | deprecated`, absent meaning `stable`.
  `stale_after` is an absolute ISO 8601 instant; a concept is stale when now ≥ it.
- **Actors** (§7): `<producer>/<version>` for agents and tools, `human:<id>` for people,
  `process:<id>` for automation. Trust classification keys off `human:`.
- **Timestamps** are ISO 8601 datetimes with an explicit UTC offset (§5).
- **Links** (§6.1): bundle-absolute (`/x.md`, recommended) and **relative** links are both
  supported now, so this template's relative-link choice is spec-supported, not a divergence.
- **Versioning** (§12): a bundle MAY declare `okf_version: "0.2"` in the bundle-root `index.md`
  frontmatter.
- Also new, and not needed here: the `Attested Computation` type (§10).

## Sources

- `SPEC.md` at commit `ad30107c31c06aec8a7d5636e0d1058118604e6f`, read 2026-09-25.
