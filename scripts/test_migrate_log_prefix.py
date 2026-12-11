#!/usr/bin/env python3
"""Tests for migrate_log_prefix.py. Stdlib only:  python3 scripts/test_migrate_log_prefix.py"""
import unittest

import migrate_log_prefix as m


class Migrate(unittest.TestCase):
    def test_old_headings_gain_the_prefix(self):
        new, changes = m.rewrite("## 2026-07-05 — Proposed a chat interface\nbody\n")
        self.assertEqual(new, "## [2026-07-05] build | Proposed a chat interface\nbody\n")
        self.assertEqual(len(changes), 1)

    def test_the_op_is_guessed_from_the_title(self):
        self.assertEqual(m.guess_op("ADR-0003: leave the door open"), "decision")
        self.assertEqual(m.guess_op("Verified LiteLLM as a source"), "verify")
        self.assertEqual(m.guess_op("Migrated this bundle to OKF v0.2"), "migrate")
        self.assertEqual(m.guess_op("Template scaffolded"), "build")
        self.assertEqual(m.guess_op("Firewall material intaken"), "ingest")
        self.assertEqual(m.guess_op("Misalignment register opened"), "build")  # "align" is not "migrate"

    def test_an_already_prefixed_heading_and_other_text_are_left_alone(self):
        text = "## [2026-12-11] lint | pass\n## Not a dated heading\nA line — with a dash\n"
        new, changes = m.rewrite(text)
        self.assertEqual(new, text)
        self.assertEqual(changes, [])

    def test_hyphen_and_en_dash_separators_work(self):
        self.assertEqual(len(m.rewrite("## 2026-01-02 - a\n## 2026-01-03 – b\n")[1]), 2)

    def test_a_second_run_changes_nothing(self):
        once, _ = m.rewrite("## 2026-07-05 — x\n")
        self.assertEqual(m.rewrite(once)[1], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
