# A knowledge base you can check
> How we turn scattered project material into a curated corpus where every claim shows its evidence.

Notes:
Audience: non-technical. Nothing here requires knowing git, the command line, or AI tooling.
The one-sentence version: this is a small, tidy library of project knowledge where every
factual note names the evidence it rests on, says whether that evidence has actually been
checked, and tells you when it needs re-checking.

Why bother: most project knowledge lives in inboxes, decks, and people's heads. AI tools
will happily answer from all of it, confidently, with no way for you to inspect what they
leaned on. This is the opposite bet — fewer notes, each one traceable.

---

## What it is: a labelled folder of notes
> Plain text files in labelled folders. No database, no platform, no vendor.

- One note = one idea, one decision, one procedure, or one source
- Every note starts with a small "label card": title, date, status, sources, re-check date
- The layout follows the Open Knowledge Format — a public standard, so the corpus is not trapped in anyone's product
- Every edit is kept automatically: who changed what, when, and why — nothing is silently overwritten

Notes:
The label card is YAML frontmatter; OKF v0.2 (Google Cloud) requires only that it parses and
that it names a type, and specifies the provenance, verification and re-check fields we use. Reserved files index.md and log.md carry the
directory map and the dated change history.

Note types in use: concept, decision (ADR), architecture, runbook, source — plus an optional
decision-support set (option, criterion, gate, finding, risk, recommendation) for when the
job is "evaluate choices and recommend", not just "record what we know".

"Every edit is kept" = version control. Say it as an undo history with a reason attached;
nobody needs to hear the word git.

---

## The integrity rules
> The rule that makes this worth having: if a note asserts something, it names its evidence.

- **Cite, or it stays a draft.** A note that makes claims lists its sources.
- **Verification is honest, and says who.** Each check of the sources against the claims is recorded with who did it: a person, or an AI agent. Only a person's check counts as human-reviewed.
- **Claims link to the specific source**, not to a vague bibliography at the end.
- **Every note carries a re-check date.** Past it, the note is stale until someone re-reads it.
- **Nothing is invented.** A named gap beats a confident guess.

Notes:
This is the "academic integrity extension" — our addition on top of OKF, not part of the
standard. The vocabulary is deliberately borrowed from scholarship: provenance, verification,
staleness.

The point for a reader: you never have to take the corpus's word for anything. You can follow
any claim back to the thing it came from, and the status field tells you honestly how much
work has been done on it. A note that looks finished but was never checked says so.

A checking script flags the obvious failures — a claim-bearing note with no sources, an
overdue re-check date, a broken link.

---

## Source rules: how material becomes evidence
> Evidence enters through exactly one door — a source note.

- Raw material (PDFs, exports, transcripts, vendor docs) lands in a private staging area — never in the corpus
- Someone reads it and writes a one-page **source note**: full citation, what it actually says, how credible it is, and which claims rest on it
- Other notes cite the source note — **never the raw file**
- Credibility is recorded explicitly: first-hand or second-hand, who wrote it, how recent, whether anything corroborates it

Notes:
Two reasons for the single door. First, it forces someone to actually read the material before
it can be cited — you cannot cite a PDF you dumped in a folder. Second, it means the corpus
contains our assessment of a source, so a later reader gets the gist without re-reading the
original.

The source note is also where "we could not find evidence for this" gets recorded. Absence of
evidence is written down as a finding, not left as a silent hole.

---

## Licensed, private, and sensitive material
> We keep the reference and our summary. We do not keep the copy.

- The staging area is excluded from the shared repository by default — licensed and paywalled material stays there
- What enters the corpus is **our own summary plus a citation** pointing at the original, where the reader's own access rights apply
- Same door handles sensitive material: individual names and internal quotes are sanitized on the way in
- Passwords and keys are blocked from ever being committed
- Where the AI assistant runs is a deliberate choice — there is a fully local mode where nothing leaves the machine

Notes:
This is the honest answer to "can I put the vendor's licensed report in here?" — no, but you
can put in a citation and a summary you wrote, which is what a literature review does anyway.
Fair-dealing-style short quotation with attribution is fine; wholesale reproduction is not.
If in doubt, the summary carries the meaning and the citation carries the entitlement.

The staging area is deliberately per-provider ("material from X") so provenance is obvious
even before the source notes exist.

---

## How we edit, 1: Obsidian
> A free app that turns the folder into a browsable wiki — edit a note like you'd edit a document.

