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



MANIFEST = "own chat/\nown scripts/\nown okf/runbooks/new-runbook.md\nonly scripts/propagate.py\nonly scripts/upgrade.py\n"
NAV_V1 = "".join(f"line {i}\n" for i in range(1, 11))


class UpgradeMergeAndOwnedEdits(unittest.TestCase):
    """Three-way merge, repo-owned edits, the manifest, --all and the uncommitted preview."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = self._tmp.name
        self.tpl = os.path.join(self.base, "okf-wiki")
        new_repo(self.tpl, "template@example.org")
        os.makedirs(os.path.join(self.tpl, "scripts"))
        for f in ("propagate.py", "upgrade.py"):
            shutil.copy(os.path.join(HERE, f), os.path.join(self.tpl, "scripts", f))
        write(os.path.join(self.tpl, ".gitignore"), "__pycache__/\n")
        write(os.path.join(self.tpl, "template-manifest.txt"), MANIFEST)
        write(os.path.join(self.tpl, "chat", "navigator.py"), NAV_V1)
        write(os.path.join(self.tpl, "README.md"), "template readme\n")
        self.v1 = commit_all(self.tpl, "v1")
        self.repo = os.path.join(self.base, "iam")
        new_repo(self.repo, "iam@example.org")
        write(os.path.join(self.repo, "chat", "navigator.py"), NAV_V1)
        write(os.path.join(self.repo, ".okf-template"), self.v1 + "\n")
        write(os.path.join(self.repo, "okf", "runbooks", "index.md"), "# Runbooks\n\n- [Own](own.md) — mine.\n")
        write(os.path.join(self.repo, "okf", "log.md"), "---\ntitle: Log\n---\n\n# Log\n\n## [2026-01-01] build | start\n")
        commit_all(self.repo, "copied at v1")

    def tearDown(self):
        self._tmp.cleanup()

    def tpl_change(self, rel, text, msg="change"):
        write(os.path.join(self.tpl, rel), text)
        return commit_all(self.tpl, msg)

    def run_it(self, *args, env=None):
        r = subprocess.run([sys.executable, os.path.join(self.tpl, "scripts", "upgrade.py"), *args],
                           capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    def read(self, rel):
        with open(os.path.join(self.repo, rel)) as f:
            return f.read()

    def edit_repo(self, rel, text):
        write(os.path.join(self.repo, rel), text)
        commit_all(self.repo, "local edit")

    def test_a_local_edit_and_a_template_edit_to_different_lines_merge_cleanly(self):
        self.edit_repo("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 LOCAL\n"))
        self.tpl_change("chat/navigator.py", NAV_V1.replace("line 9\n", "line 9 TEMPLATE\n"))
        code, out = self.run_it(self.repo, "--apply")
        self.assertEqual(code, 0, out)
        merged = self.read("chat/navigator.py")
        self.assertIn("line 2 LOCAL", merged)
        self.assertIn("line 9 TEMPLATE", merged)
        self.assertNotIn("<<<<<<<", merged)
        self.assertTrue(self.read(".okf-template").startswith(sh(self.tpl, "git", "rev-parse", "HEAD").strip()))

    def test_a_conflict_is_left_alone_named_and_not_stamped(self):
        self.edit_repo("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 LOCAL\n"))
        self.tpl_change("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 TEMPLATE\n"))
        self.tpl_change("scripts/lint.py", "lint\n")
        code, out = self.run_it(self.repo, "--apply")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.read("chat/navigator.py"), NAV_V1.replace("line 2\n", "line 2 LOCAL\n"))
        self.assertEqual(self.read("scripts/lint.py"), "lint\n")  # the rest still travels
        self.assertIn("merge by hand: chat/navigator.py", out)
        self.assertTrue(self.read(".okf-template").startswith(self.v1))  # not stamped forward

    def test_markers_go_into_the_working_tree_but_not_into_the_commit(self):
        self.edit_repo("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 LOCAL\n"))
        self.tpl_change("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 TEMPLATE\n"))
        self.tpl_change("scripts/lint.py", "lint\n")
        self.run_it(self.repo, "--apply", "--markers")
        self.assertIn("<<<<<<<", self.read("chat/navigator.py"))
        self.assertNotIn("<<<<<<<", sh(self.repo, "git", "show", "HEAD:chat/navigator.py"))
        self.assertIn("chat/navigator.py", sh(self.repo, "git", "status", "--porcelain"))

    def test_strict_leaves_a_repo_with_a_conflict_untouched(self):
        self.edit_repo("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 LOCAL\n"))
        self.tpl_change("chat/navigator.py", NAV_V1.replace("line 2\n", "line 2 TEMPLATE\n"))
        self.tpl_change("scripts/lint.py", "lint\n")
        code, _ = self.run_it(self.repo, "--apply", "--strict")
        self.assertNotEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.repo, "scripts", "lint.py")))

    def test_a_new_note_is_listed_in_the_index_and_logged_in_one_commit(self):
        write(os.path.join(self.tpl, "okf", "runbooks", "index.md"), "# T\n\n- [New runbook](new-runbook.md) — does a thing.\n")
        self.tpl_change("okf/runbooks/new-runbook.md", "# new\n")
        before = sh(self.repo, "git", "rev-list", "--count", "HEAD").strip()
        code, out = self.run_it(self.repo, "--apply")
        self.assertEqual(code, 0, out)
        idx = self.read("okf/runbooks/index.md")
        self.assertIn("- [Own](own.md) — mine.", idx)  # the repo's own line stays
        self.assertIn("- [New runbook](new-runbook.md) — does a thing.", idx)
        log = self.read("okf/log.md")
        self.assertLess(log.index("Upgraded to okf-wiki"), log.index("build | start"))
        self.assertRegex(log, r"## \[\d{4}-\d{2}-\d{2}\] build \| Upgraded to okf-wiki")
        self.assertIn("okf/runbooks/new-runbook.md", log)
        after = sh(self.repo, "git", "rev-list", "--count", "HEAD").strip()
        self.assertEqual(int(after) - int(before), 1)  # files, index, log and stamp: one commit
        self.assertEqual(sh(self.repo, "git", "status", "--porcelain").strip(), "")

    def test_an_index_with_uncommitted_changes_is_not_touched_and_is_named(self):
        write(os.path.join(self.tpl, "okf", "runbooks", "index.md"), "# T\n\n- [New runbook](new-runbook.md) — does a thing.\n")
        self.tpl_change("okf/runbooks/new-runbook.md", "# new\n")
        write(os.path.join(self.repo, "okf", "runbooks", "index.md"), "# Runbooks\n\nmy unsaved work\n")
        code, out = self.run_it(self.repo, "--apply")
        self.assertEqual(self.read("okf/runbooks/index.md"), "# Runbooks\n\nmy unsaved work\n")
        self.assertIn("uncommitted changes", out)

    def test_a_file_the_manifest_does_not_own_is_never_carried(self):
        self.tpl_change("okf/runbooks/other.md", "# not listed\n")
        self.tpl_change("chat/navigator.py", NAV_V1 + "more\n")
        self.run_it(self.repo, "--apply")
        self.assertFalse(os.path.exists(os.path.join(self.repo, "okf", "runbooks", "other.md")))

    def test_a_malformed_manifest_line_is_an_error(self):
        write(os.path.join(self.tpl, "template-manifest.txt"), "own ../escape\n")
        commit_all(self.tpl, "bad manifest")
        code, out = self.run_it(self.repo)
        self.assertNotEqual(code, 0)
        self.assertIn("template-manifest.txt:1", out)

    def test_a_dry_run_previews_an_uncommitted_template_and_apply_refuses_it(self):
        write(os.path.join(self.tpl, "chat", "navigator.py"), NAV_V1 + "uncommitted\n")
        code, out = self.run_it(self.repo)
        self.assertIn("previewing the template's uncommitted changes", out)
        self.assertIn("chat/navigator.py", out)
        self.assertEqual(self.read("chat/navigator.py"), NAV_V1)
        code, out = self.run_it(self.repo, "--apply")
        self.assertEqual(code, 2)
        self.assertIn("commit them first", out)

    def test_all_reads_the_private_list(self):
        home = os.path.join(self.base, "home")
        write(os.path.join(home, ".config", "okf-wiki", "derived-repos"), f"# mine\n{self.repo}\n")
        self.tpl_change("chat/navigator.py", NAV_V1 + "v2\n")
        code, out = self.run_it("--all", "--apply", env=dict(os.environ, HOME=home))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read("chat/navigator.py"), NAV_V1 + "v2\n")

    def test_naming_no_repo_is_an_error(self):
        code, out = self.run_it()
        self.assertNotEqual(code, 0)
        self.assertIn("name one or more repos", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
