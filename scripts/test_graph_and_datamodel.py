#!/usr/bin/env python3
"""Tests for export_graph.py and render_datamodel.py. Stdlib only:  python3 scripts/test_graph_and_datamodel.py"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest

import archmodel
import export_graph as g
import render_datamodel as rd
import test_render_c4 as fx


def bundle(files):
    d = tempfile.mkdtemp()
    for rel, text in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    return d


NOTE = """---
type: concept
title: "Alpha"
generated: {by: "claude/claude-sonnet-5-5", at: 2026-12-01T00:00:00Z}
status: stable
confidence: high
stale_after: 2027-06-01T00:00:00Z
verified:
  - {by: "claude/claude-sonnet-5-5", at: 2026-12-02T00:00:00Z, scope: "read it, twice, carefully"}
  - {by: "human:tom", at: 2026-12-03T00:00:00Z, scope: "a: b, c"}
sources:
  - {id: s, resource: ../sources/s.md}
  - {id: gone, resource: ../sources/gone.md}
---
See [beta](beta.md) and [the index](index.md).
"""


class Graph(unittest.TestCase):
    def setUp(self):
        self.d = bundle({
            "index.md": "x",
            "concepts/index.md": "x",
            "concepts/alpha.md": NOTE,
            "concepts/beta.md": "---\ntype: concept\ntitle: Beta\ntimestamp: 2026-06-15\nstatus: draft\n---\nbody\n",
            "sources/s.md": "---\ntype: source\ntitle: S\n---\nx\n",
            "templates/t.md": "---\ntype: concept\n---\n[x](../sources/nope.md)\n",
        })
        self.addCleanup(shutil.rmtree, self.d)
        self.graph = g.build(self.d)
        self.nodes = {n["id"]: n for n in self.graph["nodes"]}

    def test_notes_become_nodes_and_reserved_and_templates_are_skipped(self):
        self.assertEqual(sorted(self.nodes), ["concepts/alpha.md", "concepts/beta.md", "sources/s.md"])

    def test_verification_entries_parse_with_commas_and_colons_in_scope(self):
        v = self.nodes["concepts/alpha.md"]["verified"]
        self.assertEqual([x["by"] for x in v], ["claude/claude-sonnet-5-5", "human:tom"])
        self.assertEqual(v[1]["scope"], "a: b, c")
        self.assertEqual(v[0]["scope"], "read it, twice, carefully")

    def test_human_reviewed_needs_a_human_entry(self):
        a = self.nodes["concepts/alpha.md"]
        self.assertTrue(a["human_reviewed"])
        self.assertFalse(a["machine_confirmed"])
        self.assertFalse(self.nodes["concepts/beta.md"]["human_reviewed"])

    def test_edges_cites_links_and_broken(self):
        edges = {(e["from"], e["to"], e["kind"]) for e in self.graph["edges"]}
        self.assertIn(("concepts/alpha.md", "sources/s.md", "cites"), edges)
        self.assertIn(("concepts/alpha.md", "concepts/beta.md", "links"), edges)
        self.assertEqual([(b["to"]) for b in self.graph["broken"]], ["sources/gone.md"])  # index.md link is fine

    def test_timestamp_is_the_fallback_for_generated_at(self):
        self.assertEqual(self.nodes["concepts/beta.md"]["generated_at"], "2026-06-15")

    def test_reports(self):
        self.assertEqual(g.report_dependents(self.graph, "sources/s.md"), ["concepts/alpha.md"])
        self.assertEqual(g.report_unreviewed(self.graph), ["concepts/beta.md"])  # sources are exempt

    def test_jsonld_uses_prov_terms(self):
        ld = g.to_jsonld(self.graph)
        json.dumps(ld)
        nodes = {n["@id"]: n for n in ld["@graph"]}
        a = nodes["urn:okf:note:concepts/alpha.md"]
        self.assertIn("prov:Entity", a["@type"])
        self.assertEqual(a["prov:wasAttributedTo"], {"@id": "urn:okf:agent:claude/claude-sonnet-5-5"})
        self.assertEqual(a["prov:wasDerivedFrom"], [{"@id": "urn:okf:note:sources/s.md"}])
        self.assertEqual(a["dcterms:references"], [{"@id": "urn:okf:note:concepts/beta.md"}])
        self.assertEqual(len(a["okf:verification"]), 2)
        self.assertIn("prov:Person", nodes["urn:okf:agent:human:tom"]["@type"])
        self.assertIn("prov:SoftwareAgent", nodes["urn:okf:agent:claude/claude-sonnet-5-5"]["@type"])
        b = nodes["urn:okf:note:concepts/beta.md"]
        self.assertEqual(b["prov:generatedAtTime"]["@type"], "xsd:date")

    def test_output_is_deterministic(self):
        self.assertEqual(json.dumps(g.build(self.d)), json.dumps(self.graph))

    def test_the_real_bundle_exports(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "okf")
        graph = g.build(root)
        self.assertGreater(len(graph["nodes"]), 0)  # any bundle: a derived repo may be small
        json.dumps(g.to_jsonld(graph))


DATA_EL = (
    fx.el("data.a", "Alpha record", "data-object", "-", layer="data", desc="The thing A.")
    + fx.el("data.b", "Beta record", "data-object", "-", layer="data", desc="The thing B.")
    + fx.el("biz.o", "Order", "business-object", "-", layer="business", desc="A business thing.")
    + fx.el("app.x", "Service X", "application-component", "-")
)
DATA_REL = (
    fx.rel("r1", "data.a", "aggregation", "data.b", "holds")
    + fx.rel("r2", "data.b", "association", "data.a", "")
    + fx.rel("r3", "app.x", "access", "data.a", "reads")
    + fx.rel("r4", "app.x", "access", "biz.o", "reads")
)


class DataModel(unittest.TestCase):
    def setUp(self):
        self.m = archmodel.parse(fx.model_text(DATA_EL, DATA_REL))
        self.m["elements"][1]["name"] = "Beta | record"  # the parser refuses a pipe, so inject one after parsing

    def test_er_has_entities_and_only_data_to_data_lines(self):
        er = rd.to_er(self.m)
        self.assertTrue(er.splitlines()[2] == "erDiagram")
        self.assertIn('data_a["Alpha record"]', er)
        self.assertNotIn("app_x", er)
        self.assertNotIn("biz_o", er)
        self.assertIn('data_a ||--o{ data_b : "holds"', er)
        self.assertIn('data_b }o--o{ data_a : "association"', er)

    def test_glossary_covers_data_and_business_objects_sorted_with_users(self):
        gl = rd.to_glossary(self.m)
        rows = [l for l in gl.splitlines() if l.startswith("| ") and "Term" not in l and "---" not in l]
        self.assertEqual([r.split(" | ")[0] for r in rows], ["| Alpha record", "| Beta / record", "| Order"])
        self.assertIn("Service X", rows[0])
        self.assertIn("Service X", rows[2])
        self.assertNotIn("Service X", rows[1])

    def test_a_pipe_in_a_name_cannot_break_the_table(self):
        for r in rd.to_glossary(self.m).splitlines():
            if r.startswith("| ") and "Term" not in r and "---" not in r:
                self.assertEqual(r.count(" | "), 4)

    def test_cli_refuses_a_bad_model(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "m.md")
        with open(p, "w") as f:
            f.write(fx.model_text(fx.el("a.b", "A", "data-object", "-", layer="data", src="-")))
        self.assertEqual(rd.main(["x", p]), 1)


if __name__ == "__main__":
    unittest.main()
