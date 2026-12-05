#!/usr/bin/env python3
"""Measure a finished artwork to write its Layout Spec (decomposition mode).

Nothing here guesses: each subcommand measures one thing and prints numbers that go straight into the JSON.

  colors   color of points (x,y) or the median of regions (x0,y0,x1,y1)
  boxes    boxes of the blocks of one color (connected components): cards, rings, buttons, dividers
  lines    text lines inside a region: top and bottom y, starting x and ink width
  fonts    which Google Fonts family (and at what size) reproduces measured text widths
  circles  center and radius of circles and arcs of one color (RANSAC), including those bleeding off the canvas

Typical use:

  python layout_probe.py colors art.png 20,20 860,520 --region 36,335,486,388
  python layout_probe.py boxes art.png --color "#FDC903" --tol 70 --min-area 400
  python layout_probe.py lines art.png --region 752,505,985,620
  python layout_probe.py fonts --text "Community Meetup=593" --cap 50.5 --weights 700,800 \
      --families "Roboto Condensed,Oswald,Barlow Condensed"
  python layout_probe.py fonts --text "An approach to=153" --text "AI costs=110" \
      --families "Roboto,Inter,Arimo,Open Sans"
  python layout_probe.py circles art.png --color "#D50605" --region 1300,0,1600,300 --count 1

Requires Pillow and numpy; opencv-python for boxes; playwright for fonts.
"""
from __future__ import annotations

import argparse
import asyncio
import statistics
import sys

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def hex2rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def rgb2hex(c):
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def color_mask(im, hexcolor, tol):
    return np.abs(im - hex2rgb(hexcolor)).sum(axis=2) <= tol


def box(s):
    return tuple(int(float(v)) for v in s.split(","))


# ---------------------------------------------------------------- colors
def cmd_colors(a):
    im = load(a.image)
    for p in a.points:
        x, y = box(p)
        print(f"point {x},{y}: {rgb2hex(im[y, x])}")
    for r in a.region or []:
        x0, y0, x1, y1 = box(r)
        reg = im[y0:y1, x0:x1].reshape(-1, 3)
        s = reg.sum(1)
        print(f"region {r}: median {rgb2hex(np.median(reg, 0))}  "
              f"darkest (4%) {rgb2hex(np.median(reg[s <= np.percentile(s, 4)], 0))}  "
              f"lightest (4%) {rgb2hex(np.median(reg[s >= np.percentile(s, 96)], 0))}")


# ---------------------------------------------------------------- boxes
def cmd_boxes(a):
    import cv2
    im = load(a.image)
    m = color_mask(im, a.color, a.tol)
    if a.region:
        x0, y0, x1, y1 = box(a.region)
        keep = np.zeros_like(m)
        keep[y0:y1, x0:x1] = True
        m &= keep
    n, _, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    rows = sorted([tuple(s) for s in st[1:] if s[4] >= a.min_area], key=lambda s: (s[1], s[0]))
    print(f"{len(rows)} block(s) of {a.color} (tol {a.tol}) with area >= {a.min_area}")
    for x, y, w, h, area in rows:
        print(f"  x={x} y={y} width={w} height={h}  area={area}")


# ---------------------------------------------------------------- lines
def cmd_lines(a):
    im = load(a.image)
    x0, y0, x1, y1 = box(a.region)
    reg = im[y0:y1, x0:x1]
    border = np.concatenate([reg[0], reg[-1], reg[:, 0], reg[:, -1]])
    bg = np.median(border, axis=0)
    ink = np.abs(reg - bg).sum(axis=2) > a.threshold
    rows = ink.sum(1) > 0
    lines, start = [], None
    for i, v in enumerate(list(rows) + [False]):
        if v and start is None:
            start = i
        if not v and start is not None:
            lines.append((start, i))
            start = None
    print(f"region background {rgb2hex(bg)}; {len(lines)} line(s) of ink")
    for s, e in lines:
        cols = np.where(ink[s:e].sum(0) > 0)[0]
        inkc = reg[s:e][ink[s:e]]
        print(f"  y={y0 + s}..{y0 + e} (height {e - s})  x={x0 + cols.min()}..{x0 + cols.max() + 1} "
              f"(width {cols.max() - cols.min() + 1})  color {rgb2hex(np.median(inkc, 0))}")


# ---------------------------------------------------------------- fonts
async def _measure(families, weights, texts):
    from playwright.async_api import async_playwright
    q = "&".join("family=" + f.replace(" ", "+") + ":wght@" + ";".join(str(w) for w in weights) for f in families)
    link = f"https://fonts.googleapis.com/css2?{q}&display=block"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        spans = "".join(f"<span style=\"font-family:'{f}';font-weight:{w}\">x</span>" for f in families for w in weights)
        await pg.set_content(f'<html><head><link rel="stylesheet" href="{link}"></head><body>{spans}</body></html>')
        await pg.wait_for_load_state("networkidle")
        await pg.evaluate("document.fonts.ready")
        res = await pg.evaluate("""([fams, ws, texts]) => { const c = document.createElement('canvas').getContext('2d'); const out = [];
            for (const f of fams) for (const w of ws) { c.font = `${w} 100px "${f}"`;
              out.push({f, w, ok: document.fonts.check(`${w} 100px "${f}"`), cap: c.measureText('H').actualBoundingBoxAscent,
                        widths: texts.map(t => c.measureText(t).width)}); }
            return out; }""", [families, weights, texts])
        await b.close()
    return res


