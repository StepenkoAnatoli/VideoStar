"""Painters for places: sky, rock, a stone bridge, fog and light. Night colours, drawn flat so that
the stage's weather and focus do the rest."""
from __future__ import annotations
import math
import cv2
import numpy as np
from .art import noise, painter, premultiply
from .draw import Canvas, blur, mix

INK = "#070a10"


def _bgr(hexcolor: str) -> np.ndarray:
    c = hexcolor.lstrip("#")
    return np.array([int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)], np.float32)


@painter
def sky(w: int = 540, h: int = 1200, seed: int = 3) -> np.ndarray:
    """Storm cloud, darkest overhead."""
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    cloud = noise(h, w, seed, 5, (2.2, 1.0))
    base = _bgr("#04060b") * (1 - y) ** 1.5 + _bgr("#2c4a66") * (1 - (1 - y) ** 1.5)
    lit = _bgr("#3d5d7c")
    k = (np.clip(cloud - 0.42, 0, 1) * 2.2 * (0.35 + 0.65 * y))[..., None]
    return premultiply(base[:, None, :] * (1 - k) + lit * k, np.ones((h, w), np.float32))


@painter
def sky_flash(w: int = 540, h: int = 1200, seed: int = 3, bolt: int = 1, x: float = 0.6) -> np.ndarray:
    """Lightning inside the cloud, to be added over the sky: bright cloud bellies and one bolt."""
    cloud = noise(h, w, seed, 5, (2.2, 1.0))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    near = np.exp(-(((xx - x * w) / (0.55 * w)) ** 2 + ((yy - 0.28 * h) / (0.42 * h)) ** 2))
    glow = np.clip(cloud * 1.5 - 0.2, 0, 1) ** 1.3 * near
    img = glow[..., None] * _bgr("#c9dcff")
    if bolt:
        g, c = np.random.default_rng(seed + bolt), Canvas(w, h)
        px, py, pts = x * w, 0.02 * h, []
        while py < 0.56 * h:
            pts.append((px, py))
            px += g.normal(0, 14); py += g.uniform(12, 34)
        for width, a in ((9, 0.25), (3.2, 1.0)):
            c.poly(pts, False).stroke("#ffffff", width, a)
        fork = pts[len(pts) // 2:]
        c.poly([(p[0] + (i * 5.5), p[1] + i * 2) for i, p in enumerate(fork[:9])], False).stroke("#ffffff", 1.8, 0.8)
        b = c.array()[..., :3].astype(np.float32)
        img += b + blur(b, 10) * 1.2
    return premultiply(img, np.ones((h, w), np.float32))


def _rock(w: int, h: int, seed: int, top, dark: str, light: str) -> np.ndarray:
    """A rock face under the skyline top(x) -> y (pixels), with standing strata."""
    g = noise(h, w, seed, 6, (0.35, 3.0))
    crack = np.clip((noise(h, w, seed + 7, 6, (0.25, 4.0)) - 0.5) * 9, -1, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.clip(0.25 + 0.9 * g + 0.22 * crack - 0.55 * (yy / h), 0, 1)
    k = np.floor(k * 5) / 5                                              # banded, like cut paper
    img = _bgr(dark) * (1 - k[..., None]) + _bgr(light) * k[..., None]
    line = np.array([top(x) for x in range(w)], np.float32)
    alpha = np.clip(yy - line[None, :], 0, 1)
    return premultiply(img, alpha)


@painter
def cliff(w: int = 1600, h: int = 2000, seed: int = 11, deck: float = 0.455, gate: float = 0.055) -> np.ndarray:
    """The far wall the bridge runs into, with a gate at deck height (deck: its row, as a share of the height)
    and a long closed seam above it."""
    g = np.random.default_rng(seed)
    steps = np.cumsum(g.normal(0, 1, 64))
    top = lambda x: h * (0.03 + 0.5 * min(1.0, abs(x - w / 2) / (0.3 * w)) ** 2.3 + 0.012 * math.sin(x / w * 40) + 0.005 * float(np.interp(x, np.linspace(0, w, 64), steps)))
    out = _rock(w, h, seed, top, "#070b12", "#1b2939")
    c = Canvas(w, h)
    c.surface.get_data()[:] = out.tobytes()
    c.surface.mark_dirty()
    gw, gy = gate * w, deck * h
    c.curve([(w / 2 - gw, gy, 1), (w / 2 - gw, gy - gw * 1.9), (w / 2, gy - gw * 3.1), (w / 2 + gw, gy - gw * 1.9), (w / 2 + gw, gy, 1)]).fill("#020305")
    return c.array()


@painter
def crag(w: int = 700, h: int = 1800, seed: int = 21, side: int = 1, dark: str = "#05080e", light: str = "#152131") -> np.ndarray:
    """A wall of the gorge: rock that fills one side (side 1: its bulk is to the right) and leans in."""
    g = np.random.default_rng(seed)
    edge = np.cumsum(g.normal(0, 1, 40)) * 0.02
    ys = np.linspace(0, h, 40)
    out = _rock(w, h, seed, lambda x: 0, dark, light)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    line = (0.55 + np.interp(yy[:, 0], ys, edge) - 0.3 * (yy[:, 0] / h) ** 1.5) * w
    keep = np.clip((xx - line[:, None]) / 3, 0, 1)
    out = (out * keep[..., None]).astype(np.uint8)
    return out if side > 0 else out[:, ::-1].copy()


@painter
def deck(z0: float = -10, z1: float = 12, ppm: float = 160, width: float = 6.0, seed: int = 5, crack: float = 0.0, wet: float = 1.0) -> np.ndarray:
    """Flagstones seen from above, far end at the top. crack: 0..1, how far glowing cracks have run down the middle."""
    w, h = int(width * ppm), int((z1 - z0) * ppm)
    g, c = np.random.default_rng(seed), Canvas(w, h)
    c.poly([(0, 0), (w, 0), (w, h), (0, h)]).fill("#131a23")
    y, j = 0.0, max(0.5, 0.016 * ppm)
    while y < h:
        rh = g.uniform(0.55, 0.95) * ppm
        x = -g.uniform(0, 0.8) * ppm
        while x < w:
            rw = g.uniform(0.8, 1.7) * ppm
            tone = mix("#1c2632", "#2e3b4a", g.random())
            c.poly([(x + j, y + j), (x + rw - j, y + j), (x + rw - j, y + rh - j), (x + j, y + rh - j)]).fill(tone)
            if g.random() < 0.3:
                c.poly([(x + 3, y + 3), (x + rw - 3, y + 3), (x + rw - 3, y + rh * 0.3)]).fill("#3a4a5c", 0.35)
            x += rw
        y += rh
    img = c.array().astype(np.float32)
    sheen = noise(h, w, seed + 1, 5, (1.0, 0.25))
    img[..., :3] += (np.clip(sheen - 0.5, 0, 1) * 150 * wet)[..., None] * np.array([1.0, 0.85, 0.7], np.float32)   # wet stone picks up the sky
    out = np.clip(img, 0, 255).astype(np.uint8)
    if crack > 0:
        out = _cracks(out, seed, crack)
    return out


def _cracks(img: np.ndarray, seed: int, reach: float) -> np.ndarray:
    """Cracks with fire in them, running from the far end towards the near one."""
    h, w = img.shape[:2]
    g, c = np.random.default_rng(seed + 40), Canvas(w, h)
    stop = h * (1 - reach)
    for k in range(5):
        x, y, pts = w * (0.5 + g.normal(0, 0.05)), 0.0, []
        while y < h:
            pts.append((x, y))
            x += g.normal(0, 0.06) * w * 0.35; y += g.uniform(0.01, 0.03) * h
            x = min(max(x, 0.08 * w), 0.92 * w)
        pts = [p for p in pts if p[1] >= stop] or pts[-1:]
        if len(pts) > 1:
            for width, col, a in ((26, "#ff5a10", 0.22), (9, "#ff8a1f", 0.8), (3, "#fff0b0", 1.0)):
                c.poly(pts, False).stroke(col, width * w / 960, a)
    glow = c.array()
    out = img.copy()
    inv = 1 - glow[..., 3:].astype(np.float32) / 255
    out[..., :3] = np.clip(out[..., :3] * inv + glow[..., :3], 0, 255).astype(np.uint8)
    return out


@painter
def parapet(z0: float = -10, z1: float = 12, ppm: float = 160, height: float = 3.2, wall: float = 1.05, every: float = 7.0, seed: int = 9) -> np.ndarray:
    """The bridge's side wall seen from the deck, near end at the left: low wall, coping, tall posts with dead lamps."""
    w, h = int((z1 - z0) * ppm), int(height * ppm)
    g, c = np.random.default_rng(seed), Canvas(w, h)
    top, j = h - wall * ppm, max(0.4, 0.012 * ppm)
    c.poly([(0, top), (w, top), (w, h), (0, h)]).fill("#0b1018")
    for yy in np.arange(top, h, 0.35 * ppm):
        x = -g.uniform(0, 0.5) * ppm
        while x < w:
            bw = g.uniform(0.5, 1.0) * ppm
            c.poly([(x + j, yy + j), (x + bw - j, yy + j), (x + bw - j, yy + 0.35 * ppm - j), (x + j, yy + 0.35 * ppm - j)]).fill(mix("#111924", "#26323f", g.random()))
            x += bw
    c.poly([(0, top - 0.09 * ppm), (w, top - 0.09 * ppm), (w, top + 0.04 * ppm), (0, top + 0.04 * ppm)]).fill("#33414f")
    first = math.ceil(z0 / every) * every
    for z in np.arange(first, z1, every):
        px, pw = (z - z0) * ppm, 0.34 * ppm
        c.poly([(px - pw / 2, h), (px - pw / 2, 0.42 * h), (px + pw / 2, 0.42 * h), (px + pw / 2, h)]).fill("#0d131c")
        c.poly([(px - pw * 0.72, 0.42 * h), (px + pw * 0.72, 0.42 * h), (px + pw * 0.5, 0.385 * h), (px - pw * 0.5, 0.385 * h)]).fill("#1e2a37")
        lw = pw * 0.62                                                   # the lamp: an iron cage, long cold
        c.poly([(px - lw, 0.385 * h), (px - lw * 0.8, 0.19 * h), (px + lw * 0.8, 0.19 * h), (px + lw, 0.385 * h)]).fill("#080c13")
        c.poly([(px - lw * 0.62, 0.36 * h), (px - lw * 0.5, 0.215 * h), (px + lw * 0.5, 0.215 * h), (px + lw * 0.62, 0.36 * h)]).fill("#1c2836")
        c.poly([(px, 0.385 * h), (px, 0.19 * h)], False).stroke("#080c13", lw * 0.14)
        c.poly([(px - lw * 0.9, 0.19 * h), (px, 0.09 * h), (px + lw * 0.9, 0.19 * h)]).fill("#080c13")
    return c.array()


@painter
def fogbank(w: int = 640, h: int = 400, seed: int = 31, color: str = "#243648", most: float = 0.7) -> np.ndarray:
    n = noise(h, w, seed, 5, (2.5, 1.0))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.clip(np.minimum(yy, h - yy) / (0.38 * h), 0, 1) * np.clip(np.minimum(xx, w - xx) / (0.2 * w), 0, 1)
    a = np.clip(n * 1.7 - 0.45, 0, 1) * edge * most
    return premultiply(np.broadcast_to(_bgr(color), (h, w, 3)), a)


@painter
def light(w: int = 256, h: int = 256, color: str = "#ffa040", power: float = 1.0, falloff: float = 2.0) -> np.ndarray:
    """A pool of light, to be added: on the wet deck under a lantern, or round the lantern itself."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    k = np.clip(1 - r, 0, 1) ** falloff * power
    return premultiply(k[..., None] * _bgr(color), np.ones((h, w), np.float32))


@painter
def eye(w: int = 1400, h: int = 700, open_: float = 1.0, pupil: float = 1.0, seed: int = 2, look: float = 0.0) -> np.ndarray:
    """An eye the size of a house, opening in the rock: clear outside the lids. open_: 0 a seam of light, 1 wide;
    pupil: 1 round with dark, 0.15 a slit; look: the pupil's place, -1..1 across."""
    c, cx, cy = Canvas(w, h), w / 2, h / 2
    a, b = 0.47 * w, max(0.012, 0.42 * open_) * h
    xs = np.linspace(-1, 1, 41)
    lid = [(cx + x * a, cy - b * (1 - abs(x) ** 2.2) ** 0.75) for x in xs] + [(cx + x * a, cy + b * 0.82 * (1 - abs(x) ** 2.0) ** 0.8) for x in xs[::-1]]
    c.c.save()
    c.poly(lid).clip()
    c.ellipse(cx, cy, a, a).radial(cx + look * 0.12 * w, cy, 0.5 * w, [(0, "#fff0a0"), (0.25, "#ffc23c"), (0.6, "#f07a1c"), (1, "#7a2c06")])
    g = np.random.default_rng(seed)
    px = cx + look * 0.12 * w
    for _ in range(150):
        an, r0, r1 = g.uniform(0, 6.283), g.uniform(0.05, 0.12) * w, g.uniform(0.2, 0.5) * w
        c.poly([(px + math.cos(an) * r0, cy + math.sin(an) * r0), (px + math.cos(an) * r1, cy + math.sin(an) * r1)], False).stroke(
            "#7a2c06" if g.random() < 0.6 else "#ffe9a0", g.uniform(1.5, 4.5), 0.35)
    c.ellipse(px, cy, (0.012 + 0.10 * pupil) * w, 0.40 * h).fill("#070304")
    c.ellipse(px, cy, (0.012 + 0.10 * pupil) * w + 5, 0.40 * h + 5).stroke("#3a1204", 6, 0.8)
    c.curve([(cx + x * a, cy - b * (1 - abs(x) ** 2.2) ** 0.75 + 0.07 * h) for x in xs[4:-4]], False).stroke("#1a0802", 0.13 * h, 0.5)       # the lid's shadow
    c.c.restore()
    c.poly(lid).stroke("#05070b", 0.035 * h)
    c.poly(lid[:41], False).stroke("#3d5066", 0.008 * h, 0.9)
    return c.array()


@painter
def iris(w: int = 1300, h: int = 2300, seed: int = 8) -> np.ndarray:
    """The eye from very near: only iris, from edge to edge."""
    c, cx, cy = Canvas(w, h), w / 2, h / 2
    c.poly([(0, 0), (w, 0), (w, h), (0, h)]).radial(cx, cy, 0.95 * h / 2 * 1.3, [(0, "#ffe488"), (0.2, "#ffb436"), (0.5, "#dd6a1c"), (0.85, "#6a2606"), (1, "#2a0e02")])
    g = np.random.default_rng(seed)
    for _ in range(520):
        an, r0, r1 = g.uniform(0, 6.283), g.uniform(0.06, 0.2) * w, g.uniform(0.3, 1.0) * h
        wob = g.normal(0, 0.03)
        pts = [(cx + math.cos(an + wob * k) * (r0 + (r1 - r0) * k / 4), cy + math.sin(an + wob * k) * (r0 + (r1 - r0) * k / 4)) for k in range(5)]
        c.curve(pts, False).stroke("#6a2204" if g.random() < 0.55 else "#fff0b4", g.uniform(2, 9), g.uniform(0.15, 0.4))
    for _ in range(26):
        an, r = g.uniform(0, 6.283), g.uniform(0.3, 0.55) * w
        c.ellipse(cx + math.cos(an) * r, cy + math.sin(an) * r * 1.5, g.uniform(8, 26), g.uniform(8, 26)).fill("#4a1804", 0.35)
    return c.array()


@painter
def pupil(w: int = 1300, h: int = 2300, narrow: float = 0.5, flame: float = 1.0, lids: float = 0.0, flick: float = 0.0) -> np.ndarray:
    """What lies over the iris: the slit (narrow: 0 round-ish, 1 a hairline), the lantern's flame in its dark
    (flame: its brightness) and the rock lids above and below (lids: 0 wide open, 1 shut)."""
    c, cx, cy = Canvas(w, h), w / 2, h / 2
    rx = (0.30 - 0.25 * narrow) * w
    slit = [(cx, cy - 0.46 * h, 1), (cx + rx, cy - 0.12 * h), (cx + rx, cy + 0.12 * h), (cx, cy + 0.46 * h, 1), (cx - rx, cy + 0.12 * h), (cx - rx, cy - 0.12 * h)]
    c.curve(slit).stroke("#2a0c02", 26, 0.7, keep=True).fill("#040203")
    if flame > 0.02:
        fx, fy, s = cx, cy + 0.06 * h, 0.035 * w
        c.ellipse(fx, fy, s * 4.2, s * 5.5).radial(fx, fy, s * 5.5, [(0, "#ffb040", 0.55 * flame), (1, "#ff7a10", 0.0)])
        body = [(fx + s * 0.6 * flick, fy - s * 3.2, 1), (fx + s * 0.9, fy - s * 0.9), (fx + s * 1.15, fy + s * 0.5), (fx, fy + s * 1.5), (fx - s * 1.15, fy + s * 0.5), (fx - s * 0.9, fy - s * 0.9)]
        c.curve(body).fill("#ff8a20", flame)
        c.curve([(x + (fx - x) * 0.4, y + (fy + s * 0.4 - y) * 0.4, *r) for x, y, *r in body]).fill("#fff0b8", flame)
    top = (0.10 + 0.42 * lids) * h
    xs = np.linspace(0, w, 25)
    c.poly([(0, 0)] + [(x, top + 0.035 * h * math.sin(x / w * 3.1416) + 0.008 * h * math.sin(x * 0.03)) for x in xs] + [(w, 0)]).fill("#06080c")
    c.poly([(x, top + 0.035 * h * math.sin(x / w * 3.1416) + 0.008 * h * math.sin(x * 0.03)) for x in xs], False).stroke("#40546c", 7, 0.9)
    c.poly([(0, h)] + [(x, h - top * 0.9 - 0.03 * h * math.sin(x / w * 3.1416)) for x in xs] + [(w, h)]).fill("#06080c")
    c.poly([(x, h - top * 0.9 - 0.03 * h * math.sin(x / w * 3.1416)) for x in xs], False).stroke("#2c3c50", 6, 0.9)
    return c.array()


@painter
def spine(z0: float = -30, z1: float = 30, ppm: float = 36, drop: float = 62, above: float = 4.0, every: float = 9.0, seed: int = 13, pulse: float = 0.0,
          bone: str = "#8496ac", shade: str = "#3b4a5f") -> np.ndarray:
    """The bridge from the side, and what holds it up: not arches but a backbone, each bone with a long rib curving
    down into the dark. pulse: 0..1, the glow between the bones."""
    w, h = int((z1 - z0) * ppm), int((drop + above) * ppm)
    c, y0, g = Canvas(w, h), above * ppm, np.random.default_rng(seed)
    X = lambda z: (z - z0) * ppm
    first = math.floor(z0 / every) * every
    top, bw, bh = y0 + 0.9 * ppm, (every - 2.4) * ppm / 2, 5.4 * ppm
    for z in np.arange(first - every, z1 + every, every):                            # ribs first: they hang behind the bones
        x, ln = X(z + every / 2), g.uniform(0.74, 0.96) * drop * ppm
        us = np.linspace(0, 1, 24)
        mid = [(x + 6.5 * ppm * math.sin(math.pi * u ** 0.8) - 5.0 * ppm * u, top + bh * 0.7 + ln * u) for u in us]
        left, right = [], []
        for i, u in enumerate(us):
            a, b = mid[max(i - 1, 0)], mid[min(i + 1, 23)]
            nx, ny = -(b[1] - a[1]), b[0] - a[0]
            n = math.hypot(nx, ny) + 1e-6
            t = (1.5 - 1.25 * u) * ppm / 2
            left.append((mid[i][0] + nx / n * t, mid[i][1] + ny / n * t)); right.append((mid[i][0] - nx / n * t, mid[i][1] - ny / n * t))
        c.poly(left + right[::-1]).linear(0, top, 0, top + bh + ln, [(0, bone), (0.45, shade), (0.85, "#152030"), (1, "#0a0f17", 0.0)])
        c.poly(right, False).stroke("#c4d2e4", 0.09 * ppm, 0.45)
        c.poly(left, False).stroke("#0a0e15", 0.08 * ppm, 0.6)
    for z in np.arange(first - every, z1 + every, every):
        x = X(z + every / 2)
        if pulse > 0.01:
            gx = x + every * ppm / 2
            c.ellipse(gx, top + bh * 0.5, 1.9 * ppm, 3.6 * ppm).radial(gx, top + bh * 0.5, 3.6 * ppm, [(0, "#ffb040", 0.95 * pulse), (0.4, "#ff6a10", 0.5 * pulse), (1, "#ff6a10", 0.0)])
        c.curve([(x - bw * 0.45, top + bh * 0.9), (x + bw * 0.5, top + bh * 0.9), (x - bw * 1.0, top + bh + 5.2 * ppm, 1)]).ink(shade, "#070a10", 0.12 * ppm)      # the blade under each bone
        body = [(x - bw * 1.1, top, 1), (x + bw * 1.1, top, 1), (x + bw * 0.8, top + bh * 0.5), (x + bw * 1.08, top + bh, 1), (x - bw * 1.08, top + bh, 1), (x - bw * 0.8, top + bh * 0.5)]
        c.curve(body, tension=0.5).fill(bone)
        c.c.save()
        c.curve(body, tension=0.5).clip()
        c.curve([(x - bw * 1.2, top + bh * 0.62), (x + bw * 1.2, top + bh * 0.4), (x + bw * 1.2, top + bh * 1.1), (x - bw * 1.2, top + bh * 1.1)]).fill(shade)
        for k in (-0.55, -0.1, 0.4):
            c.curve([(x + bw * k, top + 0.3 * ppm), (x + bw * k * 0.8, top + bh * 0.5), (x + bw * k, top + bh - 0.3 * ppm)], False).stroke("#1d2836", 0.06 * ppm, 0.5)
        c.c.restore()
        c.curve(body, tension=0.5).stroke("#070a10", 0.14 * ppm)
    c.poly([(0, y0 - 0.1 * ppm), (w, y0 - 0.1 * ppm), (w, y0 + 1.0 * ppm), (0, y0 + 1.0 * ppm)]).fill("#0d131c")           # the deck's edge
    c.poly([(0, y0 - 0.1 * ppm), (w, y0 - 0.1 * ppm)], False).stroke("#3a4a5c", 0.1 * ppm)
    side = parapet(z0, z1, ppm, 3.2)                                               # the wall and its posts stand on it
    img = c.array()
    hh = side.shape[0]
    top_ = int(y0 - hh)
    part = side[max(0, -top_):, :w]
    roi = img[max(0, top_):max(0, top_) + part.shape[0], :part.shape[1]]
    roi[:] = cv2.add(part, cv2.multiply(roi, cv2.merge([255 - part[..., 3]] * 4), scale=1 / 255))        # premultiplied over premultiplied
    grain = noise(h, w, seed + 3, 5, (0.4, 2.5))
    img[..., :3] = (img[..., :3].astype(np.float32) * (0.78 + 0.44 * grain[..., None])).clip(0, 255).astype(np.uint8)
    return img


@painter
def tusk(w: int = 520, h: int = 2000, seed: int = 17, bend: float = 0.5, dark: str = "#0a0f17", light: str = "#263545") -> np.ndarray:
    """One rib alone, for the near and far sides of the backbone."""
    c = Canvas(w, h)
    us = np.linspace(0, 1, 24)
    mid = [(w * (0.36 + 0.42 * bend * math.sin(math.pi * u ** 0.8) - 0.2 * u), h * u) for u in us]
    left = [(x - w * 0.14 * (1.2 - u), y) for (x, y), u in zip(mid, us)]
    right = [(x + w * 0.14 * (1.2 - u), y) for (x, y), u in zip(mid, us)]
    c.poly(left + right[::-1]).linear(0, 0, 0, h, [(0, light), (0.6, dark), (1, dark, 0.0)])
    c.poly(right, False).stroke("#5a7088", 0.018 * w, 0.5)
    return c.array()


@painter
def shadow(w: int = 256, h: int = 256, power: float = 0.75) -> np.ndarray:
    """What stands on the ground darkens it: a soft dark patch to lay on the deck under the feet."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return premultiply(np.zeros((h, w, 3), np.float32) + _bgr("#020306"), np.clip(1 - r, 0, 1) ** 1.4 * power)


@painter
def reflection(w: int = 256, h: int = 640, color: str = "#ffa040", power: float = 1.0, seed: int = 4, shiver: float = 0.0) -> np.ndarray:
    """Lamp light on wet stone, to be added on the deck: a streak drawn out towards us and broken up by the water.
    The picture's top is the far end, where the lamp is. shiver: 0..1, the water shaken (a heartbeat under it)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = yy / h
    wide = 0.14 + 0.24 * u
    side = (xx - w / 2) / (w / 2)
    across = np.exp(-(side / wide) ** 2) * np.clip(1 - side ** 4, 0, 1)
    along = np.clip(1 - u, 0, 1) ** 1.2 * np.clip(u / 0.05, 0, 1)
    water = noise(h, w, seed, 5, (3.0, 0.2))
    rip = 0.55 + 0.9 * np.clip(water - 0.35, 0, 1) + shiver * 0.5 * np.sin(yy * 0.35 + xx * 0.02)
    return premultiply((across * along * rip * power)[..., None] * _bgr(color), np.ones((h, w), np.float32))
