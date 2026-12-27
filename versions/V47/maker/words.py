"""Words on the picture: fonts as files, lines that fit, a place clear of faces and of the apps' buttons."""
from __future__ import annotations
import functools
import os
import re
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import FONTS

SAFE = (.15, .65)                                   # rows an app leaves free, as shares of the height (V46's rule R08)
WIDE = .64                                          # how wide a text may be: in the middle of the frame it then ends before the buttons at the side
ROWS = (.60, .22, .50, .30)                         # where the middle of a caption may go, best first
MOST = 7                                            # words of a caption at once
COLOR = (232, 244, 252)                             # warm white, as BGR
CAPTION, HERO, LINE = .0345, .0875, .0260           # letter heights as shares of the picture's height
LEAST = .0170                                       # and the smallest that can be read on a telephone: 33 of 1920


@functools.lru_cache(None)
def font(px: int, bold: bool = True):
    return ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf" if bold else "Poppins-Medium.ttf"), px)


def missing(text: str) -> str:
    """Letters the font has no shape for: they would be drawn as boxes."""
    f = font(40)
    box = bytes(f.getmask("\uffff"))
    return "".join(sorted({c for c in text if not c.isspace() and bytes(f.getmask(c)) == box}))


def phrases(text: str) -> list[str]:
    """A spoken line in pieces of at most seven words, cut at its stops first."""
    out, parts = [], [[]]
    for w in text.split():                              # a stop ends a piece only at the end of a word: 3.50 and 3:07 stay whole
        parts[-1].append(w)
        if re.search(r"[,.;:!?…—][\"”’')\]]*$", w):
            parts.append([])
    for ws in parts:
        while len(ws) > MOST:
            k = (len(ws) + 1) // 2 if len(ws) < 2 * MOST else MOST
            out.append(" ".join(ws[:k]))
            ws = ws[k:]
        if not ws:
            continue
        if out and len(out[-1].split()) + len(ws) <= MOST and not re.search(r"[.!?…][\"”’']*$", out[-1]):
            out[-1] += " " + " ".join(ws)
        else:
            out.append(" ".join(ws))
    return out or [text.strip()]


def rows(text: str, px: int, bold: bool, width: float) -> list[str]:
    """One row, or two or three of nearly the same length: as few as fit."""
    f, ws = font(px, bold), text.split()
    longest = lambda r: max(f.getlength(x) for x in r)
    best = [text]
    for n in (2, 3):
        if longest(best) <= width or len(ws) < n:
            break
        cuts = [(0, i, len(ws)) for i in range(1, len(ws))] if n == 2 else [(0, i, k, len(ws)) for i in range(1, len(ws) - 1) for k in range(i + 1, len(ws))]
        best = min(([" ".join(ws[a:b]) for a, b in zip(c, c[1:])] for c in cuts), key=longest)
    return best


def fit(text: str, w: int, h: int, size: float, bold: bool = True) -> tuple[int, list[str]]:
    """The letters' height in pixels, smaller when the text would be too wide, and the rows."""
    px = max(4, round(size * h))
    while True:
        rs = rows(text, px, bold, WIDE * w)
        if px <= 4 or max(font(px, bold).getlength(r) for r in rs) <= WIDE * w:
            return px, rs
        px = max(4, int(px * .94))


@functools.lru_cache(maxsize=256)
def strip(text: str, w: int, h: int, size: float, bold: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """The letters and the soft shade behind them, as two alpha strips the width of the picture."""
    px, rs = fit(text, w, h, size, bold)
    step, pad = round(px * 1.32), round(px * 1.3)
    img = Image.new("L", (w, step * len(rs) + 2 * pad), 0)
    d = ImageDraw.Draw(img)
    for i, r in enumerate(rs):
        d.text((w / 2, pad + step * (i + .5)), r, font=font(px, bold), fill=255, anchor="mm")
    ink = np.asarray(img, np.float32) / 255
    wide, near = cv2.GaussianBlur(ink, (0, 0), px * .45) * 2.0, cv2.GaussianBlur(ink, (0, 0), px * .12) * 1.5
    return ink, np.clip(1 - (1 - .70 * np.clip(wide, 0, 1)) * (1 - .55 * np.clip(near, 0, 1)), 0, 1)


def box(text: str, y: float, w: int, h: int, size: float, bold: bool = True) -> list[float]:
    """Where the letters are, as shares of the picture: [x, y, width, height]."""
    ink, _ = strip(text, w, h, size, bold)
    ys, xs = np.flatnonzero(ink.max(1) > .5), np.flatnonzero(ink.max(0) > .5)
    top = y * h - ink.shape[0] / 2
    return [round(float(v), 4) for v in (xs[0] / w, (top + ys[0]) / h, (xs[-1] - xs[0] + 1) / w, (ys[-1] - ys[0] + 1) / h)]


def overlap(a: list[float], b: list[float]) -> float:
    """The share of a that b covers."""
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / (a[2] * a[3])


def place(text: str, size: float, w: int, h: int, faces: list[list[float]], bold: bool = True, taken=()) -> float:
    """The first row that is inside the safe area and clear of faces and other words, or else the clearest."""
    def cost(y):
        b = box(text, y, w, h, size, bold)
        out = max(0, SAFE[0] - b[1]) + max(0, b[1] + b[3] - SAFE[1])
        return 10 * out + 12 * sum(overlap(b, t) for t in taken) + sum(overlap(b, f) for f in faces)
    best = min(cost(y) for y in ROWS)
    return next(y for y in ROWS if cost(y) <= best + .02)


def draw(img: np.ndarray, text: str, y: float, size: float, much: float, bold: bool = True) -> None:
    """Put a text on a float picture, in place. much: 0 to 1, how far it has come in."""
    if much <= 0:
        return
    h, w = img.shape[:2]
    ink, shade = strip(text, w, h, size, bold)
    a = int(round(y * h - ink.shape[0] / 2))
    t, b = max(0, a), min(h, a + ink.shape[0])
    r, i, s = img[t:b], ink[t - a:b - a, :, None] * much, shade[t - a:b - a, :, None] * much
    r *= 1 - s
    r *= 1 - i
    r += np.float32(COLOR) * i
