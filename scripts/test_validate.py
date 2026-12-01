#!/usr/bin/env python3
"""Tests for validate.py: the declared version picks the rules, and each v0.2 check
fires on the shape it names. Every check is paired with a case it must NOT fire on,
so a check that always fires, or never, fails here.

    python3 scripts/test_validate.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

VALIDATE = os.path.join(os.path.dirname(os.path.realpath(__file__)), "validate.py")

GOOD = """---
type: concept
title: A note
status: stable
confidence: high
verified:
  - {by: "human:tom-jordan23", at: 2026-06-15T00:00:00Z}
  - {by: claude/unrecorded, at: 2026-06-16T00:00:00Z, scope: "read the page, 2026-06-16"}
stale_after: 2099-01-01T00:00:00Z
sources:
  - {id: s1, resource: ../sources/s1.md}
---
# A note
"""

SOURCE = """---
type: source
title: S1
status: stable
---
# S1
"""

FRAME = """---
type: frame
id: FRAME-1
title: A frame
status: draft
stale_after: 2099-01-01T00:00:00Z
intent_confirmed:
  - {by: "human:tom-jordan23", at: 2026-09-20T00:00:00Z, scope: "read back the one-paragraph understanding"}
sources: []
---
# A frame

## The decision
x
## Who decides
x
## Scope
x
## What a good answer looks like
x
## Constraints
x
## Leanings
x
## Question ledger

