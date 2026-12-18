#!/usr/bin/env python3
"""Tests for render_archimate.py. Stdlib only:  python3 scripts/test_render_archimate.py

Set ARCHIMATE_XSD_DIR to a folder holding archimate3_Model.xsd (from
https://www.opengroup.org/xsd/archimate/3.1/) and xml.xsd, and have `xmllint` on the path, to
also validate the output against the Open Group schema. Without them that test is skipped.
"""
from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

import archmodel
import render_archimate as ra
import test_render_c4 as fx

# Type names allowed by archimate3_Model.xsd (read 2026-12-18); the renderer's names must be a subset.
XSD_ELEMENT_TYPES = set("""BusinessActor BusinessRole BusinessCollaboration BusinessInterface BusinessProcess
BusinessFunction BusinessInteraction BusinessEvent BusinessService BusinessObject Contract Representation Product
ApplicationComponent ApplicationCollaboration ApplicationInterface ApplicationFunction ApplicationInteraction
ApplicationProcess ApplicationEvent ApplicationService DataObject Node Device SystemSoftware TechnologyCollaboration
TechnologyInterface Path CommunicationNetwork TechnologyFunction TechnologyProcess TechnologyInteraction
TechnologyEvent TechnologyService Artifact Equipment Facility DistributionNetwork Material Stakeholder Driver
Assessment Goal Outcome Principle Requirement Constraint Meaning Value Resource Capability CourseOfAction ValueStream
WorkPackage Deliverable ImplementationEvent Plateau Gap Grouping Location AndJunction OrJunction""".split())
XSD_REL_TYPES = set("Composition Aggregation Assignment Realization Serving Access Influence Triggering Flow Specialization Association".split())

N = {"a": ra.NS}


def model():
    return archmodel.parse(fx.model_text(
        fx.FULL_EL.replace("data-object", "data-object"),
        fx.FULL_REL,
        "| application | thin | one note | |\n| strategy | absent | none | |\n"))


class Names(unittest.TestCase):
    def test_every_kind_and_relationship_type_is_a_schema_name(self):
        kinds = {camel for ks in archmodel.KINDS.values() for camel in map(ra.camel, ks)}
        self.assertLessEqual(kinds, XSD_ELEMENT_TYPES)
        self.assertLessEqual({ra.camel(t) for t in archmodel.REL_TYPES}, XSD_REL_TYPES)

    def test_camel(self):
        self.assertEqual(ra.camel("course-of-action"), "CourseOfAction")
        self.assertEqual(ra.camel("data-object"), "DataObject")

    def test_ids_are_safe_and_unique(self):
        got = ra.make_ids("e", ["a.b", "a-b", "x"])
        self.assertEqual(got, {"a.b": "e-a-b", "a-b": "e-a-b-2", "x": "e-x"})


