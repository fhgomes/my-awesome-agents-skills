# slides-html

HTML slide decks as a single self-contained file on a fixed 1920×1080 stage,
generated from reusable **design-system** files so every deck of a speaker
looks like it belongs to the same series.

## Purpose

Conference and meetup speakers end up with decks scattered across tools and
styles. This skill makes the agent produce decks that (a) run anywhere a
browser runs, offline, with no build step; (b) never reflow on a projector or
a phone, because the whole stage scales as one unit; and (c) inherit a named
visual system (palette with accent rules, type scale in stage pixels,
components, slide-type recipes) instead of a fresh "AI look" every time.
Slides are also checked for the opposite of overflow: a titled slide whose
lower half is empty is treated as a bug, and a recurring cast of characters
can sit on the slide's own blocks instead of floating as clip-art.

## Features

- **Deck skeleton** (`assets/deck-skeleton.html`): stage CSS, keyboard / swipe
  / wheel / click / tap navigation with on-screen arrows for touch, `#n` deep
  links, fullscreen, one-slide-per-page print, a light staggered reveal
  (opacity and transform only), `prefers-reduced-motion`, fill helpers
  (`.grow`, `.fill`, `.lg` / `.xl` sizes) and the `CAST` component.
- **Fit and fill rules**: nothing overflows, and the body of every titled
  slide covers at least 75% of the height under the title; the design system
  carries a table of which size fills the card for each kind of body.
- **Design systems** (`references/design-systems/`): a documented format
  (visual thesis, colors with accent discipline, typography table, card CSS,
  components, slide-type table, motion, do/don't) plus `nightsky-java`, a
  dark frosted-card system for code-heavy Java/AI talks with 30 slide recipes.
- **Style round**: three real title-slide previews (house system, safe preset,
  wildcard) when no system is chosen, in the spirit of
  [frontend-slides](https://github.com/zarazhangrui/frontend-slides).
- **Import**: PPTX via `scripts/extract-pptx.py` (text, images, notes), PDF
  via `pymupdf`.
- **Export**: PDF or per-slide PNGs with `scripts/export-pdf.sh` (Playwright),
  or plain browser print.
- **Cast of characters** (`assets/mascots/`, `references/cast.md`): an
  example cast (two cat cut-outs, Bruce and Mia, and a duck in 12 vector
  themes plus an illustrated version) anchored to the edge of a block with
  `peek` and `perch` poses, and `scripts/add-mascot.py` to register your own
  character (trim, flat-background removal, cut / foot line detection, CSS).
- **Consistent visual assets** (`references/visual-assets.md`): a route ladder
  (reuse, CSS, code-drawn, generate) and the slide-side brief for generated
  images, used with the consistent-visual-generation skill. Images are sized
  at 2x for their slot, JPEG or WebP, and the deck folder stays under 4 MB.
- **Verification protocol**: `scripts/deck-metrics.js`, one `browser_evaluate`
  pass that reports only the slides with overflow, off-stage elements,
  clipped code, low fill, lopsided content, wrapped chip rows, a character on
  the title or blocks that never became visible; contact sheets against the
  source PDF for imported decks; a motion check; then a handful of
  screenshots, and which browsers silently freeze CSS transitions.
- **Showing the work**: drafts go to a drafts folder on a static host the
  reviewer can reach (never a `localhost` link), checked with `curl`, with
  new file names for replaced assets because CDNs cache them.

## Quick Start

```text
Build a 10-slide speaker-led deck in English, nightsky-java style, from
talk-notes.md. Save it under ~/slides-html/decks/my-talk/.
```

The agent copies the skeleton, confirms the outline (slide number, title,
type), writes the slides with real code from your project, verifies them in a
Playwright-driven browser and writes a deck README.

```text
Put the black cat peeking from behind the code block on slide 7, and the duck
standing on the security box on slide 12.
```

Register a character of your own (a transparent PNG with one straight cut and
paws past it, or a whole character on a flat background):

```bash
python scripts/add-mascot.py my-cat.png --name cat-luna-peek-over --kind cutout
python scripts/add-mascot.py figure.png --name robot --kind whole --remove-bg
```

Check every slide in one pass: paste `scripts/deck-metrics.js` as the function
of a Playwright `browser_evaluate` on the open deck at 1920×1080.

Serve and present:

```bash
python -m http.server 8766 --directory ~/slides-html
# open http://localhost:8766/decks/my-talk/index.html — arrows, F = fullscreen, P = print
```

Export:

```bash
bash scripts/export-pdf.sh ~/slides-html/decks/my-talk/index.html
```

## Requirements

- Python 3 with `python-pptx` (PPTX import) and `pymupdf` (PDF import/render),
  installed on demand; `Pillow` and `numpy` for `add-mascot.py` with raster
  images.
- Node + Playwright for `export-pdf.sh` (installed on first run), or any
  browser automation that can resize to 1920×1080 and run JavaScript for
  verification.

## Credits

Stage model, presets, animation notes and the PPTX/PDF scripts are adapted
from [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides)
(MIT, see `references/LICENSE-frontend-slides.txt`).

## See Also

- `references/design-systems/README.md` — how to extract a system from an
  existing deck (PPTX theme XML, PDF renders, HTML `:root`).
- `references/cast.md` — poses, knobs and rules for characters on slides.
- `references/visual-assets.md` — making new slide images that stay
  consistent.
- [consistent-visual-generation](../consistent-visual-generation/SKILL.md) —
  for mascots and illustrations that must stay on-model across slides.
