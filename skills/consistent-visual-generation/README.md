# consistent-visual-generation

Generate characters, avatars and mascots that stay visually consistent across AI image generations — Character Bible, canonical references, checklist and side-by-side comparison — and graphic artifacts (banners, posters, stories, event cards) described in layers like a PSD and rendered deterministically.

## Purpose

Keep a character looking like itself across dozens of generations (ChatGPT / GPT Image 2 today; Nano Banana, Midjourney, Flux as alternatives). The lever that actually matters: style and identity travel as a reference IMAGE with a different composition, while text carries only the scene — a long style block in text makes ChatGPT refuse the request as an "edit".

## Features

- **Interview mode** — `interview.md`: 6 short rounds to build a Character Bible from scratch, references read before round 1
- **Character Bible template** — `templates/character_bible_template.json`: identity locks, personality with visual translation, marks with stroke shape and intensity by comparison, wardrobe that records what each look covers
- **Prompt recipe** — the style-reference header that avoids the "classified as an edit" refusal, plus the photographic vocabulary that quietly pushes toward photorealism
- **Folder and version convention** — version in every canonical filename, `history/` never deleted, current-version pointer in the library index
- **Canon promotion** — what to do when the user approves a variant that diverges from the Bible (promote first, generate later)
- **Browser ops** — operating ChatGPT via the user's logged-in browser (claude-in-chrome in Claude, Playwright MCP --extension in Devin and other agents): unsticking black frames, downloading at full size, uploading to Drive (synced-folder route for large batches), safe parallelism and rate-limit pacing
- **Face metric** — `scripts/face_similarity.py`: OpenCV YuNet + SFace cosine similarity against the canonical face (same person at 0.363 or higher), with model download and SHA-256 verification, a crop grid and JSON output
- **Graphic artifacts** — `graphic-artifacts.md`: a piece is a Brand Bible (tokens and themes) + a Layout Spec (a PSD-like layer tree in JSON, with Polotno / Figma auto layout / W3C Design Tokens vocabulary) + a content file (slots). AI generates only the text-free plate; text, logos, photos and icons are rendered by code
- **Renderer** — `scripts/layout_render.py`: Playwright/Chromium renders the layout to PNG, one PNG per layer and a layered PSD (psd-tools), plus an automated checklist (missing slot, text overflow, font fallback, WCAG contrast on the real pixels, safe area, minimum font size, literal colors); `compare` gives side by side, SSIM, per-layer error and per-text ink offset against a reference
- **Decomposition** — `scripts/layout_probe.py`: measures a finished artwork (colors, blocks, text lines, font fitting against Google Fonts, RANSAC circles) to write its Layout Spec

## Quick Start

```
/consistent-visual-generation new <name>     # interview mode for a new character
```

Existing character: attach the approved reference as Image 1, open the prompt with the style-reference header from section 3 of SKILL.md, and run every real test in a fresh chat.

Score each generated face against the canonical one (the models download on first use):

```bash
python scripts/face_similarity.py measure --ref /path/to/canonical-face.jpg /path/to/test-*.png
```

Graphic artifact: render the bundled templates (light and dark), then copy them into `brands/<brand>/` and fill in your own tokens, layout and content:

```bash
pip install pillow numpy playwright opencv-python psd-tools && python -m playwright install chromium
python scripts/layout_render.py render --layout templates/layout_spec_template.json \n    --content templates/content_template.json --theme dark --out out/card_dark.png --psd out/card_dark.psd
```

## See Also

- [SKILL.md](SKILL.md) — Full skill (mental model, folder structure, prompt recipe, browser ops, canon promotion)
- [interview.md](interview.md) — Interview rounds for a new character
- [templates/character_bible_template.json](templates/character_bible_template.json) — Character Bible template
- [scripts/face_similarity.py](scripts/face_similarity.py) — Face metric (setup, check, measure)
- [graphic-artifacts.md](graphic-artifacts.md) — Graphic artifacts: Layout Spec vocabulary, render cycle, decomposition mode, brand interview, AI plate prompt
- [templates/brand_bible_template.json](templates/brand_bible_template.json), [templates/layout_spec_template.json](templates/layout_spec_template.json), [templates/content_template.json](templates/content_template.json) — Brand Bible, Layout Spec and content templates
- [scripts/layout_render.py](scripts/layout_render.py) — Renderer (render, compare)
- [scripts/layout_probe.py](scripts/layout_probe.py) — Measurements for decomposition mode (colors, boxes, lines, fonts, circles)
