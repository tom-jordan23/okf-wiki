---
# --- OKF v0.2 ---
type: concept
title: "OKF-Compatible Frontmatter Schema"
description: The OKF v0.2 fields, which carry our integrity rules, plus our few extension keys, and why each exists.
tags: [meta, schema, okf]
timestamp: 2026-09-25
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: stable
confidence: high
created: 2026-06-15
verified:
  - {by: "claude/claude-opus-5-5", at: 2026-09-25T00:00:00Z, scope: "the Claims against SPEC.md at ad30107 (§4.1, §5, §8, §11)"}
stale_after: 2027-03-25T00:00:00Z
sources:
  - {id: okf-v0-2-spec, resource: ../sources/okf-v0-2-spec.md}
  - {id: okf-v0-1-spec, resource: ../sources/okf-v0-1-spec.md}
---

# OKF-Compatible Frontmatter Schema

> Every note opens with a YAML frontmatter block: OKF v0.2's fields, which now carry our
> integrity rules, plus a few extension keys of ours.

## Summary

The schema has two layers:

- **OKF v0.2** — `type` (the only required field), the optional `title`, `description`,
  `resource`, `tags`, and the provenance, trust and lifecycle families: `sources`,
  `generated`, `verified`, `status`, `stale_after`. These come from the
  [OKF v0.2 spec](../sources/okf-v0-2-spec.md). Under v0.1 this template carried the same
  ideas as its own extension keys; [ADR-0007](../decisions/0007-adopt-okf-v0-2.md) maps them.
- **Extension keys (ours, not OKF)** — `confidence`, `created`, `disputed`, the `scope` in a
  `verified` entry, and the source-evidence fields. OKF permits extension keys, so the
  bundle stays conformant.

The full field-by-field table lives in [the field reference](../templates/frontmatter.md).

## Claims

- **OKF v0.2, like v0.1, requires exactly one frontmatter field, `type`; consumers must not
  reject unknown keys.** That is what keeps our extension keys legal.
  [OKF v0.2 spec](../sources/okf-v0-2-spec.md) (§4.1, §11)
- **Reserved files `index.md` and `log.md` are not concept documents and carry no `type`;
  an `index.md` carries no frontmatter at all**, except `okf_version` at the bundle root.
  [OKF v0.2 spec](../sources/okf-v0-2-spec.md) (§8, §12)
- **Trust is derived from `verified`:** no entry is *unverified*, only agent or process
  entries are *machine-confirmed*, any `human:` entry is *human-reviewed*.
  [OKF v0.2 spec](../sources/okf-v0-2-spec.md) (§5.3)
- A `verified` entry is only valid once the listed `sources` have been checked against
  the note's claims, and its `by` must name who checked. *(A convention of this template,
  defined in `CLAUDE.md` — self-sourced.)*

## Notes

See [knowledge base layout](../architecture/knowledge-base-layout.md) for where each
note type lives, and [add and verify a note](../runbooks/add-and-verify-a-note.md) for
the procedure that moves a note from `draft` to `verified`.

## Sources

- [OKF v0.1 specification](../sources/okf-v0-1-spec.md) — the required/optional fields,
  extension keys, and reserved-file rules.
