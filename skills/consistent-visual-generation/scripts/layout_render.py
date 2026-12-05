#!/usr/bin/env python3
"""Render a graphic artifact (banner, poster, card) from a layered Layout Spec.

A piece is the sum of three files, the way a character = Character Bible + reference + scene:

  Brand Bible   (identity/<brand>_brand_bible_vN.json)  tokens: colors, fonts, radii, assets, themes
  Layout Spec   (layouts/<piece>_<format>_vN.json)      the layers, bottom to top, as in a PSD
  Content       (pieces/<event>/content.json)           what changes per event: texts, photos, lists

Subcommands:

  render   Layout + content + theme -> PNG (and, on request, HTML, one PNG per layer and a layered PSD).
           Always writes a .report.json with the real box of every layer and the automated checklist:
           empty slot, text that did not fit, WCAG contrast, layer outside the safe area,
           literal color outside the Brand Bible, font that did not load.
  compare  Reference x render: side by side, difference map, global SSIM and per-layer error.

Usage:

  python layout_render.py render --layout L.json --content C.json [--theme dark] \
      --out out/piece.png [--html] [--layers-dir out/layers] [--psd out/piece.psd] [--scale 2]
  python layout_render.py compare --ref original.png --render out/piece.png \
      [--report out/piece.report.json] --out out/comp.jpg

Requires: playwright (python -m playwright install chromium), Pillow, numpy. opencv-python is optional
(SSIM). psd-tools is optional (only for --psd). Google Fonts and Iconify icons are fetched by the
browser at render time, so rendering needs network access; a local font comes in with "source": "file".
"""
from __future__ import annotations

import argparse
import asyncio
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

TOKEN_RE = re.compile(r"^\{([A-Za-z0-9_.\-]+)\}$")
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
TEXT_LIKE = {"text"}
COLOR_KEYS = {"fill", "stroke", "color", "shadowColor"}


# --------------------------------------------------------------------------- loading and resolution

def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def to_uri(value: str, base: Path) -> str:
    """Path relative to the file that declared it -> file:// URI. URLs and data: pass through."""
    if re.match(r"^(https?:|data:|file:)", value):
        return value
    p = (base / value).resolve()
    return p.as_uri()


class Resolver:
    def __init__(self, brand: dict, brand_dir: Path, theme: str | None):
        self.brand_dir = brand_dir
        tokens = dict(brand.get("tokens", {}))
        if theme:
            themes = brand.get("themes", {})
            if theme not in themes and theme != brand.get("_meta", {}).get("default_theme"):
                raise SystemExit(f"theme '{theme}' does not exist in the Brand Bible (it has: {', '.join(themes) or 'none'})")
            tokens.update(themes.get(theme, {}))
        self.tokens = tokens
        self.literal_colors: list[str] = []

    def token(self, name: str, seen=()):
        if name not in self.tokens:
            raise SystemExit(f"token '{{{name}}}' does not exist in the Brand Bible")
        if name in seen:
            raise SystemExit(f"token cycle: {' -> '.join(seen + (name,))}")
        val = self.tokens[name]
        if isinstance(val, str):
            m = TOKEN_RE.match(val)
            if m:
                return self.token(m.group(1), seen + (name,))
            if name.startswith("asset."):
                return to_uri(val, self.brand_dir)
        return val

    def value(self, val, key: str = "", where: str = ""):
        if isinstance(val, str):
            m = TOKEN_RE.match(val)
            if m:
                return self.token(m.group(1))
            if key in COLOR_KEYS and HEX_RE.match(val):
                self.literal_colors.append(f"{where}.{key} = {val}")
        if isinstance(val, dict):
            return {k: self.value(v, k, where) for k, v in val.items()}
        if isinstance(val, list):
            return [self.value(v, key, where) for v in val]
        return val


# --------------------------------------------------------------------------- HTML

def px(v) -> str:
    return f"{v}px" if isinstance(v, (int, float)) else str(v)


def box_css(layer: dict, in_flow: bool = False) -> list[str]:
    if in_flow:  # child of an auto layout: position comes from the flow, not from x/y
        css = ["position:relative", "flex:none"]
    else:
        css = ["position:absolute", f"left:{px(layer.get('x', 0))}", f"top:{px(layer.get('y', 0))}"]
    if "width" in layer:
        css.append(f"width:{px(layer['width'])}")
    if "height" in layer:
        css.append(f"height:{px(layer['height'])}")
    if layer.get("rotation"):
        css.append(f"transform:rotate({layer['rotation']}deg)")
        css.append(f"transform-origin:{layer.get('rotationOrigin', 'center')}")
    if "opacity" in layer:
        css.append(f"opacity:{layer['opacity']}")
    if layer.get("blendMode"):
        css.append(f"mix-blend-mode:{layer['blendMode']}")
    if layer.get("visible") is False:
        css.append("display:none")
    return css