- Point Obsidian at the folder; notes open as normal documents, formatted and readable
- Links between notes are clickable, with backlinks and a map view showing what rests on what
- Nothing is locked in — it is still just text files, and any editor works
- Best for: writing new notes, browsing what exists, and spotting the gaps

Notes:
Obsidian is a local app, not a cloud service — the files stay on the machine. We deliberately
use ordinary Markdown links rather than Obsidian's own link style so the notes stay readable
outside Obsidian and by other tools.

For a non-technical contributor this is the whole interface: a folder of documents that
happen to link to each other. The map view is the demo that lands — one glance shows which
claims are load-bearing and which notes are orphaned.

---

## How we edit, 2: comments in the documents
> Don't want to edit? Comment. The assistant makes the change and shows its work.

- Leave a margin note right in the document: *"out of date"*, *"source for this?"*, *"say this in plain English"*
- The AI assistant reads the comments, makes the edits, cites what it used, and clears the comment
- Or comment on a proposed change instead, if you'd rather review than write
- Every change is attributable, and the assistant cannot quietly promote a note to "verified" — a human does that

Notes:
This is the review path for people who will never open the editor. It behaves like margin
comments and track-changes: the reviewer says what is wrong; someone else does the work; the
reviewer sees what came back.

Convention to agree on: a comment marker Obsidian hides on render, so review chatter never
shows up in the published note. Worth writing this down in the operating manual — right now
it is practice, not documented rule.

The guardrail that matters: roles are separated. The assistant that writes is not the one that
signs off. A read-only checker verifies the provenance and cannot edit what it checks.

---

## Pictures follow rules too
> A diagram is a claim. It gets the same discipline as a sentence.

- **Colour means one thing only — who owns it.** Never status, never severity, so nobody has to ask "does red mean *bad*, or mean *team B*?"
- **Never colour alone.** Roughly one man in twelve cannot separate red from green; every colour is paired with a shape, label, or line style, and every diagram must survive being printed in black and white
- **A fixed shape lexicon**, decided once and reused: box = a component, rounded = a boundary, diamond = a decision point; solid line = how it works today, dashed = proposed, dotted = out of scope
- **Strength is written, not shaded**: ✓ strong / ~ partial / ✗ weak, and "now / next / later" for phasing

Notes:
The house rules live in the corpus as a note of their own — visual-vocabulary — so they are
citable and arguable like anything else. It is honestly marked draft: the accessibility
claims are stated as house rules and have not yet been backed by a formal standards source.

Why "colour = ownership only" earns its place: it is the single rule that removes the most
ambiguity from a systems diagram, and it survives greyscale printing, projector colour
shift, and colour-blind readers all at once.

---

## The visual idiom
> Sparse, native, and generated — never a screenshot of something that lives elsewhere.

- The look is deliberately plain: white fills, hairline rules, thin accent bars, colour used only where it carries meaning
- A small reusable kit — arrows, number badges, chips, stat tiles, accent-bar cards, spectrum axes, quadrant plots — so every deck reads as one system
- Diagrams start as a few lines of text in the note, and are **regenerated**, never hand-tweaked
- Same contract as the decks: **no fact ever lives only inside a picture**

Notes:
The tiered pipeline: Mermaid text in the note first (it version-controls and diffs cleanly);
generated SVG when a diagram outgrows Mermaid; native shapes on the slide for the final deck.
Regenerate at every tier — the moment you nudge the output by hand, it forks from the note
and the corpus quietly stops being true.

This deck is the demonstration: everything you are looking at was drawn from a text file
against our branded template, so re-running the build reproduces it exactly.

---

## What comes out of it
> A corpus that answers questions with its receipts attached — and renders into whatever you need to hand someone.

- Notes that a newcomer, an auditor, or a future agent can read cold and trust
- A recommendation handed over **for reaction, not rubber-stamp**: a phased path plus the choices still genuinely open
- Slide decks generated from the notes, so no fact ever lives only inside a deck
- An assistant you can ask questions of, which answers only from the notes — and names them
- To start on a new effort: copy the template, describe the effort, start writing

Notes:
This deck itself was generated from a Markdown file by the deck builder — same contract as
everything else: the text is the source of record, the slides are a render of it. Edit the
Markdown and rebuild rather than tweaking a slide, or the deck forks from the truth.

The assistant answers with the notes it used and their status — and declines rather than
inventing a citation when the corpus does not cover the question. That decline is a feature:
it tells you where to do the next piece of work.
