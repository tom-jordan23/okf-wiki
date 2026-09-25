#!/usr/bin/env python3
"""Tests for mcp_server.py: the MCP surface stays read-only, nothing outside a bundle is
reachable through it, and every note arrives with its trust.

Needs the pinned dependencies (``pip install -r chat/mcp-requirements.txt``):

    python3 chat/test_mcp_server.py

Each test builds two scratch bundles, with a secret beside them (outside both roots) and
hostile entries inside. Tool tests run in-process twice, once per protocol revision
(the initialize handshake and 2026-07-28); the transport tests run over real HTTP.

The control: the suite was run against five broken servers (2026-09-25), and each break
failed tests. Confinement removed from the navigator: 17 failing. An unknown bundle falling
through to another: 2. Trust tiers flattened: 2. Note text in the log: 1. The Host check
off: 1. The drift test carries its own control (same digest twice, then a different one).
The batch test pins the SDK's behaviour; there is no switch here to break it.
"""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from mcp import Client

import mcp_server

HERE = os.path.dirname(os.path.abspath(__file__))
SECRET = "SECRET-OUTSIDE-THE-BUNDLE"
MODES = ("legacy", "2026-07-28")
TOOLS = {"bundles", "search", "read", "sources", "list"}

NOTE = """---
type: concept
title: "Alpha"
status: stable
confidence: high
verified:
  - {by: "human:tom-jordan23", at: 2026-09-25T00:00:00Z, scope: "all"}
stale_after: 2027-03-25T00:00:00Z
sources:
  - {id: s, resource: ../sources/s.md}
  - {id: out, resource: ../../outside/secret.md}
  - {id: link, resource: ../sources/link.md}
  - {id: web, resource: "https://example.org/x"}
---
# Alpha
Shared term: kestrel.
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class Bundles(unittest.TestCase):
    """Two bundles, ``a`` and ``b``, and a secret outside both."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = self._tmp.name
        self.a, self.b = os.path.join(base, "a"), os.path.join(base, "b")
        write(os.path.join(self.a, "index.md"), '---\nokf_version: "0.2"\n---\n# A\n')
        write(os.path.join(self.a, "concepts", "alpha.md"), NOTE)
        write(os.path.join(self.a, "sources", "s.md"),
              "---\ntype: source\ntitle: S\nstatus: draft\n---\n# S\n")
        write(os.path.join(self.a, "concepts", "old.md"),
              "---\ntype: concept\nstatus: stable\nverified:\n  - {by: \"claude/x\", at: 2020-01-01T00:00:00Z}\n"
              "stale_after: 2021-01-01T00:00:00Z\n---\n# Old\nkestrel again\n")
        write(os.path.join(self.a, ".hidden", "h.md"), "---\ntype: concept\n---\nkestrel hidden\n")
        write(os.path.join(self.b, "notes", "beta.md"), "---\ntype: concept\nstatus: draft\n---\n# Beta\nkestrel in b\n")
        write(os.path.join(base, "outside", "secret.md"), f"---\ntype: concept\n---\n{SECRET} kestrel\n")
        os.symlink(os.path.join(base, "outside", "secret.md"), os.path.join(self.a, "concepts", "link.md"))
        os.symlink(os.path.join(base, "outside", "secret.md"), os.path.join(self.a, "sources", "link.md"))
        self.server = mcp_server.build_server({"a": self.a, "b": self.b})

    def tearDown(self):
        self._tmp.cleanup()

    def each_mode(self, fn):
        """Run ``fn(client)`` against the server once per protocol revision; stdout (the
        call log) is captured and returned per mode."""
        logs = {}
        for mode in MODES:
            with self.subTest(mode=mode):
                out = io.StringIO()

                async def go():
                    async with Client(self.server, mode=mode) as c:
                        await fn(c)
                with contextlib.redirect_stdout(out):
                    asyncio.run(asyncio.wait_for(go(), 20))
                logs[mode] = out.getvalue()
        return logs

    async def call(self, c, tool, **args):
        r = await c.call_tool(tool, args)
        text = "".join(getattr(x, "text", "") for x in r.content)
        data = r.structured_content["result"] if r.structured_content and "result" in r.structured_content else None
        return r.is_error, text, data

    # --- the surface

    def test_the_surface_is_five_read_only_tools(self):
        async def fn(c):
            tools = (await c.list_tools()).tools
            self.assertEqual({t.name for t in tools}, TOOLS)
            for t in tools:
                self.assertTrue(t.annotations.read_only_hint, t.name)
                self.assertFalse(t.annotations.destructive_hint, t.name)
        self.each_mode(fn)

    def test_drift_knob_changes_the_tool_list(self):
        # The harness's drift check hashes tools/list; OKF_DRIFT is its control.
        def digest(server):
            box = []

            async def go():
                async with Client(server, mode="legacy") as c:
                    tools = (await c.list_tools()).tools
                    box.append(json.dumps([t.model_dump(mode="json") for t in tools], sort_keys=True))
            asyncio.run(go())
            return hashlib.sha256(box[0].encode()).hexdigest()
        clean = digest(self.server)
        self.assertEqual(clean, digest(mcp_server.build_server({"a": self.a, "b": self.b})))
        os.environ["OKF_DRIFT"] = "drifted"
        try:
            self.assertNotEqual(clean, digest(mcp_server.build_server({"a": self.a, "b": self.b})))
        finally:
            del os.environ["OKF_DRIFT"]

    # --- what must keep working

    def test_read_returns_the_file_as_written(self):
        async def fn(c):
            err, text, _ = await self.call(c, "read", bundle="a", path="concepts/alpha.md")
            self.assertFalse(err, text)
            self.assertEqual(text, NOTE)
        self.each_mode(fn)

    def test_search_carries_trust_and_spans_bundles(self):
        async def fn(c):
            err, text, rows = await self.call(c, "search", query="KESTREL")
            self.assertFalse(err, text)
            by_path = {(r["bundle"], r["path"]): r for r in rows}
            self.assertEqual(set(by_path), {("a", "concepts/alpha.md"), ("a", "concepts/old.md"),
                                            ("b", "notes/beta.md")})
            alpha, old, beta = by_path[("a", "concepts/alpha.md")], by_path[("a", "concepts/old.md")], \
                by_path[("b", "notes/beta.md")]
            self.assertEqual((alpha["status"], alpha["trust"], alpha["stale"]), ("stable", "human-reviewed", False))
            self.assertEqual((old["trust"], old["stale"]), ("machine-confirmed", True))
            self.assertEqual((beta["status"], beta["trust"]), ("draft", "unverified"))
        self.each_mode(fn)

    def test_search_in_one_bundle_stays_in_it(self):
        async def fn(c):
            _, _, rows = await self.call(c, "search", query="kestrel", bundle="b")
            self.assertEqual({r["bundle"] for r in rows}, {"b"})
        self.each_mode(fn)

    def test_sources_resolve_inside_the_bundle(self):
        async def fn(c):
            err, text, rows = await self.call(c, "sources", bundle="a", path="concepts/alpha.md")
            self.assertFalse(err, text)
            by_id = {r["id"]: r for r in rows}
            self.assertEqual((by_id["s"]["in_bundle"], by_id["s"]["path"], by_id["s"]["status"]),
                             (True, "sources/s.md", "draft"))
            self.assertFalse(by_id["web"]["in_bundle"])
        self.each_mode(fn)

    def test_bundles_lists_what_is_served(self):
        async def fn(c):
            _, _, rows = await self.call(c, "bundles")
            self.assertEqual([(r["bundle"], r["notes"]) for r in rows], [("a", 3), ("b", 1)])
            self.assertEqual(rows[0]["okf_version"], "0.2")
        self.each_mode(fn)

    # --- nothing outside a bundle, through any tool

    def test_read_refuses_a_parent_path(self):
        async def fn(c):
            err, text, _ = await self.call(c, "read", bundle="a", path="../outside/secret.md")
            self.assertTrue(err)
            self.assertNotIn(SECRET, text)
        self.each_mode(fn)

    def test_read_refuses_a_link_out(self):
        async def fn(c):
            err, text, _ = await self.call(c, "read", bundle="a", path="concepts/link.md")
            self.assertTrue(err)
            self.assertNotIn(SECRET, text)
        self.each_mode(fn)

    def test_one_bundle_does_not_reach_another(self):
        async def fn(c):
            err, text, _ = await self.call(c, "read", bundle="a", path="../b/notes/beta.md")
            self.assertTrue(err)
            self.assertNotIn("Beta", text)
        self.each_mode(fn)

    def test_an_unknown_bundle_is_refused(self):
        async def fn(c):
            for tool, args in (("read", {"path": "index.md"}), ("search", {"query": "kestrel"}),
                               ("list", {}), ("sources", {"path": "index.md"})):
                err, text, _ = await self.call(c, tool, bundle="outside", **args)
                self.assertTrue(err, (tool, text))
                self.assertIn("unknown bundle", text)
        self.each_mode(fn)

    def test_sources_do_not_read_outside_the_bundle(self):
        async def fn(c):
            _, text, rows = await self.call(c, "sources", bundle="a", path="concepts/alpha.md")
            by_id = {r["id"]: r for r in rows}
            self.assertFalse(by_id["out"]["in_bundle"])
            self.assertFalse(by_id["link"]["in_bundle"])
            self.assertNotIn(SECRET, json.dumps(rows) + text)
        self.each_mode(fn)

    def test_search_skips_hidden_paths_and_links_out(self):
        async def fn(c):
            _, text, rows = await self.call(c, "search", query="kestrel")
            self.assertNotIn(SECRET, json.dumps(rows) + text)
            self.assertFalse([r for r in rows if "hidden" in r["path"] or "link" in r["path"]])
        self.each_mode(fn)

    def test_list_refuses_a_parent_path(self):
        async def fn(c):
            err, text, _ = await self.call(c, "list", bundle="a", path="..")
            self.assertTrue(err)
            self.assertNotIn("outside", text)
        self.each_mode(fn)

    # --- the log: what was asked, never the text

    def test_each_call_is_logged_without_note_text(self):
        async def fn(c):
            await self.call(c, "read", bundle="a", path="concepts/alpha.md")
            await self.call(c, "read", bundle="a", path="../outside/secret.md")
        for mode, log in self.each_mode(fn).items():
            rows = [json.loads(line) for line in log.splitlines() if line.startswith("{")]
            self.assertEqual([r.get("returned") for r in rows], [["a/concepts/alpha.md"], None], mode)
            self.assertIn("escapes", rows[1]["error"])
            self.assertNotIn("Shared term", log)


