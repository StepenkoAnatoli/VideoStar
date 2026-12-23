"""The picture edit: every shot brought to one size and frame rate, graded, titled and encoded.

Frames are read and written one at a time, so length does not need memory. The same film and files
give the same frames.
"""
from __future__ import annotations
import functools, os, subprocess, unicodedata
from typing import Callable, Iterator
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from . import ROOT, film as films

FONT = os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf")
BORN, GROWN = 0.972, 1.026        # a title's scale as it appears, and after 4.5 s


class Footage:
    """A video's frames at film times, read forward."""

    def __init__(self, path: str, start: float = 0.0):
        self.cap, self.path, self.k = cv2.VideoCapture(path), path, -1
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        if not self.cap.isOpened() or not self.fps > 0:
            raise ValueError(f"{path}: cannot be read")
        self.start, self.img = start, None

    def at(self, t: float) -> np.ndarray:
        want = int((self.start + t) * self.fps + 1e-6)
        if want < self.k:
            raise ValueError("footage is read forward")
        while self.k < want:
            ok, img = self.cap.read()
            if not ok:
                raise ValueError(f"{self.path}: ends at frame {self.k}; the film needs frame {want}")
            self.k, self.img = self.k + 1, img
        return self.img

    def close(self) -> None:
        self.cap.release()


def fit(img: np.ndarray, w: int, h: int, crop_y: float = 0.5, zoom: float = 1.0) -> np.ndarray:
    """Fill the film's frame: the widest part of the picture with its shape, zoomed, centred across
    and placed by crop_y down. Footage that is enlarged is sharpened a little."""
    H, W = img.shape[:2]
    cw = min(W, H * w / h) / zoom
    ch = cw * h / w
    x0, y0, k = (W - cw) / 2, (H - ch) * crop_y, w / cw
    if k < 1:       # shrinking: average, so fine lines do not shimmer
        a, b, c, d = int(round(y0)), int(round(y0 + ch)), int(round(x0)), int(round(x0 + cw))
        return cv2.resize(img[a:b, c:d], (w, h), interpolation=cv2.INTER_AREA)
    if k == 1 and (H, W) == (h, w):
        return img.copy()
    # pixel centres stay on pixel centres
    m = np.float32([[k, 0, -x0 * k + (k - 1) / 2], [0, k, -y0 * k + (k - 1) / 2]])
    out = cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    if k > 1.05:
        out = cv2.addWeighted(out, 1.38, cv2.GaussianBlur(out, (0, 0), 1.5), -0.38, 0)
    return out


def _joined(text: str) -> str:
    """Accents typed as marks of their own, joined to their letters: the type is set letter by letter."""
    return unicodedata.normalize("NFC", text)


def _runs(text: str, font, track: float) -> tuple[list[tuple[str, float]], float]:
    x, out = 0.0, []
    for c in _joined(text):
        out.append((c, x))
        x += font.getlength(c) + track
    return out, x - track


def missing(text: str) -> str:
    """The characters of a title that the font has no shape for: they would be drawn as boxes."""
    font = ImageFont.truetype(FONT, 40)
    box = bytes(font.getmask("\uffff"))
    return "".join(sorted({c for c in _joined(text)
                           if c != " " and (unicodedata.category(c)[0] in "MCZ" or bytes(font.getmask(c)) == box)}))


def type_size(text: str, w: int, h: int, size: float, track: float) -> float:
    """The size, in pixels, a title is really drawn at: what was asked, or less to fit 86% of the width."""
    px = size * h
    _, width = _runs(text, ImageFont.truetype(FONT, max(4, round(px))), track * px)
    return px if width <= 0.86 * w else px * 0.86 * w / width


def outside(text: str, w: int, h: int, size: float, track: float, y: float) -> bool:
    """Whether some of a title's letters, at the largest they grow to, fall above or below the picture."""
    px = type_size(text, w, h, size, track)
    _, top, _, bottom = ImageFont.truetype(FONT, max(4, round(px))).getbbox(_joined(text), anchor="lm")
    return y * h + top * GROWN < 0 or y * h + bottom * GROWN > h