def cmd_fonts(a):
    pairs = []
    for t in a.text:
        txt, _, w = t.rpartition("=")
        pairs.append((txt, float(w)))
    fams = [f.strip() for f in a.families.split(",")]
    weights = [int(w) for w in a.weights.split(",")]
    res = asyncio.run(_measure(fams, weights, [t for t, _ in pairs]))
    rows = []
    for r in res:
        if not r["ok"]:
            continue
        if a.cap:  # size from the cap height, error from the width
            size = 100 * a.cap / r["cap"]
            errs = [abs(m * size / 100 - w) / w for m, (_, w) in zip(r["widths"], pairs)]
        else:  # size from the median of the widths, error from the spread
            size = 100 * statistics.median(w / m for m, (_, w) in zip(r["widths"], pairs))
            errs = [abs(m * size / 100 - w) / w for m, (_, w) in zip(r["widths"], pairs)]
        rows.append((sum(errs) / len(errs) * 100, r["f"], r["w"], size))
    print("mean width error | family | weight | estimated size (px)")
    for err, f, w, size in sorted(rows)[: a.top]:
        print(f"  {err:5.2f}%  {f} {w}  {size:.1f}px")
    print("Width alone barely separates similar grotesques: check the letterforms (a, g, J, R) in a crop.")


# ---------------------------------------------------------------- circles
def _fit(P):
    x, y = P[:, 0].astype(float), P[:, 1].astype(float)
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    cx, cy, c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]
    return cx, cy, float(np.sqrt(c + cx * cx + cy * cy))


def cmd_circles(a):
    im = load(a.image)
    H, W, _ = im.shape
    m = color_mask(im, a.color, a.tol)
    x0, y0, x1, y1 = box(a.region) if a.region else (0, 0, W, H)
    sub = np.zeros_like(m)
    sub[y0:y1, x0:x1] = m[y0:y1, x0:x1]
    if a.outline:  # filled shape: use only its edge, without the canvas edge
        import cv2
        er = cv2.erode(sub.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        sub = sub & ~er
        sub[0, :] = sub[-1, :] = False
        sub[:, 0] = sub[:, -1] = False
    ys, xs = np.where(sub)
    P = np.c_[xs, ys]
    rng = np.random.default_rng(0)
    print(f"{len(P)} pixels of {a.color} in the region")
    for k in range(a.count):
        if len(P) < 30:
            break
        best = None
        for _ in range(3000):
            s = P[rng.choice(len(P), 3, replace=False)]
            try:
                cx, cy, r = _fit(s)
            except Exception:
                continue
            if not np.isfinite(r) or r < a.min_radius or r > 4 * max(W, H):
                continue
            inl = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r) < a.tol_px
            if best is None or inl.sum() > best[0]:
                best = (inl.sum(), inl)
        if best is None:
            break
        cx, cy, r = _fit(P[best[1]])
        print(f"  circle {k + 1}: center ({cx:.1f}, {cy:.1f}) radius {r:.1f}  "
              f"-> ellipse x={cx - r:.0f} y={cy - r:.0f} width={2 * r:.0f} height={2 * r:.0f}  ({best[0]} px)")
        P = P[~best[1]]
    print("Stroked arc: the measured radius is the centerline's; with strokeWidth s drawn inward, use radius + s/2.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("colors")
    c.add_argument("image")
    c.add_argument("points", nargs="*", help="x,y")
    c.add_argument("--region", action="append", help="x0,y0,x1,y1 (repeatable)")
    b = sub.add_parser("boxes")
    b.add_argument("image")
    b.add_argument("--color", required=True)
    b.add_argument("--tol", type=int, default=60, help="summed RGB distance (0-765)")
    b.add_argument("--min-area", type=int, default=300)
    b.add_argument("--region")
    l = sub.add_parser("lines")
    l.add_argument("image")
    l.add_argument("--region", required=True)
    l.add_argument("--threshold", type=int, default=90)
    f = sub.add_parser("fonts")
    f.add_argument("--text", action="append", required=True, help='"text=width_px" (repeatable)')
    f.add_argument("--cap", type=float, help="measured cap height (px); without it, fits by width only")
    f.add_argument("--families", required=True)
    f.add_argument("--weights", default="400")
    f.add_argument("--top", type=int, default=10)
    ci = sub.add_parser("circles")
    ci.add_argument("image")
    ci.add_argument("--color", required=True)
    ci.add_argument("--tol", type=int, default=90)
    ci.add_argument("--region")
    ci.add_argument("--count", type=int, default=1)
    ci.add_argument("--outline", action="store_true", help="filled shape: fit by its edge")
    ci.add_argument("--tol-px", type=float, default=2.0)
    ci.add_argument("--min-radius", type=float, default=20)
    a = ap.parse_args()
    {"colors": cmd_colors, "boxes": cmd_boxes, "lines": cmd_lines, "fonts": cmd_fonts, "circles": cmd_circles}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
