# Consistent graphic artifacts: banner, poster, story, card

Triggers: "make the event banner", "create the promo art", "story version", "dark version",
"reproduce this artwork", "build the template", "I want the layered PSD", "describe this art in layers",
"swap the speakers and render it again", or any piece with text, logo and data that has to come out the
same from one event to the next.

Same family of principles as the character method, applied to a graphic piece:

| Character | Graphic artifact |
| --- | --- |
| Character Bible: identity that does not change | **Brand Bible**: color, font, radius, stroke, asset and theme tokens, what never to do |
| Canonical reference / character sheet | **Layout Spec**: the piece in layers, like a PSD described in JSON |
| Scene prompt | **Content**: what changes per event (texts, photos, lists) |
| Checklist + side by side + face score | The render's **automated checklist** + `compare` against the reference + face score on photos |
| Canon promotion | Version promotion of the layout or the Brand Bible |

The method was developed by measuring and re-rendering real community-event banners (a 16:9 banner
and a 9:16 story, light and dark themes, layered PSD). Section 9 summarizes what came out of them.

## 0. Four modes

- **New piece for a brand and layout that already exist**: write only the `content.json` (section 4)
  and render (section 5). That is every event after the first one.
- **New format** (16:9 → 9:16, 1:1, 4:5): new layout, same Brand Bible, same content. Section 6.
- **Reproduce a finished artwork** (someone sent the PNG): decomposition mode, section 7. Measure the
  art, write the Brand Bible and the Layout Spec, render and compare until they match.
- **Brand new from scratch**: brand interview, section 8, and only then a layout.

## 1. Mental model (Dec 2026 research + decomposing real event banners)

1. **The piece is data + layout + brand, not an image.** The PNG is render output. Whoever edits the
   art edits one of the three files, and every version (themes, formats) comes out again from the
   same place.
2. **AI generates only the plate; code renders the rest.** No generator guarantees text, logos, exact
   positions, exact hex colors or a real face. OpenAI's own documentation lists "precise text
   placement", brand-element consistency and precise layout positioning as limits. In benchmarks,
   text accuracy drops as the number of text regions grows (Qwen-Image-2512: 86.5 → 42.9 going from
   4 to 12 regions). An event banner has 30 to 40 text regions. So: background, setting photography
   and illustration may come from AI, **with no text, no logo, no people**; title, dates, names,
   address, button, icons and logo come from the deterministic render.
3. **A photo of a real person never goes through the generator.** It comes in as an image layer, cut
   by a mask. If the background must go (cut-out style), use rembg/BiRefNet and score the face before
   and after with `scripts/face_similarity.py`.
4. **Content has a single source.** Decomposing the examples surfaced the divergences that hand-made
   art always produces: the light version of one banner had a typo and a missing article in the
   subtitle that the dark version did not; the dark artwork was 872 px tall and the light one 900; in
   another meetup the 16:9 said the doors opened at 6:30 pm and the 9:16 said 7:00 pm, and the third
   speaker's job title changed between the two. With one `content.json` feeding every format and
   theme, that cannot happen.
5. **A layer points to a semantic token, never to a hex.** A theme is a set of token overrides on the
   same layout. Semantic, because designers swap roles between themes: in one banner's dark theme the
   info bar's icons and dividers turn gray instead of the accent blue. With `color.info.icon` that is
   one line in the theme; with `color.accent` straight on the layer, there would be no way.
6. **JSON here is not a prompt, it is the render source.** Lesson 4 of SKILL.md still holds for the
   image generator: it does not understand JSON better than prose. But the renderer does, and the
   renderer draws the piece. For the AI plate, turn the relevant part into short prose (section 11).
7. **One layout per format.** Reframing 16:9 into 9:16 is a redesign: speaker cards become rows, the
   social-media strip leaves the story, the safe area changes. Automatic scaling by aspect ratio only
   works for small variations (1080x1350 from 1080x1080).