class Xml(unittest.TestCase):
    def setUp(self):
        self.m = model()
        self.text = ra.to_xml(self.m, "text")
        self.root = ET.fromstring(self.text.encode("utf-8"))

    def test_shape_and_child_order(self):
        self.assertEqual(self.root.tag, f"{{{ra.NS}}}model")
        order = [c.tag.split("}")[1] for c in self.root if isinstance(c.tag, str)]
        self.assertEqual(order, ["name", "documentation", "elements", "relationships", "propertyDefinitions"])
        self.assertTrue(self.text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<model'))

    def test_elements_carry_type_name_and_provenance(self):
        els = self.root.findall("a:elements/a:element", N)
        self.assertEqual(len(els), 7)
        web = next(e for e in els if e.get("identifier") == "e-app-web")
        self.assertEqual(web.get(f"{{{ra.XSI}}}type"), "ApplicationComponent")
        self.assertEqual(web.find("a:name", N).text, "Web UI")
        got = {p.get("propertyDefinitionRef"): p.find("a:value", N).text for p in web.findall("a:properties/a:property", N)}
        self.assertEqual(got["propid-model-id"], "app.web")
        self.assertEqual(got["propid-layer"], "application")
        self.assertEqual(got["propid-state"], "extracted")

    def test_assumed_rows_say_so(self):
        api = next(e for e in self.root.findall("a:elements/a:element", N) if e.get("identifier") == "e-app-api")
        states = [p.find("a:value", N).text for p in api.findall("a:properties/a:property", N)
                  if p.get("propertyDefinitionRef") == "propid-state"]
        self.assertEqual(states, ["assumed"])

    def test_relationships_reference_elements(self):
        ids = {e.get("identifier") for e in self.root.findall("a:elements/a:element", N)}
        rels = self.root.findall("a:relationships/a:relationship", N)
        self.assertEqual(len(rels), 7)
        for r in rels:
            self.assertIn(r.get("source"), ids)
            self.assertIn(r.get("target"), ids)
        r6 = next(r for r in rels if r.get("identifier") == "r-r6")
        self.assertEqual(r6.get(f"{{{ra.XSI}}}type"), "Flow")
        self.assertEqual(r6.find("a:name", N).text, 'Asks "why"')

    def test_every_property_reference_is_defined(self):
        defined = {d.get("identifier") for d in self.root.findall("a:propertyDefinitions/a:propertyDefinition", N)}
        used = {p.get("propertyDefinitionRef") for p in self.root.iter(f"{{{ra.NS}}}property")}
        self.assertTrue(used and used <= defined)

    def test_documentation_lists_layer_coverage_including_gaps(self):
        doc = self.root.find("a:documentation", N).text
        self.assertIn("strategy=absent", doc)
        self.assertIn("application=thin", doc)
        self.assertIn("physical=not-assessed", doc)

    def test_special_characters_are_escaped_and_output_is_deterministic(self):
        m = archmodel.parse(fx.model_text(fx.el("a.b", "A & <B>", "application-component", "-", desc="x < y")))
        out = ra.to_xml(m, "t")
        ET.fromstring(out.encode("utf-8"))
        self.assertIn("A &amp; &lt;B&gt;", out)
        self.assertEqual(out, ra.to_xml(m, "t"))

    def test_an_empty_model_is_still_well_formed(self):
        out = ra.to_xml(archmodel.parse(fx.model_text()), "t")
        root = ET.fromstring(out.encode("utf-8"))
        self.assertIsNone(root.find("a:elements", N))
        self.assertIsNone(root.find("a:propertyDefinitions", N))


class Csv(unittest.TestCase):
    def setUp(self):
        self.files = ra.to_csv(model())
        self.rows = {k: list(csv.reader(io.StringIO(v))) for k, v in self.files.items()}

    def test_headers_match_the_archi_user_guide(self):
        self.assertEqual(self.rows["elements"][0], ["ID", "Type", "Name", "Documentation", "Specialization"])
        self.assertEqual(self.rows["relations"][0], ["ID", "Type", "Name", "Documentation", "Source", "Target", "Specialization"])
        self.assertEqual(self.rows["properties"][0], ["ID", "Key", "Value"])

    def test_types_and_cross_references(self):
        els = {r[0]: r for r in self.rows["elements"][1:]}
        self.assertEqual(els["e-sys-wiki"][1], "ApplicationComponent")
        rel = next(r for r in self.rows["relations"][1:] if r[0] == "r-r4")
        self.assertEqual(rel[1], "ServingRelationship")
        self.assertIn(rel[4], els)
        self.assertIn(rel[5], els)
        for pid, key, _ in self.rows["properties"][1:]:
            self.assertTrue(pid in els or pid.startswith("r-"), pid)
            self.assertIn(key, ra.PROPERTY_KEYS)

    def test_everything_is_quoted(self):
        for line in self.files["elements"].splitlines():
            self.assertRegex(line, r'^"')
            self.assertRegex(line, r'"$')


class Cli(unittest.TestCase):
    def run_cli(self, *extra):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "demo-model.md")
        with open(os.path.join(d, "a.md"), "w") as f:
            f.write("x")
        with open(p, "w") as f:
            f.write(fx.model_text(fx.FULL_EL, fx.FULL_REL))
        return d, p, ra.main(["x", p, *extra])

    def test_csv_writes_three_prefixed_files(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        _, p, code = self.run_cli("--format", "csv", "-o", os.path.join(d, "out"))
        self.assertEqual(code, 0)
        self.assertEqual(sorted(os.listdir(os.path.join(d, "out"))),
                         ["demo-model-elements.csv", "demo-model-properties.csv", "demo-model-relations.csv"])

    def test_csv_needs_a_directory(self):
        self.assertEqual(ra.main(["x", "whatever.md", "--format", "csv"]), 2)

    def test_a_model_with_errors_is_not_rendered(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "m.md")
        with open(p, "w") as f:
            f.write(fx.model_text(fx.el("a.b", "A", "application-component", "-", src="-")))
        self.assertEqual(ra.main(["x", p]), 1)


@unittest.skipUnless(os.environ.get("ARCHIMATE_XSD_DIR") and shutil.which("xmllint"),
                     "set ARCHIMATE_XSD_DIR and install xmllint to validate against the Open Group XSD")
class SchemaValidation(unittest.TestCase):
    def test_output_validates_against_the_open_group_schema(self):
        src = os.environ["ARCHIMATE_XSD_DIR"]
        with tempfile.TemporaryDirectory() as d:
            for name in ("archimate3_Model.xsd", "xml.xsd"):
                shutil.copy(os.path.join(src, name), d)
            xsd = os.path.join(d, "archimate3_Model.xsd")
            with open(xsd, encoding="utf-8") as f:
                text = f.read().replace("http://www.w3.org/2001/xml.xsd", "xml.xsd")  # no network in the test
            with open(xsd, "w", encoding="utf-8") as f:
                f.write(text)
            doc = os.path.join(d, "model.xml")
            with open(doc, "w", encoding="utf-8") as f:
                f.write(ra.to_xml(model(), "text"))
            r = subprocess.run(["xmllint", "--noout", "--nonet", "--schema", xsd, doc], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
