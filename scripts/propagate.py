#!/usr/bin/env python3
"""Carry one okf-wiki commit to the repos that were started from this template.

Derived repos are copies, not clones: they share no history with okf-wiki, so a
template fix cannot be cherry-picked. It travels by copying the files the commit
changed. This script does that, and refuses where copying would be wrong.

For each derived repo, for the files the commit changed under the paths the template
owns (TEMPLATE_PATHS):

- **up to date**: every file already matches the commit. Nothing to do.
- **refused**: a file differs from the template's version *before* the commit, so the
  repo changed it locally (or has uncommitted changes to it). Copying would overwrite
  that work. The repo is left untouched; merge by hand.
- **updated**: the files are copied, the repo's checks run (CHECKS, each only if the
  file exists there), and on success the change is committed with the repo's own
  identity. If a check fails, the copy is undone and nothing is committed.

Nothing is ever pushed. Without --apply it only reports.

The list of derived repos is private (it names other projects), so it lives outside
this public template: one path per line in ~/.config/okf-wiki/derived-repos (or
--repos FILE). Blank lines and # comments are ignored; ~ is expanded.

Usage:
    python3 scripts/propagate.py <commit> [--apply] [--repos FILE]

No third-party dependencies.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

# What the template owns and hands out. Everything else in a derived repo (its README,
# CLAUDE.md, its okf/ notes) is the effort's own and is never touched.
TEMPLATE_PATHS = ("chat/", "scripts/", "okf/templates/", "deploy/")

# The template's own tooling, never carried: in an effort it would treat that effort as
# the template.
TEMPLATE_ONLY = {"scripts/propagate.py", "scripts/test_propagate.py"}

# Run in the derived repo after copying, in order; a check is skipped if its script is
# not there. A non-zero exit undoes the copy.
CHECKS = (
    # A stricter validator must not land in a repo whose bundle it would reject.
    ("scripts/validate.py", ["python3", "scripts/validate.py"]),
    ("scripts/test_validate.py", ["python3", "scripts/test_validate.py"]),
    ("scripts/test_migrate_okf_v02.py", ["python3", "scripts/test_migrate_okf_v02.py"]),
    ("chat/test_navigator.py", ["python3", "chat/test_navigator.py"]),
    ("chat/run_poc.py", ["python3", "chat/run_poc.py", "--dry-run"]),
)

DEFAULT_REPOS = os.path.expanduser("~/.config/okf-wiki/derived-repos")
TEMPLATE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def git(repo: str, *args: str, check: bool = True, binary: bool = False):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, check=False)
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {repo}: {out.stderr.decode().strip()}")
    return out.stdout if binary else out.stdout.decode()


def blob(commit: str, path: str) -> bytes | None:
    """The file's bytes in the template at `commit`, or None if it does not exist there."""
    out = subprocess.run(["git", "-C", TEMPLATE, "show", f"{commit}:{path}"], capture_output=True)
    return out.stdout if out.returncode == 0 else None


def read(repo: str, path: str) -> bytes | None:
    p = os.path.join(repo, path)
    if not os.path.isfile(p) or os.path.islink(p):
        return None
    with open(p, "rb") as f:
        return f.read()


def changed_files(commit: str) -> list[str]:
    """Files the commit changed under TEMPLATE_PATHS, less TEMPLATE_ONLY (renames as delete + add)."""
    if len(git(TEMPLATE, "rev-list", "--parents", "-n", "1", commit).split()) != 2:
        raise SystemExit(f"{commit}: only an ordinary commit with one parent can be carried")
    out = git(TEMPLATE, "diff-tree", "--no-commit-id", "--no-renames", "-r", "--name-only", commit)
    return sorted(p for p in out.split("\n") if p and p.startswith(TEMPLATE_PATHS) and p not in TEMPLATE_ONLY)


