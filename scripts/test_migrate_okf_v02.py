#!/usr/bin/env python3
"""Tests for migrate_okf_v02.py, on a scratch bundle holding every shape the six real
bundles had on 2026-09-25: owner- and agent-verified notes, agent scopes, a disputed
note, unverified drafts, comment lines inside a `sources` list, inline source lists,
an unquoted ": " in a title, and index files with frontmatter.

    python3 scripts/test_migrate_okf_v02.py

Two of these tests (comments inside `sources`, and the unquoted colon) failed on the first
version of the script, when it was run on copies of the real bundles. That is their control.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
MIGRATE = os.path.join(HERE, "migrate_okf_v02.py")
VALIDATE = os.path.join(HERE, "validate.py")

try:
    import yaml  # only to prove the output is real YAML; the scripts do not need it
except ImportError:
    yaml = None

INDEX = """---
# Reserved OKF file (index.md): directory listing — no `type`.
title: Knowledge Base Index
status: verified
review_by: 2027-06-15
---

# Knowledge Base Index

- [A](concepts/a.md)
"""

NOTES = {
    "index.md": INDEX,
    "concepts/index.md": INDEX.replace("Knowledge Base Index", "Concepts"),
    "log.md": "---\ntitle: Log\nstatus: verified\nreview_by: 2027-06-15\n---\n\n# Log\n\n## 2026-09-25 — x\n\n- y\n",
    "concepts/owner.md": """---
# --- OKF v0.1 ---
type: concept
title: Owner-verified
timestamp: 2026-06-15
# --- integrity extension (NOT part of OKF) ---
status: verified
confidence: high
created: 2026-06-15
last_verified: 2026-06-15
verified_by: tom.jordan23@gmail.com
review_by: 2026-12-15
sources:
  # the first group
  - ../sources/s1.md
  # the second group
  - ../sources/s2.md
---

# Owner-verified

Body text: unchanged, even with: colons.
""",
    "concepts/agent.md": """---
type: concept
title: Lessons learned: what works
status: verified
last_verified: 2026-07-20
verified_by: claude (fetched and read the page, 2026-07-20)
review_by: 2027-01-20
sources: [../sources/s1.md, ../sources/s2.md]
---
# Agent-verified
""",
    "concepts/disputed.md": """---
type: concept
title: Disputed
status: disputed
last_verified: 2026-07-01
verified_by: claude
review_by: 2027-01-01
sources:
  - ../sources/s1.md
---
# Disputed
""",
    "concepts/draft.md": """---