def auto_layout_css(layer: dict) -> list[str]:
    """layoutMode/itemSpacing/padding/primaryAxisAlign/counterAxisAlign, like Figma auto layout."""
    mode = layer.get("layoutMode")
    if not mode:
        return []
    al = {"start": "flex-start", "center": "center", "end": "flex-end", "space-between": "space-between",
          "baseline": "baseline"}
    css = ["display:flex", f"flex-direction:{'row' if mode == 'horizontal' else 'column'}",
           f"gap:{px(layer.get('itemSpacing', 0))}",
           f"justify-content:{al[layer.get('primaryAxisAlign', 'start')]}",
           f"align-items:{al[layer.get('counterAxisAlign', 'start')]}"]
    if "padding" in layer:
        pd = layer["padding"]
        css.append("padding:" + (" ".join(px(v) for v in pd) if isinstance(pd, list) else px(pd)))
    return css


def radius_css(r) -> str:
    if isinstance(r, list):
        return "border-radius:" + " ".join(px(v) for v in r)
    return f"border-radius:{px(r)}"


def shadow_css(sh: dict, for_text=False) -> str:
    x, y, blur, color = sh.get("x", 0), sh.get("y", 0), sh.get("blur", 0), sh.get("color", "rgba(0,0,0,.25)")
    if for_text:
        return f"filter:drop-shadow({px(x)} {px(y)} {px(blur)} {color})"
    return f"box-shadow:{px(x)} {px(y)} {px(blur)} {sh.get('spread', 0)}px {color}"


def fade_css(fades: list[dict]) -> str:
    """fade: [{"to": "bottom", "start": 0.6}] -> a mask that fades to transparent in that direction."""
    grads = []
    for f in fades:
        start = f.get("start", 0.6)
        end = f.get("end", 1.0)
        grads.append(f"linear-gradient(to {f['to']}, #000 {start*100:.1f}%, transparent {end*100:.1f}%)")
    g = ", ".join(grads)
    comp = "intersect" if len(grads) > 1 else "add"
    return f"-webkit-mask-image:{g};mask-image:{g};mask-composite:{comp};-webkit-mask-composite:source-in"


def text_style(layer: dict) -> list[str]:
    css = []
    mapping = {
        "fontFamily": lambda v: f"font-family:'{v}'",
        "fontSize": lambda v: f"font-size:{px(v)}",
        "fontWeight": lambda v: f"font-weight:{v}",
        "fontStyle": lambda v: f"font-style:{v}",
        "lineHeight": lambda v: f"line-height:{v}",
        "letterSpacing": lambda v: f"letter-spacing:{px(v)}",
        "textTransform": lambda v: f"text-transform:{v}",
        "fill": lambda v: f"color:{v}",
        "textDecoration": lambda v: f"text-decoration:{v}",
    }
    for k, fn in mapping.items():
        if k in layer:
            css.append(fn(layer[k]))
    return css


