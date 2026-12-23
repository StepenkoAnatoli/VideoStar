"""Vector drawing on cairo, handed on as premultiplied BGRA arrays (cairo's own layout)."""
from __future__ import annotations
import math
import cairo
import cv2
import numpy as np


def rgb(c, a: float = 1.0) -> tuple[float, float, float, float]:
    """'#rrggbb' or an (r, g, b) of 0..1, with alpha."""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (*c[:3], a)


def mix(a, b, k: float):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


class Canvas:
    """A cairo surface in a unit space: draw in `units`, get pixels at `scale`."""

    def __init__(self, w: float, h: float, scale: float = 1.0):
        self.w, self.h = int(round(w * scale)), int(round(h * scale))
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.w, self.h)
        self.c = cairo.Context(self.surface)
        self.c.scale(scale, scale)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)

    def array(self) -> np.ndarray:
        self.surface.flush()
        a = np.ndarray((self.h, self.surface.get_stride() // 4, 4), np.uint8, self.surface.get_data())
        return a[:, :self.w].copy()

    # paths ---------------------------------------------------------------------------------
    def poly(self, pts, closed: bool = True):
        c = self.c
        c.new_path()
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        if closed:
            c.close_path()
        return self

    def curve(self, pts, closed: bool = True, tension: float = 0.5):
        """A smooth line through the points (Catmull-Rom, as beziers). A point given as (x, y, 1) is a corner."""
        c, n = self.c, len(pts)
        c.new_path()
        c.move_to(pts[0][0], pts[0][1])
        for i in range(n if closed else n - 1):
            p0, p1 = pts[(i - 1) % n] if closed or i else pts[0], pts[i]
            p2 = pts[(i + 1) % n]
            p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
            k1, k2 = (0 if len(p1) > 2 else tension / 3 * 2), (0 if len(p2) > 2 else tension / 3 * 2)
            c.curve_to(p1[0] + (p2[0] - p0[0]) * k1, p1[1] + (p2[1] - p0[1]) * k1,
                       p2[0] - (p3[0] - p1[0]) * k2, p2[1] - (p3[1] - p1[1]) * k2, p2[0], p2[1])
        if closed:
            c.close_path()
        return self

    def ellipse(self, x, y, rx, ry, rot: float = 0.0):
        c = self.c
        c.new_path()
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(rx, max(ry, 1e-6))
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        return self

    # paint ---------------------------------------------------------------------------------
    def fill(self, color, a: float = 1.0, keep: bool = False):
        self.c.set_source_rgba(*rgb(color, a))
        (self.c.fill_preserve if keep else self.c.fill)()
        return self

    def stroke(self, color, width: float, a: float = 1.0, keep: bool = False):
        self.c.set_source_rgba(*rgb(color, a))
        self.c.set_line_width(width)
        (self.c.stroke_preserve if keep else self.c.stroke)()
        return self

    def ink(self, fill, line="#0a0c12", width: float = 3.0):
        """Fill, then outline: the comic's line."""
        return self.fill(fill, keep=True).stroke(line, width)

    def linear(self, x0, y0, x1, y1, stops, keep: bool = False):
        g = cairo.LinearGradient(x0, y0, x1, y1)
        for o, col, *al in stops:
            g.add_color_stop_rgba(o, *rgb(col, al[0] if al else 1.0))
        self.c.set_source(g)
        (self.c.fill_preserve if keep else self.c.fill)()
        return self

    def radial(self, x, y, r, stops, keep: bool = False, r0: float = 0.0):
        g = cairo.RadialGradient(x, y, r0, x, y, r)
        for o, col, *al in stops:
            g.add_color_stop_rgba(o, *rgb(col, al[0] if al else 1.0))
        self.c.set_source(g)
        (self.c.fill_preserve if keep else self.c.fill)()
        return self

    def clip(self):
        self.c.clip()
        return self

    def text(self, s: str, x: float, y: float, size: float, font: str, color="#000000", weight: bool = False,
             outline=None, outline_w: float = 0.0, center: bool = True, rot: float = 0.0, skew: float = 0.0):
        c = self.c
        c.save()
        c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if weight else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        e = c.text_extents(s)
        c.translate(x, y)
        c.rotate(rot)
        if skew:
            c.transform(cairo.Matrix(1, 0, -skew, 1, 0, 0))
        c.move_to(-(e.width / 2 + e.x_bearing) if center else 0, 0)
        c.text_path(s)
        if outline is not None:
            self.stroke(outline, outline_w, keep=True)
        self.fill(color)
        c.restore()
        return e.width


def blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """A wide blur, done at quarter size."""
    if sigma < 0.6:
        return img
    if sigma < 3:
        return cv2.GaussianBlur(img, (0, 0), sigma)
    h, w = img.shape[:2]
    s = cv2.resize(img, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(s, (0, 0), sigma / 4), (w, h), interpolation=cv2.INTER_LINEAR)


def over(dst: np.ndarray, src: np.ndarray, x: int = 0, y: int = 0, gain: float = 1.0) -> None:
    """Premultiplied BGRA src over BGR dst, in place, at (x, y); what falls outside is dropped."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    if gain != 1.0:
        s = cv2.convertScaleAbs(s, alpha=gain)
    d = dst[y0:y1, x0:x1]
    inv = cv2.cvtColor(255 - s[..., 3], cv2.COLOR_GRAY2BGR)
    d[:] = cv2.add(s[..., :3], cv2.multiply(d, inv, scale=1 / 255))
