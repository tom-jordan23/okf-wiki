#!/usr/bin/env python3
"""Tests for archmodel.py and render_c4.py. Stdlib only:  python3 scripts/test_render_c4.py"""
from __future__ import annotations

import os
import re
import tempfile
import unittest

import archmodel
import render_c4

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "okf", "templates", "architecture-model.md")

EL = "| id | name | layer | kind | c4 | description | source | claim | state | confidence |\n|---|---|---|---|---|---|---|---|---|---|\n"
RE_ = "| id | from | type | to | label | source | claim | state | confidence |\n|---|---|---|---|---|---|---|---|---|\n"
CO = "| layer | coverage | evidence | note |\n|---|---|---|---|\n"


def model_text(elements="", relationships="", coverage="", title="Demo"):
    return (f"---\ntype: architecture\ntitle: \"{title}\"\n---\n\n# Architecture model: {title}\n\n"
            f"## Elements\n\n{EL}{elements}\n## Relationships\n\n{RE_}{relationships}\n"
            f"## Layer coverage\n\n{CO}{coverage}\n## Gaps and assumptions\n\ntext\n")


def el(i, name, kind, c4, layer="application", state="extracted", src="a.md", desc="d"):
    return f"| {i} | {name} | {layer} | {kind} | {c4} | {desc} | {src} | claim | {state} | medium |\n"


def rel(i, a, t, b, label="uses", state="extracted", src="a.md"):
    return f"| {i} | {a} | {t} | {b} | {label} | {src} | claim | {state} | medium |\n"


FULL_EL = (
    el("user.reader", "Reader", "business-actor", "person", layer="business")
    + el("sys.wiki", "Wiki", "application-component", "system")
    + el("app.web", "Web UI", "application-component", "container")
    + el("app.api", "API", "application-component", "container", state="assumed", src="-")
    + el("app.router", "Router", "application-component", "component")
    + el("ext.llm", "LLM", "application-service", "external")
    + el("data.note", "Note", "data-object", "-", layer="data")
)
FULL_REL = (
    rel("r1", "sys.wiki", "composition", "app.web", "")
    + rel("r2", "sys.wiki", "composition", "app.api", "")
    + rel("r3", "app.api", "composition", "app.router", "")
    + rel("r4", "user.reader", "serving", "app.web", "Reads notes")
    + rel("r5", "app.web", "flow", "app.api", "Calls", state="assumed", src="-")
    + rel("r6", "app.api", "flow", "ext.llm", 'Asks "why"')
    + rel("r7", "app.api", "access", "data.note", "Reads")
)


def load(text):
    return archmodel.parse(text)


class Parse(unittest.TestCase):
    def test_rows_are_read_by_column_name(self):
        m = load(model_text(el("a.b", "A", "application-component", "system")))
        self.assertEqual(m["title"], "Demo")
        self.assertEqual(m["elements"][0]["name"], "A")
        self.assertEqual(m["elements"][0]["c4"], "system")

    def test_wrong_header_is_refused(self):
        text = model_text().replace("| id | name |", "| id | label |", 1)
        with self.assertRaises(archmodel.ModelError):
            load(text)

    def test_a_ragged_row_is_refused(self):
        with self.assertRaises(archmodel.ModelError):
            load(model_text("| a.b | A | application | application-component |\n"))

    def test_a_missing_section_is_refused(self):
        with self.assertRaises(archmodel.ModelError):
            load("---\ntype: architecture\n---\n# x\n## Elements\n")

    def test_the_empty_template_parses(self):
        with open(TEMPLATE, encoding="utf-8") as f:
            m = load(f.read())
        self.assertEqual((m["elements"], m["relationships"], m["coverage"]), ([], [], []))


