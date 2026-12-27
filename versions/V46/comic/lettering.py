"""Words on the picture: captions for the film's lines, and the comic's sound words.

Captions have one look. A line is cut into short phrases, each shown while it is spoken (and long
enough to read), in capitals with a dark edge on a soft dark plate, inside the part of a phone's
screen that apps leave clear, and never over a face's eyes or mouth. A shout is bigger than speech,
a small voice smaller.
"""
from __future__ import annotations
import math
import re
import cairo
import cv2
import numpy as np
from .draw import Canvas, over

SAFE = (65, 288, 888, 1248)             # left, top, right, bottom on a 1080x1920 frame: clear of the apps' own buttons and text
FONT, LOUD = "Anton", "Anton"
SIZE = {"shout": 92, "say": 68, "small": 56}        # letter height in pixels at 1080 wide
SHORTEST, FASTEST, MOST_WORDS = 0.83, 17.0, 7       # seconds on screen; characters a second; words in a phrase
TRIES = (1150, 400, 1010, 560, 880, 700)            # where a caption's middle may sit, in order of liking


def phrases(text: str, most: int = MOST_WORDS, least: int = 3) -> list[str]:
    """A line as phrases of at most `most` words: cut at sentence ends, then at commas, then in the middle;
    a piece shorter than `least` words joins its neighbour when the two still fit."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    out = []
    for p in parts:
        words = p.split()
        while len(words) > most:
            cut = next((i + 1 for i in sorted(range(len(words) - 1), key=lambda i: abs(i + 1 - len(words) / 2)) if words[i].endswith(",") and i + 1 <= most), None)
            cut = cut or min(most, math.ceil(len(words) / 2))
            out.append(" ".join(words[:cut]))
            words = words[cut:]
        out.append(" ".join(words))
    i = 0
    while i + 1 < len(out):
        a, b = len(out[i].split()), len(out[i + 1].split())
        if (a < least or b < least) and a + b <= most:
            out[i:i + 2] = [out[i] + " " + out[i + 1]]
        else:
            i += 1
    return out


def schedule(lines: list[dict], lengths: dict, end: float = math.inf) -> list[dict]:
    """When each phrase is on screen. lines: [{"id", "who", "text", "at", "loud"}], lengths: {id: seconds spoken}.
    A phrase starts as it is spoken and stays until the next, at least SHORTEST seconds and long enough to
    read at FASTEST characters a second; it gives way when the next line's first phrase comes. Where the phrases of a
    fast line do not all fit before that, or before the film's end, each has a like, shorter time."""
    out, lines = [], sorted(lines, key=lambda l: l["at"])
    for l, stop in zip(lines, [*(x["at"] for x in lines[1:]), end]):
        ps = phrases(l["text"])
        total, t = sum(len(p) for p in ps), l["at"]
        n = lengths.get(l["id"], 0.075 * len(l["text"]))
        least = min(SHORTEST, (stop - l["at"]) / len(ps))
        for k, p in enumerate(ps):
            start = min(max(t, out[-1]["at"] + least), stop - (len(ps) - k) * least) if k else t
            if out and out[-1]["line"] == l["id"]:
                out[-1]["to"] = start
            t += n * len(p) / total
            out.append({"line": l["id"], "who": l["who"], "text": p.upper(), "loud": l.get("loud", "say"), "at": round(start, 3),
                        "to": round(max(l["at"] + n + 0.3, start + SHORTEST, start + len(p) / FASTEST), 3)})
    for a, b in zip(out, out[1:]):
        a["to"] = min(a["to"], b["at"])
    return out


def _wrap(c: Canvas, text: str, size: float, width: float, font: str) -> list[str]:
    c.c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.c.set_font_size(size)
    lines, cur = [], ""
    for w in text.split():
        if cur and c.c.text_extents(cur + " " + w).x_advance > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) == 2:                                        # two lines of like length, not a line and an orphan
        words = text.split()
        ext = lambda ws: c.c.text_extents(" ".join(ws)).x_advance
        cut = min(range(1, len(words)), key=lambda i: max(ext(words[:i]), ext(words[i:])))
        lines = [" ".join(words[:cut]), " ".join(words[cut:])]
    return lines


_made: dict = {}