class Builder:
    def __init__(self, layout: dict, layout_dir: Path, content: dict, content_dir: Path, res: Resolver):
        self.layout = layout
        self.layout_dir = layout_dir
        self.slots = content.get("slots", {})
        self.content_dir = content_dir
        self.res = res
        self.components = layout.get("components", {})
        self.meta: dict[str, dict] = {}  # id -> metadata for the report
        self.missing: list[str] = []
        self.fonts_used: set[tuple[str, str]] = set()

    # an image slot is relative to the content file; a literal is relative to the layout
    def slot_value(self, name: str, scope: dict | None, lid: str):
        src = scope if scope is not None else self.slots
        if name in src:
            return src[name], True
        self.missing.append(f"{lid}: slot '{name}' has no value in the content")
        return None, True

    def image_src(self, layer: dict, scope: dict | None, lid: str):
        if "slot" in layer:
            v, _ = self.slot_value(layer["slot"], scope, lid)
            if v is None:
                return None
            if isinstance(v, str) and TOKEN_RE.match(v):
                return self.res.value(v)
            return to_uri(v, self.content_dir)
        src = layer.get("src")
        if src is None:
            return None
        if isinstance(src, str) and src.startswith("asset:"):
            return self.res.token("asset." + src[6:])
        if src.startswith("file:") or src.startswith("http") or src.startswith("data:"):
            return src
        return to_uri(src, self.layout_dir)

    def text_value(self, layer: dict, scope: dict | None, lid: str) -> str:
        if "runs" in layer:
            parts = []
            for i, run in enumerate(layer["runs"]):
                run = self.res.value(run, where=f"{lid}.runs[{i}]")
                if "slot" in run:
                    v, _ = self.slot_value(run["slot"], scope, lid)
                    t = "" if v is None else str(v)
                else:
                    t = run.get("text", "")
                style = ";".join(text_style(run))
                parts.append(f'<span style="{style}">{html.escape(t)}</span>')
            return "".join(parts)
        if "slot" in layer:
            v, _ = self.slot_value(layer["slot"], scope, lid)
            t = "" if v is None else str(v)
        else:
            t = layer.get("text", "")
        if layer.get("prefix"):
            t = layer["prefix"] + t
        return html.escape(t)

    def layer_html(self, raw: dict, path: str, scope: dict | None, in_flow: bool = False) -> str:
        lid = f"{path}{raw['id']}"
        layer = self.res.value({k: v for k, v in raw.items() if k not in ("children", "runs")}, where=lid)
        if "runs" in raw:
            layer["runs"] = raw["runs"]
        t = layer["type"]
        self.meta[lid] = {
            "type": t,
            "role": layer.get("role"),
            "bleed": bool(layer.get("bleed")),
            "fill": layer.get("fill") if t == "text" else None,
            "fontSize": layer.get("fontSize"),
            "slot": layer.get("slot"),
            "name": layer.get("name"),
        }
        if t == "text":
            fam = layer.get("fontFamily")
            if fam:
                self.fonts_used.add((fam, str(layer.get("fontWeight", 400))))
            for run in raw.get("runs", []):
                rr = self.res.value(run)
                if rr.get("fontFamily") or fam:
                    self.fonts_used.add((rr.get("fontFamily", fam), str(rr.get("fontWeight", layer.get("fontWeight", 400)))))
        css = box_css(layer, in_flow)
        attrs = f'data-layer="{html.escape(lid)}" data-type="{t}"'
        inner = ""

        if t in ("rect", "ellipse"):
            if "fill" in layer:
                css.append(f"background:{layer['fill']}")
            if "stroke" in layer:
                css.append(f"border:{px(layer.get('strokeWidth', 1))} {layer.get('strokeStyle', 'solid')} {layer['stroke']}")
            css.append("box-sizing:border-box")
            if t == "ellipse":
                css.append("border-radius:50%")
            elif "cornerRadius" in layer:
                css.append(radius_css(layer["cornerRadius"]))
            if "shadow" in layer:
                css.append(shadow_css(layer["shadow"]))
            if "fade" in layer:
                css.append(fade_css(layer["fade"]))

        elif t == "text":
            va = {"top": "flex-start", "middle": "center", "bottom": "flex-end"}[layer.get("verticalAlign", "top")]
            ha = layer.get("align", "left")
            css += ["display:flex", f"align-items:{va}", "box-sizing:border-box"]
            if layer.get("wrap") is False:
                css.append("white-space:nowrap")
            css += text_style(layer)
            if "shadow" in layer:
                css.append(shadow_css(layer["shadow"], for_text=True))
            fit = layer.get("textOverflow", "clip")
            attrs += f' data-fit="{fit}" data-min="{layer.get("minFontSize", 0)}" data-maxlines="{layer.get("maxLines", 0)}"'
            ws = "white-space:nowrap" if layer.get("wrap") is False else "white-space:pre-wrap"
            inner = f'<span class="t" style="display:block;width:100%;text-align:{ha};{ws}">{self.text_value(layer, scope, lid)}</span>'

        elif t == "image":
            src = self.image_src(layer, scope, lid)
            css.append("overflow:hidden")
            if "fill" in layer:  # placeholder color, shown while there is no image
                css.append(f"background:{layer['fill']}")
            mask = layer.get("mask")
            if mask == "circle":
                css.append("border-radius:50%")
            elif "cornerRadius" in layer:
                css.append(radius_css(layer["cornerRadius"]))
            if "fade" in layer:
                css.append(fade_css(layer["fade"]))
            if "shadow" in layer:
                css.append(shadow_css(layer["shadow"], for_text=True))
            fit = layer.get("objectFit", "cover")
            pos = layer.get("focus", "50% 50%")
            zoom = layer.get("zoom", 1)
            img_css = f"width:100%;height:100%;object-fit:{fit};object-position:{pos};display:block"
            if zoom != 1:
                img_css += f";transform:scale({zoom});transform-origin:{pos}"
            if src and src.startswith("file:"):
                from urllib.request import url2pathname
                from urllib.parse import urlparse
                fp = Path(url2pathname(urlparse(src).path))
                if not fp.exists():
                    self.missing.append(f"{lid}: image file does not exist: {fp}")
                    src = None
            if src:
                inner = f'<img src="{html.escape(src)}" style="{img_css}">'
            if "ring" in layer:  # ring over the photo, drawn inward
                ring = layer["ring"]
                inner += (f'<div style="position:absolute;inset:0;border-radius:inherit;'
                          f'box-shadow:inset 0 0 0 {px(ring.get("width", 6))} {ring["color"]}"></div>')
                css.append("position:absolute")

        elif t == "icon":
            color = layer.get("fill", "#000")
            icon, base = layer.get("icon"), self.layout_dir
            if "slot" in layer:  # icon from the content: an Iconify name ("mdi:youtube") or an SVG path
                icon, _ = self.slot_value(layer["slot"], scope, lid)
                base = self.content_dir
            if icon and re.match(r"^[a-z0-9-]+:[a-z0-9-]+$", icon):
                prefix, name = icon.split(":", 1)
                src = f"https://api.iconify.design/{prefix}/{name}.svg?color={quote(color)}"
            elif icon:
                src = to_uri(icon, base)
            else:
                src = to_uri(layer["src"], self.layout_dir)
            inner = f'<img src="{html.escape(src)}" style="width:100%;height:100%;display:block">'
            if "background" in layer:
                css.append(f"background:{layer['background']}")
            if "cornerRadius" in layer:
                css.append(radius_css(layer["cornerRadius"]))
            if "padding" in layer:
                css.append(f"padding:{px(layer['padding'])}")
            css.append("box-sizing:border-box")

        elif t == "group":
            flow = bool(layer.get("layoutMode"))
            inner = "".join(self.layer_html(ch, lid + ".", scope, flow) for ch in raw.get("children", []))
            if "fill" in layer:
                css.append(f"background:{layer['fill']}")
            if "cornerRadius" in layer:
                css.append(radius_css(layer["cornerRadius"]))
            if "shadow" in layer:
                css.append(shadow_css(layer["shadow"]))
            if layer.get("clip"):
                css.append("overflow:hidden")
            css += auto_layout_css(layer)

        elif t == "repeat":
            items, _ = self.slot_value(layer["slot"], scope, lid)
            items = items or []
            comp = self.components[layer["component"]]
            cw, ch = comp.get("width"), comp.get("height")
            n = len(items)
            cells = layer.get("cells")
            if layer.get("layoutMode"):
                pos = []
            elif cells:
                pos = [(c["x"], c["y"]) for c in cells[:n]]
            else:
                flow = layer.get("flow", {})
                gap = flow.get("gap", 0)
                direction = flow.get("direction", "row")
                span = layer.get("width" if direction == "row" else "height", 0)
                size = cw if direction == "row" else ch
                total = n * size + max(n - 1, 0) * gap
                justify = flow.get("justify", "start")
                start = {"start": 0, "center": (span - total) / 2, "end": span - total}.get(justify, 0)
                pos = []
                for i in range(n):
                    off = start + i * (size + gap)
                    pos.append((off, 0) if direction == "row" else (0, off))
            parts = []
            comp_flow = bool(comp.get("layoutMode"))
            for i, item in enumerate(items):
                kids = "".join(self.layer_html(c, f"{lid}.{i}.", item, comp_flow) for c in comp["children"])
                self.meta[f"{lid}.{i}"] = {"type": "item", "role": None, "bleed": False}
                ccss = auto_layout_css(comp)
                if layer.get("layoutMode"):  # the repeat itself in auto layout: items flow
                    ccss.append("position:relative;flex:none")
                    if cw:
                        ccss.append(f"width:{cw}px")
                    if ch:
                        ccss.append(f"height:{ch}px")
                else:
                    ix, iy = pos[i]
                    ccss.append(f"position:absolute;left:{ix}px;top:{iy}px;width:{cw}px;height:{ch}px")
                parts.append(f'<div data-layer="{lid}.{i}" data-type="item" style="{";".join(ccss)}">{kids}</div>')
            inner = "".join(parts)
            css += auto_layout_css(layer)
        else:
            raise SystemExit(f"{lid}: unknown layer type '{t}'")

        if layer.get("css"):  # escape hatch: raw CSS, recorded in the report
            css += [f"{k}:{v}" for k, v in layer["css"].items()]
            self.meta[lid]["raw_css"] = True
        return f'<div {attrs} style="{";".join(css)}">{inner}</div>'

    def font_links(self, brand: dict) -> str:
        out = []
        google = []
        for f in brand.get("fonts", []):
            if f.get("source", "google") == "google":
                w = ";".join(str(x) for x in sorted(f.get("weights", [400, 700])))
                ital = f.get("italic", False)
                if ital:
                    spec = "ital,wght@" + ";".join([f"0,{x}" for x in sorted(f.get("weights", [400]))] +
                                                   [f"1,{x}" for x in sorted(f.get("weights", [400]))])
                else:
                    spec = f"wght@{w}"
                google.append("family=" + f["family"].replace(" ", "+") + ":" + spec)
            elif f.get("source") == "file":
                for w, path in f.get("files", {}).items():
                    out.append(f"@font-face{{font-family:'{f['family']}';font-weight:{w};"
                               f"src:url('{to_uri(path, self.res.brand_dir)}')}}")
        links = ""
        if google:
            links += f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{"&".join(google)}&display=block">'
        if out:
            links += "<style>" + "".join(out) + "</style>"
        return links

    def document(self, brand: dict) -> str:
        m = self.layout["_meta"]["canvas"]
        w, h = m["width"], m["height"]
        bg = self.res.value(self.layout["_meta"].get("background", "transparent"))
        body = "".join(self.layer_html(l, "", None) for l in self.layout["layers"])
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{self.font_links(brand)}
<style>html,body{{margin:0;padding:0;background:transparent}}
#canvas{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{bg}}}
#canvas *{{box-sizing:border-box}}</style></head>
<body><div id="canvas">{body}</div></body></html>"""


# --------------------------------------------------------------------------- JS in the browser

FIT_JS = r"""
() => {
  const out = [];
  for (const el of document.querySelectorAll('[data-type="text"]')) {
    const span = el.querySelector('.t');
    const fit = el.dataset.fit, min = parseFloat(el.dataset.min) || 0, maxLines = parseInt(el.dataset.maxlines) || 0;
    const cs = getComputedStyle(el);
    let size = parseFloat(cs.fontSize);
    const start = size;
    const lh = () => { const v = getComputedStyle(el).lineHeight; return v === 'normal' ? parseFloat(getComputedStyle(el).fontSize) * 1.2 : parseFloat(v); };
    const lines = () => Math.round(span.getBoundingClientRect().height / lh());
    const over = () => span.scrollWidth > el.clientWidth + 0.5 || span.getBoundingClientRect().height > el.clientHeight + 0.5 || (maxLines && lines() > maxLines);
    if (fit === 'fit') {
      while (over() && size > Math.max(min, 4)) { size -= 0.5; el.style.fontSize = size + 'px'; }
    }
    out.push({id: el.dataset.layer, fontSize: size, startFontSize: start, lines: lines(), overflow: over(), text: span.innerText});
  }
  return out;
}
"""

BOXES_JS = r"""
() => {
  const c = document.getElementById('canvas').getBoundingClientRect();
  const out = {};
  for (const el of document.querySelectorAll('[data-layer]')) {
    let r = el.getBoundingClientRect();
    if (el.dataset.type === 'text') { const s = el.querySelector('.t').getBoundingClientRect();
      // ink box: the real width of the lines
      const range = document.createRange(); range.selectNodeContents(el.querySelector('.t'));
      const rr = range.getBoundingClientRect(); r = {left: rr.left, top: s.top, width: rr.width, height: s.height}; }
    out[el.dataset.layer] = {x: r.left - c.left, y: r.top - c.top, width: r.width, height: r.height,
      frameX: el.getBoundingClientRect().left - c.left, frameY: el.getBoundingClientRect().top - c.top,
      frameW: el.getBoundingClientRect().width, frameH: el.getBoundingClientRect().height};
  }
  return out;
}
"""

FONTS_JS = r"""
(list) => list.map(([f, w]) => [f, w, document.fonts.check(`${w} 20px "${f}"`)])
"""


# --------------------------------------------------------------------------- render

def wcag_lum(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = wcag_lum(a), wcag_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_color(c: str):
    if not c:
        return None
    c = c.strip()
    if HEX_RE.match(c):
        h = c[1:]
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.match(r"rgba?\(([^)]+)\)", c)
    if m:
        return tuple(int(float(v)) for v in m.group(1).split(",")[:3])
    return None


async def render(args):
    from playwright.async_api import async_playwright
    from PIL import Image
    import numpy as np

    layout_path = Path(args.layout).resolve()
    content_path = Path(args.content).resolve()
    layout = load_json(layout_path)
    content = load_json(content_path)
    brand_rel = layout["_meta"].get("brand")
    if args.brand:
        brand_path = Path(args.brand).resolve()
    elif brand_rel:
        brand_path = (layout_path.parent / brand_rel).resolve()
    else:
        raise SystemExit("no Brand Bible: pass --brand or fill in _meta.brand in the layout")
    brand = load_json(brand_path)
    theme = args.theme or content.get("_meta", {}).get("theme") or layout["_meta"].get("default_theme")
    res = Resolver(brand, brand_path.parent, theme)
    b = Builder(layout, layout_path.parent, content, content_path.parent, res)
    doc = b.document(brand)

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    html_path = out.with_suffix(".html")
    html_path.write_text(doc, encoding="utf-8")
    cw, chh = layout["_meta"]["canvas"]["width"], layout["_meta"]["canvas"]["height"]
    scale = args.scale

    report = {"layout": str(layout_path), "content": str(content_path), "brand": str(brand_path),
              "theme": theme, "canvas": [cw, chh], "issues": [], "text": [], "boxes": {}, "contrast": []}

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": cw, "height": chh}, device_scale_factor=scale)
        await page.goto(html_path.as_uri())
        await page.wait_for_load_state("networkidle")
        await page.evaluate("document.fonts.ready")
        fonts = await page.evaluate(FONTS_JS, sorted(b.fonts_used))
        for f, w, ok in fonts:
            if not ok:
                report["issues"].append({"level": "error", "check": "font",
                                         "msg": f"font '{f}' weight {w} did not load: the browser used a fallback"})
        report["text"] = await page.evaluate(FIT_JS)
        report["boxes"] = await page.evaluate(BOXES_JS)
        canvas = page.locator("#canvas")
        await canvas.screenshot(path=str(out), omit_background=True)

        # contrast: the real background under each text, with every text hidden
        await page.add_style_tag(content='[data-type="text"]{visibility:hidden!important}')
        bg_path = out.with_name(out.stem + ".__bg.png")
        await canvas.screenshot(path=str(bg_path), omit_background=False)
        bg = np.array(Image.open(bg_path).convert("RGB"))
        bg_path.unlink()
        await page.evaluate("document.querySelectorAll('style:last-of-type').forEach(s=>s.remove())")

        layer_files = []
        if args.layers_dir or args.psd:
            ldir = Path(args.layers_dir).resolve() if args.layers_dir else out.parent / (out.stem + "_layers")
            ldir.mkdir(parents=True, exist_ok=True)
            layer_files = await export_layers(page, canvas, layout, report["boxes"], ldir, scale)
        await browser.close()

    # ---- automated checklist
    for t in report["text"]:
        meta = b.meta.get(t["id"], {})
        if t["overflow"]:
            report["issues"].append({"level": "error", "check": "text", "layer": t["id"],
                                     "msg": f"text did not fit its box ({t['lines']} lines, {t['fontSize']}px)"})
        elif t["fontSize"] < t["startFontSize"]:
            report["issues"].append({"level": "warning", "check": "text", "layer": t["id"],
                                     "msg": f"font shrunk from {t['startFontSize']} to {t['fontSize']}px to fit"})
        min_px = layout["_meta"].get("min_font_size")
        if min_px and t["text"].strip() and t["fontSize"] < min_px:
            report["issues"].append({"level": "warning", "check": "legibility", "layer": t["id"],
                                     "msg": f"{t['fontSize']}px is below the format minimum ({min_px}px)"})
        if not t["text"].strip():
            report["issues"].append({"level": "warning", "check": "text", "layer": t["id"], "msg": "empty text"})
        box = report["boxes"].get(t["id"])
        fill = parse_color(meta.get("fill") or "")
        if box and fill and box["width"] > 0 and t["text"].strip():
            x0, y0 = int(max(box["x"], 0) * scale), int(max(box["y"], 0) * scale)
            x1, y1 = int(min(box["x"] + box["width"], cw) * scale), int(min(box["y"] + box["height"], chh) * scale)
            if x1 > x0 and y1 > y0:
                region = bg[y0:y1, x0:x1].reshape(-1, 3).astype(float)
                med = tuple(int(v) for v in np.median(region, axis=0))
                # per-pixel contrast; the 10th percentile catches text running over another shape
                c = region / 255
                lin = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
                lum = lin @ np.array([0.2126, 0.7152, 0.0722])
                lf = wcag_lum(fill)
                per_px = (np.maximum(lum, lf) + 0.05) / (np.minimum(lum, lf) + 0.05)
                ratio = contrast(fill, med)
                worst = float(np.percentile(per_px, 10))
                big = (t["fontSize"] or 0) >= 24
                need = 3.0 if big else 4.5
                report["contrast"].append({"layer": t["id"], "ratio": round(ratio, 2), "ratio_p10": round(worst, 2),
                                           "fill": meta.get("fill"), "background": "#%02X%02X%02X" % med, "min": need})
                if min(ratio, worst) < need:
                    where = "on the median background" if ratio < need else "on part of the background (text over another shape?)"
                    report["issues"].append({"level": "warning", "check": "contrast", "layer": t["id"],
                                             "msg": f"contrast {min(ratio, worst):.2f}:1 < {need}:1 {where} (WCAG AA, {'large' if big else 'normal'} text)"})
    safe = layout["_meta"].get("safe_area")
    if safe:
        sx, sy, sw, sh = safe["x"], safe["y"], safe["width"], safe["height"]
        for lid, box in report["boxes"].items():
            meta = b.meta.get(lid, {})
            if meta.get("bleed") or meta.get("role") == "decor" or meta.get("type") in ("item", "group", "repeat"):
                continue
            if meta.get("type") not in ("text", "icon", "image"):
                continue
            if box["width"] == 0:
                continue
            if box["x"] < sx - 0.5 or box["y"] < sy - 0.5 or box["x"] + box["width"] > sx + sw + 0.5 or box["y"] + box["height"] > sy + sh + 0.5:
                report["issues"].append({"level": "warning", "check": "safe area", "layer": lid,
                                         "msg": "layer leaves the safe area (mark it bleed: true if on purpose)"})
    for m in b.missing:
        report["issues"].append({"level": "error", "check": "slot", "msg": m})
    for lc in res.literal_colors:
        report["issues"].append({"level": "warning", "check": "token", "msg": f"literal color outside the Brand Bible: {lc}"})
    report["layer_files"] = layer_files
    report["png"] = str(out)

    if args.psd:
        write_psd(Path(args.psd).resolve(), layer_files, (cw * scale, chh * scale), out)
        report["psd"] = str(Path(args.psd).resolve())
    if not args.html:
        html_path.unlink()
    else:
        report["html"] = str(html_path)

    rep_path = Path(args.report).resolve() if args.report else out.with_suffix(".report.json")
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    errs = [i for i in report["issues"] if i["level"] == "error"]
    warns = [i for i in report["issues"] if i["level"] == "warning"]
    print(f"render: {out}  ({cw}x{chh} @{scale}x, theme {theme})")
    for i in report["issues"]:
        print(f"  [{i['level']}] {i['check']}: {i.get('layer', '')} {i['msg']}")
    print(f"checklist: {len(errs)} error(s), {len(warns)} warning(s). report: {rep_path}")
    return 1 if errs else 0


async def export_layers(page, canvas, layout, boxes, ldir: Path, scale):
    """One transparent PNG per leaf layer (groups and repeats become folders in the PSD)."""
    files = []

    async def shoot(lid: str, fname: str):
        await page.evaluate("""(lid) => {
            for (const el of document.querySelectorAll('[data-layer]')) el.style.visibility = 'hidden';
            const t = document.querySelector(`[data-layer="${lid}"]`);
            t.style.visibility = 'visible';
            for (const k of t.querySelectorAll('[data-layer]')) k.style.visibility = 'visible';
        }""", lid)
        path = ldir / fname
        await canvas.screenshot(path=str(path), omit_background=True)
        return path

    async def visit(layer_list, prefix, group_path):
        for raw in layer_list:
            lid = f"{prefix}{raw['id']}"
            t = raw["type"]
            if t == "repeat":
                n = len([k for k in boxes if re.match(re.escape(lid) + r"\.\d+$", k)])
                comp = layout["components"][raw["component"]]
                for i in range(n):
                    await visit(comp["children"], f"{lid}.{i}.", group_path + [raw["id"], f"{raw['id']} {i + 1}"])
            elif t == "group":
                if raw.get("fill"):
                    # the group's own fill becomes a layer of its own
                    await page.evaluate("""(lid)=>{for (const el of document.querySelectorAll('[data-layer]')) el.style.visibility='hidden';
                        const t=document.querySelector(`[data-layer="${lid}"]`); t.style.visibility='visible';}""", lid)
                    path = ldir / f"{len(files):03d}_{lid}__background.png"
                    await canvas.screenshot(path=str(path), omit_background=True)
                    files.append({"id": lid + ".background", "name": (raw.get("name") or raw["id"]) + " (background)",
                                  "group": group_path + [raw["id"]], "file": str(path)})
                await visit(raw.get("children", []), lid + ".", group_path + [raw["id"]])
            else:
                path = await shoot(lid, f"{len(files):03d}_{lid}.png")
                files.append({"id": lid, "name": raw.get("name") or raw["id"], "group": group_path, "file": str(path)})

    await visit(layout["layers"], "", [])
    await page.evaluate("for (const el of document.querySelectorAll('[data-layer]')) el.style.visibility=''")
    return files


def write_psd(psd_path: Path, layer_files, size, composite_png: Path):
    """PSD with one pixel layer per element, named by its id, inside folders (groups and repeats).

    psd-tools >= 1.11 (create_group/create_pixel_layer). Text becomes pixels: psd-tools does not create
    editable text layers. For editable text the path is ag-psd (Node), see graphic-artifacts.md.
    """
    try:
        from psd_tools import PSDImage
    except ImportError:
        raise SystemExit("--psd needs psd-tools >= 1.11: pip install psd-tools")
    from PIL import Image

    psd = PSDImage.new("RGBA", (int(size[0]), int(size[1])))
    groups: dict[tuple, object] = {}

    def container(path: list[str]):
        if not path:
            return psd
        key = tuple(path)
        if key not in groups:
            groups[key] = container(path[:-1]).create_group(name=path[-1], open_folder=False)
        return groups[key]

    n = 0
    for lf in layer_files:
        im = Image.open(lf["file"]).convert("RGBA")
        bbox = im.getbbox()
        if not bbox:
            continue
        container(lf["group"]).create_pixel_layer(im.crop(bbox), name=lf["name"], top=bbox[1], left=bbox[0])
        n += 1
    psd.save(str(psd_path))
    print(f"psd: {psd_path} ({n} layers)")


# --------------------------------------------------------------------------- compare

def compare(args):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np

    ref = Image.open(args.ref).convert("RGB")
    ren = Image.open(args.render).convert("RGBA")
    flat = Image.new("RGB", ren.size, (255, 255, 255))
    flat.paste(ren, mask=ren.split()[3])
    ren = flat
    note = ""
    if ren.size != ref.size:
        note = f"different sizes: reference {ref.size}, render {ren.size}; render resized"
        ren = ren.resize(ref.size, Image.LANCZOS)
    a = np.asarray(ref).astype(np.float32)
    b = np.asarray(ren).astype(np.float32)
    diff = np.abs(a - b).mean(axis=2)
    mae = float(diff.mean())

    ssim = None
    try:
        import cv2
        ga = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float64)
        gb = cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float64)
        C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        k = (11, 11)
        mu1, mu2 = cv2.GaussianBlur(ga, k, 1.5), cv2.GaussianBlur(gb, k, 1.5)
        s1 = cv2.GaussianBlur(ga * ga, k, 1.5) - mu1 ** 2
        s2 = cv2.GaussianBlur(gb * gb, k, 1.5) - mu2 ** 2
        s12 = cv2.GaussianBlur(ga * gb, k, 1.5) - mu1 * mu2
        smap = ((2 * mu1 * mu2 + C1) * (2 * s12 + C2)) / ((mu1 ** 2 + mu2 ** 2 + C1) * (s1 + s2 + C2))
        ssim = float(smap.mean())
    except ImportError:
        pass

    per_layer = []
    W0, H0 = ref.size
    rep_types = {}
    if args.report:
        rep = load_json(Path(args.report))
        rep_types = {t["id"]: "text" for t in rep.get("text", [])}
        sx = ref.size[0] / rep["canvas"][0]
        sy = ref.size[1] / rep["canvas"][1]
        for lid, box in rep["boxes"].items():
            x0, y0 = int(max(box["frameX"], 0) * sx), int(max(box["frameY"], 0) * sy)
            x1 = int(min(box["frameX"] + box["frameW"], rep["canvas"][0]) * sx)
            y1 = int(min(box["frameY"] + box["frameH"], rep["canvas"][1]) * sy)
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue
            per_layer.append((float(diff[y0:y1, x0:x1].mean()), lid, (x0, y0, x1, y1)))
        per_layer.sort(reverse=True)

    # ink offset per text layer: how far to move x/y to match the reference
    ink = []
    if args.report:
        def ink_box(arr, x0, y0, x1, y1):
            reg = arr[y0:y1, x0:x1]
            border = np.concatenate([reg[0], reg[-1], reg[:, 0], reg[:, -1]])
            bgc = np.median(border, axis=0)
            m = np.abs(reg - bgc).sum(axis=2) > 90
            ys, xs = np.where(m)
            if len(xs) < 4:
                return None
            return x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1
        for lid, box in rep["boxes"].items():
            if rep_types.get(lid) != "text":
                continue
            m = 6
            x0, y0 = int(max(box["x"] * sx - m, 0)), int(max(box["y"] * sy - m, 0))
            x1 = int(min((box["x"] + box["width"]) * sx + m, W0))
            y1 = int(min((box["y"] + box["height"]) * sy + m, H0))
            if x1 - x0 < 4 or y1 - y0 < 4:
                continue
            ra, rb = ink_box(a, x0, y0, x1, y1), ink_box(b, x0, y0, x1, y1)
            if ra and rb:
                ink.append({"layer": lid, "dx": int(ra[0] - rb[0]), "dy": int(ra[1] - rb[1]),
                            "dw": int((ra[2] - ra[0]) - (rb[2] - rb[0])), "dh": int((ra[3] - ra[1]) - (rb[3] - rb[1]))})

    # image: reference | render | difference (the brighter, the more different)
    heat = np.clip(diff * 3, 0, 255).astype(np.uint8)
    heat_rgb = np.stack([heat, (heat * 0.35).astype(np.uint8), np.zeros_like(heat)], axis=2)
    W, H = ref.size
    pad, top = 16, 44
    sheet = Image.new("RGB", (W * 3 + pad * 4, H + top + pad), (24, 24, 24))
    for i, (im, label) in enumerate([(ref, "reference"), (ren, "render"), (Image.fromarray(heat_rgb), "difference x3")]):
        sheet.paste(im, (pad + i * (W + pad), top))
        d = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype("arial.ttf", 22)
        except OSError:
            font = ImageFont.load_default()
        d.text((pad + i * (W + pad), 10), label, fill=(230, 230, 230), font=font)
    if per_layer:
        d = ImageDraw.Draw(sheet)
        for err, lid, (x0, y0, x1, y1) in per_layer[:5]:
            ox = pad + 2 * (W + pad)
            d.rectangle((ox + x0, top + y0, ox + x1, top + y1), outline=(0, 200, 255), width=2)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)

    result = {"ref": str(args.ref), "render": str(args.render), "mae": round(mae, 2),
              "ssim": None if ssim is None else round(ssim, 4), "note": note,
              "worst_layers": [{"layer": l, "mae": round(e, 2)} for e, l, _ in per_layer[:12]],
              "text_ink_offset": [i for i in ink if any(abs(i[k]) > 1 for k in ("dx", "dy", "dw", "dh"))]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="layout + content + theme -> PNG/HTML/layers/PSD + checklist")
    r.add_argument("--layout", required=True)
    r.add_argument("--content", required=True)
    r.add_argument("--brand", help="Brand Bible (default: the layout's _meta.brand)")
    r.add_argument("--theme", help="Brand Bible theme (default: the content's, then the layout's)")
    r.add_argument("--out", required=True, help="output PNG")
    r.add_argument("--scale", type=float, default=1, help="PNG scale factor (2 = retina)")
    r.add_argument("--html", action="store_true", help="keep the generated HTML next to the PNG")
    r.add_argument("--layers-dir", help="export one transparent PNG per layer")
    r.add_argument("--psd", help="write a layered PSD (needs psd-tools)")
    r.add_argument("--report", help="report path (default: <out>.report.json)")
    c = sub.add_parser("compare", help="reference x render: side by side, difference, SSIM, per-layer error")
    c.add_argument("--ref", required=True)
    c.add_argument("--render", required=True)
    c.add_argument("--report", help="the render's report, for the per-layer error")
    c.add_argument("--out", required=True, help="side-by-side image")
    c.add_argument("--json", help="write the result as JSON")
    a = ap.parse_args()
    if a.cmd == "render":
        sys.exit(asyncio.run(render(a)))
    sys.exit(compare(a))


if __name__ == "__main__":
    main()
