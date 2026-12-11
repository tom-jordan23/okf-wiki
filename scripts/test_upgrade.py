#!/usr/bin/env python3
"""Tests for upgrade.py, on scratch repos: a template with several commits and derived copies
that share no history with it.

    python3 scripts/test_upgrade.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from test_propagate import commit_all, new_repo, sh, write  # noqa: E402


class Upgrade(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = self._tmp.name
        self.tpl = os.path.join(base, "okf-wiki")
        new_repo(self.tpl, "template@example.org")
        os.makedirs(os.path.join(self.tpl, "scripts"))
        for f in ("propagate.py", "upgrade.py"):
            shutil.copy(os.path.join(HERE, f), os.path.join(self.tpl, "scripts", f))
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v1\n")
        write(os.path.join(self.tpl, "README.md"), "template readme\n")
        commit_all(self.tpl, "start")
        self.repos = {}
        for name in ("behind", "edited", "fresh"):
            d = os.path.join(base, name)
            new_repo(d, f"{name}@example.org")
            write(os.path.join(d, "chat", "navigator.py"), "v1\n")
            write(os.path.join(d, "README.md"), f"{name}'s readme\n")
            write(os.path.join(d, "CLAUDE.md"), "# own\n")
            write(os.path.join(d, "okf", "log.md"), "---\n---\n## 2026-07-05 — old heading\n")
            commit_all(d, "copied")
            self.repos[name] = d
        write(os.path.join(self.repos["edited"], "chat", "navigator.py"), "v1 + local fix\n")
        commit_all(self.repos["edited"], "local fix")
        # Two template commits after the copy: a repo must get both in one run.
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v2\n")
        commit_all(self.tpl, "navigator v2")
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v3\n")
        write(os.path.join(self.tpl, "scripts", "lint.py"), "lint\n")
        write(os.path.join(self.tpl, "README.md"), "template readme, changed\n")
        self.head = commit_all(self.tpl, "navigator v3, lint")

    def tearDown(self):
        self._tmp.cleanup()

    def run_it(self, names, *flags):
        r = subprocess.run([sys.executable, os.path.join(self.tpl, "scripts", "upgrade.py"),
                            *[self.repos[n] for n in names], *flags], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def read(self, name, rel):
        with open(os.path.join(self.repos[name], rel)) as f:
            return f.read()

    def test_a_dry_run_changes_nothing(self):
        code, out = self.run_it(["behind"])
        self.assertIn("would upgrade", out)
        self.assertEqual(self.read("behind", "chat/navigator.py"), "v1\n")
        self.assertFalse(os.path.exists(os.path.join(self.repos["behind"], ".okf-template")))

    def test_a_repo_several_commits_behind_gets_the_latest_in_one_run(self):
        code, out = self.run_it(["behind"], "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read("behind", "chat/navigator.py"), "v3\n")
        self.assertEqual(self.read("behind", "scripts/lint.py"), "lint\n")
        self.assertEqual(self.read("behind", "README.md"), "behind's readme\n")  # not owned: stays home
        self.assertTrue(self.read("behind", ".okf-template").startswith(self.head))

    def test_a_second_run_is_up_to_date_and_uses_the_stamp(self):
        self.run_it(["behind"], "--apply")
        code, out = self.run_it(["behind"], "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("up to date", out)
        self.assertEqual(sh(self.repos["behind"], "git", "status", "--porcelain").strip(), "")

    def test_a_locally_changed_file_is_refused_and_nothing_is_stamped(self):
        code, out = self.run_it(["edited"], "--apply")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.read("edited", "chat/navigator.py"), "v1 + local fix\n")
        self.assertFalse(os.path.exists(os.path.join(self.repos["edited"], ".okf-template")))

    def test_skip_local_carries_the_rest_names_the_file_and_does_not_stamp(self):
        code, out = self.run_it(["edited"], "--apply", "--skip-local")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.read("edited", "scripts/lint.py"), "lint\n")
        self.assertIn("chat/navigator.py", out)
        self.assertFalse(os.path.exists(os.path.join(self.repos["edited"], ".okf-template")))

    def test_the_checklist_names_what_the_repo_owns(self):
        _, out = self.run_it(["behind"], "--apply")
        self.assertIn("CLAUDE.md lacks the maintenance block", out)
        self.assertIn("old headings", out)

    def test_an_unknown_stamp_is_ignored_not_trusted(self):
        write(os.path.join(self.repos["fresh"], ".okf-template"), "deadbeefdeadbeef\n")
        commit_all(self.repos["fresh"], "bad stamp")
        code, out = self.run_it(["fresh"], "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read("fresh", "chat/navigator.py"), "v3\n")

    def test_a_file_added_commits_ago_is_new_not_dropped_but_a_deleted_one_stays_deleted(self):
        # lint.py was added in the template's last-but-nothing commit; add a later commit too.
        write(os.path.join(self.tpl, "chat", "extra.py"), "extra\n")
        commit_all(self.tpl, "later commit")
        d = self.repos["fresh"]
        write(os.path.join(d, "chat", "extra.py"), "extra\n")
        commit_all(d, "had it once")
        sh(d, "git", "rm", "-q", "chat/extra.py")
        commit_all(d, "dropped it on purpose")
        code, out = self.run_it(["fresh"], "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read("fresh", "scripts/lint.py"), "lint\n")  # new to the repo
        self.assertFalse(os.path.exists(os.path.join(d, "chat", "extra.py")))  # stays dropped

    def test_a_repo_outside_any_list_works_by_path(self):
        code, _ = self.run_it(["fresh"], "--apply")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