class Check(unittest.TestCase):
    def check(self, elements="", relationships="", coverage=""):
        return archmodel.check(load(model_text(elements, relationships, coverage)))

    def test_a_clean_model_has_no_errors(self):
        errors, _ = self.check(FULL_EL, FULL_REL)
        self.assertEqual(errors, [])

    def test_duplicate_and_bad_ids(self):
        errors, _ = self.check(el("a.b", "A", "application-component", "system") * 2 + el("Bad Id", "B", "application-component", "-"))
        self.assertTrue(any("duplicate element id" in e for e in errors))
        self.assertTrue(any("must match" in e for e in errors))

    def test_kind_must_belong_to_the_layer_but_cross_cutting_takes_any(self):
        errors, _ = self.check(el("a.b", "A", "node", "-", layer="application"))
        self.assertTrue(any("not valid in layer" in e for e in errors))
        errors, _ = self.check(el("a.b", "A", "requirement", "-", layer="cross-cutting"))
        self.assertEqual(errors, [])

    def test_dangling_relationship_ends(self):
        errors, _ = self.check(el("a.b", "A", "application-component", "-"), rel("r1", "a.b", "flow", "ghost"))
        self.assertTrue(any("'ghost' is not an element id" in e for e in errors))

    def test_extracted_needs_a_source_but_assumed_does_not(self):
        errors, _ = self.check(el("a.b", "A", "application-component", "-", src="-"))
        self.assertTrue(any("needs a source note" in e for e in errors))
        errors, _ = self.check(el("a.b", "A", "application-component", "-", src="-", state="assumed"))
        self.assertEqual(errors, [])

    def test_source_must_resolve_when_a_base_dir_is_given(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "a.md"), "w").close()
            m = load(model_text(el("a.b", "A", "application-component", "-") + el("a.c", "C", "application-component", "-", src="gone.md")))
            errors, _ = archmodel.check(m, d)
        self.assertEqual(len(errors), 1)
        self.assertIn("gone.md", errors[0])

    def test_orphan_elements_and_coverage_mismatches_are_warnings_only(self):
        errors, warnings = self.check(el("a.b", "A", "application-component", "-"),
                                      coverage="| application | absent | none | |\n")
        self.assertEqual(errors, [])
        self.assertTrue(any("no relationships" in w for w in warnings))
        self.assertTrue(any("`absent` but has 1" in w for w in warnings))

    def test_template_vocabulary_matches_the_code(self):
        """The template is what authors read; drift between it and archmodel.py is a bug."""
        with open(TEMPLATE, encoding="utf-8") as f:
            text = f.read()
        tokens = lambda line: re.findall(r"`([^`]+)`", line)
        def bullet(label):
            return next(l for l in text.split("\n") if l.lstrip("- ").startswith(f"**{label}"))
        self.assertEqual(tokens(bullet("layer:"))[0].split(" | "), list(archmodel.LAYERS))
        self.assertEqual(tokens(bullet("c4**"))[-1].split(" | "), list(archmodel.C4))
        self.assertEqual(tokens(bullet("relationship type:"))[0].split(), list(archmodel.REL_TYPES))
        self.assertEqual(tokens(bullet("confidence:"))[0].split(" | "), list(archmodel.CONFIDENCE))
        states = [t for t in tokens(bullet("state:")) if t in archmodel.STATES]
        self.assertEqual(states, list(archmodel.STATES))
        cov = text.split("`coverage`:", 1)[1].split(".", 1)[0]
        self.assertEqual(tokens(cov)[0].split(" | "), list(archmodel.COVERAGE))
        for layer, kinds in archmodel.KINDS.items():
            line = next(l for l in text.split("\n") if l.strip().startswith(f"- {layer}:"))
            self.assertEqual(tokens(line)[0].split(), list(kinds), layer)


