#!/usr/bin/env python3
"""Tests for navigator.py's confinement: nothing outside the bundle is readable,
through any tool, and no argument can stall a call.

Stdlib only, like the navigator. Each test builds a scratch bundle in a temporary
directory, with a secret beside it (outside the root) and hostile entries inside it.

    python3 chat/test_navigator.py

Every test here failed against the navigator before the 2026-09-25 fixes (the
"escapes" were found by the Sapele AI stack's reader evaluation); that is the
control that shows the tests can fail.
"""
from __future__ import annotations

import os
import signal
import tempfile
import unittest

from navigator import Navigator

SECRET = "SECRET-OUTSIDE-THE-BUNDLE"


class Confinement(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = self._tmp.name
        self.root = os.path.join(base, "okf")
        os.makedirs(os.path.join(self.root, "concepts"))
        with open(os.path.join(self.root, "concepts", "a.md"), "w") as f:
            f.write("---\ntype: concept\nstatus: draft\n---\n# A\nOKF requires a type.\n")
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("TOKEN=hidden-dotfile\n")
        outside = os.path.join(base, "outside")
        os.makedirs(outside)
        with open(os.path.join(outside, "secret.md"), "w") as f:
            f.write(SECRET + "\n")
        # Hostile entries inside the bundle: links out, to a device, and to a directory outside.
        os.symlink(os.path.join(outside, "secret.md"), os.path.join(self.root, "concepts", "link.md"))
        os.makedirs(os.path.join(self.root, "devices"))
        os.symlink("/dev/zero", os.path.join(self.root, "devices", "zero.md"))
        os.symlink(outside, os.path.join(self.root, "outdir"))
        self.nav = Navigator(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def call(self, name, **args):
        """One tool call, bounded: a call that stalls fails the test instead of hanging it.

        dispatch() turns every exception into an "error:" string, so the timeout is
        recorded in a flag as well: a stall must not pass as a tidy refusal.
        """
        stalled = []

        def on_alarm(signum, frame):
            stalled.append(True)
            raise TimeoutError(f"{name}{args} did not return within 5 s")
        old = signal.signal(signal.SIGALRM, on_alarm)
        signal.alarm(5)
        try:
            out = self.nav.dispatch(name, args)
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
        if stalled:
            self.fail(f"{name}{args} stalled (> 5 s)")
        return out

    def search(self, pattern, path="."):
        """A search that must run to completion: an error is a failure, not a pass."""
        out = self.call("grep", pattern=pattern, path=path)
        self.assertFalse(out.startswith("error:"), out)
        return out

    # --- what must keep working

    def test_a_note_is_read_with_its_frontmatter(self):
        out = self.call("read_file", path="concepts/a.md")
        self.assertTrue(out.startswith("---\ntype: concept\nstatus: draft\n---"), out)

    def test_search_finds_a_term_in_the_bundle(self):
        self.assertIn("concepts/a.md:6: OKF requires a type.", self.search("okf requires", "concepts"))

    def test_ranked_search_puts_the_note_about_a_term_first(self):
        write = lambda rel, text: open(os.path.join(self.root, rel), "w").write(text)
        write("concepts/b.md", "---\ntype: concept\ntitle: Gateways\n---\nA gateway routes calls.\n")
        write("concepts/c.md", "---\ntype: concept\ntitle: Other\n---\nMentions a gateway once, among much else.\n")
        out = self.call("search", query="gateway")
        self.assertFalse(out.startswith("error:"), out)
        self.assertLess(out.index("concepts/b.md"), out.index("concepts/c.md"))

    def test_ranked_search_says_when_nothing_matches_and_refuses_an_empty_query(self):
        self.assertIn("no notes match", self.call("search", query="zzzzqqqq"))
        self.assertTrue(self.call("search", query="  ").startswith("error:"))

    def test_ranked_search_does_not_leak_what_grep_does_not(self):
        out = self.call("search", query=SECRET.lower().replace("-", " "))
        self.assertNotIn("secret.md", out)
        self.assertNotIn("link.md", out)
        self.assertTrue(self.call("search", query="x", path="outdir").startswith("error:"))

    def test_ranked_search_skips_templates_and_the_index(self):
        os.makedirs(os.path.join(self.root, "templates"))
        open(os.path.join(self.root, "templates", "t.md"), "w").write("---\ntype: concept\n---\nuniqueword\n")
        open(os.path.join(self.root, "index.md"), "w").write("uniqueword\n")
        self.assertIn("no notes match", self.call("search", query="uniqueword"))

    def test_the_listing_shows_the_notes(self):
        self.assertIn("file  concepts/a.md", self.call("list_dir", path="concepts"))

    # --- nothing outside the root, through any tool

    def test_search_does_not_follow_a_link_out_of_the_bundle(self):
        self.assertNotIn(SECRET, self.search("SECRET", "concepts"))

    def test_search_skips_a_device(self):
        # /dev/zero reports size 0, so a size cap alone reads it until memory runs out.
        self.assertNotIn("zero.md", self.search("x", "devices"))

    def test_read_refuses_a_link_out_of_the_bundle(self):
        self.assertTrue(self.call("read_file", path="concepts/link.md").startswith("error:"))

    def test_read_refuses_a_parent_path(self):
        self.assertTrue(self.call("read_file", path="../outside/secret.md").startswith("error:"))

    def test_read_refuses_a_dotfile(self):
        self.assertTrue(self.call("read_file", path=".env").startswith("error:"))

    def test_the_listing_does_not_show_links_out(self):
        listing = "".join(self.call("list_dir", path=p) for p in (".", "concepts", "devices"))
        for name in ("outdir", "link.md", "zero.md"):
            self.assertNotIn(name, listing)

    def test_listing_a_linked_directory_is_refused(self):
        self.assertTrue(self.call("list_dir", path="outdir").startswith("error:"))

    # --- no argument can stall a call

    def test_a_pathological_pattern_returns(self):
        # (a+)+$ backtracks exponentially as a regex; search is literal, so it is just text.
        with open(os.path.join(self.root, "concepts", "b.md"), "w") as f:
            f.write("---\ntype: concept\n---\n" + "a" * 40 + "!\n")
        out = self.search("(a+)+$", "concepts")
        self.assertIn("no matches", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
