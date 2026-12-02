---
name: slides-html
description: >-
  Build, import and restyle HTML slide decks: a single self-contained file on
  a fixed 1920×1080 stage that scales to any screen, zero dependencies, driven
  by reusable design-system files (palette with accent discipline, type scale
  in stage pixels, components, slide-type recipes). Use whenever the user
  wants a presentation, deck, slides, a talk outline turned into slides, a
  PPTX/PDF deck converted to HTML, a deck restyled ("make it look like my
  other deck", "in the nightsky style"), a design system extracted from an
  existing deck (colors, fonts, slide types) so future decks look the same, a
  PDF or per-slide images exported from an HTML deck, an HTML deck reviewed
  or fixed (overflow, layout, fonts, a half-empty slide), or a cast of
  characters placed on slides and integrated with the slide's own elements
  ("put the cat on this slide", "add the duck mascot", "a character peeking
  from behind the code"). Ships a working deck skeleton, the nightsky-java
  design system, an example cast of characters (cut-outs and their
  component), a layout-metrics pass and a PDF exporter — do not rewrite these
  from scratch. Also triggers on the equivalent phrases in other languages.
---

# slides-html

Decks are single HTML files with inline CSS/JS, authored on a fixed 1920×1080
stage that scales as a whole to any screen (letterbox, never reflow). Assets
(images, local fonts) sit in a sibling `assets/` folder. Decks live under one
root the user chooses (`DECKS_ROOT`, for example `~/slides-html`), one folder
per deck: `$DECKS_ROOT/decks/<slug>/index.html`.

Design comes from a **design system** file (`references/design-systems/*.md`):
palette with accent discipline, type scale in stage pixels, card/canvas CSS,
components, slide-type recipes and do/don'ts. `nightsky-java` is the bundled
house style for code-heavy tech talks (extracted from a real 47-card
conference deck). Read each system's frontmatter to choose; read the whole
file before generating.

Method and base files come from `zarazhangrui/frontend-slides` (MIT, see
`references/LICENSE-frontend-slides.txt`), adapted: no hosting step, design
systems instead of ad-hoc previews when a house style exists, metrics-first
browser verification.

## 0. Detect the mode

| The user wants…                                          | Mode                | Go to |
| -------------------------------------------------------- | ------------------- | ----- |
| a new deck from a topic, notes or a markdown outline     | **Generate**        | §1    |
| a PPTX or PDF converted                                  | **Import file**     | §4    |
| "make it look like deck X" / "extract the style"         | **Design system**   | §5    |
| changes to an existing HTML deck                         | **Enhance**         | §6    |
| a PDF / images of a deck                                 | **Export**          | §7    |

## 1. Generate: brief

Ask everything at once (one message, or the structured-question UI if there is
one): purpose and audience, language of the slides, length, whether content
exists (outline file, notes, rough bullets, topic only), density (speaker-led:
one idea per slide, 1–3 bullets; reading-first: self-contained slides, 4–8
bullets), and images available (folder path, or none).

If the user already named a design system or said "like my other deck", skip
the style round. Otherwise offer three one-slide previews (§2). Do not ask
about inline editing, sharing or export up front.

When content comes from a document (talk notes, an article, a README), read
it fully and build the slide outline from its headings; confirm the outline
in one message (slide number, title, type from the design system's table)
before writing HTML. Outlines longer than 25 slides get a section structure
with "shout"/section slides between parts.

## 2. Style round (only when no design system is chosen)

Generate three real title slides for this deck into `decks/<slug>/.previews/`
(style-a/b/c.html): one from a design system in `references/design-systems/`,
one safe preset from `references/style-presets.md`, one wildcard designed for
the brief. Never print internal labels ("option A", "preview", template names)
on the slide. Show them to the user (§9: a hosted link when the reviewer is
not at this machine) and ask which one, or "mix".

Design-system slot first: an existing system means consistency across talks,
which is what a speaker with a recurring audience needs more than novelty.

## 3. Generate: build the deck

1. Copy `assets/deck-skeleton.html` to `decks/<slug>/index.html`. Keep every
   block marked `KEEP` (stage CSS, reveal animation, controller). Replace the
   `THEME` block and the `DESIGN SYSTEM` components with the chosen system's
   CSS. Copy the system's background/logo assets into `decks/<slug>/assets/`
   (nightsky-java: `assets/nightsky-bg-navy.jpg` from this skill → `assets/bg-navy.jpg`).
   When the talk has a cast (the example cats, the duck, another character),
   copy the files it uses from `assets/mascots/` into `assets/` and place them
   with the `CAST` component on the edge of a block, never as a photo in a
   corner: read `references/cast.md` first.
   Any image the deck needs that does not exist yet (a new pose, a new
   character, section art, a cover illustration) follows
   `references/visual-assets.md`: load the `consistent-visual-generation`
   skill and generate from the character's library, never from a loose
   prompt; diagrams and anything with words are drawn as SVG or HTML.
   Images are sized for their slot at 2× (full-bleed 1920px wide, a column
   photo 1200px) and saved as JPEG q82 or WebP; no PNG for photos or
   gradients. The deck folder without its PDF stays under 4 MB, because
   every image loads before the first slide shows.
2. Write slides in outline order. Each `<section class="slide" data-label="…">`
   is one slide type from the system's table; put content blocks in `.reveal`
   for the staggered entrance. Comment each slide with `<!-- N. TYPE — title -->`.
3. Code on slides is real code: read it from the project or the source notes,
   trim to the lines that carry the point, keep comments that explain the why.
   Highlight tokens with the `pre.code` span classes.
4. Speaker notes go in an HTML comment at the end of each slide
   (`<!-- notes: … -->`), never on the slide.
5. Fit and fill. Fit: nothing scrolls, nothing overflows the card, nothing
   overlaps. If a code block does not fit at the system's minimum code size,
   split it into two slides with the same title (the reference deck does this
   six times). If a table has more than 8 rows, split or summarize.
   Fill: nothing piles up at the top either. On a titled slide the body goes
   inside `.grow` and is sized to the height it has (larger code size, `.lg`
   tables and boxes, stretched columns): at least 75% of the height under the
   title is covered and the rest is split above and below. The design system
   file has the table of what fills the card for each kind of body. When the
   deck comes from a PDF or PPTX, the source layout is the reference for
   proportions: put every source page beside its HTML slide and fix each
   slide where the HTML is emptier, smaller, in a different order, or missing
   an element (a table or diagram that was an image in the source is redrawn
   in HTML or SVG, never dropped).
6. Verify in the browser (§8): every slide at 1920×1080, then one narrow
   viewport to confirm letterboxing. Check `scrollHeight <= clientHeight` on
   every `.card`, that no two absolutely positioned panels intersect, and that
   no titled slide leaves more than 25% of the card's inner height empty under
   its last block.
7. Write `decks/<slug>/README.md`: talk, date, design system, source content
   path, and how to regenerate. If the decks root keeps an index README, add
   the deck to its table.

Density and slide count: speaker-led talks run about one slide per minute of
talk, with code slides counting double because they need narration; reading
decks can be a third of that.

## 4. Import PPTX / PDF

`python scripts/extract-pptx.py deck.pptx out/` (needs `python-pptx`) gives
per-slide text, images and notes. For PDF, render pages with `pymupdf` and
read the text layer. Present the extracted outline, pick a design system (§2),
then generate (§3) preserving order, images and notes.

## 5. Design system: extract or author

Read `references/design-systems/README.md`. Extraction is mostly measuring:
theme colors, computed type sizes scaled to 1920, actual column ratios,
components, one reference render per slide type. Save as
`references/design-systems/<slug>.md` in this skill, keep a copy with 12–15
`ref-slide-NN.png` renders under `$DECKS_ROOT/design-systems/<slug>/`, and
list it in the decks-root README.

## 6. Enhance an existing deck

Read the deck fully first. Adding content is the main risk: count what the
slide already holds against the density it was designed for, and split into a
continuation slide instead of shrinking type. After any change, re-verify (§8)
and keep the `KEEP` blocks intact. A deck is a snapshot of the skeleton at the
time it was generated: if the skeleton has since gained a fix (print rule,
hashchange, a new component), port only what the deck needs, and do not
retrofit the controller unless navigation is broken.

A design system can lack a component the content needs (a quote, a third
lane, a closing slide without a QR). Extend it in the same grammar (same
radii, side-line, palette meaning), note the addition in the deck README, and
propose adding it to the system file so the next deck does not reinvent it.

## 7. Export

- PDF: `bash scripts/export-pdf.sh decks/<slug>/index.html [out.pdf] [--compact]`
  (Playwright screenshots each `.slide` at 1920×1080 through a local server;
  first run downloads Chromium). Animations are flattened; say so.
- PNG per slide: same script leaves the screenshots in a temp folder; copy
  them to `decks/<slug>/slides-png/` when the user wants images (carousels,
  thumbnails).
- Print: the skeleton has `@media print` rules, so Ctrl+P → Save as PDF also
  works without Playwright.

## 8. Verifying in the browser

This section is for your own checks. A local server is a tool for the check
and is stopped when the check ends; a reviewer who is not at this machine
never gets a `localhost` link (§9). Once a deck or draft is published, the
same checks run against its hosted URL.

Local files are often blocked in embedded browsers; serve the deck instead
(`python -m http.server 8766 --directory $DECKS_ROOT`, then open
`http://localhost:8766/decks/<slug>/index.html#<n>`).

Which browser: a **Playwright**-driven page (`browser_navigate`, resize to
1920×1080, `browser_evaluate`, `browser_take_screenshot`) is the reliable one
for decks: the page is an active tab, transitions run, screenshots are real.
Embedded preview panes and background browser tabs pause CSS transitions
(`getAnimations()` stuck at `currentTime 0`) and their screenshots time out or
come back blank, which looks like a broken deck when it is not. Keep the
screenshot folder out of version control.

Verification is metrics first, pixels second. `scripts/deck-metrics.js` is
that pass, ready to use: paste the function into one `browser_evaluate` on the
open deck (1920×1080) and it walks every slide and returns only the slides
with something to look at (overflow, off-stage elements, clipped code, fill
under the title, lopsided content, wrapped chip rows, a character on the
title, blocks that never became visible). Run it in every language the deck
has. A row of items that must stay on one line and is not `.eg`, `.pills` or
`.chips` gets `data-one-line`. What it collects: `.card` `scrollHeight` vs
`clientHeight`, elements whose rect leaves the 1920×1080 stage, minimum
`.reveal` opacity (must reach 1), slide count, the empty height under the
last content block of each titled slide (flag above 25% of the card's inner
height), every `pre` whose `scrollWidth > clientWidth` (clipped code), a cast
member whose rect meets the title's text.
Then screenshot the cover, the densest code slide, the table slide and the
takeaways, and look at them. Navigating to `#n` on an already open page
switches slides through `hashchange`; on a fresh load the controller reads the
hash.

When the deck was built from a PDF or PPTX, render the source pages
(`pymupdf`) and build contact sheets, source page on the left and HTML slide
on the right, four pairs per image, and read ALL of them: a slide can pass
every metric and still be worse than its source.

Motion check: after a slide change, `document.getAnimations()` lists only
`opacity` and `transform` transitions plus the `peek-in` / `perch-in`
keyframes. To look at an entrance, pause the animations and set
`currentTime` (300, 380, 450, 1000 ms) instead of racing screenshots.

## 9. Showing the work

When the reviewer follows the work remotely (another machine, a phone), a
`localhost` link is a link to nothing. Anything they should look at goes on a
host they can reach, and they get that URL, with `#N` to open a given slide.

- **Drafts** (style previews, component demos, half-built decks) go in a
  drafts folder on whatever static host the user has (for example
  `$DECKS_ROOT/decks/drafts/<slug>/`, published under `/drafts/<slug>/`), each
  with its own `assets/`. Finished decks live in `$DECKS_ROOT/decks/<slug>/`.
- **Confirm before saying "it's up"**: `curl` the URL with and without the
  trailing slash, and one asset. CDNs cache assets for hours, so a replaced
  image gets a new file name instead of overwriting the old one.
- When a draft is approved, move it to the finished decks (or fold it into the
  deck it was testing) and delete the draft.
- An unlisted drafts folder is still the open web: nothing private goes in it
  (client names, unpublished numbers, other people's material).

## Supporting files

| File                                              | Purpose                                                   | Read when                       |
| ------------------------------------------------- | --------------------------------------------------------- | ------------------------------- |
| `assets/deck-skeleton.html`                       | Working deck: stage CSS, controller, reveal, sample components (nightsky-java) | §3 always                       |
| `assets/viewport-base.css`                        | The mandatory stage CSS on its own (already inside the skeleton) | fixing a foreign deck           |
| `assets/nightsky-bg-navy.jpg`                     | Background image of the nightsky-java system              | §3 with nightsky-java           |
| `assets/mascots/` (`*.webp`, `*.svg`, `mascots.json`, `mascots.css`) | The example cast: cat cut-outs (Bruce, Mia), the duck in 12 themes plus an illustrated version, and their cut / foot lines | §3 when the talk has a cast |
| `references/cast.md`                              | Characters anchored to blocks: poses (`peek`, `perch`), knobs, rules, adding a character | before placing any character    |
| `scripts/add-mascot.py`                           | Register a new character image (trim, background removal, cut line, CSS rules) | adding a character              |
| `references/visual-assets.md`                     | Making images for slides that stay consistent: route ladder (reuse, CSS, code-drawn, generate), character libraries, the slide-side brief, and how it combines with the `consistent-visual-generation` skill | before creating or generating any image for a deck |
| `references/design-systems/README.md`             | What a design system file contains; how to extract one    | §2, §5                          |
| `references/design-systems/nightsky-java.md`      | House style for code-heavy tech talks                     | §3 with nightsky-java           |
| `references/style-presets.md`                     | 12 safe presets (fonts, palettes, signature elements)     | §2 safe slot                    |
| `references/html-template.md`                     | Architecture notes, inline editing pattern, image pipeline | §3 when adding editing/images  |
| `references/animation-patterns.md`                | Entrance/background/interactive effects by feeling        | §2 wildcard, §3 motion          |
| `scripts/extract-pptx.py`                         | PPTX → JSON + images                                      | §4                              |
| `scripts/deck-metrics.js`                         | One-pass layout check of every slide (in-page function for `browser_evaluate`) | §8, every verification |
| `scripts/export-pdf.sh`                           | Deck → PDF via Playwright                                 | §7                              |
