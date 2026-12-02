# Cast: characters anchored to the slide's own elements

A deck can have a cast: the bundled example cast (two cats, Bruce and Mia,
and a duck), or any other character a talk calls for. A cast member is never a photo dropped in a
corner. It **touches a block of the slide**: it hides behind the block's edge,
rests its paws on it, or stands on it. That contact is the whole effect; an
image floating 40px away from everything reads as clip-art.

The component is plain HTML and CSS, lives in `assets/deck-skeleton.html`
(block `CAST`) and works with any design system.

Before placing a character for the first time, build a scratch deck with one
slide per pose below and look at it: the poses are easier to judge rendered
than described.

## 1. Two kinds of image

| Kind    | What it is                                                                 | Poses                              |
| ------- | -------------------------------------------------------------------------- | ---------------------------------- |
| cut-out | A character with ONE straight cut (where the body would continue) and something reaching past it: paws, hands, a tail | `peek over`, `peek right`, `peek left` (fixed by where the cut is) |
| whole   | A full character on a transparent background (PNG, WEBP or SVG)            | `perch`, `peek over/right/left whole` |

Cut-outs give the strongest illusion (the paws lie over the block). Whole
characters are the general case: any transparent image works.

## 2. Poses

The host is the block the character relates to. Give it `class="peek-host"`
(it only sets `position: relative`) and put the `img` inside it, after the
content.

```html
<!-- cut-out behind the right edge of a code block -->
<div class="peek-host reveal" style="width:78%">
  <pre class="code">…</pre>
  <img class="peek right" src="assets/cat-bruce-peek-right.webp" alt="Bruce peeking from behind the code">
</div>

<!-- cut-out on the top edge of a box in a grid -->
<div class="box peek-host"><h4>Guardrails</h4><p>What must never happen</p>
  <img class="peek over" style="--at:80%; --size:230px" src="assets/cat-mia-peek-over.webp" alt="Mia peeking over the box"></div>

<!-- whole character standing on the block -->
<div class="peek-host reveal"><pre class="code">…</pre>
  <img class="perch" style="--at:84%; --size:250px" src="assets/duck-rag.svg" alt="The duck inspecting documents"></div>

<!-- whole character hiding behind an edge; `flip` mirrors it so it looks into the slide -->
<img class="peek right whole" style="--show:.46; --size:330px" src="assets/duck-java.svg" alt="…">
<img class="peek left whole flip" style="--show:.5" src="assets/duck-base.svg" alt="…">

<!-- the host is a word of the title: paws on the letters -->
<h1>Why are there <span class="peek-host amber">2 cats<img class="peek over" style="--at:50%; --size:215px"
    src="assets/cat-bruce-peek-over.webp" alt="Bruce peeking over the words"></span> in my talk?</h1>
```

| Pose                    | Reads as                                  | Needs                                         |
| ----------------------- | ----------------------------------------- | --------------------------------------------- |
| `peek over`             | peeking over the top edge, paws on it      | free space above the edge                     |
| `peek right` / `left`   | gripping the side of the block             | about 300px beside the block: narrow the host (`width:78%`, or `margin-left:250px`) |
| `perch`                 | standing on the block                      | free space above the edge                     |
| `peek … whole`          | part of a character showing past an edge   | same as the matching `peek`                   |
| any of them on a `span` | sitting on a word                          | a word on the FIRST line of the title         |

Knobs, as inline custom properties on the `img`:

- `--at`: position along the edge. `%` of the host's width for `over` and
  `perch` (default 80% / 85%), of its height for the side poses (default 50%).
- `--size`: px. Width for `over` (default 250) and `perch` (default 170);
  height for the side poses (default 440, clamped to 94% of the block so the
  cut never shows above or below it).
- `--show` (whole + peek only): fraction of the image left visible, 0 to 1.
- `--peek-delay`: entrance delay (default .3s); stagger when a slide has two.
- class `flip`: mirror the image (a character should look into the slide).

Entrance: a character fades in over 0.6s while it settles the last few
percent from behind its edge (a `perch` comes down 26px); a `peek … whole`
only fades, because its clip is static. Only opacity and transform move, on
purpose: short, soft, and composited by the browser without repainting. Print and PDF export get the
final pose.

## 3. Rules

- The character touches a block or it is not on the slide.
- An `over` or `perch` pose must not cover the title or any text. Long title:
  move it right (`--at` up to 92%), shrink it (cats down to 200px), or use a
  side pose. Check the rendered slide, not the markup.
