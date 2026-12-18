#!/usr/bin/env python3
"""Tests for the relationship-validity check (archmodel + Archi's matrix) and ground_model.py.
Stdlib only:  python3 scripts/test_model_checks.py"""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest

import archmodel
import ground_model as gm
import render_archimate as ra
import test_render_c4 as fx

HERE = os.path.dirname(os.path.abspath(__file__))


class Matrix(unittest.TestCase):
    def test_the_vendored_data_carries_its_provenance_and_licence(self):
        with open(archmodel.MATRIX_FILE, encoding="utf-8") as f:
            head = [next(f) for _ in range(4)]
        self.assertIn("MIT", head[0])
        self.assertIn("github.com/archimatetool/archi/blob/", head[1])
        self.assertTrue(os.path.isfile(os.path.join(HERE, "data", "ARCHI-LICENSE.txt")))
        with open(os.path.join(HERE, "data", "ARCHI-LICENSE.txt")) as f:
            self.assertIn("MIT License", f.read())

    def test_every_kind_in_the_vocabulary_has_a_row_in_the_matrix(self):
        sources = {s for s, _ in archmodel.matrix()}
        for kinds in archmodel.KINDS.values():
            for k in kinds:
                self.assertIn(archmodel.camel(k), sources, k)

    def test_known_pairs(self):
        self.assertEqual(sorted(archmodel.allowed_relationships("application-component", "data-object")),
                         ["access", "association"])
        self.assertIn("serving", archmodel.allowed_relationships("application-component", "business-actor"))
        self.assertIn("composition", archmodel.allowed_relationships("application-component", "application-component"))
        self.assertNotIn("composition", archmodel.allowed_relationships("application-component", "data-object"))

    def test_every_relationship_type_has_a_letter_and_association_is_always_allowed(self):
        self.assertEqual(set(archmodel.REL_LETTER), set(archmodel.REL_TYPES))
        for (s, t), letters in archmodel.matrix().items():
            self.assertIn("o", letters, (s, t))

    def test_an_invalid_relationship_is_a_warning_in_check_and_listed(self):
        text = fx.model_text(
            fx.el("app.a", "A", "application-component", "-") + fx.el("data.d", "D", "data-object", "-", layer="data"),
            fx.rel("r1", "app.a", "composition", "data.d") + fx.rel("r2", "app.a", "access", "data.d"))
        m = archmodel.parse(text)
        errors, warnings = archmodel.check(m)
        self.assertEqual(errors, [])
        self.assertTrue(any("r1" in w and "does not allow `composition`" in w for w in warnings))
        self.assertFalse(any("r2" in w and "does not allow" in w for w in warnings))
        self.assertEqual([r["id"] for r, *_ in archmodel.invalid_relationships(m)], ["r1"])

    def test_a_missing_data_file_skips_the_check(self):
        saved, archmodel._matrix = archmodel._matrix, {}
        try:
            m = archmodel.parse(fx.model_text(fx.el("a.b", "A", "application-component", "-")
                                              + fx.el("d.d", "D", "data-object", "-", layer="data"),
                                              fx.rel("r1", "a.b", "composition", "d.d")))
            self.assertEqual(archmodel.invalid_relationships(m), [])
        finally:
            archmodel._matrix = saved


class RenderArchimateRefusal(unittest.TestCase):
    def model_file(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "a.md"), "w") as f:
            f.write("x")
        p = os.path.join(d, "m.md")
        with open(p, "w") as f:
            f.write(fx.model_text(
                fx.el("app.a", "A", "application-component", "-") + fx.el("data.d", "D", "data-object", "-", layer="data"),
                fx.rel("r1", "app.a", "composition", "data.d") + fx.rel("r2", "app.a", "access", "data.d")))
        return d, p

    def test_refuses_by_default_and_writes_nothing(self):
        d, p = self.model_file()
        out = os.path.join(d, "o.xml")
        self.assertEqual(ra.main(["x", p, "-o", out]), 1)
        self.assertFalse(os.path.exists(out))

    def test_skip_invalid_omits_and_says_so_in_the_model_documentation(self):
        d, p = self.model_file()
        out = os.path.join(d, "o.xml")
        self.assertEqual(ra.main(["x", p, "--skip-invalid", "-o", out]), 0)
        with open(out) as f:
            xml = f.read()
        self.assertNotIn('identifier="r-r1"', xml)
        self.assertIn('identifier="r-r2"', xml)
        self.assertIn("Omitted as not allowed by ArchiMate 3.2: r1", xml)


NOTE = "# Gateway\n\nThe AI gateway (LiteLLM) proxies model calls. Leadership asks questions of the chat.\n"


class Grounding(unittest.TestCase):
    def test_exact_name_words_and_parentheticals(self):
        self.assertEqual(gm.grounded("AI gateway (LiteLLM)", NOTE), "name")
        self.assertEqual(gm.grounded("Leadership chat (proposed)", NOTE), "words")  # both words occur
        self.assertEqual(gm.grounded("Model calls", NOTE), "name")
        self.assertIsNone(gm.grounded("Voice layer", NOTE))

    def test_plurals_match_and_substrings_do_not(self):
        self.assertEqual(gm.grounded("Model call", NOTE), "name")
        self.assertIsNone(gm.grounded("Gate", "# Gateway\n"))  # `gate` is not the word `gateway`

    def test_code_names_with_dots_match(self):
        self.assertEqual(gm.grounded("validate.py", "Run `validate.py` first."), "name")

    def check(self, elements, rels="", note=NOTE):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "a.md"), "w") as f:
            f.write(note)
        return gm.check(archmodel.parse(fx.model_text(elements, rels)), d)

    def test_only_extracted_and_owner_stated_rows_are_checked(self):
        els = (fx.el("g.a", "Gateway", "application-service", "-")
               + fx.el("g.b", "Unmentioned thing", "application-service", "-")
               + fx.el("g.c", "Unmentioned inferred", "application-service", "-", state="inferred")
               + fx.el("g.d", "Unmentioned guess", "application-service", "-", state="assumed", src="-"))
        warnings, n = self.check(els)
        self.assertEqual(n, {"checked": 2, "ungrounded": 1, "skipped": 2})
        self.assertIn("g.b", warnings[0])

    def test_a_relationship_needs_both_ends_in_its_source(self):
        els = (fx.el("g.a", "Gateway", "application-service", "-")
               + fx.el("g.b", "Voice layer", "application-service", "-", state="inferred"))
        warnings, _ = self.check(els, fx.rel("r1", "g.a", "flow", "g.b"))
        self.assertEqual(len(warnings), 1)
        self.assertIn("'Voice layer'", warnings[0])

    def test_a_missing_source_file_is_left_to_archmodel(self):
        warnings, n = self.check(fx.el("g.a", "Gateway", "application-service", "-", src="gone.md"))
        self.assertEqual((warnings, n["checked"]), ([], 0))

    def test_the_real_self_model_is_grounded(self):
        path = os.path.join(os.path.dirname(HERE), "okf", "architecture", "okf-wiki-model.md")
        if not os.path.isfile(path):  # the template's own model is not carried to derived repos
            self.skipTest("okf/architecture/okf-wiki-model.md exists only in the template")
        warnings, n = gm.check(archmodel.load(path), os.path.dirname(path))
        self.assertEqual(warnings, [])
        self.assertGreater(n["checked"], 20)


if __name__ == "__main__":
    unittest.main()
