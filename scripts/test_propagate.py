#!/usr/bin/env python3
"""Tests for propagate.py, on scratch repos: a template and derived copies that share no
history with it, as the real ones do.

    python3 scripts/test_propagate.py

The refusal test is the guard's control: with plan()'s local-change check removed, it
fails (shown when the script was written, 2026-09-25).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))


def sh(cwd, *cmd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def new_repo(path, email):
    os.makedirs(path)
    sh(path, "git", "init", "-q", "-b", "main")
    sh(path, "git", "config", "user.email", email)
    sh(path, "git", "config", "user.name", "Test Owner")


def commit_all(path, msg):
    sh(path, "git", "add", "-A")
    sh(path, "git", "commit", "-q", "-m", msg)
    return sh(path, "git", "rev-parse", "HEAD").strip()


class Propagate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = self._tmp.name
        # The template: this propagate.py, a navigator at v1, a README the template does not hand out.
        self.tpl = os.path.join(base, "okf-wiki")
        new_repo(self.tpl, "template@example.org")
        os.makedirs(os.path.join(self.tpl, "scripts"))
        shutil.copy(os.path.join(HERE, "propagate.py"), os.path.join(self.tpl, "scripts", "propagate.py"))
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v1\n")
        write(os.path.join(self.tpl, "README.md"), "template readme\n")
        commit_all(self.tpl, "start")
        # Derived repos: copies of the files, fresh history, their own identity.
        self.repos = {}
        for name in ("clean", "edited", "dirty"):
            d = os.path.join(base, name)
            new_repo(d, f"{name}@example.org")
            write(os.path.join(d, "chat", "navigator.py"), "v1\n")
            write(os.path.join(d, "README.md"), f"{name}'s own readme\n")
            commit_all(d, "copied from the template")
            self.repos[name] = d
        write(os.path.join(self.repos["edited"], "chat", "navigator.py"), "v1 with a local fix\n")
        commit_all(self.repos["edited"], "local fix")
        write(os.path.join(self.repos["dirty"], "chat", "navigator.py"), "work in progress\n")
        # The commit to carry: navigator to v2, a new chat file, and a README change that must stay home.
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v2\n")
        write(os.path.join(self.tpl, "chat", "new.py"), "new\n")
        write(os.path.join(self.tpl, "README.md"), "template readme, changed\n")
        self.commit = commit_all(self.tpl, "navigator: v2")
        self.list = os.path.join(base, "derived-repos")

    def tearDown(self):
        self._tmp.cleanup()

    def run_it(self, names, *flags):
        with open(self.list, "w") as f:
            f.write("# derived repos\n\n" + "".join(self.repos[n] + "\n" for n in names))
        return subprocess.run([sys.executable, os.path.join(self.tpl, "scripts", "propagate.py"),
                               self.commit, "--repos", self.list, *flags],
                              capture_output=True, text=True, timeout=120)

    def head(self, name):
        return sh(self.repos[name], "git", "log", "-1", "--format=%s|%ae").strip()

    def text(self, name, path):
        with open(os.path.join(self.repos[name], path)) as f:
            return f.read()

    def test_a_dry_run_reports_and_changes_nothing(self):
        r = self.run_it(["clean"])
        self.assertIn("clean: would update", r.stdout)
        self.assertEqual(self.text("clean", "chat/navigator.py"), "v1\n")
        self.assertEqual(self.head("clean"), "copied from the template|clean@example.org")

    def test_apply_copies_and_commits_as_the_repo(self):
        r = self.run_it(["clean"], "--apply")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.text("clean", "chat/navigator.py"), "v2\n")
        self.assertEqual(self.text("clean", "chat/new.py"), "new\n")
        self.assertTrue(self.head("clean").startswith("navigator: v2 (from okf-wiki "), self.head("clean"))
        self.assertTrue(self.head("clean").endswith("|clean@example.org"))
        self.assertEqual(sh(self.repos["clean"], "git", "status", "--porcelain"), "")

    def test_a_file_outside_the_template_paths_stays_home(self):
        self.run_it(["clean"], "--apply")
        self.assertEqual(self.text("clean", "README.md"), "clean's own readme\n")

    def test_a_second_run_finds_it_up_to_date(self):
        self.run_it(["clean"], "--apply")
        r = self.run_it(["clean"], "--apply")
        self.assertIn("clean: up to date", r.stdout)
        self.assertEqual(r.returncode, 0)

    def test_a_local_change_is_refused_and_left_alone(self):
        r = self.run_it(["edited"], "--apply")
        self.assertIn("edited: refused: chat/navigator.py was changed locally", r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.text("edited", "chat/navigator.py"), "v1 with a local fix\n")
        self.assertEqual(self.head("edited"), "local fix|edited@example.org")

    def test_uncommitted_work_is_refused(self):
        r = self.run_it(["dirty"], "--apply")
        self.assertIn("dirty: refused: uncommitted changes", r.stdout)
        self.assertEqual(self.text("dirty", "chat/navigator.py"), "work in progress\n")

    def test_one_refusal_does_not_stop_the_others(self):
        r = self.run_it(["edited", "clean"], "--apply")
        self.assertIn("edited: refused", r.stdout)
        self.assertIn("clean: updated, committed", r.stdout)

    def test_a_failing_check_undoes_the_copy(self):
        d = self.repos["clean"]
        write(os.path.join(d, "chat", "test_navigator.py"), "import sys; sys.exit(1)\n")
        commit_all(d, "a check that fails")
        r = self.run_it(["clean"], "--apply")
        self.assertIn("clean: NOT updated: check failed, copy undone", r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.text("clean", "chat/navigator.py"), "v1\n")
        self.assertFalse(os.path.exists(os.path.join(d, "chat", "new.py")))
        self.assertEqual(sh(d, "git", "status", "--porcelain"), "")
        self.assertEqual(self.head("clean"), "a check that fails|clean@example.org")

    def test_a_repo_behind_on_an_earlier_template_version_is_updated(self):
        # v0 is an older template version of the navigator; a repo still on it is behind, not customized.
        d = self.repos["clean"]
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v0\n")
        old = commit_all(self.tpl, "navigator: v0 (history)")
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v1\n")
        commit_all(self.tpl, "navigator: back to v1")
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v2\n")
        self.commit = commit_all(self.tpl, "navigator: v2 again")
        write(os.path.join(d, "chat", "navigator.py"), "v0\n")
        commit_all(d, "on an old template version")
        r = self.run_it(["clean"], "--apply")
        self.assertIn("clean: updated, committed", r.stdout)
        self.assertEqual(self.text("clean", "chat/navigator.py"), "v2\n")
        self.assertTrue(old)

    def test_a_file_the_repo_removed_stays_removed(self):
        d = self.repos["clean"]
        os.remove(os.path.join(d, "chat", "navigator.py"))
        commit_all(d, "we do not use the navigator")
        r = self.run_it(["clean"], "--apply")
        self.assertIn("kept removed: chat/navigator.py", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(d, "chat", "navigator.py")))
        self.assertEqual(self.text("clean", "chat/new.py"), "new\n")

    def test_skip_local_carries_the_rest_and_names_the_local_file(self):
        r = self.run_it(["edited"], "--apply", "--skip-local")
        self.assertIn("edited: updated, committed", r.stdout)
        self.assertIn("merge by hand: chat/navigator.py", r.stdout)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.text("edited", "chat/navigator.py"), "v1 with a local fix\n")
        self.assertEqual(self.text("edited", "chat/new.py"), "new\n")
        body = sh(self.repos["edited"], "git", "log", "-1", "--format=%b")
        self.assertIn("Not carried, changed locally (merge by hand): chat/navigator.py", body)

    def test_a_repo_already_past_the_commit_is_up_to_date(self):
        self.run_it(["clean"], "--apply")
        write(os.path.join(self.tpl, "chat", "navigator.py"), "v3\n")
        newer = commit_all(self.tpl, "navigator: v3")
        self.commit, old = newer, self.commit
        self.run_it(["clean"], "--apply")
        self.commit = old  # re-run the older commit against a repo now at v3
        r = self.run_it(["clean"], "--apply")
        self.assertIn("clean: up to date", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_the_script_itself_is_not_carried(self):
        with open(os.path.join(self.tpl, "scripts", "propagate.py"), "a") as f:
            f.write("# changed\n")
        self.commit = commit_all(self.tpl, "tooling only")
        r = self.run_it(["clean"], "--apply")
        self.assertIn("changes nothing under", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.repos["clean"], "scripts", "propagate.py")))

    def test_a_missing_repo_list_is_an_error(self):
        r = subprocess.run([sys.executable, os.path.join(self.tpl, "scripts", "propagate.py"), self.commit,
                            "--repos", os.path.join(self._tmp.name, "nope")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no repo list", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
