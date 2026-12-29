"""What an animator adds by hand, made by code: speed lines, the frames of a blow, a drawing in two tones, the glow of a cel."""
import math
import cv2
import numpy as np

INK, PAPER, RED = (12, 8, 14), (250, 250, 252), (40, 10, 200)


def spikes(im, at, seed, n=80, inner=.42, thick=1.0, ink=INK):
    """Wedges of ink that run from the edge towards a point. at: [x, y] in parts of the picture; inner: how much round it stays free."""
    h, w = im.shape[:2]; g = np.random.default_rng(seed); im = cv2.resize(im, (w * 2, h * 2), interpolation=cv2.INTER_LINEAR); cx, cy = at[0] * w * 2, at[1] * h * 2; far = math.hypot(w, h) * 2.8; a = 0
    while a < 2 * math.pi:
        a += g.gamma(1.6, 2 * math.pi / n / 1.6); r = inner * w * 2 * (g.uniform(.75, 1) if g.random() < .35 else g.uniform(1, 2.1)); d = g.gamma(1.3, .0062) * thick
        q = lambda r, a: (int((cx + r * math.cos(a)) * 16), int((cy + r * math.sin(a) * .72) * 16)); cv2.fillConvexPoly(im, np.array([q(r, a), q(far, a - d), q(far, a + d)], np.int32), ink, cv2.LINE_AA, 4)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)


def burst(size, at, seed, dark=False):
    """The picture on which a blow lands: ink on paper, a ragged ring and a star."""
    w, h = size; ink, paper = (PAPER, INK) if dark else (INK, PAPER); im = spikes(np.full((h, w, 3), paper, np.uint8), at, seed, 210, .20, 1.5, ink); g = np.random.default_rng(seed + 9); R = w * .082
    ring = lambda r: (np.stack([at[0] * w + r * np.cos(np.linspace(0, 2 * np.pi, len(r), False)), at[1] * h + r * np.sin(np.linspace(0, 2 * np.pi, len(r), False))], 1) * 16).astype(np.int32)
    cv2.fillPoly(im, [ring(R * (1 + np.where(np.arange(64) % 2, .34, -.02) * g.uniform(.4, 1.4, 64)))], ink, cv2.LINE_AA, 4); cv2.fillPoly(im, [ring(R * .86 * (1 + g.normal(0, .035, 40)))], paper, cv2.LINE_AA, 4); return im


def two_tones(im, dark=INK, light=RED):
    """A drawing turned into two tones and its own outlines."""
    g = cv2.bilateralFilter(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 9, 40, 9); m = np.clip((cv2.GaussianBlur((g > min(np.percentile(g, 58), cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0])).astype(np.float32), (0, 0), 1.1) - .35) / .3, 0, 1)
    e = cv2.GaussianBlur(cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5), (0, 0), .7) / 255; m = (m * e)[..., None]; return (np.array(dark) * (1 - m) + np.array(light) * m).astype(np.uint8)


BLOW = 6                                            # frames: two of ink on paper, two of paper on ink, two of the drawing in two tones


def blow(im, k, at, seed):
    """Frame k of a blow, over the drawing that would stand there."""
    return burst(im.shape[1::-1], at, seed + k // 2, k >= 2) if k < 4 else two_tones(im)


class Cel:
    """The last touch on every anime picture: the lights glow a little, nothing bright is burnt out, and a breath of grain."""
    def __init__(s, size, seed=4):
        s.w, s.h = size; g = np.random.default_rng(seed); s.grain = []
        for _ in range(4): q = cv2.GaussianBlur(g.normal(0, 2.2, (s.h, s.w)).astype(np.float32), (0, 0), .7) * 1.5; s.grain.append((q.clip(0, 40).astype(np.uint8), (-q).clip(0, 40).astype(np.uint8)))

    def __call__(s, im, n, hits):
        z, dx, dy = shake(n, hits, 1.01, 1.3); im = place(im, s.w, s.h, z, dx, dy); b = cv2.GaussianBlur(cv2.subtract(cv2.resize(im, (s.w // 4, s.h // 4), interpolation=cv2.INTER_AREA), (165, 165, 165, 0)), (0, 0), s.w / 160)
        im = cv2.add(im, cv2.multiply(cv2.resize(cv2.convertScaleAbs(b, alpha=.72), (s.w, s.h)), cv2.bitwise_not(im), scale=1 / 255)); a, b = s.grain[n // 2 % 4]; return cv2.subtract(cv2.add(im, cv2.merge([a] * 3)), cv2.merge([b] * 3))


def shake(n, hits, zoom, strength=1.0, rate=24):
    """How a blow moves the picture at frame n: size, and pixels to the side and down."""
    z = zoom; dx = dy = 0
    for at, a in hits:
        t = n / rate - at
        if -.02 <= t < .4: e = strength * a * math.exp(-max(t, 0) / .085); z += .022 * e; dx += 11 * e * math.sin(n * 2.7 + at); dy += 9 * e * math.cos(n * 3.3 + at)
    return z, dx, dy


def place(im, w, h, z, dx, dy):
    M = np.float32([[z * w / im.shape[1], 0, w / 2 * (1 - z) + dx], [0, z * h / im.shape[0], h / 2 * (1 - z) + dy]]); return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
