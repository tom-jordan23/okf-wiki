#!/usr/bin/env python3
"""Render a preso/-format Markdown speaker-script onto an org-branded .pptx template.

Consumes exactly the deck format preso/build_pptx.py defines (title block, '---' slide
separators, '## heading', '> BLUF', '- bullets', 'Notes:' speaker notes), so the Markdown
stays the single source of record.

The branded template supplies the master, theme fonts, and any logo/crest; this builder
adds the house idiom on top — an accent tick continuing as a hairline rule under each
title, ink body text, and accent colour used only where it carries meaning.

To adopt it for your organisation, edit the BRAND block below and drop your template in
preso/templates/ (git-ignored). Nothing else in the file is org-specific.

Usage:
    python3 build_branded_deck.py <deck.md> [--template <branded.pptx>] [--out <x.pptx>]
                                            [--source-line "…"] [--badge "…"]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

TEMPLATE_DIR = Path(__file__).parent / "templates"

# ══════════════════════════════════════════════════════════════════════════
# BRAND — the only org-specific block. Edit these for your organisation.
# ══════════════════════════════════════════════════════════════════════════
# Palette. ACCENT is the one brand colour; the rest are neutrals. Colour is
# used sparingly and never as the sole carrier of meaning — see the visual
# vocabulary note (okf/concepts/visual-vocabulary.md).
ACCENT = RGBColor(0xC5, 0x05, 0x0C)   # brand accent: titles on the cover, ticks, BLUF
INK = RGBColor(0x1A, 0x25, 0x40)      # body text
GREY = RGBColor(0x4A, 0x57, 0x77)     # secondary text
RULE = RGBColor(0xD8, 0xDB, 0xE2)     # hairline separators
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

# Layout indices into your template's slide masters. VERIFY THESE against your
# own template — they differ per template. To list them:
#   python3 -c "from pptx import Presentation; \
#       print([(i, l.name) for i, l in enumerate(Presentation('t.pptx').slide_layouts)])"
L_TITLE_SLIDE = 1
L_BLANK = 7

# Content geometry, in inches, for a 13.333 x 7.5 (16:9) slide.
X0 = 0.6    # left margin
CW = 12.1   # content width
# ══════════════════════════════════════════════════════════════════════════


# ── parsing (mirrors preso/build_pptx.py) ──────────────────────────────────
def parse_deck(text: str):
    blocks, current = [], []
    for line in text.splitlines():
        if line.strip() == "---":
            blocks.append(current)
            current = []
        else:
            current.append(line)
    blocks.append(current)

    slides = []
    deck_title, deck_subtitle, deck_notes = "Untitled deck", "", ""
    for i, block in enumerate(blocks):
        heading, bluf, bullets, body, notes = "", "", [], [], []
        in_notes = False
        for raw in block:
            line = raw.rstrip()
            if not line.strip():
                if in_notes and notes:
                    notes.append("")
                continue
            if line.strip() == "Notes:":
                in_notes = True
                continue
            if in_notes:
                notes.append(line.strip())
            elif line.startswith("## "):
                heading = line[3:].strip()
            elif line.startswith("# "):
                heading = line[2:].strip()
            elif line.startswith("> "):
                bluf = (bluf + " " + line[2:].strip()).strip()
            elif line.startswith(("- ", "* ")):
                bullets.append(line[2:].strip())
            else:
                body.append(line.strip())

        notes_text = "\n".join(notes).strip()
        if i == 0:
            deck_title = heading or deck_title
            deck_subtitle = bluf or " ".join(body)
            deck_notes = notes_text
            continue
        if not (heading or bullets or body or notes):
            continue
        slides.append({"heading": heading, "bluf": bluf, "bullets": bullets,
                       "body": body, "notes": notes_text})
    return deck_title, deck_subtitle, deck_notes, slides


def split_markup(text: str):
    """['**bold**', '*em*', plain] -> [(text, bold, italic), ...]"""
    segs = []
    for piece in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not piece:
            continue
        strong = piece.startswith("**")
        em = piece.startswith("*") and not strong
        segs.append((piece.strip("*") if (strong or em) else piece, strong, em))
    return segs or [(text, False, False)]


# ── low-level helpers ──────────────────────────────────────────────────────
def _set_bullet(p, char="•"):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        el = pPr.find(qn(tag))
        if el is not None:
            pPr.remove(el)
    pPr.set("marL", str(Inches(0.28)))
    pPr.set("indent", str(-Inches(0.28)))
    bu = etree.SubElement(pPr, qn("a:buChar"))
    bu.set("char", char)


def _clear_bullet(p):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        el = pPr.find(qn(tag))
        if el is not None:
            pPr.remove(el)
    etree.SubElement(pPr, qn("a:buNone"))


def rich_para(tf, segments, *, size=12, color=INK, bullet=False, align=None,
              space_after=None, first=False):
    if first and tf.paragraphs and not tf.paragraphs[0].runs:
        p = tf.paragraphs[0]
    else:
        p = tf.add_paragraph()
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.space_after = Pt(space_after)
    _set_bullet(p) if bullet else _clear_bullet(p)
    if isinstance(segments, str):
        segments = [(segments, False, False)]
    for seg in segments:
        text, bold = seg[0], seg[1]
        italic = seg[2] if len(seg) > 2 else False
        seg_color = seg[3] if len(seg) > 3 else None
        run = p.add_run()
        run.text = text
        run.font.bold = bold
        run.font.italic = italic
        run.font.size = Pt(size)
        run.font.color.rgb = seg_color if seg_color is not None else color
    return p


def add_textbox(slide, x, y, w, h, *, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(0)
    tf.vertical_anchor = anchor
    return tf


def add_box(slide, x, y, w, h, text="", *, fill=None, line=None, line_width=1.4,
            font_size=12, font_color=None, bold=False, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(8)
    tf.margin_top = tf.margin_bottom = Pt(5)
    tf.vertical_anchor = anchor
    if text:
        rich_para(tf, [(text, bold, False)], size=font_size,
                  color=font_color or INK, align=align, first=True)
    return shape


def add_speaker_notes(slide, text):
    if not text:
        return
    nf = slide.notes_slide.notes_text_frame
    nf.clear()
    for para in text.strip().split("\n\n"):
        p = nf.add_paragraph()
        p.text = " ".join(para.split())


def remove_all_placeholders(slide):
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)


def fresh_presentation(template: Path):
    prs = Presentation(str(template))
    while len(prs.slides) > 0:
        rId = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(rId)
        del prs.slides._sldIdLst[0]
    return prs


# ── slide patterns ─────────────────────────────────────────────────────────
def cover(prs, title, subtitle, notes, source_line, badge):
    slide = prs.slides.add_slide(prs.slide_layouts[L_TITLE_SLIDE])
    remove_all_placeholders(slide)
    tf = add_textbox(slide, X0, 2.3, 12.0, 1.6)
    rich_para(tf, [(title, True)], size=40, color=ACCENT, first=True)
    # the Title Slide layout already carries a cardinal rule here — don't double it
    tf = add_textbox(slide, X0, 4.15, 12.0, 0.9)
    rich_para(tf, split_markup(subtitle), size=20, color=INK, first=True)
    if source_line:
        tf = add_textbox(slide, X0, 5.15, 12.0, 0.5)
        rich_para(tf, [(source_line, False, True)], size=12.5, color=GREY, first=True)
    if badge:
        add_box(slide, X0, 5.8, 4.6, 0.4, badge, fill=WHITE, line=ACCENT,
                line_width=1.1, font_size=11.5, font_color=ACCENT, bold=True,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    add_speaker_notes(slide, notes)
    return slide


def content_slide(prs, title, *, title_size=25):
    """Title + the signature rule: a short accent tick continuing as a
    hairline grey rule across the content width."""
    slide = prs.slides.add_slide(prs.slide_layouts[L_BLANK])
    remove_all_placeholders(slide)
    tf = add_textbox(slide, X0, 0.42, CW + 0.15, 0.72)
    rich_para(tf, [(title, True)], size=title_size, color=INK, first=True)
    add_box(slide, X0, 1.18, 1.15, 0.024, fill=ACCENT)
    add_box(slide, X0 + 1.15, 1.18, CW - 1.15, 0.014, fill=RULE)
    return slide


def build_content(prs, s):
    slide = content_slide(prs, s["heading"])
    y = 1.5
    if s["bluf"]:
        tf = add_textbox(slide, X0, y, CW, 0.8)
        rich_para(tf, split_markup(s["bluf"]), size=15, color=ACCENT,
                  first=True)
        for run in tf.paragraphs[0].runs:
            run.font.bold = True
        y += 0.62 if len(s["bluf"]) < 96 else 0.95

    lines = s["bullets"] + s["body"]
    if lines:
        size = 14 if len(lines) <= 4 else 13
        tf = add_textbox(slide, X0, y + 0.18, CW, 7.5 - y - 0.7)
        for i, line in enumerate(lines):
            rich_para(tf, split_markup(line), size=size, bullet=True,
                      space_after=11, first=(i == 0))
    add_speaker_notes(slide, s["notes"])
    return slide


def resolve_template(explicit: str | None):
    """Return the template to build on: the one given, else the single template in
    preso/templates/. Ambiguity and absence are both errors with a usable message."""
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise SystemExit(f"error: branded template not found: {explicit}")
        return path

    found = sorted(p for p in TEMPLATE_DIR.glob("*.p[po]t*x") if p.is_file())
    if not found:
        raise SystemExit(
            f"error: no branded template in {TEMPLATE_DIR}/.\n"
            "       Drop (or symlink) your org's .pptx/.potx there — those files are\n"
            "       git-ignored — or pass --template. See preso/README.md.\n"
            "       For unbranded slides, use build_pptx.py instead."
        )
    if len(found) > 1:
        names = ", ".join(p.name for p in found)
        raise SystemExit(f"error: several templates in {TEMPLATE_DIR}/ ({names}); "
                         "pick one with --template.")
    return found[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("deck")
    ap.add_argument("--out")
    ap.add_argument("--template", help="branded .pptx/.potx (default: the one in templates/)")
    ap.add_argument("--source-line", default="")
    ap.add_argument("--badge", default="")
    args = ap.parse_args()

    if not os.path.isfile(args.deck):
        sys.stderr.write(f"error: no such deck file: {args.deck}\n")
        return 2
    template = resolve_template(args.template)

    with open(args.deck, encoding="utf-8") as f:
        title, subtitle, title_notes, slides = parse_deck(f.read())

    prs = fresh_presentation(template)
    cover(prs, title, subtitle, title_notes, args.source_line, args.badge)
    for s in slides:
        build_content(prs, s)

    # Default output carries a brand suffix (<deck>.<brand>.pptx), taken from the
    # template's name — it embeds the template's assets, and .gitignore keeps that
    # shape out of the repo.
    brand = template.stem.split("-")[0]
    out = args.out or f"{os.path.splitext(args.deck)[0]}.{brand}.pptx"
    prs.save(out)
    print(f"built {out}  ({len(slides) + 1} slides, template={template.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