def plan(repo: str, commit: str, files: list[str]) -> tuple[str, str]:
    """('up to date' | 'refused' | 'update', reason)."""
    if not os.path.isdir(os.path.join(repo, ".git")):
        return "refused", "not a git repository"
    dirty = git(repo, "status", "--porcelain", "--", *files).strip()
    if dirty:
        return "refused", f"uncommitted changes: {dirty.splitlines()[0].strip()}"
    if all(read(repo, f) == blob(commit, f) for f in files):
        return "up to date", ""
    for f in files:
        before, now = blob(f"{commit}^", f), read(repo, f)
        if now != before and now != blob(commit, f):
            return "refused", f"{f} was changed locally (it matches neither side of the commit)"
    return "update", ""


def apply(repo: str, commit: str, files: list[str], subject: str) -> str:
    """Copy, check, commit. Returns the new commit's short hash; undoes the copy on failure."""
    for f in files:
        data, p = blob(commit, f), os.path.join(repo, f)
        if data is None:
            if os.path.lexists(p):
                os.remove(p)
        else:
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            with open(p, "wb") as fh:
                fh.write(data)
    for script, cmd in CHECKS:
        if os.path.isfile(os.path.join(repo, script)):
            r = subprocess.run(cmd, cwd=repo, capture_output=True, timeout=300)
            if r.returncode != 0:
                undo(repo, commit, files)
                tail = (r.stdout + r.stderr).decode(errors="replace").strip().splitlines()[-3:]
                raise RuntimeError(f"check failed, copy undone: {' '.join(cmd)}: {' | '.join(tail)}")
    email = git(repo, "config", "user.email", check=False).strip() or git(repo, "log", "-1", "--format=%ae").strip()
    name = git(repo, "config", "user.name", check=False).strip() or git(repo, "log", "-1", "--format=%an").strip()
    env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email,
               GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)
    git(repo, "add", "-A", "--", *files)
    short = git(TEMPLATE, "rev-parse", "--short", commit).strip()
    msg = f"{subject} (from okf-wiki {short})\n\nCarried by okf-wiki scripts/propagate.py from {git(TEMPLATE, 'rev-parse', commit).strip()}.\n"
    r = subprocess.run(["git", "-C", repo, "commit", "-q", "-m", msg, "--", *files], env=env, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"commit failed: {r.stderr.decode().strip()}")
    return git(repo, "rev-parse", "--short", "HEAD").strip()


def undo(repo: str, commit: str, files: list[str]) -> None:
    """Put every file back as it was before the copy (the pre-commit template version,
    which plan() proved the repo had, or absent)."""
    for f in files:
        data, p = blob(f"{commit}^", f), os.path.join(repo, f)
        if data is None:
            if os.path.lexists(p):
                os.remove(p)
        else:
            with open(p, "wb") as fh:
                fh.write(data)
    git(repo, "reset", "-q", "--", *files, check=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("commit")
    ap.add_argument("--apply", action="store_true", help="copy, check and commit (default: report only)")
    ap.add_argument("--repos", default=DEFAULT_REPOS, help=f"file listing derived repos (default {DEFAULT_REPOS})")
    a = ap.parse_args()
    commit = git(TEMPLATE, "rev-parse", "--verify", f"{a.commit}^{{commit}}").strip()
    files = changed_files(commit)
    if not files:
        print(f"{commit[:7]} changes nothing under {', '.join(TEMPLATE_PATHS)}: nothing to carry")
        return 0
    if not os.path.isfile(a.repos):
        print(f"no repo list at {a.repos}: one derived repo path per line", file=sys.stderr)
        return 2
    with open(a.repos) as f:
        repos = [os.path.expanduser(l.strip()) for l in f if l.strip() and not l.strip().startswith("#")]
    subject = git(TEMPLATE, "log", "-1", "--format=%s", commit).strip()
    print(f"{commit[:7]} {subject}\n  files: {', '.join(files)}\n")
    failed = 0
    for repo in repos:
        name = os.path.basename(os.path.normpath(repo))
        state, why = plan(repo, commit, files)
        if state == "update" and a.apply:
            try:
                print(f"  {name}: updated, committed {apply(repo, commit, files, subject)}")
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed += 1
                print(f"  {name}: NOT updated: {e}")
        else:
            failed += state == "refused"
            label = "would update (dry run; --apply to commit)" if state == "update" else state
            print(f"  {name}: {label}{': ' + why if why else ''}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
