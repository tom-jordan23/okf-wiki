# preso/ — decks from Markdown

An **optional** presentation tier: build leadership decks from Markdown, deterministically.
It is a sibling to `docs/` (a publish surface), lives **outside** the `okf/` bundle, and
carries no OKF frontmatter. Delete this whole directory if you don't present.

## The contract

1. **The Markdown is the source of record.** One `.md` per deck holds the speaker script
   (BLUF on each slide face; the precise, caveated version in the notes). `build_pptx.py`
   *mirrors* it — it never becomes a second source of truth. Change content in the `.md`
   and re-run the build.
2. **Every slide claim traces back to an `okf/` note.** A deck is a rendering of the
   knowledge base, not new knowledge. If a slide asserts something, the note it rests on
   exists and is linked from the speaker script.
3. **Decks are generated, never hand-edited.** No fact lives only inside a `.pptx`. If you
   tweak a slide in PowerPoint, you've forked the source — put the change in the `.md`.

## Use

```sh
pip install -r preso/requirements.txt     # one third-party dep: python-pptx
cd preso
./build.sh                                # build every *.md in this dir
./build.sh example-recommendation         # build one deck
```

`build.sh` prints an actionable message (and exits cleanly) if `python-pptx` or a branded
template is missing — the rest of the repo stays dependency-free; only deck-building needs
the dep.

## Branded templates (optional)

Drop an org-branded `.pptx`/`.potx` in `preso/templates/` and point the builder at it. Those
files are **git-ignored** (they're often proprietary) — symlink yours in, or commit only a
neutral house template you own. The builder works with no template at all (plain slides).

`build_branded_deck.py` is a second, **styled** builder over the same deck format: it renders
onto your branded template and applies a house idiom (accent tick + hairline rule under each
title, a single accent colour, theme fonts inherited from the template). It reads the
identical Markdown, so the `.md` is still the source of record.

```sh
python3 build_branded_deck.py <deck>.md \
    [--template templates/<branded>.pptx] [--source-line "…"] [--badge "…"]
```

With no `--template` it uses the single template in `templates/`, and says so if there is
none or more than one.

To adopt it, edit the **`BRAND` block** at the top of the file — accent colour, neutrals,
your template's layout indices, and the content geometry. That block is the only
org-specific part; the rest of the file is generic. Or delete the file and use
`build_pptx.py` for unbranded slides.

Output is named `<deck>.<brand>.pptx` after the template it was built on. That shape is
**git-ignored**: the rendered file embeds the branded template's assets, so it stays local
and is rebuilt from the `.md` rather than committed.

## Files

```text
preso/
  README.md                    this file
  requirements.txt             python-pptx (the only third-party dep in the repo)
  build.sh                     wrapper: dep/template checks, renders <deck>.md -> <deck>.pptx
  build_pptx.py                the deterministic builder (python-pptx)
  build_branded_deck.py        styled builder: same deck format, onto a branded template
  example-recommendation.md    a domain-neutral worked deck (delete with the other examples)
  curated-corpus-overview.md   what this repo is + how it's used (non-technical, 10 slides)
  templates/                   branded .pptx/.potx go here (git-ignored)
```