- A side pose stays inside the block's height and inside the card.
- One character per slide. Two only when the slide's joke is the two of them.
  A row of them (a roster, a "team" slide) is a slide type of its own.
- About one slide in six at most. On code blocks, boxes, callouts and title
  words; never on tables, diagrams, screenshots or QR blocks.
- Match the character to the content when there is a reason: give each
  member a role and keep it (in the example cast, Mia is "Head of Security"
  on guardrails and Bruce is "Senior Code Reviewer" on code), or pick the duck
  theme that names the topic (`duck-rag` on retrieval, `duck-security` on
  security).
- One cast per talk. Cats and ducks in the same deck only if the talk
  introduces both; otherwise it reads as two brands.
- Keep the alt text meaningful: the character is content for the audience,
  so say who it is and what it is doing.

## 4. The cast that ships with the skill

`assets/mascots/` holds the files; `mascots.json` describes them and
`mascots.css` has the per-file `--cut` / `--foot` rules (already pasted in the
skeleton). Copy the files a deck uses into its `assets/`, keeping the names:
the CSS finds each file's cut line by name.

| Files                                   | Who                                             | Kind    |
| --------------------------------------- | ----------------------------------------------- | ------- |
| `cat-bruce-peek-over/right/left.webp`   | Bruce, black cat                                | cut-out |
| `cat-mia-peek-over/right/left.webp`     | Mia, tuxedo cat                                 | cut-out |
| `duck-<theme>.svg` (12)                 | The duck, vector line: `base`, `rag`, `java`, `ai`, `security`, `architecture`, `talk`, `career`, `recruiting`, `conversation`, `community`, `newsletter` | whole |
| `duck-security-illustrated.webp`        | The duck, illustrated raster version (security theme) | whole |

The SVGs are exports of a vector builder with the canvas trimmed to the
drawing. If you keep a character library for your own cast (Character Bible,
themes file, builder; see `references/visual-assets.md`), that library is the
source of truth and the files here are copies: when a theme is added or
redrawn there, re-register it (§5).

## 5. Adding a character

```bash
# a cut-out (transparent PNG with one straight cut and paws past it)
python scripts/add-mascot.py luna-over.png --name cat-luna-peek-over --kind cutout

# a whole character on a flat background
python scripts/add-mascot.py figure.png --name pirate-captain --kind whole --remove-bg

# a vector character; --foot-y is where the feet touch the ground, in viewBox units
python scripts/add-mascot.py duck.svg --name duck-open-source --kind whole --foot-y 99.8
```

The script trims the image, finds the cut line (or takes the foot line),
writes a web-sized file into `assets/mascots/`, updates `mascots.json` and
regenerates `mascots.css`. Paste the new `mascots.css` rules into the deck's
`<style>` (and into the skeleton when the character joins the standing cast).

What makes a good cut-out: the cut is one straight line, the body fills that
line edge to edge, and only the paws (or hands) cross it, by 5 to 10% of the
image.

A new pose of an existing character (a cat lying on top of a block, a tail
hanging over the code), a new theme or a new character is not improvised: it
goes through `references/visual-assets.md`, which picks the most
deterministic route (reuse, CSS, code-drawn, and only then generation) and,
for generated images, runs the `consistent-visual-generation` method against
the character's library (Bible, canonical block, style reference image,
checklist, promotion). Keep each character's library next to your decks
(for example `$DECKS_ROOT/characters/<name>/`), with ready-to-run prompt
files for new poses.

**Characters the user does not own** (anime, film, game characters, a
company's mascot): the component accepts any image the user brings, but the
skill does not generate or redraw them, and they do not join
`assets/mascots/`. Keep them in the deck's own `assets/`, say where the image
came from in the deck README, and prefer what is the user's own: their photos
(a cosplay, a costume) cut out with `--remove-bg` or a background remover,
their own illustrations, an original character in a themed kit.

## 6. Verifying

In the browser, at 1920×1080, after the entrance has finished (about 3.5s):
for every `.peek` and `.perch`, the image is loaded, its rect is inside the
`.card`, a side pose is within its host's top and bottom, and the rect does
not intersect the title's text range (`Range.selectNodeContents(h1)`), except
for the word it is hosted on. Then look at a screenshot of each slide: a cat
over text or a cut edge showing past a block is obvious to the eye and
invisible to the numbers.
