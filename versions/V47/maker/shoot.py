"""The camera: one still painting becomes a moving shot.

A distance map lets the camera move through the painting, near things more than far ones. People breathe, dust
hangs in the light, a slow light moves over the room. The numbers are those of the painted films the owner liked.
"""
from __future__ import annotations
import functools
import math
import cv2
import numpy as np
from . import words

MAN = 2.0                                           # how far away the person stands, in the camera's own units
LIGHT = {  # tint (blue, green, red), brightness, colour, contrast, dust
    "morning": ((.93, 1, 1.04), 1.02, 1.05, 1.04, 1.1), "warm": ((.88, .99, 1.08), 1.02, 1.05, 1.04, 1.2), "day": ((.97, 1, 1.02), 1.02, 1.04, 1.03, .6),
    "cold": ((1.08, .98, .90), .84, .80, 1.10, .3), "night": ((1.06, .98, .92), .80, .85, 1.08, .3)}
CLOSE = .36                                         # how high a face is in a close shot, as a share of the frame
NEAR = {"wide": .7, "full": 1.0, "medium": 1.35, "close": 2.1, "insert": 2.6}


DIM = (60.0, 30.0)                                  # a painting under the first is a dark one, and all of one at the second


def ss(t: float, a: float, b: float) -> float:
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def faces(img: np.ndarray) -> list[list[float]]:
    """Faces a small detector finds, as shares of the picture, the biggest first. It misses many seen from the side."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml")
    got = det.detectMultiScale(g, 1.08, 6, minSize=(w // 14, w // 14))
    return [[float(x / w), float(y / h), float(a / w), float(b / h)] for x, y, a, b in sorted(got, key=lambda r: -r[2])]


def prepare(img: np.ndarray, cut, depth) -> dict:
    """What the camera needs to know about a painting: the person's cut-out, the distances, the faces."""
    h, w = img.shape[:2]
    m = np.clip(cut(img), 0, 1).astype(np.float32)
    d = cv2.resize(depth(img).astype(np.float32), (w // 4, h // 4))
    return {"m": (m * 255).astype(np.uint8), "d": d, "faces": np.float32(faces(img)).reshape(-1, 4)}


class Painting:
    def __init__(self, img: np.ndarray, know: dict, size: tuple[int, int]):
        ow, oh = size
        ih, iw = img.shape[:2]
        k = max((ow * 1.016) / iw, oh / ih)
        self.w, self.h = max(ow, round(iw * k)), max(oh, round(ih * k))
        self.ow, self.oh, self.s = ow, oh, self.w / 768
        W, H = self.w, self.h
        self.im = cv2.resize(cv2.bilateralFilter(img, 5, 9, 2), (W, H), interpolation=cv2.INTER_CUBIC)
        self.m = cv2.resize(know["m"], (W, H))
        qw, qh = W // 4, H // 4
        d, mm = cv2.resize(know["d"], (qw, qh)), cv2.resize(self.m, (qw, qh)) / 255.0
        row = np.arange(qh, dtype=np.float32)[:, None] / qh
        body = (mm > .9) & (row < .7)
        man, low = float(np.median(d[body])) if body.mean() > .02 else float(np.percentile(d, 75)), float(np.percentile(d, 4))
        far = 2.6
        iz = 1 / far + (d - low) / max(man - low, 1e-6) * (1 / MAN - 1 / far)
        iz = np.clip(iz, 1 / 6, 1 / 1.05).astype(np.float32)
        iz = np.minimum(iz, 1 / MAN + .24 * np.clip((row - .79) / .21, 0, 1) ** 1.3)      # the very front would tear
        self.iz = cv2.GaussianBlur(cv2.dilate(iz, np.ones((5, 5))), (0, 0), 4)
        self.dark = darkness(img)
        self.near = cv2.GaussianBlur(cv2.dilate(mm.astype(np.float32), np.ones((9, 9))), (0, 0), 5)
        gy, gx = np.mgrid[0:qh, 0:qw].astype(np.float32)
        self.gx, self.gy = gx * 4 + 1.5, gy * 4 + 1.5
        f = know["faces"]
        self.faces = [[float(v) for v in r] for r in f]
        if len(f):
            self.at = (float(f[0][0] + f[0][2] / 2), float(f[0][1] + f[0][3] * .7))
        elif body.mean() > .02:
            ys, xs = np.nonzero(mm > .5)
            top = np.percentile(ys, 2)
            up = ys < top + .25 * qh
            self.at = (float(xs[up].mean() / qw), float(min(.6, (top / qh) + .10)))
        else:
            self.at = (.5, .48)

    def through(self, dz: float, dx: float, dy: float, t: float) -> np.ndarray:
        """The painting from a camera that has moved: dz forward, dx to the side, dy up or down."""
        W, H, cx, cy, f0 = self.w, self.h, self.w / 2, self.h * .42, 2160 * self.s
        sx, sy = self.gx, self.gy
        for _ in range(4):
            iz = cv2.remap(self.iz, sx / 4 - .375, sy / 4 - .375, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            k = 1 / (1 - dz * iz)
            sx, sy = cx + (self.gx - cx) / k + f0 * dx * (iz - 1 / MAN), cy + (self.gy - cy) / k + f0 * dy * (iz - 1 / MAN)
        # breath: the chest rises, the shoulders sway a little
        n = cv2.remap(self.near, sx / 4 - .375, sy / 4 - .375, cv2.INTER_LINEAR)
        x, y = sx / W, sy / H
        ay = min(.95, self.at[1] + .20)
        b, c = math.sin(t * 1.9), np.exp(-((x - self.at[0]) / .22) ** 2 - ((y - ay) / .11) ** 2)
        up = np.clip((ay + .14 - y) / .45, 0, 1)
        sx = sx - self.s * n * (1.3 * up * math.sin(t * .83 + 1) + c * .9 * b * (x - self.at[0]) / .22)
        sy = sy + self.s * n * 1.7 * b * np.exp(-((y - ay + .045) / .13) ** 2)
        mx, my = cv2.resize(sx, (W, H)), cv2.resize(sy, (W, H))
        return cv2.remap(self.im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def path(move: str, u: float, seconds: float) -> tuple[float, float, float]:
    """Where the camera is, u of the way through a shot."""
    far, e = min(.17, .045 + .026 * seconds), .55 * u + .45 * u * u * (3 - 2 * u)
    side = min(.09, .03 + .014 * seconds)
    return {"push": (.02 + far * e, 0, 0), "pull": (.02 + far * (1 - e), 0, 0), "left": (.07 + .02 * e, side * (.5 - e), 0), "right": (.07 + .02 * e, side * (e - .5), 0),
            "rise": (.06 + .03 * e, 0, side * (.5 - e)), "still": (.03 + .025 * e, 0, 0)}[move]


@functools.lru_cache(maxsize=4)
def _motes(n: int = 120) -> np.ndarray:
    return np.random.default_rng(9).uniform(0, 1, (n, 6))


def _lum(o: np.ndarray) -> np.ndarray:
    return o @ np.float32([.114, .587, .299])


def dust(o: np.ndarray, t: float, amount: float) -> np.ndarray:
    h, w = o.shape[:2]
    d, r0 = np.zeros((h // 2, w // 2), np.float32), w / 1080
    for a, b, c, e, f, g in _motes():
        x, y = (a + .012 * t * (c - .3) + .02 * math.sin(t * .5 + f * 6)) % 1, (b - .010 * t * (e + .2) + .015 * math.sin(t * .37 + g * 6)) % 1
        r = (1 + 2.6 * c ** 3) * r0
        cv2.circle(d, (int(x * w * 4), int(y * h * 4)), max(1, int(r * 8)), (.25 + .75 * e) * (.5 + .5 * math.sin(t * (1 + f) + g * 6)) / (1 + r * .5), -1, cv2.LINE_AA, 3)
    d = cv2.resize(cv2.GaussianBlur(d, (0, 0), 1.1 * r0 + .1), (w, h))
    lit = cv2.resize(cv2.GaussianBlur(cv2.resize(_lum(o), (w // 8, h // 8)), (0, 0), 14 * r0 + .1), (w, h))
    return o + (d * np.clip(lit - 35, 0, 150) * amount * .79)[..., None] * np.float32([.72, .92, 1.0])


def darkness(img: np.ndarray) -> float:
    """0: a painting with light in it, 1: a very dark one, which is not to be made darker by the light of its shot."""
    return float(np.clip((DIM[0] - _lum(img.astype(np.float32)).mean()) / (DIM[0] - DIM[1]), 0, 1))


def grade(o: np.ndarray, light: str, t: float, dark: float = 0) -> np.ndarray:
    tint, gain, sat, contrast, _ = LIGHT[light]
    o = o.astype(np.float32)
    grey, gain, sat, middle = _lum(o)[..., None], gain + (1.3 - gain) * dark, sat + (1 - sat) * dark, 95 * (1 - dark)      # in the dark, contrast must not press the rest to black
    o = (grey + (o - grey) * sat) * np.float32(tint) * gain * (1 + .012 * math.sin(t * 1.7))
    return (o - middle) * contrast + middle


def sparks(o: np.ndarray, t: float, film_t: float) -> np.ndarray:
    """Glowing sparks that fly up through the picture, near ones big and fast."""
    h, w = o.shape[:2]
    d, r0 = np.zeros((h // 2, w // 2), np.float32), w / 1080
    for a, b, c, e, f, g in _motes()[:90]:
        v = .12 + .38 * c
        y = (b - v * film_t) % 1.1 - .05
        x = (a + .05 * math.sin(film_t * (1 + f) + g * 6) + .04 * film_t * (e - .4)) % 1
        dx, dy = .05 * (1 + f) * math.cos(film_t * (1 + f) + g * 6) * .045, v * .045
        lit = (.35 + .65 * e) * (.55 + .45 * math.sin(film_t * (6 + 9 * f) + g * 6))
        cv2.line(d, (int(x * w * 4), int(y * h * 4)), (int((x - dx) * w * 4), int((y + dy) * h * 4)), lit, max(1, round((1 + 3 * c * c) * r0)), cv2.LINE_AA, 3)
    d = cv2.resize(cv2.GaussianBlur(d, (0, 0), .7 * r0 + .1) + .8 * cv2.GaussianBlur(d, (0, 0), 6 * r0 + .1), (w, h))
    return o + d[..., None] * np.float32([60, 150, 255])


@functools.lru_cache(maxsize=2)
def _cloud(n: int = 256) -> np.ndarray:
    """Smoke that can be laid side by side without a seam."""
    g, out = np.random.default_rng(4), np.zeros((n, n), np.float32)
    for k in (4, 8, 16, 32):
        small = g.random((k, k)).astype(np.float32)
        big = cv2.resize(np.tile(small, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]
        out += big * 4 / k
    return np.clip((out - out.mean()) / out.std() * .25 + .35, 0, 1)


def smoke(o: np.ndarray, t: float, film_t: float) -> np.ndarray:
    """Smoke that drifts over the lower part of the picture and takes the colour of the light near it."""
    h, w = o.shape[:2]
    qh, qw, c = h // 8, w // 8, _cloud()
    y, x = np.mgrid[0:qh, 0:qw].astype(np.float32)
    k = 256 / qw
    part = lambda s, vx, vy: cv2.remap(c, ((x * k * s + film_t * vx) % 256).astype(np.float32), ((y * k * s + film_t * vy) % 256).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    a = part(.7, 9, 14) * part(1.3, -13, 21) * np.clip((y / qh - .25) / .6, 0, 1)
    near = cv2.GaussianBlur(cv2.resize(np.clip(o, 0, 255), (qw, qh), interpolation=cv2.INTER_AREA), (0, 0), qw / 9)
    return o + cv2.resize(a[..., None] * (near * .9 + 26) * 1.5, (w, h), interpolation=cv2.INTER_CUBIC)


def lightning(o: np.ndarray, t: float, film_t: float) -> np.ndarray:
    """The light of the bright places jumps up and dies away: once at the start and then every 1.4 seconds, so slowly that it hurts nobody."""
    k = max(math.exp(-(t - at) / .16) if t >= at else 0 for at in (.12, 1.52, 2.92, 4.32, 5.72))
    return o * (1 + .22 * k) + np.clip(o - 90, 0, None) * .9 * k


OVER = {"sparks": sparks, "smoke": smoke, "lightning": lightning}      # what is laid over the picture; shake, burn and black are in frame()


def glow(o: np.ndarray, at: float = 170, much: float = .42) -> np.ndarray:
    h, w = o.shape[:2]
    s = cv2.GaussianBlur(cv2.resize(np.clip(o - at, 0, None), (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 32 * w / 1080 / 4 * 1.4 + .1)
    return o + cv2.resize(s, (w, h)) * much * np.float32([.72, .92, 1.08])


@functools.lru_cache(maxsize=4)
def _corners(w: int, h: int, much: float) -> np.ndarray:
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return (1 - much * np.clip(((x / w - .5) ** 2 * 1.2 + (y / h - .5) ** 2) * 2, 0, 1))[..., None]


def zoom(shot: dict, t: float, face: float) -> float:
    """How much closer than the painting: a shot may reuse a wider painting, a close one goes on until the face is
    large, and a long one jumps closer once. face: the height of the face in the painting, 0 if none was found."""
    z = max(1.0, min(1.9, NEAR[shot["size"]] / NEAR[shot["painted_size"]]))
    if shot["size"] == "close" and face:
        z = max(1.0, min(1.6, CLOSE / face))
    if shot.get("closer_at") is not None and t >= shot["closer_at"]:
        z = min(2.0, z * 1.32)
    return z


def seen(p: Painting, shot: dict, t: float) -> tuple[float, float, float]:
    """The part of the painting in the frame: its left and top edge and its zoom. t: seconds into the shot."""
    z = 1.02 * zoom(shot, t, p.faces[0][3] if p.faces else 0)
    w, h = p.ow / z, p.oh / z
    to = z > 1.1 and shot.get("who", True)                    # with nobody named there may be many in the picture: then to the middle of it
    fx, fy = p.at if to else (.5, .5)
    return min(max(fx * p.w - w / 2, 0), p.w - w), min(max(fy * p.h - h * (.36 if to else .5), 0), p.h - h), z


def face_boxes(p: Painting, shot: dict, t: float) -> list[list[float]]:
    """The faces as they stand in the frame, in shares of it."""
    x0, y0, z = seen(p, shot, t)
    return [[(f[0] * p.w - x0) * z / p.ow, (f[1] * p.h - y0) * z / p.oh, f[2] * p.w * z / p.ow, f[3] * p.h * z / p.oh] for f in p.faces]


def frame(p: Painting, shot: dict, t: float, n: int, total: int) -> np.ndarray:
    """One finished frame. t: seconds into the shot; n: the frame's number in the film; total: the film's frames."""
    u, film_t, fps = t / shot["seconds"], n / shot["fps"], shot["fps"]
    dz, dx, dy = path(shot["move"], u, shot["seconds"])
    fx = shot.get("effects") or []
    hand = lambda a: (math.sin(film_t * .71 + a) * .6 + math.sin(film_t * 1.33 + a * 2) * .4) * .004
    o = p.through(dz, dx + hand(0), dy + .7 * hand(2), film_t)
    x0, y0, z = seen(p, shot, t)
    if "shake" in fx:
        a = p.ow * .022 * math.exp(-t * 3.2) / z
        x0, y0 = x0 + a * math.sin(t * 47), y0 + a * math.sin(t * 39 + 1)
    o = cv2.warpAffine(o, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (p.ow, p.oh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    o = grade(o, shot["light"], film_t, p.dark)
    if z > 1.3:                                     # a painting looked at from near is soft
        o += .5 * (o - cv2.GaussianBlur(o, (0, 0), 2.0 * p.ow / 1080 + .1))
    if shot["light"] in ("morning", "warm", "day"):         # a slow light crosses the room
        h, w = p.oh // 8, p.ow // 8
        gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
        band = np.exp(-((gx / w * .8 + gy / h * .5 - (-.1 + 1.3 * u)) / .22) ** 2)
        o += cv2.resize(band, (p.ow, p.oh))[..., None] * np.float32([6, 15, 24])
    o = dust(o, film_t, LIGHT[shot["light"]][4])
    for e in fx:
        if e in OVER:
            o = OVER[e](o, t, film_t)
    o = glow(o, much=.42 * (1.5 + .9 * math.sin(film_t * 5.1) * math.sin(film_t * 3.3 + 1)) if "burn" in fx else .42)
    dim = max([0.0] + [ss(t, x["at"] - (.7 if "black" in fx else .1), x["at"] + (.1 if "black" in fx else .5)) * (1 if "black" in fx else .30) for x in shot["texts"] if x["kind"] == "title"])
    o = o * _corners(p.ow, p.oh, .34) * (1 - dim)
    for x in shot["texts"]:
        words.draw(o, x["text"], x["y"], x["size"], ss(t, x["at"], x["at"] + .22) * (1 - ss(t, x["to"] - .18, x["to"])), x["bold"])
    if n < .5 * fps:
        o = o * (.55 + .45 * ss(n / fps, 0, .5))
    if n > total - .45 * fps:
        o = o * (1 - ss(n / fps, total / fps - .45, total / fps - .04))
    g = np.random.default_rng(n).normal(0, 1, (p.oh // 2, p.ow // 2)).astype(np.float32)
    return np.clip(o + cv2.resize(g, (p.ow, p.oh), interpolation=cv2.INTER_CUBIC)[..., None] * 1.8, 0, 255).astype(np.uint8)