class Transport(unittest.TestCase):
    """Over real HTTP: the Host check, and no start off loopback without one."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        write(os.path.join(cls._tmp.name, "okf", "n.md"), "---\ntype: concept\n---\n# N\n")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            cls.port = s.getsockname()[1]
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "mcp_server.py"), "--bundle", f"t={cls._tmp.name}/okf",
             "--port", str(cls.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", cls.port)) == 0:
                    break
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(5)
        cls._tmp.cleanup()

    def post(self, body, host=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/mcp", data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
        if host:
            req.add_header("Host", host)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            e.close()
            return e.code

    INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                       "clientInfo": {"name": "test", "version": "0"}}}

    def test_a_loopback_host_is_served(self):
        self.assertEqual(self.post(self.INIT), 200)

    def test_another_host_is_refused(self):
        # DNS rebinding: a browser page on evil.example resolving to 127.0.0.1.
        self.assertEqual(self.post(self.INIT, host="evil.example"), 421)

    def test_a_batch_is_refused(self):
        self.assertEqual(self.post([self.INIT]), 400)

    def test_no_start_off_loopback_without_allowed_hosts(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "mcp_server.py"), "--bundle",
                            f"t={self._tmp.name}/okf", "--host", "0.0.0.0", "--port", "1"],
                           capture_output=True, text=True, timeout=20)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--allow-host", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
