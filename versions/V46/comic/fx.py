"""Weather, sparks and the camera's tricks. Two kinds:

LAYERS are drawn in among a shot's cards, at a depth: rain, splashes on the ground, embers. Embers
and splashes live in the world and go through the camera, so they move with it as things do.

POST effects work on the finished frame: lightning, bloom, speed lines, an impact frame, the grade,
a fade, lettering. Light is only ever raised or lowered smoothly here, apart from the impact frame,
which lasts three frames, once.
"""
from __future__ import annotations
import math
import cv2
import numpy as np
from .draw import Canvas, blur, over
from .lettering import sound_word

LAYERS: dict = {}
POST: dict = {}


def layer(fn):
    LAYERS[fn.__name__] = fn
    return fn


def post(fn):
    POST[fn.__name__] = fn
    return fn


def _bgr(c) -> tuple:
    c = c.lstrip("#")
    return (int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16))


def _add(img: np.ndarray, mask: np.ndarray, color, k: float, screen: bool = False) -> None:
    """Light of one colour, shaped by a grey mask, added to the frame. screen: added only as far as the frame is
    dark there, as a thin bright thing shows against a dark ground and is lost against a bright one."""
    if mask.shape[:2] != img.shape[:2]:
        mask = cv2.resize(mask, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    b, g, r = (c * k / 255 for c in color)
    light = cv2.merge([cv2.convertScaleAbs(mask, alpha=b), cv2.convertScaleAbs(mask, alpha=g), cv2.convertScaleAbs(mask, alpha=r)])
    img[:] = cv2.add(img, cv2.multiply(light, cv2.bitwise_not(img), scale=1 / 255) if screen else light)


@layer
def rain(img, cam, clock, count: int = 240, length: float = 80, width: float = 1.3, slant: float = 0.16, speed: float = 1.7, alpha: float = 0.3,
         seed: int = 1, color: str = "#cfe0f5", soft: float = 0.0, spread: float = 0.0, screen: bool = False, **_):
    """Streaks falling down the frame. soft: blurred, for drops close to the lens. spread: 0 parallel, 1 fanning out
    from a point above (rain seen while looking up) or -1 running in to a point (looking down). screen: for a bright
    picture. Big soft streaks added over a glow make it flicker (V45's flash check found it in this film's flare
    shot); screened, they show only against the dark."""
    h, w = img.shape[:2]
    q = 4 if soft else 1
    s = w / 1080 / q
    g = np.random.default_rng(seed)
    x0, ph, v, ln = g.random(count), g.random(count), g.uniform(0.75, 1.25, count), g.uniform(0.6, 1.3, count) * length * s
    span = h / q + 2 * length * s
    y = ((ph + clock.film * speed * v) % 1.0) * span - length * s
    x = (x0 * 1.5 - 0.25) * w / q + slant * y
    mask = np.zeros((h // q, w // q), np.uint8)
    th = max(1, int(round(width * s)))
    cx, cy = w / q / 2, (-0.6 if spread > 0 else 1.6) * h / q
    for i in range(count):
        dx, dy = slant * ln[i], ln[i]
        if spread:
            vx, vy = x[i] - cx, y[i] - cy
            n = math.hypot(vx, vy) + 1e-6
            k = abs(spread)
            dx, dy = (dx * (1 - k) + vx / n * ln[i] * k * np.sign(spread)), (dy * (1 - k) + vy / n * ln[i] * k * np.sign(spread))
        cv2.line(mask, (int(x[i] * 16), int(y[i] * 16)), (int((x[i] + dx) * 16), int((y[i] + dy) * 16)), 255, th, cv2.LINE_AA, 4)
    if soft:
        mask = cv2.GaussianBlur(mask, (0, 0), soft * s * q / 4 + 0.5)
    _add(img, mask, _bgr(color), alpha * min(1.0, width * s) if th == 1 and not soft else alpha, screen)


@layer
def splashes(img, cam, clock, count: int = 70, x=(-3, 3), z=(-6, 30), y: float = 0.0, alpha: float = 0.5, seed: int = 3, color: str = "#b8d0ea", **_):
    """Rings where rain meets stone, in the world: they keep their place when the camera moves."""
    h, w = img.shape[:2]
    g = np.random.default_rng(seed)
    px, pz, ph, per = g.uniform(x[0], x[1], count), g.uniform(z[0], z[1], count), g.random(count), g.uniform(0.3, 0.5, count)
    u = (clock.film / per + ph) % 1.0
    turn = np.floor(clock.film / per + ph)
    px = x[0] + ((px - x[0]) + turn * 1.618) % (x[1] - x[0])               # a new place each time round
    cp = cam.view(np.stack([px, np.full(count, y), pz], 1))
    ok = cp[:, 2] > 0.5
    sp = cam.screen(cp, (w, h))
    mask = np.zeros((h, w), np.uint8)
    f = cam.lens * w
    for i in np.flatnonzero(ok):
        r = f * (0.03 + 0.10 * u[i]) / cp[i, 2]
        if r < 0.7 or not (0 <= sp[i, 0] < w and 0 <= sp[i, 1] < h):
            continue
        flat = float(np.clip(abs(cp[i, 1]) / cp[i, 2], 0.06, 0.7))
        cv2.ellipse(mask, (int(sp[i, 0]), int(sp[i, 1])), (int(r) + 1, int(r * flat) + 1), 0, 0, 360, int(255 * (1 - u[i])), 1, cv2.LINE_AA)
    _add(img, mask, _bgr(color), alpha)


@layer
def rings(img, cam, clock, beats=(), count: int = 46, x=(-3, 3), z=(-4, 14), y: float = 0.0, alpha: float = 0.9, seed: int = 5, color: str = "#cfe0f5",
          spread: float = 0.55, life: float = 0.8, still: float = 0.0, **_):
    """Every puddle ringing at once: the picture of a heartbeat under the stone. beats: the shot's seconds at which
    it comes; from each, rings open on the ground (in the world, through the camera) and die away. still: how
    bright each puddle's own edge is drawn, lying quiet until then."""
    h, w = img.shape[:2]
    g = np.random.default_rng(seed)
    px, pz, big = g.uniform(x[0], x[1], count), g.uniform(z[0], z[1], count), g.uniform(0.6, 1.3, count)
    cp = cam.view(np.stack([px, np.full(count, y), pz], 1))
    sp = cam.screen(cp, (w, h))
    f = cam.lens * w
    mask = np.zeros((h, w), np.uint8)
    thick = lambda d: max(1, int(round(5 * w / 1080 / max(1.0, d / 2.5))))
    if still:
        for i in np.flatnonzero(cp[:, 2] > 0.4):
            r = f * 0.22 * big[i] / cp[i, 2]
            if r >= 2 and -r <= sp[i, 0] < w + r and -r <= sp[i, 1] < h + r:
                flat = float(np.clip(abs(cp[i, 1]) / cp[i, 2], 0.05, 0.8))
                cv2.ellipse(mask, (int(sp[i, 0]), int(sp[i, 1])), (int(r) + 1, int(r * flat) + 1), 0, 200, 340, int(255 * still), thick(cp[i, 2]), cv2.LINE_AA)
    for t0 in beats:
        u = (clock.t - t0) / life
        if not 0 <= u < 1:
            continue
        for i in np.flatnonzero(cp[:, 2] > 0.4):
            for k, lag in enumerate((0.0, 0.18)):                       # two rings, one after the other
                v = u - lag
                if v <= 0:
                    continue
                r = f * spread * big[i] * v ** 0.6 / cp[i, 2]
                if r < 1 or not (-r <= sp[i, 0] < w + r and -r <= sp[i, 1] < h + r):
                    continue
                flat = float(np.clip(abs(cp[i, 1]) / cp[i, 2], 0.05, 0.8))
                cv2.ellipse(mask, (int(sp[i, 0]), int(sp[i, 1])), (int(r) + 1, int(r * flat) + 1), 0, 0, 360, int(255 * (1 - v) ** 1.2), thick(cp[i, 2]), cv2.LINE_AA)
    if mask.any():
        _add(img, mask, _bgr(color), alpha, screen=True)


@layer
def embers(img, cam, clock, at=(0, 1, 0), count: int = 40, life: float = 2.2, rise: float = 1.6, spread: float = 0.5, strength: float = 1.0,
           size: float = 0.035, seed: int = 7, color: str = "#ff9a3c", wind: float = 0.4, **_):
    """Sparks rising from a place in the world and blown off by the wind."""
    if strength <= 0.01:
        return
    h, w = img.shape[:2]
    g = np.random.default_rng(seed)
    ph, sx, sz, sp_, wob = g.random(count), g.normal(0, 1, count), g.normal(0, 1, count), g.uniform(0.6, 1.4, count), g.random(count) * 6.28
    u = (clock.film / life + ph) % 1.0
    age = u * life
    live = g.random(count) < strength
    pts = np.stack([at[0] + sx * spread * u + wind * age * age + 0.12 * np.sin(age * 3.1 + wob), at[1] + rise * age * sp_, at[2] + sz * spread * u], 1)
    cp = cam.view(pts)
    sc = cam.screen(cp, (w, h))
    f = cam.lens * w
    small = np.zeros((h // 4, w // 4), np.uint8)
    dots = np.zeros((h, w), np.uint8)
    for i in np.flatnonzero((cp[:, 2] > 0.4) & live):
        r = f * size * (1 - 0.6 * u[i]) / cp[i, 2]
        a = math.sin(math.pi * min(1.0, u[i] * 1.15)) ** 0.6 * min(1.0, strength)
        if not (-50 <= sc[i, 0] < w + 50 and -50 <= sc[i, 1] < h + 50):
            continue
        cv2.circle(dots, (int(sc[i, 0] * 16), int(sc[i, 1] * 16)), max(1, int(r * 16)), int(255 * a), -1, cv2.LINE_AA, 4)
        cv2.circle(small, (int(sc[i, 0] / 4), int(sc[i, 1] / 4)), max(1, int(r * 0.9)), int(200 * a), -1, cv2.LINE_AA)
    _add(img, cv2.GaussianBlur(small, (0, 0), 2.5), _bgr(color), 0.9)
    _add(img, dots, _bgr("#ffe6b0"), 1.0)


@post
def flash(img, clock, k: float = 0.0, color: str = "#cfe0ff", **_):
    """Lightning on everything: the frame lifted towards a cold white by k (0..1)."""
    if k <= 0.003:
        return img
    b, g, r = _bgr(color)
    out = cv2.convertScaleAbs(img, alpha=1 + 1.4 * k)
    return cv2.add(out, np.full_like(out, (int(b * 0.2 * k), int(g * 0.2 * k), int(r * 0.2 * k))))


@post
def bloom(img, clock, over_: int = 150, k: float = 0.8, radius: float = 22, **_):
    """Bright things glow."""
    if k <= 0:
        return img
    hot = cv2.subtract(img, np.full_like(img, over_))
    return cv2.add(img, cv2.convertScaleAbs(blur(hot, radius * img.shape[1] / 1080), alpha=k * 2.2))


@post
def glow(img, clock, at=(0.5, 0.5), radius: float = 0.4, k: float = 0.5, color: str = "#ff9a3c", **_):
    """A soft light on the lens round a point of the frame (shares of its width and height)."""
    if k <= 0.003:
        return img
    h, w = img.shape[:2]
    q = np.zeros((h // 8, w // 8), np.float32)
    yy, xx = np.mgrid[0:h // 8, 0:w // 8].astype(np.float32)
    d = np.sqrt((xx - at[0] * w / 8) ** 2 + (yy - at[1] * h / 8) ** 2) / (radius * w / 8)
    q = (np.clip(1 - d, 0, 1) ** 2 * 255).astype(np.uint8)
    out = img.copy()
    _add(out, q, _bgr(color), k)
    return out


@post
def speedlines(img, clock, k: float = 0.0, center=(0.5, 0.45), count: int = 90, inner: float = 0.28, color: str = "#dfeaff", seed: int = 99, **_):
    """Lines of speed running in to a point. Each line keeps its place and only breathes in and out along its
    length: lines redrawn at random every other frame flicker over the whole picture, and V45's flash check
    counted that as more than three flashes a second."""
    if k <= 0.01:
        return img
    h, w = img.shape[:2]
    g = np.random.default_rng(seed)
    mask = np.zeros((h, w), np.uint8)
    cx, cy, far = center[0] * w, center[1] * h, math.hypot(w, h)
    for _ in range(count):
        a, r0, wd, ph, tone = g.uniform(0, 6.283), g.uniform(inner, inner + 0.35) * w, g.uniform(0.004, 0.016), g.uniform(0, 6.283), g.uniform(120, 255)
        r0 *= 1 + 0.12 * math.sin(clock.film * 5 + ph)
        p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        p1, p2 = (cx + math.cos(a - wd) * far, cy + math.sin(a - wd) * far), (cx + math.cos(a + wd) * far, cy + math.sin(a + wd) * far)
        cv2.fillConvexPoly(mask, np.round(np.array([p0, p1, p2]) * 16).astype(np.int32), int(tone), cv2.LINE_AA, 4)
    out = img.copy()
    _add(out, mask, _bgr(color), k)
    return out


@post
def impact(img, clock, at: float = 0.0, fps: int = 24, center=(0.5, 0.5), angle: float = -28, lines: bool = False, **_):
    """An impact frame: for three frames the picture is ink and paper, split by the blow, then it is itself again.
    One swing of light and back: it is counted as a single flash by the checks. lines: only the blow and its burst,
    drawn over the picture in the lantern's colour, with no paper and ink: for a blow that comes within a second
    of lightning or of a cut, where the whole swing would take the film over the flash limit."""
    j = int(math.floor((clock.t - at) * fps + 1e-6))
    if j < 0 or j > 2:
        return img
    h, w = img.shape[:2]
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, ink = cv2.threshold(cv2.GaussianBlur(grey, (0, 0), 2), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    burst = np.zeros((h, w), np.uint8)
    g, cx, cy, far = np.random.default_rng(5 + j), center[0] * w, center[1] * h, math.hypot(w, h)
    for _ in range(46):
        a, r0, wd = g.uniform(0, 6.283), g.uniform(0.10, 0.34) * w, g.uniform(0.006, 0.03)
        pts = [(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a - wd) * far, cy + math.sin(a - wd) * far), (cx + math.cos(a + wd) * far, cy + math.sin(a + wd) * far)]
        cv2.fillConvexPoly(burst, np.round(np.array(pts) * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
    a = math.radians(angle)
    d = np.array([math.cos(a), math.sin(a)]) * far
    n = np.array([-math.sin(a), math.cos(a)]) * 0.035 * w
    bar = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(bar, np.round(np.array([(cx, cy) - d - n, (cx, cy) + d - n, (cx, cy) + d + n, (cx, cy) - d + n]) * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
    if lines:
        out = img.copy()
        _add(out, cv2.max(burst, bar), (120, 190, 255), (0.5, 0.36, 0.2)[j], screen=True)
        return out
    if j == 0:                      # paper: the scene's lights as white, the blow and its burst in ink
        m = cv2.max(cv2.bitwise_not(cv2.max(burst, bar)), 0)
        m = cv2.min(m, cv2.max(ink, 150))
        return cv2.merge([m, m, cv2.convertScaleAbs(m, alpha=0.96)])
    if j == 1:                      # ink: the same, turned over, in the lantern's colour
        m = cv2.max(burst, bar)
        return cv2.merge([cv2.convertScaleAbs(m, alpha=0.25), cv2.convertScaleAbs(m, alpha=0.72), m])
    out = img.copy()
    _add(out, cv2.max(burst, bar), (120, 190, 255), 0.35)
    return out


_vig: dict = {}


@post
def grade(img, clock, gain=(1.0, 1.0, 1.0), lift: float = 0.0, gamma: float = 1.0, vignette: float = 0.5, grain: float = 5.0, **_):
    """The film's look: channel gains (r, g, b), a lifted or crushed toe, a dark edge and a little grain."""
    x = np.arange(256, dtype=np.float32) / 255
    lut = np.stack([np.clip((x ** gamma * gain[2 - c] + lift) * 255, 0, 255) for c in range(3)], 1).astype(np.uint8)[:, None, :]
    out = cv2.LUT(img, lut)
    h, w = img.shape[:2]
    if vignette:
        key = (h, w, round(vignette, 2))
        if key not in _vig:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            d = np.sqrt(((xx - w / 2) / (w * 0.72)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2)
            v = (np.clip(1 - vignette * np.clip(d - 0.35, 0, 1) ** 1.6, 0, 1) * 255).astype(np.uint8)
            _vig.clear()
            _vig[key] = cv2.merge([v, v, v])
        out = cv2.multiply(out, _vig[key], scale=1 / 255)
    if grain:
        n = np.random.default_rng(int(clock.film * 24)).integers(0, 255, (h // 2, w // 2), np.uint8)
        n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
        out = cv2.addWeighted(out, 1.0, cv2.merge([n, n, n]), grain / 255, -grain / 2)
    return out


@post
def fade(img, clock, k: float = 0.0, **_):
    """To black by k (0..1)."""
    return img if k <= 0.003 else cv2.convertScaleAbs(img, alpha=max(0.0, 1 - k))


_text: dict = {}


@post
def text(img, clock, text: str = "", at=(0.5, 0.5), size: float = 0.07, font: str = "Anton", color: str = "#f4ead8", alpha: float = 1.0, spacing: float = 0.0,
         edge: str | None = None, **_):
    """Lettering on the frame, centred on at (shares of width and height). size: letter height as a share of the width.
    edge: a dark line round the letters, so that they hold over a bright picture."""
    if alpha <= 0.003 or not text:
        return img
    h, w = img.shape[:2]
    key = (text, w, size, font, color, spacing, edge)
    if key not in _text:
        c = Canvas(w, int(size * w * 2.2))
        s = " ".join(text) if spacing else text
        c.text(s, w / 2, size * w * 1.55, size * w, font, color, outline=edge, outline_w=size * w * 0.18 if edge else 0.0)
        _text[key] = c.array()
    t = _text[key]
    out = img.copy()
    over(out, t, int((at[0] - 0.5) * w), int(at[1] * h - t.shape[0] / 2), alpha)
    return out


_word: dict = {}


@post
def word(img, clock, text: str = "", at=(0.2, 0.4), size: float = 0.15, show=(0.0, 1.0), angle: float = -8, color: str = "#ffe14a", edge: str = "#0b0d14",
         grow: float = 0.3, skew: float = 0.15, **_):
    """A sound word from the comic, lettered on the film for as long as show says (seconds of the shot): it lands
    big and settles, so that a viewer with the sound off still gets the blow. at: where its first letter stands."""
    if not show[0] <= clock.t < show[1] or not text:
        return img
    h, w = img.shape[:2]
    age = int((clock.t - show[0]) * 24 + 1e-6)
    swell = (1.35, 1.12, 1.0)[min(age, 2)]
    key = (text, w, size, swell, angle, color, edge, grow, skew, tuple(at))
    if key not in _word:
        c = Canvas(w, h)
        sound_word(c, {"text": text, "at": at, "size": size * swell, "angle": angle, "color": color, "edge": edge, "grow": grow, "skew": skew}, 0, 0, w, h)
        if len(_word) > 12:
            _word.clear()
        _word[key] = c.array()
    out = img.copy()
    over(out, _word[key], 0, 0, min(1.0, (show[1] - clock.t) * 8))
    return out