class Dsl(unittest.TestCase):
    def setUp(self):
        self.model = load(model_text(FULL_EL, FULL_REL))
        self.dsl = render_c4.to_dsl(self.model, "text")

    def test_hierarchy_nests_containers_and_components(self):
        d = self.dsl
        self.assertRegex(d, r'sys_wiki = softwareSystem "Wiki"')
        self.assertLess(d.index("sys_wiki = "), d.index("app_web = "))
        self.assertLess(d.index("app_api = "), d.index("app_router = "))
        self.assertIn("component", d)

    def test_only_c4_elements_are_drawn(self):
        self.assertNotIn("data_note", self.dsl)
        self.assertIn("1 relationship(s) not drawn", self.dsl)

    def test_arrows_skip_nesting_and_keep_labels_escaped(self):
        d = self.dsl
        self.assertIn('user_reader -> app_web "Reads notes"', d)
        self.assertIn('app_api -> ext_llm "Asks \\"why\\""', d)
        self.assertNotIn("sys_wiki -> app_web", d)

    def test_assumed_is_tagged_and_external_is_tagged(self):
        d = self.dsl
        self.assertRegex(d, r'app_api = container "API" "d" \{\n\s+tags "Assumed"')
        self.assertRegex(d, r'ext_llm = softwareSystem "LLM" "d" \{\n\s+tags "External"')
        self.assertIn('app_web -> app_api "Calls" "" "Assumed"', d)

    def test_provenance_travels_as_properties(self):
        self.assertIn('"source" "a.md"', self.dsl)
        self.assertIn('"model-id" "app.web"', self.dsl)

    def test_views_are_declared_per_level(self):
        d = self.dsl
        self.assertIn('systemContext sys_wiki "ctx_sys_wiki"', d)
        self.assertIn('container sys_wiki "cont_sys_wiki"', d)
        self.assertIn('component app_api "comp_app_api"', d)
        self.assertNotIn("component app_web", d)

    def test_braces_balance_and_output_is_deterministic(self):
        self.assertEqual(self.dsl.count("{"), self.dsl.count("}"))
        self.assertEqual(self.dsl, render_c4.to_dsl(self.model, "text"))

    def test_a_lone_container_goes_in_the_only_system(self):
        m = load(model_text(el("s.a", "S", "application-component", "system") + el("c.a", "C", "application-component", "container")))
        self.assertRegex(render_c4.to_dsl(m), r"s_a = softwareSystem.*\n(?:.*\n)*?\s+c_a = container")

    def test_ambiguous_parents_are_an_error_not_a_guess(self):
        two = el("s.a", "S1", "application-component", "system") + el("s.b", "S2", "application-component", "system") + el("c.a", "C", "application-component", "container")
        with self.assertRaises(render_c4.RenderError):
            render_c4.to_dsl(load(model_text(two)))
        orphan = el("c.a", "C", "application-component", "container") + el("k.a", "K", "application-component", "component")
        with self.assertRaises(render_c4.RenderError) as ctx:
            render_c4.to_dsl(load(model_text(orphan)))
        self.assertIn("component 'k.a'", str(ctx.exception))

    def test_identifiers_are_safe_and_unique(self):
        used = set()
        a, b, c = (render_c4.ident(x, used) for x in ("a.b", "a-b", "1x"))
        self.assertEqual((a, b, c), ("a_b", "a_b_2", "e_1x"))


class Mermaid(unittest.TestCase):
    def test_context_and_container_diagrams(self):
        m = render_c4.to_mermaid(load(model_text(FULL_EL, FULL_REL)))
        self.assertIn("C4Context", m)
        self.assertIn("C4Container", m)
        self.assertIn('Person(user_reader, "Reader", "d")', m)
        self.assertIn('System_Ext(ext_llm, "LLM", "d")', m)
        self.assertIn('System_Boundary(sys_wiki_b, "Wiki")', m)
        self.assertIn("Asks 'why'", m)  # a double quote cannot appear inside a Mermaid string
        context = m.split("C4Container")[0]
        self.assertIn('Rel(user_reader, sys_wiki, "Reads notes")', context)  # lifted from the container
        self.assertIn('Rel(sys_wiki, ext_llm, "Asks \'why\'")', context)
        self.assertNotIn("app_web", context)


class Cli(unittest.TestCase):
    def test_errors_stop_the_render(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.md")
            with open(p, "w") as f:
                f.write(model_text(el("a.b", "A", "application-component", "-", src="-"), ""))
            self.assertEqual(render_c4.main(["x", p]), 1)

    def test_a_good_model_writes_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = os.path.join(d, "m.md"), os.path.join(d, "out.dsl")
            with open(os.path.join(d, "a.md"), "w") as f:
                f.write("x")
            with open(p, "w") as f:
                f.write(model_text(FULL_EL.replace("a.md", "a.md"), FULL_REL))
            self.assertEqual(render_c4.main(["x", p, "-o", out]), 0)
            with open(out) as f:
                self.assertTrue(f.read().startswith("// Generated by"))


if __name__ == "__main__":
    unittest.main()
