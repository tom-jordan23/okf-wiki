#!/usr/bin/env python3
"""Tests for lint.py. Stdlib only:  python3 scripts/test_lint.py"""
from __future__ import annotations

import os
import tempfile
import unittest

import lint


def note(title, body="", extra=""):
    return f"---\ntype: concept\ntitle: \"{title}\"\n{extra}---\n{body}\n"


class Lint(unittest.TestCase):
    def bundle(self, files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for rel, text in files.items():
            path = os.path.join(tmp.name, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
        return lint.lint(tmp.name)

    def test_a_note_only_the_index_lists_is_an_orphan(self):
        r = self.bundle({
            "index.md": "[a](concepts/a.md) [b](concepts/b.md)",
            "concepts/index.md": "[a](a.md) [b](b.md)",
            "concepts/a.md": note("Alpha note", "see [b](b.md)"),
            "concepts/b.md": note("Beta note"),
        })
        self.assertEqual(r["orphans"], ["concepts/a.md"])  # b is linked from a; a only from indexes

    def test_a_frontmatter_citation_counts_as_inbound(self):
        r = self.bundle({
            "concepts/a.md": note("Alpha note", extra="sources:\n  - {id: s, resource: ../sources/s.md}\n"),
            "sources/s.md": "---\ntype: source\ntitle: \"Source one\"\n---\nx\n",
            "concepts/b.md": note("Beta note", "[a](a.md)"),
        })
        self.assertNotIn("sources/s.md", r["orphans"])

    def test_examples_and_templates_are_not_reported(self):
        r = self.bundle({"concepts/EXAMPLE-x.md": note("Example"), "templates/t.md": note("Tpl")})
        self.assertEqual(r["orphans"], [])

    def test_a_title_named_in_prose_but_not_linked_is_reported(self):
        r = self.bundle({
            "concepts/a.md": note("Alpha note", "This builds on the Frontmatter Schema idea."),
            "concepts/b.md": note("Frontmatter Schema", "[a](a.md)"),
        })
        self.assertEqual(r["unlinked"], [("concepts/a.md", "concepts/b.md", "Frontmatter Schema")])

    def test_a_linked_mention_is_not_reported(self):
        r = self.bundle({
            "concepts/a.md": note("Alpha note", "Uses the [Frontmatter Schema](b.md)."),
            "concepts/b.md": note("Frontmatter Schema", "[a](a.md)"),
        })
        self.assertEqual(r["unlinked"], [])

    def test_a_short_title_is_not_matched(self):
        r = self.bundle({
            "concepts/a.md": note("Alpha note", "Mentions Data a lot. Data data."),
            "concepts/b.md": note("Data", "[a](a.md)"),
        })
        self.assertEqual(r["unlinked"], [])

    def test_disputed_notes_are_listed(self):
        r = self.bundle({"concepts/a.md": note("Alpha note", extra="disputed: true\n")})
        self.assertEqual(r["disputes"], ["concepts/a.md"])

    def test_log_entries_need_the_prefix(self):
        r = self.bundle({"log.md": "---\ntitle: L\n---\n## [2026-12-11] ingest | A source\n## 2026-12-01 — old style\n"})
        self.assertEqual(len(r["log"]), 1)
        self.assertIn("old style", r["log"][0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
