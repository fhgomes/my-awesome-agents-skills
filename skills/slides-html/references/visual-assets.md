# Visual assets: making images for slides that stay consistent

Every image a deck needs beyond photos and screenshots (a new pose of a cast
member, a new character, section art, a cover illustration) is made so it can
be made again and still look like the same thing. This skill owns what a
slide needs from the image; the **`consistent-visual-generation`** skill owns
how a character stays the same across generations. Use both: load that skill
before generating anything, and follow this file for the slide-side brief.

## 1. Pick the most deterministic route that works

| Route | When | How |
| --- | --- | --- |
| 1. Reuse | The cast already has it | `assets/mascots/` + `references/cast.md` |
| 2. Compose in CSS | The need is a position, size, mirror, crop or a combination of existing files | `.peek`, `.perch`, `whole`, `--show`, `flip`; two files on one host |
| 3. Draw in code | Diagrams, icons, flat characters with a builder | SVG by hand or by script (a deck's own diagram script; a character's vector builder plus its themes file). Same input, same output, no generator involved. |
| 4. Generate, with the method | A new pose of a realistic character, an illustrated scene, section art | `consistent-visual-generation` + §3 below |

Generation is the last route, not the first. A diagram or anything with words
in it is never generated: text is HTML or SVG, so it stays sharp at 4K,
selectable and translatable (a real conference deck redrew two raster
diagrams as SVG for exactly this reason).

## 2. Identity lives in a character library, not in the prompt

A character that appears in decks has a library with the structure that skill
defines: Character Bible, canonical identity block, style block, one prompt
file per reference, approved images with the version in the file name, a
checklist and a versions history.

Keep one library per character, next to the decks that use it, for example:

| Character | Library |
| --- | --- |
| A realistic character (the example cats) | `$DECKS_ROOT/characters/<name>/` |
| A flat vector character (the example duck) | `$DECKS_ROOT/characters/<name>/`, plus its vector builder and a themes file |
| Characters shared with other projects | wherever those projects keep them; point to it from the deck README |

Rules that come from that method and are not negotiable here:

- The Character Bible rules. A reference image is not a source of identity.
- A new character starts with its Bible (that skill's interview mode, or a
  draft pre-filled from existing assets and marked "to validate"). No image
  before the Bible.
- Image carries identity and style; text carries the scene. Attach an approved
  image as the style reference and keep the prompt short.
- The style reference must be a DIFFERENT composition from the one requested,
  or the generator returns the same image.
- Fresh chat for every attempt. Something missing or wrong: fix the prompt
  file and run again; do not negotiate inside the chat.
- "Approved" on an image that diverges from the Bible is a change of canon:
  write the next Bible version before generating anything else.
- No canonical file without a version in its name; the previous version moves
  to `history/`, never deleted.

## 3. What a slide needs from the image (the brief)

Put these in the prompt file, after the character's canonical block.

**Cut-out for `peek` (hides behind an edge).** Ask for the wall, not for a
crop: "head and shoulders above a perfectly straight horizontal line that
crosses the whole image; the chest ends flat on that line as if the character
stands behind a wall; both front paws come over the line and hang below it by
about 8% of the image height; nothing else is below the line". For a side
pose the line is vertical and the paws grip it, one above the other. One line
only; a second edge in the image cannot be placed on a block.

**Whole character for `perch`.** "Every paw (or foot) touches one straight
invisible ground line at the very bottom of the image." Parts meant to hang
over the block (a tail, a reaching paw) go below that line and are named in
the prompt with how far they hang.

**Background.** Ask for a transparent background. Fallback: one perfectly
flat colour, no gradient, no floor, no cast shadow, chosen far from both the
darkest and the lightest tone of the character (a black cat on navy cannot be
cut out; a white-pawed cat on white cannot either). Avoid chroma green and
magenta on fur: they spill into whiskers.

**Light for a dark deck.** A dark character needs a rim light or it melts
into the card. The eyes never emit light (never write "glow").

**Direction.** The character looks into the slide. Generate the side that is
needed when the character is asymmetric; mirror with `flip` only when its
Bible says mirroring is allowed.

**Nothing but the subject.** No text, no logo, no prop the Bible does not
list, no frame. At least 1500px on the long side.

**Scenes and section art** (not cut-outs): 16:9; palette taken from the
deck's design system tokens (name the hex values); empty space on the side
where the title sits; no words in the image; the style reference is an
approved illustration from the same deck or the same design system, so all
section art of a talk reads as one series. Keep the prompt and the reference
used in the deck's README.

## 4. From the generator to the deck

1. Run the prompt file with the method (browser procedure: that skill, §4).
2. Side-by-side against the canonical images; run the character's checklist,
   including its "slide asset" block. For a human character, also compare the
   face with a face-similarity metric if one is available.
3. `python scripts/add-mascot.py <image> --name <character>-<pose> --kind cutout|whole [--remove-bg]`
   and look at the result on a mid-blue and on a navy background.
4. Build one test slide with it in a drafts folder and show it to the
   reviewer (SKILL.md §9). An image is judged on a slide, not in a viewer.
5. Approved: promote in the character library (all the steps of that skill's
   promotion list), then copy the slide file into `assets/mascots/` and paste
   the regenerated `mascots.css` rules into the skeleton. In `mascots.json`
   the `note` names the prompt file and version that produced it.

A generated image that was not promoted stays in the library's `variants/`
with its own prefix, and never reaches `assets/mascots/`.

## 5. What this skill does not generate

Characters the user does not own (anime, film and game characters, another
company's mascot). The user may bring such an image for a deck; it stays in
that deck's `assets/` with its source noted, and is not reproduced, restyled
or added to the cast. Offer what is the user's own instead: a themed duck, a
cut-out of their own photo, an original character with its own Bible.
