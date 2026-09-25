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


def bundle(tmp, *, root_index="---\nokf_version: \"0.2\"\n---\n# Index\n", notes=None):
    b = os.path.join(tmp, "okf")
    for d in ("concepts", "sources"):
        os.makedirs(os.path.join(b, d), exist_ok=True)
    files = {"index.md": root_index, "concepts/index.md": "# Concepts\n", "log.md": "# Log\n\n## 2026-09-25\n* x\n",
             "concepts/a.md": GOOD, "sources/s1.md": SOURCE, "sources/index.md": "# Sources\n"}
    files.update(notes or {})
    for rel, text in files.items():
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