8. **The layout fixes what the hand misaligns.** In one banner the second speaker's photo sat 8 px
   off the card's center, the gaps between cards were 50 and 45 px, and the photo ring was a 237x243
   ellipse. The repeated component centers and equalizes by itself. Record those corrections in the
   layout's `_meta.corrections_vs_reference`, so nobody "fixes" them back.
9. **Measure before you look.** The render returns the real box of every layer; `compare` returns how
   many px each text is off. Adjusting a layout "by eye" converges slowly and breaks other layers.

## 2. Folder structure

One folder per brand, like one per character:

```
brands/<brand>/
  identity/<brand>_brand_bible_vN.json        # rules color, font, radius, assets, themes
  layouts/<piece>_<format>_vN.json            # one Layout Spec per format (banner-16x9, story-9x16...)
  assets/                                      # official logo, approved plates (images outside git)
  pieces/<yyyy-mm-event>/
    content.json                               # the event's texts and photos, once for every format
    assets/                                    # that event's speaker photos
    render/<piece>_<format>_vN_<theme>.png     # + .report.json, .psd, _layers/
  docs/versions-history.md                     # version -> what changed -> why
```

- A render's filename carries the version of the **layout** that produced it and the theme:
  `meetup_banner-16x9_v1_dark.png`.
- The previous version of a layout or Brand Bible goes to `history/` and is never deleted (same rule
  as SKILL.md section 2).
- Images follow the repository's `.gitignore`: they live in Drive (or wherever the team keeps
  binaries) and the path goes into `docs/`.

## 3. Layout Spec: the PSD described in JSON

Vocabulary borrowed from those who already solved this, so no names are invented: element fields from
**Polotno** (`x`, `y`, `width`, `height`, `rotation`, `opacity`, `fill`, `fontFamily`, `fontSize`,
`lineHeight`, `letterSpacing`, `align`, `verticalAlign`, `textOverflow`, `minFontSize`), **Figma** auto
layout (`layoutMode`, `itemSpacing`, `padding`, `primaryAxisAlign`, `counterAxisAlign`), **W3C Design
Tokens** aliases (`{color.accent}`) and content addressed by name, as in template APIs (Bannerbear,
Placid, Canva autofill), here through the `slot` field.

Conventions:

- `layers` in **bottom-to-top** order (the first one is the background). That is the order in which
  the PSD is assembled.
- Everything in canvas px. A child's `x`/`y` are relative to its group or repeat item.
- `stroke` is drawn **inside** the box. An arc measured with radius r and stroke s becomes a box of
  diameter 2r + s.
- Color, font, radius and stroke only through tokens. A literal color (`"#D50605"`) raises a warning in
  the checklist.
- Text and images that change per event only through `slot`. The brand's fixed text may go in `text`.
- A unique `id` (becomes the technical name); `name` is the human label shown in the PSD's layers panel.

Fields common to every layer: `id`, `name`, `type`, `x`, `y`, `width`, `height`, `rotation`,
`opacity`, `blendMode`, `visible`, `role` (`decor` | `plate` | content), `bleed` (may leave the safe
area on purpose), `locked` (brand element, does not change per event), `notes`, `css` (escape hatch
with raw CSS; use sparingly, it shows up in the report).