type: concept
title: Draft
status: draft              # promote to verified only after you have read the source
last_verified:
verified_by:
review_by: YYYY-MM-DD
sources: []
---
# Draft
""",
    "sources/s1.md": "---\ntype: source\ntitle: S1\nstatus: verified\nlast_verified: 2026-06-15\nverified_by: claude\nreview_by: 2026-12-15\nresource:   # OKF: a URL\n---\n# S1\n",
    "sources/s2.md": "---\ntype: source\ntitle: S2\nstatus: draft\nlast_verified:\nverified_by:\nreview_by: 2026-12-15\n---\n# S2\n",
}


def fm_body(text):
    end = text.find("\n---\n", 3)
    return text[4:end], text[end + 5:]


class Migrate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.b = os.path.join(self._tmp.name, "okf")
        for rel, text in NOTES.items():
            p = os.path.join(self.b, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(text)

    def tearDown(self):
        self._tmp.cleanup()

    def migrate(self, *flags):
        return subprocess.run([sys.executable, MIGRATE, self.b, *flags], capture_output=True, text=True)

    def read(self, rel):
        with open(os.path.join(self.b, rel)) as f:
            return f.read()

    def applied(self):
        r = self.migrate("--apply")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    # --- reporting

    def test_a_dry_run_changes_nothing(self):
        r = self.migrate()
        self.assertIn("would rewrite", r.stdout)
        for rel, text in NOTES.items():
            self.assertEqual(self.read(rel), text, rel)

    def test_a_second_run_finds_it_done(self):
        self.applied()
        self.assertIn("already declares OKF v0.2", self.migrate("--apply").stdout)

    # --- the mapping (ADR-0007)

    def test_an_owner_verified_note(self):
        self.applied()
        fm, _ = fm_body(self.read("concepts/owner.md"))
        self.assertIn("status: stable", fm)
        self.assertIn('verified:\n  - {by: "human:tom-jordan23", at: 2026-06-15T00:00:00Z}', fm)
        self.assertIn("stale_after: 2026-12-15T00:00:00Z", fm)
        for gone in ("verified_by", "last_verified", "review_by"):
            self.assertNotIn(gone + ":", fm)
        self.assertIn("# --- OKF v0.2 ---", fm)

    def test_comments_inside_a_sources_list_stay_and_every_entry_converts(self):
        self.applied()
        fm, _ = fm_body(self.read("concepts/owner.md"))
        self.assertIn("sources:\n  # the first group\n  - {id: s1, resource: ../sources/s1.md}\n"
                      "  # the second group\n  - {id: s2, resource: ../sources/s2.md}", fm)

    def test_an_agent_scope_and_an_inline_source_list(self):
        self.applied()
        fm, _ = fm_body(self.read("concepts/agent.md"))
        self.assertIn('  - {by: "claude/unrecorded", at: 2026-07-20T00:00:00Z, scope: "fetched and read the page, 2026-07-20"}', fm)
        self.assertIn("sources:\n  - {id: s1, resource: ../sources/s1.md}\n  - {id: s2, resource: ../sources/s2.md}", fm)

    def test_an_unquoted_colon_is_quoted_and_the_text_kept(self):
        self.applied()
        self.assertIn('title: "Lessons learned: what works"', self.read("concepts/agent.md"))

    def test_disputed_becomes_draft_and_says_so(self):
        self.applied()
        self.assertIn("status: draft\ndisputed: true", self.read("concepts/disputed.md"))

    def test_an_unverified_draft_keeps_its_comment_and_gets_no_verified(self):
        self.applied()
        fm, _ = fm_body(self.read("concepts/draft.md"))
        self.assertIn("status: draft              # promote to verified", fm)
        self.assertNotIn("verified:", fm)
        self.assertIn("sources: []", fm)

    def test_index_files_lose_their_frontmatter_and_the_root_declares_v02(self):
        self.applied()
        self.assertEqual(self.read("concepts/index.md"), fm_body(NOTES["concepts/index.md"])[1])
        self.assertEqual(self.read("index.md"), '---\nokf_version: "0.2"\n---\n' + fm_body(INDEX)[1])

    def test_every_body_is_byte_identical(self):
        self.applied()
        for rel, text in NOTES.items():
            if not rel.endswith("index.md"):
                self.assertEqual(fm_body(self.read(rel))[1], fm_body(text)[1], rel)

    @unittest.skipIf(yaml is None, "PyYAML not installed")
    def test_every_frontmatter_is_real_yaml(self):
        self.applied()
        for rel in NOTES:
            text = self.read(rel)
            if text.startswith("---\n"):
                yaml.safe_load(fm_body(text)[0])

    def test_the_result_passes_the_v02_validator(self):
        self.applied()
        r = subprocess.run([sys.executable, VALIDATE, self.b, "--today", "2026-09-25"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("declares OKF v0.2", r.stdout)

    def test_a_note_already_in_v02_form_is_left_alone(self):
        v02 = '---\ntype: concept\ntitle: Already\nstatus: stable\nstale_after: 2027-01-01T00:00:00Z\n---\n# Already\n'
        with open(os.path.join(self.b, "concepts/already.md"), "w") as f:
            f.write(v02)
        self.applied()
        self.assertEqual(self.read("concepts/already.md"), v02)

    # --- refusal: never guess

    def test_an_unknown_verifier_is_refused_and_nothing_changes(self):
        with open(os.path.join(self.b, "concepts/draft.md"), "w") as f:
            f.write(NOTES["concepts/draft.md"].replace("last_verified:\nverified_by:", "last_verified: 2026-07-01\nverified_by: someone-else"))
        before = {rel: self.read(rel) for rel in NOTES}
        r = self.migrate("--apply")
        self.assertEqual(r.returncode, 1)
        self.assertIn("verified_by 'someone-else' is neither the owner nor claude", r.stdout)
        self.assertEqual({rel: self.read(rel) for rel in NOTES}, before)

    def test_a_verifier_with_no_date_is_refused(self):
        with open(os.path.join(self.b, "concepts/draft.md"), "w") as f:
            f.write(NOTES["concepts/draft.md"].replace("verified_by:\n", "verified_by: claude\n"))
        r = self.migrate("--apply")
        self.assertEqual(r.returncode, 1)
        self.assertIn("last_verified is empty", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