| # | Question | Blocking | State | Answer or assumption | Source |
|---|---|---|---|---|---|
| Q-1 | Who decides? | yes | answered | The CIO | [interview](../sources/s1.md) |
| Q-2 | Is X in scope? | no | open | - | - |
"""

OPTION = """---
type: option
id: OPT-1
title: An option
status: draft
stale_after: 2099-01-01T00:00:00Z
---
# An option
"""


def bundle(tmp, *, root_index="---\nokf_version: \"0.2\"\n---\n# Index\n", notes=None):
    b = os.path.join(tmp, "okf")
    for d in ("concepts", "sources"):
        os.makedirs(os.path.join(b, d), exist_ok=True)
    files = {"index.md": root_index, "concepts/index.md": "# Concepts\n", "log.md": "# Log\n\n## 2026-09-25\n* x\n",
             "concepts/a.md": GOOD, "sources/s1.md": SOURCE, "sources/index.md": "# Sources\n"}
    files.update(notes or {})
    for rel, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(b, rel)), exist_ok=True)
        with open(os.path.join(b, rel), "w") as f:
            f.write(text)
    return b


def run(b):
    r = subprocess.run([sys.executable, VALIDATE, b, "--today", "2026-09-25"], capture_output=True, text=True)
    return r.returncode, r.stdout


class Validate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def v02(self, **notes):
        return run(bundle(self._tmp.name, notes=notes))

    # --- the declaration picks the rules

    def test_a_clean_v02_bundle_passes_with_no_warnings(self):
        rc, out = self.v02()
        self.assertEqual(rc, 0, out)
        self.assertIn("declares OKF v0.2", out)
        self.assertIn("none", out.split("warnings, non-fatal):")[1])

    def test_the_same_bundle_without_the_declaration_is_checked_as_v01(self):
        # v0.1 wants frontmatter on every file, so the bare index files are errors there.
        rc, out = run(bundle(self._tmp.name, root_index="# Index\n"))
        self.assertIn("declares OKF v0.1", out)
        self.assertEqual(rc, 1, out)

    def test_an_unknown_declared_version_is_an_error(self):
        rc, out = run(bundle(self._tmp.name, root_index='---\nokf_version: "9.9"\n---\n# I\n'))
        self.assertEqual(rc, 1)
        self.assertIn("'9.9' is not one this validator knows", out)

    # --- §8: index files

    def test_a_subdirectory_index_with_frontmatter_is_an_error(self):
        rc, out = self.v02(**{"concepts/index.md": "---\ntitle: Concepts\n---\n# Concepts\n"})
        self.assertEqual(rc, 1)
        self.assertIn("concepts/index.md: an index.md carries no frontmatter in v0.2", out)

    def test_the_root_index_may_carry_only_okf_version(self):
        rc, out = run(bundle(self._tmp.name, root_index='---\nokf_version: "0.2"\ntitle: Index\n---\n# I\n'))
        self.assertEqual(rc, 1)
        self.assertIn(": title", out)

    def test_an_unquoted_colon_in_a_value_is_an_error_and_a_quoted_one_is_not(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("title: A note", "title: Lessons: what works")})
        self.assertEqual(rc, 1)
        self.assertIn("`title` holds an unquoted ': '", out)
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("title: A note", 'title: "Lessons: what works"')})
        self.assertEqual(rc, 0, out)
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("title: A note", "title: A note\nresource:   # OKF: a URL")})
        self.assertEqual(rc, 0, out)

    # --- §5 families (warnings, so the exit code stays 0)

    def test_a_v01_status_is_flagged(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("status: stable", "status: verified")})
        self.assertEqual(rc, 0)
        self.assertIn("`status: verified` is not a v0.2 lifecycle state", out)

    def test_a_verifier_that_is_not_an_actor_is_flagged(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace('"human:tom-jordan23"', "tom.jordan23@gmail.com")})
        self.assertIn("is not an actor", out)

    def test_a_date_that_is_not_an_instant_is_flagged(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("at: 2026-06-15T00:00:00Z", "at: 2026-06-15")})
        self.assertIn("'2026-06-15' is not an ISO 8601 instant", out)

    def test_a_passed_stale_after_is_flagged_and_a_future_one_is_not(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("2099-01-01", "2026-09-01")})
        self.assertIn("stale since 2026-09-01T00:00:00Z", out)
        self.assertNotIn("stale since", self.v02()[1])

    def test_a_path_string_source_is_flagged(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("  - {id: s1, resource: ../sources/s1.md}", "  - ../sources/s1.md")})
        self.assertIn("a `sources` entry needs a `resource`", out)

    def test_a_block_mapping_source_is_read(self):
        block = "  - id: s1\n    resource: ../sources/s1.md"
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("  - {id: s1, resource: ../sources/s1.md}", block)})
        self.assertNotIn("needs a `resource`", out)

    def test_a_bare_verified_mapping_counts_as_one_entry(self):
        bare = GOOD.replace('verified:\n  - {by: "human:tom-jordan23", at: 2026-06-15T00:00:00Z}\n  - {by: claude/unrecorded, at: 2026-06-16T00:00:00Z, scope: "read the page, 2026-06-16"}',
                            'verified: {by: "human:tom-jordan23", at: 2026-06-15T00:00:00Z}')
        self.assertIn("verified: {by:", bare)
        self.assertIn("none", self.v02(**{"concepts/a.md": bare})[1].split("warnings, non-fatal):")[1])

    def test_verified_without_sources_is_flagged(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace("sources:\n  - {id: s1, resource: ../sources/s1.md}\n", "sources: []\n")})
        self.assertIn("verified but `sources` is empty", out)

    def test_a_scope_with_commas_inside_quotes_is_one_field(self):
        rc, out = self.v02(**{"concepts/a.md": GOOD.replace('scope: "read the page, 2026-06-16"', 'scope: "a, b, c: d"')})
        self.assertIn("none", out.split("warnings, non-fatal):")[1])

    # --- noise that is not a finding

    def test_a_verified_source_note_with_no_sources_is_not_flagged_but_a_concept_is(self):
        src = SOURCE.replace("status: stable", 'status: stable\nverified:\n  - {by: claude/x, at: 2026-06-15T00:00:00Z}')
        self.assertNotIn("verified but `sources` is empty", self.v02(**{"sources/s1.md": src})[1])
        self.assertIn("verified but `sources` is empty", self.v02(**{"concepts/a.md": GOOD.replace(
            "sources:\n  - {id: s1, resource: ../sources/s1.md}\n", "sources: []\n")})[1])

    def test_template_placeholder_links_are_not_flagged_but_note_links_are(self):
        tpl = GOOD.replace("# A note", "# A note\n[x](../sources/the-source.md)")
        self.assertNotIn("unresolved link", self.v02(**{"templates/t.md": tpl})[1])
        self.assertIn("unresolved link", self.v02(**{"concepts/a.md": tpl})[1])

    # --- read_depth

    def test_read_depth_must_be_a_known_value_when_present(self):
        bad = SOURCE.replace("status: stable", "status: stable\nread_depth: skimmed")
        ok = SOURCE.replace("status: stable", "status: stable\nread_depth: full-text")
        self.assertIn("`read_depth: skimmed` not in", self.v02(**{"sources/s1.md": bad})[1])
        self.assertNotIn("read_depth", self.v02(**{"sources/s1.md": ok})[1])

    # --- the interview gate (ADR-0008)

    def test_a_confirmed_frame_with_an_open_non_blocking_question_is_clean(self):
        rc, out = self.v02(**{"frames/f.md": FRAME})
        self.assertEqual(rc, 0, out)
        self.assertIn("none", out.split("warnings, non-fatal):")[1])

    def test_an_agent_cannot_confirm_intent(self):
        rc, out = self.v02(**{"frames/f.md": FRAME.replace('"human:tom-jordan23"', "claude/claude-opus-5-5")})
        self.assertIn("only a person confirms intent", out)

    def test_a_blocking_question_still_open_after_confirmation_is_flagged(self):
        rc, out = self.v02(**{"frames/f.md": FRAME.replace("| Q-2 | Is X in scope? | no |", "| Q-2 | Is X in scope? | yes |")})
        self.assertIn("blocking question Q-2 is still open", out)

    def test_an_answered_question_needs_a_source_and_an_assumed_one_needs_its_assumption(self):
        rc, out = self.v02(**{"frames/f.md": FRAME.replace("| [interview](../sources/s1.md) |", "| - |")})
        self.assertIn("Q-1 is answered but names no source", out)
        rc, out = self.v02(**{"frames/f.md": FRAME.replace("| no | open | - | - |", "| no | assumed | - | - |")})
        self.assertIn("Q-2 is assumed but states no assumption", out)

    def test_a_ledger_state_outside_the_enum_is_flagged(self):
        self.assertIn("`maybe` is not a state", self.v02(**{"frames/f.md": FRAME.replace("| open |", "| maybe |")})[1])

    def test_a_frame_missing_a_section_is_flagged(self):
        self.assertIn("missing its `## Leanings` section",
                      self.v02(**{"frames/f.md": FRAME.replace("## Leanings\nx\n", "")})[1])

    def test_decision_support_notes_without_a_confirmed_frame_are_flagged_once(self):
        rc, out = self.v02(**{"options/o.md": OPTION, "options/p.md": OPTION})
        self.assertEqual(out.count("no `frame` note with a human `intent_confirmed`"), 1)
        self.assertIn("2 decision-support note(s)", out)

    def test_a_confirmed_frame_satisfies_the_gate_and_an_unconfirmed_one_does_not(self):
        rc, out = self.v02(**{"options/o.md": OPTION, "frames/f.md": FRAME})
        self.assertNotIn("no `frame` note", out)
        unconfirmed = FRAME.replace("intent_confirmed:", "x_not_confirmed:")
        self.assertIn("no `frame` note", self.v02(**{"options/o.md": OPTION, "frames/f.md": unconfirmed})[1])

    def test_worked_examples_neither_need_nor_supply_a_frame(self):
        self.assertNotIn("no `frame` note", self.v02(**{"options/EXAMPLE-o.md": OPTION})[1])
        self.assertIn("no `frame` note", self.v02(**{"options/o.md": OPTION, "frames/EXAMPLE-f.md": FRAME})[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
