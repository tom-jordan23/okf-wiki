#!/usr/bin/env python3
"""Bring one or more repos started from this template up to the template's current files.

propagate.py carries ONE commit to the repos listed in a private file. This carries
EVERYTHING a repo is missing, in one pass, to the repos you name or (--all) the private list.

What it does for each repo, and what you no longer do by hand:

- Takes the files the template owns (template-manifest.txt) that changed since the repo's stamp
  and applies propagate's rules: a file equal to an earlier template version is updated, one
  already at or past it is left, and one the repo deleted on purpose stays deleted.
- A file the repo CHANGED ITSELF is merged three ways (git merge-file): base is the template at
  the repo's stamp, theirs is the template now, ours is the repo's file. A clean merge is
  applied. A conflict is not: the file is left alone and named for a hand merge (--markers
  writes the conflict markers into the working tree, uncommitted, so your editor can show them).
  A repo with no stamp has no base, so its locally changed files are named for a hand merge.
- Edits the repo's own files that follow mechanically: a line in the folder index.md for each
  note the repo did not have (copied from the template's own index), and one log entry.
  Skipped, and named, if that file has uncommitted changes.
- Runs the repo's checks, commits everything in ONE commit, and writes the stamp
  `.okf-template` (the template commit the repo is brought to) in that commit. The stamp is
  written only when nothing was left for a hand merge. A failing check undoes the copy.

Still by hand, listed at the end: the CLAUDE.md maintenance block, old-style log headings.
Nothing is ever pushed.

A dry run (the default) previews even an uncommitted template, so you can look before you commit
it. --apply needs the template committed.

Usage:
    python3 scripts/upgrade.py REPO [REPO ...] [--apply] [--markers] [--strict]
    python3 scripts/upgrade.py --all [--apply]        # the repos in ~/.config/okf-wiki/derived-repos

--skip-local is accepted and does nothing: carrying the rest is now the default. --strict
restores all-or-nothing: a repo with any file to merge by hand is left untouched.
For a repo on another machine, clone or copy this template there and run it from that copy.
No third-party dependencies.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import propagate as P  # noqa: E402

STAMP = ".okf-template"
STAMP_COMMENT = "# okf-wiki commit this repo was last upgraded to (scripts/upgrade.py)"


def owned_changes(since: str | None, head: str) -> list[str]:
    """Template files, at `head` or deleted since `since`, that the template hands out."""
    rng = [f"{since}..{head}"] if since else [head]
    out = P.git(P.TEMPLATE, "log", "--no-renames", "--name-only", "--format=", *rng, "--", *P.TEMPLATE_PATHS)
    return sorted({p for p in out.split("\n") if p and p.startswith(P.TEMPLATE_PATHS) and p not in P.TEMPLATE_ONLY})


def read_stamp(repo: str) -> str | None:
    data = P.read(repo, STAMP)
    if not data:
        return None
    first = data.decode(errors="replace").strip().split()[0] if data.strip() else ""
    # A stamp the template does not know (another template, a typo) is ignored, not trusted.
    ok = re.fullmatch(r"[0-9a-f]{7,40}", first) and subprocess.run(
        ["git", "-C", P.TEMPLATE, "cat-file", "-e", f"{first}^{{commit}}"], capture_output=True).returncode == 0
    return first if ok else None


def preview_commit() -> str:
    """A commit object holding the template's working tree (uncommitted and new files included),
    parented on HEAD and referenced by nothing. For dry runs only."""
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(d, "index"), GIT_AUTHOR_NAME="preview",
                   GIT_AUTHOR_EMAIL="preview@localhost", GIT_COMMITTER_NAME="preview", GIT_COMMITTER_EMAIL="preview@localhost")

        def run(*a):
            r = subprocess.run(["git", "-C", P.TEMPLATE, *a], env=env, capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()}")
            return r.stdout.strip()

        run("read-tree", "HEAD")
        run("add", "-A")
        return run("commit-tree", run("write-tree"), "-p", "HEAD", "-m", "preview of uncommitted template")


def classify(repo: str, files: list[str], head: str):
    """Split the files the repo lacks into (new, dropped).

    propagate.plan() reads "absent here, present in the template's previous commit" as "the
    repo dropped it on purpose". That is right for one commit and wrong for an upgrade, where a
    file added three commits ago is simply new to the repo. Here a file is *dropped* only if it
    was once in the repo's history and is gone now; one it never had is *new*.
    """
    new, dropped = [], []
    for f in files:
        if P.read(repo, f) is not None or P.blob(head, f) is None:
            continue
        seen = P.git(repo, "log", "--all", "--format=%h", "-n", "1", "--", f, check=False).strip()
        (dropped if seen else new).append(f)
    return new, dropped


def try_merge(repo: str, f: str, base_commit: str | None, head: str):
    """Three-way merge of a locally changed file: (merged bytes, number of conflicts), or None
    when it cannot be tried (no stamp, a side missing, a binary file)."""
    if not base_commit:
        return None
    base, ours, theirs = P.blob(base_commit, f), P.read(repo, f), P.blob(head, f)
    if base is None or ours is None or theirs is None:
        return None
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, data in (("ours", ours), ("base", base), ("theirs", theirs)):
            paths.append(os.path.join(d, name))
            with open(paths[-1], "wb") as fh:
                fh.write(data)
        r = subprocess.run(["git", "merge-file", "-p", "-L", "this repo", "-L", "template at last upgrade",
                            "-L", "template now", *paths], capture_output=True)
    if r.returncode < 0 or r.returncode > 127:
        return None
    return r.stdout, r.returncode


def _dirty(repo: str, path: str) -> bool:
    return bool(P.git(repo, "status", "--porcelain", "--", path, check=False).strip())


def index_edits(repo: str, new: list[str], head: str):
    """({index path: new bytes}, [notes]) listing each new note in its folder's index.md, using the
    template's own index line for it. A repo's index.md is its own, so nothing is touched if it
    has uncommitted changes or has no line to copy."""
    wanted: dict = {}
    notes = []
    for f in new:
        folder, name = os.path.split(f)
        if not folder.startswith("okf/") or folder == "okf/templates" or not name.endswith(".md") or name == "index.md":
            continue
        idx = f"{folder}/index.md"
        tpl, cur = P.blob(head, idx), P.read(repo, idx)
        if cur is None:
            notes.append(f"{idx} does not exist: list {name} in it yourself")
            continue
        if f"]({name})".encode() in cur:
            continue
        line = next((l for l in (tpl or b"").decode().splitlines() if f"]({name})" in l), None)
        if line is None:
            notes.append(f"the template's {idx} has no line for {name}: list it in {idx} yourself")
            continue
        wanted.setdefault(idx, []).append(line)
    out = {}
    for idx, lines in sorted(wanted.items()):
        if _dirty(repo, idx):
            notes.append(f"{idx} has uncommitted changes: add {len(lines)} line(s) for the new notes yourself")
            continue
        cur = P.read(repo, idx)
        out[idx] = cur + (b"" if cur.endswith(b"\n") else b"\n") + ("\n".join(lines) + "\n").encode()
    return out, notes


def log_edit(repo: str, short: str, carried: list[str], merged: list[str], hand: list[str]):
    """(new log bytes or None, note or None): one entry at the top of okf/log.md, newest first."""
    cur = P.read(repo, "okf/log.md")
    if cur is None:
        return None, None
    if _dirty(repo, "okf/log.md"):
        return None, "okf/log.md has uncommitted changes: add the upgrade entry yourself"
    names = lambda xs: ", ".join(xs[:8]) + (f" and {len(xs) - 8} more" if len(xs) > 8 else "")
    body = [f"## [{datetime.date.today().isoformat()}] build | Upgraded to okf-wiki {short}", "",
            f"- Carried {len(carried)} template file(s) with scripts/upgrade.py: {names(carried)}."]
    if merged:
        body.append(f"- Merged with this repo's own edits (three-way): {names(merged)}.")
    if hand:
        body.append(f"- Left for a hand merge: {names(hand)}.")
    entry = ("\n".join(body) + "\n\n").encode()
    m = re.search(rb"(?m)^## ", cur)
    return (cur[:m.start()] + entry + cur[m.start():]) if m else (cur + (b"" if cur.endswith(b"\n") else b"\n") + b"\n" + entry), None


def checklist(repo: str) -> list[str]:
    """What the repo owns and this script will not do, still undone."""
    todo = []
    claude = P.read(repo, "CLAUDE.md") or b""
    if b"LLM-wiki maintenance" not in claude:
        todo.append("CLAUDE.md lacks the maintenance block: paste it from okf/templates/maintenance-operations.md")
    log = P.read(repo, "okf/log.md") or b""
    if re.search(rb"(?m)^## \d{4}-\d{2}-\d{2}\s+[\xe2\x80\x94\xe2\x80\x93-]", log):
        todo.append("okf/log.md has old headings: python3 scripts/migrate_log_prefix.py, check the guessed ops, then --apply")
    return todo


def stamp_bytes(head: str) -> bytes:
    return f"{head}\n{STAMP_COMMENT}\n".encode()


def write_stamp(repo: str, head: str) -> None:
    with open(os.path.join(repo, STAMP), "wb") as f:
        f.write(stamp_bytes(head))
    name = P.git(repo, "config", "user.name", check=False).strip() or P.git(repo, "log", "-1", "--format=%an").strip()
    email = P.git(repo, "config", "user.email", check=False).strip() or P.git(repo, "log", "-1", "--format=%ae").strip()
    env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)
    P.git(repo, "add", "--", STAMP)
    subprocess.run(["git", "-C", repo, "commit", "-q", "-m", f"Record okf-wiki upgrade level {head[:7]}", "--", STAMP],
                   env=env, capture_output=True, check=True)


def repo_list(a) -> list[str]:
    repos = list(a.repos)
    if a.all:
        if not os.path.isfile(P.DEFAULT_REPOS):
            raise SystemExit(f"no repo list at {P.DEFAULT_REPOS}: one derived repo path per line")
        with open(P.DEFAULT_REPOS) as f:
            repos += [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    if not repos:
        raise SystemExit("name one or more repos, or pass --all")
    seen, out = set(), []
    for r in (os.path.abspath(os.path.expanduser(r)) for r in repos):
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repos", nargs="*")
    ap.add_argument("--all", action="store_true", help=f"also upgrade every repo in {P.DEFAULT_REPOS}")
    ap.add_argument("--apply", action="store_true", help="copy, check, commit and stamp (default: report only)")
    ap.add_argument("--markers", action="store_true",
                    help="write merge-conflict markers into the working tree (uncommitted) for files that conflict")
    ap.add_argument("--strict", action="store_true", help="leave a repo untouched if any file needs a hand merge")
    ap.add_argument("--skip-local", action="store_true", help="accepted for compatibility; no longer needed")
    a = ap.parse_args()
    any_dirty = bool(P.git(P.TEMPLATE, "status", "--porcelain").strip())
    tracked_dirty = bool(P.git(P.TEMPLATE, "status", "--porcelain", "--untracked-files=no").strip())
    if a.apply and tracked_dirty:
        print("the template has uncommitted changes: commit them first, then --apply (a dry run previews them)", file=sys.stderr)
        return 2
    dirty = any_dirty and not a.apply  # --apply carries only what is committed
    head = preview_commit() if dirty else P.git(P.TEMPLATE, "rev-parse", "HEAD").strip()
    short = P.git(P.TEMPLATE, "rev-parse", "--short", "HEAD").strip() + ("+uncommitted" if dirty else "")
    if dirty:
        print("note: previewing the template's uncommitted changes (dry run)\n")
    elif any_dirty:
        print("note: untracked files in the template are not carried until they are committed\n")
    failed = 0
    for repo in repo_list(a):
        name = os.path.basename(repo)
        stamp = read_stamp(repo)
        files = owned_changes(stamp, head)
        new, dropped = classify(repo, files, head) if os.path.isdir(os.path.join(repo, ".git")) else ([], [])
        todo_files = [f for f in files if f not in new + dropped]
        if todo_files:
            state, why, carry, local = P.plan(repo, head, todo_files, skip_local=True)
        else:  # plan() with no files would judge the whole working tree
            state, why, carry, local = "up to date", "", [], []
        if state == "refused":
            failed += 1
            print(f"  {name}: refused: {why}")
            continue
        carry = sorted(set(carry) | set(new))
        merged, conflicted, hand = {}, {}, []
        for f in local:
            r = try_merge(repo, f, stamp, head)
            if r is None:
                hand.append(f)
            elif r[1] == 0:
                merged[f] = r[0]
            else:
                conflicted[f] = r[0]
                hand.append(f)
        if hand and a.strict:
            failed += 1
            print(f"  {name}: refused (--strict): merge by hand first: {', '.join(hand)}")
            continue
        carried = sorted(set(carry) | set(merged))
        notes = [f"kept removed: {', '.join(dropped)}"] if dropped else []
        owned, extra = {}, []
        if carried:
            owned, extra = index_edits(repo, new, head)
            entry, note = log_edit(repo, short, carry, sorted(merged), hand)
            if entry is not None:
                owned["okf/log.md"] = entry
            extra += [note] if note else []
        if a.apply and carried:
            override = {**merged, **owned}
            files_to_commit = carried + sorted(owned)
            if not hand:
                override[STAMP] = stamp_bytes(head)
                files_to_commit.append(STAMP)
            try:
                h = P.apply(repo, head, files_to_commit, f"Upgrade to okf-wiki {short}", hand, override)
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed += 1
                print(f"  {name}: NOT upgraded: {e}")
                continue
            print(f"  {name}: upgraded {len(carried)} file(s), committed {h}"
                  + (f" ({len(merged)} merged with local edits)" if merged else "")
                  + ("" if hand else f"; stamped at {short}"))
            if a.markers:
                for f, data in conflicted.items():
                    with open(os.path.join(repo, f), "wb") as fh:
                        fh.write(data)
        elif carried:
            print(f"  {name}: would upgrade {len(carried)} file(s) (dry run; --apply to commit): {', '.join(carried)}")
            if merged:
                print(f"     would merge cleanly with local edits: {', '.join(sorted(merged))}")
            if owned:
                print(f"     would also edit the repo's own: {', '.join(sorted(owned))}")
        else:
            print(f"  {name}: files up to date")
            if a.apply and not hand and stamp != head and not dirty:
                write_stamp(repo, head)
                print(f"     stamped {STAMP} at {short}")
        if hand:
            failed += 1
            how = "conflict markers are in the working tree (uncommitted)" if (a.markers and a.apply and conflicted) else \
                  "rerun with --markers to see the conflicts in your editor" if conflicted else "no base to merge from (no stamp, or a side is missing)"
            print(f"     merge by hand: {', '.join(hand)} ({how})")
        for n in notes + extra:
            print(f"     note: {n}")
        for item in checklist(repo):
            print(f"     TODO (repo-owned): {item}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
