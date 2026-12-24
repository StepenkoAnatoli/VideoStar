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
from . import ROOT, film as films, manhwa

FONT = os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf")
BORN, GROWN = 0.972, 1.026        # a title's scale as it appears, and after 4.5 s
DELIVERY_PRESETS: dict[str, tuple[int, str, str]] = {
    "mobile_9x16": (21, "8M", "16M"),
    "social_long": (23, "2.5M", "5M"),
    "youtube_4k": (18, "35M", "70M"),
    "cinema": (18, "16M", "32M"),
    "archive": (17, "25M", "50M"),
}
EASES = {"linear", "in_out", "out", "in"}
TRANSITIONS = {"dissolve", "whip_pan", "zoom_punch"}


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


def _ease(u: float, mode: str = "linear") -> float:
    u = float(np.clip(u, 0.0, 1.0))
    if mode == "in_out":
        return u * u * (3.0 - 2.0 * u)
    if mode == "out":
        return 1.0 - (1.0 - u) ** 3
    if mode == "in":
        return u ** 3
    return u


def fit(img: np.ndarray, w: int, h: int, crop_y: float = 0.5, zoom: float = 1.0,
        crop_x: float = 0.5, shift_px: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """Fill the film's frame: the widest part of the picture with its shape, zoomed, placed by
    crop_x across and crop_y down, with optional pixel shift (e.g. camera shake). Footage that is
    enlarged is sharpened a little."""
    H, W = img.shape[:2]
    cw = min(W, H * w / h) / zoom
    ch = cw * h / w
    sx, sy = shift_px
    x0 = float(np.clip((W - cw) * crop_x - sx / max(w / cw, 1e-6), 0.0, max(0.0, W - cw)))
    y0 = float(np.clip((H - ch) * crop_y - sy / max(w / cw, 1e-6), 0.0, max(0.0, H - ch)))
    k = w / cw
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
    """Draw the titles and manhwa overlays showing at t, in place."""
    h, w = img.shape[:2]
    for q in items:
        if q.get("style", "title") != "title":
            manhwa.draw_overlay(img, t, q, default_fade_out=q.get("fade_out", 0.12))
            continue
        since, over = t - q["at"], q.get("fade", 0.2)
        fade_out = q.get("fade_out", films.FADE_OUT_S)
        o = min(since / over if over else float(since >= 0), (q["to"] - t) / fade_out if fade_out > 0 else float(t <= q["to"]), 1.0)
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
        trans = s.get("transition")
        tn = round(s.get("transition_s", 0.25 if trans == "zoom_punch" else 0) * fps) if trans == "zoom_punch" else n
        def _cam(shot: dict, frame_k: int) -> tuple[float, float, float, tuple[float, float]]:
            u = _ease(frame_k / max(1, shot["frames"] - 1), shot.get("ease", "linear"))
            z0 = shot.get("zoom_from", shot.get("zoom", 1.0))
            z1 = shot.get("zoom_to", z0)
            cx0 = shot.get("pan_x_from", shot.get("crop_x", 0.5))
            cx1 = shot.get("pan_x_to", cx0)
            cy0 = shot.get("pan_y_from", shot.get("crop_y", 0.5))
            cy1 = shot.get("pan_y_to", cy0)
            zoom = z0 + (z1 - z0) * u
            cx = cx0 + (cx1 - cx0) * u
            cy = cy0 + (cy1 - cy0) * u
            shx, shy = 0.0, 0.0
            sh = shot.get("shake")
            if sh:
                dt = frame_k / fps - float(sh.get("at", 0.0))
                decay = max(0.05, float(sh.get("decay_s", 0.35)))
                if 0.0 <= dt <= decay * 3.0:
                    amp = float(sh.get("intensity", 12.0)) * np.exp(-dt / decay)
                    rng = np.random.default_rng((7919, shot["start_frame"] + frame_k))
                    shx, shy = float(rng.uniform(-amp, amp)), float(rng.uniform(-amp, amp))
            return cy, zoom, cx, (shx, shy)
        try:
            for k in mine:
                cy, zm, cx, sh_px = _cam(s, k)
                if trans == "zoom_punch" and tn > 0 and k < tn:
                    pu = _ease((k + 1) / (tn + 1), "out")
                    zm = min(2.0, zm * (1.0 + 0.14 * (1.0 - pu)))
                img = fit(foot.at(k / fps), w, h, cy, zm, cx, sh_px) if foot else black.copy()
                if k < n and before is not None:
                    pcy, pzm, pcx, _ = _cam(p, p["frames"] - 1)
                    old = fit(before.at(k / fps), w, h, pcy, pzm, pcx)
                    raw_a = (k + 1) / (n + 1)
                    a = _ease(raw_a, "in_out") if trans in ("dissolve", "whip_pan") else raw_a
                    if trans == "whip_pan":
                        shift = int(round(w * a))
                        comp = np.zeros_like(img)
                        if shift < w:
                            comp[:, :w - shift] = old[:, shift:]
                        if shift > 0:
                            comp[:, w - shift:] = img[:, :shift]
                        ksize = max(3, int(round(w * 0.035 * np.sin(np.pi * a))) | 1)
                        kern = np.zeros((ksize, ksize), np.float32)
                        kern[ksize // 2, :] = 1.0 / ksize
                        img = cv2.filter2D(comp, -1, kern)
                    else:
                        img = cv2.addWeighted(img, a, old, 1 - a, 0)
                f = s["start_frame"] + k
                yield f, finish(fade(img, s, k, fps), f, film, look)
        finally:
            for x in (foot, before):
                if x:
                    x.close()


def encode(film: dict, tier: str, source, out: str, crf: int | None = None, deliver: str | None = None) -> None:
    w, h = films.size(film, tier)
    preset_name = deliver or film.get("deliver") or "archive"
    if preset_name not in DELIVERY_PRESETS:
        raise ValueError(f"deliver must be one of {', '.join(sorted(DELIVERY_PRESETS))}")
    p_crf, maxrate, bufsize = DELIVERY_PRESETS[preset_name]
    use_crf = p_crf if crf is None else crf
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(film["fps"]), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium" if tier == "final" else "veryfast",
           "-crf", str(use_crf), "-maxrate", maxrate, "-bufsize", bufsize, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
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
