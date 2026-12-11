#!/usr/bin/env python3
"""Bring one or more repos started from this template up to the template's current files.

propagate.py carries ONE commit to the repos listed in a private file. This carries
EVERYTHING a repo is missing, in one pass, to repos at any path you name (ADR-0009 follow-up).

For each repo it takes the files the template owns (propagate.TEMPLATE_PATHS) that changed
since the repo's stamp, and applies propagate's rules to the template's current version of
each: a file equal to an earlier template version is updated, one already at or past it is
left, one the repo changed itself is refused (or named for a hand merge with --skip-local),
and one the repo deleted stays deleted. Checks run after the copy; a failure undoes it.

The stamp is `.okf-template` at the repo root: the template commit the repo was last brought
to. A repo with no stamp is treated as needing every owned file; the content rules above
still leave what it already has alone, so the first run is safe. The stamp is written only
with --apply, and only when nothing was left for a hand merge.

It cannot change the files a repo owns itself. After the copy it prints a checklist of those
(CLAUDE.md block, runbook index lines, old log headings). Nothing is ever pushed.

Usage:
    python3 scripts/upgrade.py REPO [REPO ...] [--apply] [--skip-local]

For a repo on another machine, clone or copy this template there and run it from that copy.
No third-party dependencies.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import propagate as P  # noqa: E402

STAMP = ".okf-template"


def owned_changes(since: str | None) -> list[str]:
    """Template files, at HEAD or deleted since `since`, that the template hands out."""
    rng = [f"{since}..HEAD"] if since else ["HEAD"]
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


def checklist(repo: str) -> list[str]:
    """What the repo owns and this script will not touch, still undone."""
    todo = []
    claude = P.read(repo, "CLAUDE.md") or b""
    if b"LLM-wiki maintenance" not in claude:
        todo.append("CLAUDE.md lacks the maintenance block: paste it from okf/templates/maintenance-operations.md")
    index = P.read(repo, "okf/runbooks/index.md") or b""
    if os.path.isfile(os.path.join(repo, "okf/runbooks/ingest-a-source.md")) and b"ingest-a-source.md" not in index:
        todo.append("okf/runbooks/index.md does not list the new runbooks (same template file)")
    log = P.read(repo, "okf/log.md") or b""
    if re.search(rb"(?m)^## \d{4}-\d{2}-\d{2}\s+[\xe2\x80\x94\xe2\x80\x93-]", log):
        todo.append("okf/log.md has old headings: python3 scripts/migrate_log_prefix.py, check the guessed ops, then --apply")
    return todo


def write_stamp(repo: str, head: str) -> None:
    with open(os.path.join(repo, STAMP), "w") as f:
        f.write(f"{head}\n# okf-wiki commit this repo was last upgraded to (scripts/upgrade.py)\n")
    name = P.git(repo, "config", "user.name", check=False).strip() or P.git(repo, "log", "-1", "--format=%an").strip()
    email = P.git(repo, "config", "user.email", check=False).strip() or P.git(repo, "log", "-1", "--format=%ae").strip()
    env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_NAME=name, GIT_COMMITTER_EMAIL=email)
    P.git(repo, "add", "--", STAMP)
    subprocess.run(["git", "-C", repo, "commit", "-q", "-m", f"Record okf-wiki upgrade level {head[:7]}", "--", STAMP],
                   env=env, capture_output=True, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repos", nargs="+")
    ap.add_argument("--apply", action="store_true", help="copy, check, commit and stamp (default: report only)")
    ap.add_argument("--skip-local", action="store_true",
                    help="carry the other files when some were changed locally, naming those for a hand merge")
    a = ap.parse_args()
    head = P.git(P.TEMPLATE, "rev-parse", "HEAD").strip()
    if P.git(P.TEMPLATE, "status", "--porcelain").strip():
        print("note: the template has uncommitted changes; only committed files are carried\n")
    short = head[:7]
    failed = 0
    for repo in (os.path.abspath(os.path.expanduser(r)) for r in a.repos):
        name = os.path.basename(repo)
        stamp = read_stamp(repo)
        files = owned_changes(stamp)
        new, dropped = classify(repo, files, head) if os.path.isdir(os.path.join(repo, ".git")) else ([], [])
        state, why, carry, local = P.plan(repo, head, [f for f in files if f not in new + dropped], a.skip_local)
        if dropped:
            why = "; ".join(x for x in (why, f"kept removed: {', '.join(dropped)}") if x)
        if new and state in ("up to date", "update"):
            state, carry = "update", sorted(set(carry) | set(new))
        done = False
        if state == "update" and a.apply:
            try:
                h = P.apply(repo, head, carry, f"Upgrade to okf-wiki {short}", local)
                print(f"  {name}: upgraded {len(carry)} file(s), committed {h}")
                done = True
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                failed += 1
                print(f"  {name}: NOT upgraded: {e}")
                continue
        elif state == "up to date":
            print(f"  {name}: files up to date" + (f" ({why})" if why else ""))
            done = True
        else:
            failed += state == "refused"
            label = f"would upgrade {len(carry)} file(s) (dry run; --apply to commit): {', '.join(carry)}" \
                if state == "update" else f"{state}: {why}"
            print(f"  {name}: {label}")
        if local:
            failed += 1
            print(f"     merge by hand (changed locally): {', '.join(local)}")
        elif done and a.apply and state != "refused" and stamp != head:
            write_stamp(repo, head)
            print(f"     stamped {STAMP} at {short}")
        for item in checklist(repo):
            print(f"     TODO (repo-owned): {item}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
