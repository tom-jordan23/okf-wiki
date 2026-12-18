---
# --- OKF v0.2 ---
type: source
title: "A Guide to the ArchiMate Model Exchange File Format"
description: The Open Group's guide and XSD for exchanging ArchiMate models between tools as XML; the target for generated ArchiMate artifacts.
tags: [source, archimate, standard, architecture]
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-17T00:00:00Z}
resource: https://pubs.opengroup.org/architecture/archimate31-exchange-file-format-guide
# --- OKF v0.2 trust and lifecycle (§5), plus our extension keys ---
status: draft
confidence: low
created: 2026-12-17
stale_after: 2027-06-17T00:00:00Z
# --- source evidence fields ---
source_type: standard
read_depth: summary-tool   # known only from a web-search summary; the page itself was not opened. No `verified` entry until someone reads it.
author: The Open Group
publisher: The Open Group
url: https://pubs.opengroup.org/architecture/archimate31-exchange-file-format-guide
accessed: 2026-12-17
credibility: high
---

# A Guide to the ArchiMate Model Exchange File Format

> The Open Group, "A Guide to the ArchiMate Model Exchange File Format" (ArchiMate 3.1/3.2),
> with the XSD schemas at <https://www.opengroup.org/xsd/archimate/>. Known from a search
> summary, accessed 2026-12-17; **not read in full**.

## What it supports

The design of the planned ArchiMate renderer: generate the Open Exchange XML from a
canonical architecture model, one way only.

## Summary (from the search summary, to be confirmed by reading)

- A standard XML file format for exchanging ArchiMate models between tools. It covers
  concepts of all ArchiMate types, relationships, and object properties.
- It is a transfer mechanism, **not a storage format**: tools usually re-save an imported
  model in their own format.
- Lossless round-tripping between tools is not possible, so treat generation as one-way.
- XSD schemas and example models are published, so output can be validated.
- Archi's exchange module is open source and is the practical reference for the XML Archi
  reads and writes. Archi's own CSV import and jArchi scripting were **not** covered by the
  search; check the Archi documentation before relying on them.

## Assessment

Primary, authoritative standard body. Credibility is high, but this note's confidence is
low because only a summary was seen. Read the guide and validate a generated file against
the XSD before any `verified` entry.