@functools.lru_cache(maxsize=256)
def lettering(text: str, w: int, h: int, size: float, color: str, track: float) -> np.ndarray:
    """One line of capitals-friendly type with a soft shadow, as a BGRA strip w wide, shrunk to
    fit 86% of the width."""
    px = type_size(text, w, h, size, track)
    font = ImageFont.truetype(FONT, max(4, round(px) if px == size * h else int(px)))
    glyphs, width = _runs(text, font, track * px)
    strip = int(px * 3)
    ink = Image.new("L", (w, strip), 0)
    d = ImageDraw.Draw(ink)
    for c, x in glyphs:
        d.text(((w - width) / 2 + x, strip / 2), c, font=font, fill=255, anchor="lm")
    shade = np.zeros((strip, w), np.float32)
    for r, a in ((px * 0.35, 0.95), (px * 0.10, 0.75)):
        shade = 1 - (1 - shade) * (1 - a * np.asarray(ink.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255)
    a = np.asarray(ink, np.float32) / 255
    alpha = 1 - (1 - shade) * (1 - a)
    rgb = np.array([int(color[i:i + 2], 16) for i in (5, 3, 1)], np.float32)
    out = np.dstack([rgb[None, None] * (a / np.maximum(alpha, 1e-6))[..., None], alpha * 255])
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def titles(img: np.ndarray, t: float, items: list[dict]) -> None:
    """Draw the titles showing at t, in place. Each fades in and out and grows very slightly."""
    h, w = img.shape[:2]
    for q in items:
        since, over = t - q["at"], q.get("fade", 0.2)
        o = min(since / over if over else float(since >= 0), (q["to"] - t) / films.FADE_OUT_S, 1.0)
        if o <= 0:
            continue
        el = lettering(q["text"], w, h, q.get("size", 0.11), q.get("color", "#f6efe2"), q.get("tracking", 0.12))
        s = BORN + (GROWN - BORN) * min((t - q["at"]) / 4.5, 1)
        eh, cy = el.shape[0], q.get("y", 0.87) * h
        y0, y1 = max(0, int(cy - eh / 2)), min(h, int(cy + eh / 2) + 1)
        m = np.float32([[s, 0, w / 2 * (1 - s)], [0, s, cy - eh / 2 * s - y0]])
        r = cv2.warpAffine(el, m, (w, y1 - y0), flags=cv2.INTER_LINEAR).astype(np.float32)
        a = r[..., 3:] / 255 * o
        img[y0:y1] = np.clip(img[y0:y1] * (1 - a) + r[..., :3] * a, 0, 255).astype(np.uint8)


class Look:
    """The grade for the whole film: contrast, darker corners and grain, the same maths on every
    frame. The grain is drawn from one seed and moved about, so it never crawls or repeats in step."""

    def __init__(self, w: int, h: int, look: dict | None):
        k = {"contrast": 0.2, "vignette": 0.17, "grain": 7.0, **(look or {})}
        x = np.arange(256) / 255.0
        self.lut = np.clip((x + k["contrast"] * (x * x * (3 - 2 * x) - x)) * 255 + 0.5, 0, 255).astype(np.uint8)
        yy, xx = np.linspace(-1, 1, h, dtype=np.float32)[:, None], np.linspace(-1, 1, w, dtype=np.float32)[None]
        self.vignette = (1 - k["vignette"] * np.clip(xx ** 2 * 0.9 + yy ** 2 * 0.45 - 0.25, 0, 1))[..., None]
        g = np.random.default_rng(4).normal(0, 1, (h + 64, w + 64)).astype(np.float32)
        self.grain = cv2.GaussianBlur(g, (0, 0), 0.7) * k["grain"] * min(1.0, h / 804)
        self.w, self.h = w, h

    def __call__(self, img: np.ndarray, frame: int) -> np.ndarray:
        img = cv2.LUT(img, self.lut)
        ox, oy = np.random.default_rng((4, frame)).integers(0, 64, 2)
        g = self.grain[oy:oy + self.h, ox:ox + self.w] * np.sqrt(np.clip(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) / 90.0, 0, 1), dtype=np.float32)
        return np.clip(img * self.vignette + g[..., None], 0, 255).astype(np.uint8)


def fade(img: np.ndarray, s: dict, k: int, fps: float) -> np.ndarray:
    """Frame k of a shot, darkened by the shot's own fades from and to black."""
    light = 1.0
    if s.get("fade_in"):
        light = min(light, (k + 1) / (s["fade_in"] * fps))
    if s.get("fade_out"):
        light = min(light, (s["frames"] - 1 - k) / (s["fade_out"] * fps))
    return img if light >= 1 else cv2.convertScaleAbs(img, alpha=max(0.0, light))


def finish(img: np.ndarray, frame: int, film: dict, look: Look) -> np.ndarray:
    img = look(img, frame)
    titles(img, frame / film["fps"], film.get("titles") or [])
    return img


def frames(film: dict, tier: str, source: Callable[[dict], str | None], only: set[int] | None = None) -> Iterator[tuple[int, np.ndarray]]:
    """Every finished frame of the film, in order, with its number. source gives a shot's video.
    only: just these frames (footage is still read from the shot's start)."""
    w, h = films.size(film, tier)
    fps, look, tl = film["fps"], Look(w, h, film.get("look")), films.timeline(film)
    black = np.zeros((h, w, 3), np.uint8)
    for i, s in enumerate(tl):
        mine = range(s["frames"]) if only is None else sorted(k - s["start_frame"] for k in only if 0 <= k - s["start_frame"] < s["frames"])
        if not mine:
            continue
        path, before = source(s), None
        foot = Footage(path, s.get("in", 0) if s["kind"] == "clip" else 0) if path else None
        n = round(s.get("dissolve", 0) * fps)
        if n:
            p = tl[i - 1]
            before = Footage(source(p), p.get("in", 0) + p["frames"] / fps)
        try:
            for k in mine:
                img = fit(foot.at(k / fps), w, h, s.get("crop_y", 0.5), s.get("zoom", 1.0)) if foot else black.copy()
                if k < n:
                    old = fit(before.at(k / fps), w, h, p.get("crop_y", 0.5), p.get("zoom", 1.0))
                    a = (k + 1) / (n + 1)
                    img = cv2.addWeighted(img, a, old, 1 - a, 0)
                f = s["start_frame"] + k
                yield f, finish(fade(img, s, k, fps), f, film, look)
        finally:
            for x in (foot, before):
                if x:
                    x.close()


def encode(film: dict, tier: str, source, out: str, crf: int = 17) -> None:
    w, h = films.size(film, tier)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(film["fps"]), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium" if tier == "final" else "veryfast",
           "-crf", str(crf), "-maxrate", "25M", "-bufsize", "50M", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for _, img in frames(film, tier, source):
            ff.stdin.write(img.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError(f"ffmpeg exited with {ff.returncode}")
    except BaseException:
        ff.kill()
        ff.wait()
        raise