| `type` | Own fields |
| --- | --- |
| `rect`, `ellipse` | `fill`, `stroke`, `strokeWidth`, `cornerRadius` (number or `[tl,tr,br,bl]`), `shadow {x,y,blur,color}`, `fade` |
| `text` | `text` or `slot` or `runs` (spans with their own style), `fontFamily`, `fontSize`, `fontWeight`, `fontStyle`, `lineHeight`, `letterSpacing`, `textTransform`, `fill`, `align`, `verticalAlign`, `wrap` (false = one line), `textOverflow` (`fit` shrinks down to `minFontSize`), `maxLines` |
| `image` | `src` (`asset:<name>` from the Brand Bible, or a path) or `slot`, `objectFit` (`cover`/`contain`), `focus` ("50% 20%"), `zoom`, `mask: "circle"`, `cornerRadius`, `ring {width,color}`, `fade [{to,start,end}]` |
| `icon` | `icon` (an Iconify name, e.g. `ph:clock-bold`, `ri:youtube-fill`) or `src` (SVG) or `slot`, `fill` (glyph color), `background`, `cornerRadius`, `padding` |
| `group` | `children`, `fill` and `cornerRadius` (the group's background becomes its own layer in the PSD), `clip`, optional auto layout |
| `repeat` | `slot` (a list in the content), `component` (defined in `components`), and one of: `flow {direction,gap,justify}`, explicit `cells [{x,y}]`, or auto layout (`layoutMode`) for items of variable width |

`components` are reusable groups with `width`, `height` and `children`; inside them, `slot` reads the
field of the list item (`name`, `photo`, `talk`). The layout's `_meta` holds `canvas`, `safe_area`,
`min_font_size`, `brand` (path to the Brand Bible), `default_theme`, `derived_from` and
`corrections_vs_reference`.

Annotated model: `templates/layout_spec_template.json` (renders as is, in both themes).

**Not supported yet** (note it in `notes` if you need it): gradient as a token, text on a path, Figma
constraints for self-resizing, masks of arbitrary shape. For gradients and effects the `css` escape
hatch works in the HTML, but it does not become an editable property in the PSD.

## 4. Brand Bible and content

**Brand Bible** (`templates/brand_bible_template.json`): `identity` (essence, visual translation,
`never`), `tokens` (dotted keys: `color.page`, `font.display`, `radius.card`, `asset.logo`; a value can
be an alias `{color.accent}`), `themes` (only each theme's overrides), `fonts` (Google Fonts or a local
file), `type_scale`, `logo` (clear space, minimum size, prohibitions), `photo_treatment`, `motifs` (the
recurring shapes, described), `ai_plate` (what AI may generate and how to ask), `voice`.

Golden rule, the same as the Character Bible's: **the Brand Bible rules; another event's artwork is not
a source of tokens.** If the eyedropper on an old artwork gives a different color, the old artwork was
wrong, or the Brand Bible needs a version promotion (with a record of why).

**Content** (`templates/content_template.json`): `_meta` (event, layouts that use it, theme) and
`slots`. Exact text, proofread **before** the render: this is where spelling and information get
approved. Intentional line breaks with `\n`. Lists for repeats (`speakers`, `socials`). Image paths
relative to the `content.json` itself. A divergence found between sources (two artworks, the website,
an email) goes into `_meta.notes` and is asked to the user, never settled by a guess.

## 5. Cycle of a piece

```bash
S=<this skill's folder>/scripts/layout_render.py
python $S render --layout layouts/meetup_banner-16x9_v1.json \
    --content pieces/2026-12-event/content.json --theme light \
    --out pieces/2026-12-event/render/meetup_banner-16x9_v1_light.png \
    --scale 2 --psd pieces/2026-12-event/render/meetup_banner-16x9_v1_light.psd
```

1. **Approved content** (section 4). Without it, the render only multiplies text errors by format.
2. **Render.** Out comes the PNG and the `.report.json`, with the automated checklist:
   - `slot`: a field with no value in the content, or an image file that does not exist;
   - `text`: did not fit its box, or was shrunk to fit (a warning with the final size);
   - `font`: the family/weight did not load and the browser swapped in another (an error: it breaks the
     identity without anyone noticing);
   - `contrast`: WCAG ratio measured on the **real pixels** under each text (a render without the
     texts), 4.5:1 for normal text and 3:1 for large text (24 px or more). Both the median background
     and the 10th percentile per pixel are checked, so text running over another shape is caught;
   - `safe area`: a content layer outside `_meta.safe_area` (decoration with `bleed: true` passes);
   - `legibility`: text below `_meta.min_font_size`;
   - `token`: a literal color outside the Brand Bible.
   Exits with code 1 if there is any error.
3. **Look at the PNG** and run the piece checklist (section 10). A vision model's critique is advisory:
   in benchmarks, vision models were barely sensitive to design-principle violations.
4. **Variants**: `--theme dark` and the other layouts, with the same content.
5. **Delivery**: PNG at `--scale 2` for social media, PSD for whoever will edit, `--html` for debugging.
6. **Record**: whatever changed in the layout or the Brand Bible goes into `docs/versions-history.md`.

Rendering needs network access: Google Fonts and Iconify icons are fetched by the browser. A
proprietary font goes into the Brand Bible with `"source": "file"` and the path of each weight.

Dependencies: `pip install pillow numpy playwright opencv-python psd-tools` and
`python -m playwright install chromium`. `opencv-python` is only for SSIM and `layout_probe.py boxes`;
`psd-tools` (1.11 or newer) only for `--psd`.

### Outputs and what each one preserves

| Output | How | Preserves |
| --- | --- | --- |
| PNG | Playwright screenshots the HTML | Everything, pixel exact. `--scale 2` for retina |
| PNG per layer | `--layers-dir`: each layer alone, transparent background | Position on the canvas |
| PSD | `--psd` (psd-tools ≥ 1.11): one pixel layer per element, named, groups as folders | Layers, names, groups. **Text becomes pixels**: psd-tools does not create editable text layers |
| PSD with editable text | ag-psd (Node) writes a text layer; Photoshop asks to "Update" on open | Not implemented here; path noted |
| HTML | `--html` | Inspection in the browser, fine tuning |

Alternatives when the destination is another tool: **Canva** (brand template + autofill and
`resize-design` through the Canva connector, if connected), **Figma** (`use_figma` from the official
MCP, beta) and **Penpot** (official MCP, open source). The Layout Spec stays the source; the tool is a
destination.

## 6. New format and new theme

- **Theme**: tokens only. If a role changes color between themes (an icon turns gray in the dark
  one), create the semantic token and use it on the layer. Never duplicate the layout per theme.
- **Format**: copy the closest layout, change `canvas`, `safe_area` and `min_font_size`, and recompose.
  List in `_meta.omitted_slots` what the format leaves out and why. The story/reels safe area varies
  between sources (top ~250 px, bottom 320 to 670 px): it is layout data, adjust it there.
- **One AI plate per format**: generate the plate at the right aspect ratio. Stretching the 16:9 plate
  into 9:16 loses resolution and crops the subject.
- Check the variants side by side with the same content; the automated checklist must reach zero in
  all of them.

## 7. Decomposition mode: reproducing a finished artwork

The order that worked on real banners. Tool: `scripts/layout_probe.py`.

1. **Keep the reference** in a scratch folder with a descriptive name (format, theme). Never edit it.
2. **Palette**: `layout_probe.py colors art.png x,y ... --region x0,y0,x1,y1`. A region median, not a
   lone pixel (compression and antialiasing lie). Text: the median of the darkest (or lightest) 4%.
3. **Blocks**: `boxes --color <hex> --tol 70` gives the boxes of cards, rings, buttons, dividers.
4. **Text lines**: `lines --region ...` gives the top, bottom, x and ink width of each line. The cap
   height comes from a line with capitals only and no accents.
5. **Font**: `fonts --text "Title=593" --cap 50.5 --families "..." --weights 700,800`. Width alone
   barely separates similar grotesques (Roboto, Inter and Arial land within 1% of each other): confirm
   the shapes of `a`, `g`, `J`, `R` in a crop. Record in the Brand Bible that the font was inferred,
   not confirmed.
6. **Circles and arcs**: `circles --color <hex> --region ... --outline` for a filled shape (fits by its
   edge, ignoring the canvas edge), without `--outline` for a stroked arc, `--count N` for several.
7. **Write** the Brand Bible (measured tokens, already with semantic names) and the Layout Spec.
8. **Crop assets for the test only** (logo, venue photo, speaker photos) and note in the Brand Bible
   that production uses the official file.
9. **Render and compare**:
   ```bash
   python $S compare --ref art.png --render render.png --report render.report.json --out comp.jpg
   ```
   Out comes the reference | render | difference image, the SSIM, the per-layer error (the worst ones
   outlined in the difference panel) and `text_ink_offset`: for each text, how many px the ink is
   shifted (`dx`, `dy`) and how much wider or taller it is (`dw`, `dh`). Fix `x`/`y`/`fontSize` by
   those numbers.
10. **Stop when** text offsets are within ±3 px and what is left is antialiasing or a deliberate
    correction (noted in `corrections_vs_reference`). On the light-theme 16:9 banner this method was
    developed on: SSIM 0.80 and a mean error of 14/255, most of it on letter edges.

**Do not try to reproduce the whole artwork with the image generator.** An attached reference plus
"make the same with another text" falls into SKILL.md lesson 7 (same composition = an edit that
returns the image itself) and into lesson 2 of this guide (text is unreliable).

## 8. Brand interview (new brand, no reference artwork)

Same rules as `interview.md`: one round at a time, with the structured question tool (AskUserQuestion
in Claude, ask_user_question in Devin), never invent an answer.

1. **Context**: which piece, for whom, where it is published (LinkedIn, Instagram feed/story, a big
   screen, print), the formats needed, who edits it later (PSD? Canva?).
2. **Identity**: 2 to 4 colors with a role (background, surface, ink, accent, highlight), themes
   (light, dark), what is never allowed (gradient, shadow, filtered photos).
3. **Typography**: one display and one text family, with weights. A licensed font? A local file.
4. **Shapes and motifs**: corners (radius), rings, bands, shapes that bleed; where they sit.
5. **Photography and AI**: real photos of people (always), setting photos (real or an AI plate),
   illustration style if any.
6. **Content hierarchy**: what reads first, second, third; fixed and variable fields.
7. **Confirmation** in a table (tokens | typography | motifs | prohibitions) and only then the files.

## 9. Decomposed examples

### A user-group meetup banner (rendered)

Brand Bible v1, a 16:9 banner layout, a 9:16 story layout and one `content.json`. Four pieces
(2 formats × 2 themes) from the same content, checklist at zero, a PSD with 60 named layers in folders
(topics, speakers 1..3, info bar, CTA, socials).

Layers of the 16:9, bottom to top: background · venue façade plate (fading downward and to the
right) · circle and three arcs in the top-right corner · circle and arc in the bottom-left corner ·
logo · title (2 lines) · month and year · highlight rule · topics group (3 texts and 2 dots) · speakers
repeat (card, circular photo with ring, name, bar, talk) · date, time and venue bar (3 icons, 6 texts,
2 dividers) · CTA (2-line call, button, label) · socials call · socials repeat in auto layout (icon in a
circle + handle).

### A two-community meetup (decomposed only, not rendered)

A different visual language, the same vocabulary: proof that the descriptor is generic.

| Layer | Type | Note |
| --- | --- | --- |
| Petrol-blue background with blurred curved shapes | `image`, `role: plate` | A perfect AI-plate candidate: no text, abstract, generated per format |
| "MEETUP" | `text` | Light display, wide `letterSpacing`, uppercase |
| Host company name | `text` | Heavy display, white |
| "& <community>" | `text` | Same family, `{color.accent}` mint green |
| Tagline box | `group` with `stroke` and `cornerRadius`, plug `icon` + `text` | |
| Date / time | `text` with `runs` | "Date: " regular + bold value: fixed label in the layout, value in the slot |
| Vertical divider + address | `rect` + `text` with `runs` | |
| "GET YOUR FREE TICKET" button | white `group` + `text` with `runs` | |
| Speaker cards | `repeat` with explicit `cells` | 16:9: one wide on top and two tall below, in two components; 9:16: three rows |
| Card background | `rect` with a gradient | One gradient per card (green, blue, purple): no gradient token yet, use `css` |
| Speaker photo | background-free cut-out `image` | Cut out with rembg/BiRefNet + a face score before and after |
| Both organizers' logos | `image` + `rect` divider | Each brand's official file |

Divergences between this artwork's 16:9 and 9:16: start time (6:30 pm × 7:00 pm) and the third
speaker's job title. Exactly what a single `content.json` prevents.

## 10. Piece checklist (on top of the automated one)

1. Every text read against the approved `content.json`: proper names, accents, dates, the right
   weekday for the date.
2. The weekday matches the date on the calendar.
3. Time, address and link identical in every format.
4. Official logo, undistorted, with clear space.
5. Speaker photos: the whole face inside the circle, no chin or forehead cut off, same scale across
   them.
6. No photo of a person went through the generator. If the background was removed, the face score is
   recorded.
7. AI plate without any invented letter, number, logo or signage (zoom in).
8. The hierarchy reads in the right order at 25% size (a feed thumbnail).
9. Nothing important in the story/reels interface area.
10. Dark theme checked on a dark screen; light theme on a light screen.
11. Automated checklist at zero in every format and theme.
12. Layout version in the filename; history updated if the layout or the Brand Bible changed.

## 11. AI plate: how to ask

Everything in SKILL.md applies: a fresh chat for every real test, a style image only with a different
composition, a short prompt. What changes for a plate:

```
Image 1 is attached ONLY as a style reference: match its color grade, lighting and level of detail.
Do not copy its composition. Create a brand new image from the description below.

SCENE: <one sentence: the place or the theme, no people>
FORMAT: <horizontal 16:9 | vertical 9:16>, full bleed.
EMPTY AREAS: keep <the left 45% | the bottom 40%> calm, low-contrast and free of objects: text will be
placed there later.
COLORS: dominant <brand colors in words>, accents in <color>.
NO text, no letters, no numbers, no logos, no signage, no people, no watermark.
```

- One plate per format, generated at its aspect ratio (not cropped from another format).
- **A real place with a brand on its façade** (a company's headquarters, for example): use a licensed
  real photo. The generator invents signage, and wrong signage of a real company is worse than an
  abstract plate.
- A consistent series: the previous event's approved plate goes in as Image 1 of the next one; change
  only the SCENE line.
- Transparency: through the API, `background="transparent"`, and check the alpha channel for real (a
  drawn checkerboard is not transparency). In ChatGPT, do not count on alpha.
- Generator: ChatGPT moved to Images 2.5 (Sept 2026) and 2.6 (the Nov 2026 date appears only in
  third-party reports; OpenAI promises better poster layout and SVG export). None of that changes the
  plate × render split: there is still no text guarantee. Ideogram 4 (text with a `bbox`) and Recraft
  are alternatives only when a **stylized typographic** element has to come from AI; then it goes
  through text reading before entering the piece.

## Sources

- Polotno, design format: <https://polotno.com/docs/schema>
- Figma REST, nodes and auto layout: <https://developers.figma.com/docs/rest-api/file-node-types/>
- W3C Design Tokens, stable format 2025.10: <https://w3.org/community/design-tokens/2025/10/28/design-tokens-specification-reaches-first-stable-version/>
- psd-tools (writing pixel layers and groups): <https://psd-tools.readthedocs.io/en/latest/usage.html>
- ag-psd (text layers): <https://github.com/Agamnentzar/ag-psd>
- OpenAI, image generation and its limits: <https://developers.openai.com/api/docs/guides/image-generation>
- OpenAI cookbook, image prompting and evaluation: <https://developers.openai.com/cookbook/examples/multimodal/image-gen-models-prompting-guide>, <https://developers.openai.com/cookbook/examples/multimodal/image_evals>
- Text in multiple regions (UltraText): <https://arxiv.org/abs/2610.09823>
- Paper2Poster (layout as code + visual critic): <https://arxiv.org/html/2505.21497v2>
- PRISM (VLM sensitivity to design principles): <https://arxiv.org/abs/2606.00592>
- Qwen-Image-Layered (decomposing an image into RGBA layers): <https://huggingface.co/Qwen/Qwen-Image-Layered>
- WCAG 2.2, minimum contrast: <https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html>