def fitted(text: str, loud: str = "say", width: int = 1080) -> tuple[float, list[str]]:
    """The height of a caption's letters, counted as if the frame were 1080 wide, and its lines."""
    k = width / 1080
    size, room = SIZE[loud] * k, (SAFE[2] - SAFE[0]) * k - 56 * k
    probe = Canvas(8, 8)
    lines = _wrap(probe, text, size, room, FONT)
    while len(lines) > 2 or max(probe.c.text_extents(l).x_advance for l in lines) > room:       # a long shout, or one long word: smaller, never a third line or out of the picture
        size *= 0.92
        lines = _wrap(probe, text, size, room, FONT)
    return size / k, lines


def caption(text: str, loud: str = "say", color: str = "#ffffff", width: int = 1080) -> np.ndarray:
    """One caption as a premultiplied BGRA picture: at most two lines, no wider than the safe area."""
    key = (text, loud, color, width)
    if key in _made:
        return _made[key]
    k = width / 1080
    size, lines = fitted(text, loud, width)
    size *= k
    probe = Canvas(8, 8)
    probe.c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    probe.c.set_font_size(size)
    tw = max(probe.c.text_extents(l).x_advance for l in lines)
    w, h = int(tw + 56 * k), int(len(lines) * size * 1.18 + 30 * k)
    plate = Canvas(w, h)
    r = 18 * k
    plate.c.new_sub_path()
    for cx, cy, a in ((w - r - 4, r + 4, -90), (w - r - 4, h - r - 4, 0), (r + 4, h - r - 4, 90), (r + 4, r + 4, 180)):
        plate.c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    plate.c.close_path()
    plate.fill("#05070b", 0.55)
    soft = cv2.GaussianBlur(plate.array(), (0, 0), 3 * k)      # a soft plate, so that it does not read as a box
    c = Canvas(w, h)
    c.surface.get_data()[:] = np.ascontiguousarray(soft).tobytes()
    c.surface.mark_dirty()
    for i, l in enumerate(lines):
        c.text(l, w / 2, 15 * k + size * (0.98 + 1.18 * i), size, FONT, color, outline="#05070b", outline_w=size * 0.16)
    _made[key] = c.array()
    return _made[key]


def box(pic: np.ndarray, y: float, width: int = 1080) -> tuple[int, int, int, int]:
    """Where a caption with its middle at height y lands: left, top, right, bottom. Its x is the middle of the safe area."""
    k = width / 1080
    cx = (SAFE[0] + SAFE[2]) / 2 * k
    h, w = pic.shape[:2]
    return int(cx - w / 2), int(y * k - h / 2), int(cx - w / 2) + w, int(y * k - h / 2) + h


def place(pic: np.ndarray, keep_clear: list, width: int = 1080, tries=TRIES, margin: int = 16, height: int | None = None) -> float:
    """The height (in 1080-wide pixels) for a caption's middle: the first liked place inside the safe area that
    touches none of the boxes to keep clear (eyes, mouths: left, top, right, bottom in frame pixels). If every
    place touches one, the place that covers least. In a frame of another shape than 1080x1920 the places and the safe
    area move with its height."""
    k = width / 1080
    tall = height / (1920 * k) if height else 1.0
    top, bottom = SAFE[1] * tall * k, SAFE[3] * tall * k
    best, least = None, None
    for y in (t * tall for t in tries):
        x0, y0, x1, y1 = box(pic, y, width)
        if y0 < top or y1 > bottom:
            continue
        cover = sum(max(0, min(x1, b[2] + margin) - max(x0, b[0] - margin)) * max(0, min(y1, b[3] + margin) - max(y0, b[1] - margin)) for b in keep_clear)
        if cover == 0:
            return y
        if least is None or cover < least:
            best, least = y, cover
    if best is None and pic.shape[0] <= tall * 1920 * k:           # a low, wide frame: in the middle of it
        return tall * 960
    if best is None:
        raise ValueError("the caption is too tall for the safe area")
    return best


def draw(frame: np.ndarray, pic: np.ndarray, y: float, alpha: float = 1.0) -> None:
    x0, y0, _, _ = box(pic, y, frame.shape[1])
    over(frame, pic, x0, y0, alpha)


def sound_word(c: Canvas, s: dict, x0: float, y0: float, w: float, h: float) -> None:
    """A sound word, letter by letter. s: {"text", "at": [x, y], "size": letter height as a share of the panel's width,
    "angle": degrees, "color", "edge", "grow": how much the letters swell along the word}."""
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
