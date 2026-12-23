"""The comic page: the panels one under another as a vertical-scroll comic has them, with gutters,
speech balloons and sound words. Each panel is a still of one shot's staging, in its own frame, and
is also saved bare (out/panels/NN.png) before the lettering goes on.

A panel in the comic file: {"shot", "t", "size": [w, h], "x": left edge (default: centred), "gap": space above,
"camera": {...its own framing}, "balloons": [...], "words": [...]}. Places inside a panel are shares of
its width and height.
"""
from __future__ import annotations
import math
import os
import cv2
import numpy as np
from . import film
from .draw import Canvas, over
from .spec import timeline

LETTER, LOUD = "Comic Relief", "Anton"


def _wrap(c: Canvas, text: str, size: float, width: float, font: str = LETTER) -> list[str]:
    import cairo
    c.c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.c.set_font_size(size)
    lines, cur = [], ""
    for w in text.split():
        if cur and c.c.text_extents(cur + " " + w).x_advance > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


def balloon(c: Canvas, b: dict, x0: float, y0: float, w: float, h: float, cast: dict) -> None:
    """One balloon. b: {"who", "text", "at": [x, y], "tail": [x, y] or none, "style": speech | shout | small | flame | caption,
    "width": share of the panel the words may take}."""
    import cairo
    style = b.get("style", "speech")
    size = {"shout": 44, "small": 26, "flame": 30, "caption": 30}.get(style, 34)
    lines = _wrap(c, b["text"].upper(), size, b.get("width", 0.42) * w)
    c.c.select_font_face(LETTER, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.c.set_font_size(size)
    tw, th = max(c.c.text_extents(l).x_advance for l in lines), len(lines) * size * 1.16
    cx, cy = x0 + b["at"][0] * w, y0 + b["at"][1] * h
    rx, ry = tw / 2 * 1.22 + 26, th / 2 * 1.32 + 22
    paper, ink, letters, line = {"flame": ("#2a1206", "#ffab33", "#ffe2a0", 5), "caption": ("#f1e6c8", "#0b0d14", "#0b0d14", 4),
                                 "shout": ("#ffffff", "#0b0d14", "#0b0d14", 6)}.get(style, ("#ffffff", "#0b0d14", "#0b0d14", 4))
    g = np.random.default_rng(abs(hash(b["text"])) % 2 ** 31)
    if style == "caption":
        outline = [(cx - tw / 2 - 22, cy - th / 2 - 16), (cx + tw / 2 + 22, cy - th / 2 - 16), (cx + tw / 2 + 22, cy + th / 2 + 16), (cx - tw / 2 - 22, cy + th / 2 + 16)]
        shape = lambda: c.poly(outline)
    elif style == "shout":
        n = 26
        outline = [(cx + math.cos(i / n * 6.2832) * rx * (1.22 if i % 2 else 0.98) * (1 + 0.06 * g.random()), cy + math.sin(i / n * 6.2832) * ry * (1.3 if i % 2 else 1.0) * (1 + 0.06 * g.random()))
                   for i in range(n)]
        shape = lambda: c.poly(outline)
    else:
        wob = 0.05 if style == "flame" else 0.0
        outline = [(cx + math.cos(a) * rx * (1 + wob * g.normal()), cy + math.sin(a) * ry * (1 + wob * g.normal())) for a in np.linspace(0, 6.2832, 20, endpoint=False)]
        shape = lambda: c.curve(outline)
    tail = None
    if b.get("tail"):
        tx, ty = x0 + b["tail"][0] * w, y0 + b["tail"][1] * h
        d = math.hypot(tx - cx, ty - cy) + 1e-6
        ux, uy = (tx - cx) / d, (ty - cy) / d
        base = 0.55 * min(rx, ry)
        tail = [(cx - uy * base * 0.5 + ux * base, cy + ux * base * 0.5 + uy * base), (tx, ty), (cx + uy * base * 0.5 + ux * base, cy - ux * base * 0.5 + uy * base)]
    if style == "small":
        c.c.set_dash([10, 8])
    if tail:
        c.poly(tail).stroke(ink, line * 2)
    shape().stroke(ink, line * 2)
    c.c.set_dash([])
    if tail:
        c.poly(tail).fill(paper)
    shape().fill(paper)
    for i, l in enumerate(lines):
        c.text(l, cx, cy - th / 2 + size * (0.9 + 1.16 * i), size, LETTER, letters, weight=True)


def sound_word(c: Canvas, s: dict, x0: float, y0: float, w: float, h: float) -> None:
    """A sound word, letter by letter. s: {"text", "at": [x, y], "size": letter height as a share of the panel's width,
    "angle": degrees, "color", "edge", "grow": how much the letters swell along the word}."""
    import cairo
    size, ang, grow = s.get("size", 0.14) * w, math.radians(s.get("angle", -8)), s.get("grow", 0.25)
    x, y = x0 + s["at"][0] * w, y0 + s["at"][1] * h
    c.c.select_font_face(LOUD, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    n = max(1, len(s["text"]) - 1)
    for edge, width, fill in ((s.get("shadow", "#000000"), 26, None), (s.get("edge", "#0b0d14"), 14, None), (None, 0, s.get("color", "#ffe14a"))):
        px, py = x, y
        for i, ch in enumerate(s["text"]):
            z = size * (1 + grow * i / n)
            c.c.set_font_size(z)
            adv = c.c.text_extents(ch).x_advance if ch != " " else z * 0.3
            dx, dy = (6, 8) if width == 26 else (0, 0)
            if ch != " ":
                c.text(ch, px + dx, py + dy, z, LOUD, fill or edge, outline=None if fill else edge, outline_w=width * size / 150, center=False, rot=ang, skew=s.get("skew", 0.15))
            px += math.cos(ang) * adv * 1.04
            py += math.sin(ang) * adv * 1.04


def panel(spec: dict, p: dict, talk: dict) -> np.ndarray:
    """A panel's picture with nothing written on it."""
    shot = next(s for s in timeline(spec) if s["id"] == p["shot"])
    return film.frame(spec, shot, p["t"], size=p["size"], talk=talk, change=p.get("camera"))


def layout(spec: dict) -> tuple[dict, list[tuple[int, int, int, int]], int]:
    """Where each panel sits on the page: (page settings, [(x, y, w, h), ...], the page's height)."""
    lay = {"width": 1080, "gutter": 70, "paper": "#07090d", "edge": "#e9e4d8", "head": 330, "foot": 300, **spec.get("page", {})}
    places, y = [], lay["head"]
    for i, p in enumerate(spec["panels"]):
        y += p.get("gap", lay["gutter"]) if i else 0
        places.append((p.get("x", (lay["width"] - p["size"][0]) // 2), y, *p["size"]))
        y += p["size"][1]
    return lay, places, y + lay["foot"]


def make(spec: dict, out: str) -> str:
    """Writes out/panels/NN.png (bare) and out/page.png (lettered). Returns the page's path."""
    lay, places, height = layout(spec)
    talk = film.mouths(out)
    os.makedirs(os.path.join(out, "panels"), exist_ok=True)
    c = Canvas(lay["width"], height)
    c.poly([(0, 0), (lay["width"], 0), (lay["width"], height), (0, height)]).fill(lay["paper"])
    c.text(spec["title"].upper(), lay["width"] / 2, 190, 104, LOUD, "#f4ead8")
    c.text(f"EPISODE {spec.get('episode', 1)}", lay["width"] / 2, 252, 30, "Inter", "#ff9a3c")
    page = cv2.cvtColor(c.array(), cv2.COLOR_BGRA2BGR)
    for i, (p, (x, y, w, h)) in enumerate(zip(spec["panels"], places), 1):
        pic = panel(spec, p, talk)
        cv2.imwrite(os.path.join(out, "panels", f"{i:02d}.png"), pic)
        page[y:y + h, x:x + w] = pic
    c = Canvas(lay["width"], height)
    for p, (x, y, w, h) in zip(spec["panels"], places):
        c.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]).stroke(lay["edge"], 5)
        for s in p.get("words", []):
            sound_word(c, s, x, y, w, h)
        for b in p.get("balloons", []):
            balloon(c, b, x, y, w, h, spec["characters"])
    c.text(lay.get("last", "TO BE CONTINUED"), lay["width"] / 2, height - 130, 44, LOUD, "#ff9a3c")
    over(page, c.array())
    path = os.path.join(out, "page.png")
    cv2.imwrite(path, page)
    return path
