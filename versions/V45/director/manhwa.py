"""Manhwa visual grammar overlays: speech bubbles, narration boxes, [SYSTEM] HUD windows, and SFX.

Rendered natively inside V45's picture pipeline so every film can use comic speech bubbles with
directional tails, auto-wrapped dialogue, speaker badges, glowing [SYSTEM] windows, and stylized
impact SFX (including Korean Hangul) without external post-processing scripts.
"""
from __future__ import annotations
import functools, math, os, unicodedata
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from . import ROOT

STYLES = {"title", "speech", "narration", "system", "sfx"}

_FONT_CANDIDATES = {
    "speech": [
        "/usr/share/fonts/truetype/sand-box/google/Comic Neue/ComicNeue-Bold.ttf",
        "/usr/share/fonts/truetype/sand-box/google/Comic Relief/ComicRelief-Bold.ttf",
        os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf"),
    ],
    "narration": [
        os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "system": [
        "/usr/share/fonts/truetype/sand-box/google/Chakra Petch/ChakraPetch-Bold.ttf",
        "/usr/share/fonts/truetype/sand-box/google/Space Mono/SpaceMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf"),
    ],
    "sfx": [
        "/usr/share/fonts/truetype/sand-box/google/Bangers/Bangers-Regular.ttf",
        "/usr/share/fonts/truetype/sand-box/google/Anton/Anton-Regular.ttf",
        os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf"),
    ],
    "cjk": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf"),
    ],
}


@functools.lru_cache(maxsize=64)
def _font_path(kind: str) -> str:
    for p in _FONT_CANDIDATES.get(kind, _FONT_CANDIDATES["narration"]):
        if os.path.isfile(p):
            return p
    return os.path.join(ROOT, "..", "V18", "fonts", "SpaceGrotesk_700Bold.ttf")


@functools.lru_cache(maxsize=128)
def _font(kind: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_font_path(kind), max(10, int(px)))


def _has_cjk(text: str) -> bool:
    return any("\uac00" <= c <= "\ud7af" or "\u3000" <= c <= "\u9fff" for c in text)


def _hex_rgba(color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    c = color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _wrap(text: str, font: ImageFont.FreeTypeFont, max_px: int) -> list[str]:
    out: list[str] = []
    for para in text.splitlines():
        words = para.split()
        if not words:
            out.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            test = cur + " " + word
            if font.getlength(test) <= max_px:
                cur = test
            else:
                out.append(cur)
                cur = word
        out.append(cur)
    return out or [""]


def _render_speech(w: int, h: int, item: dict) -> tuple[np.ndarray, int, int]:
    text = item["text"]
    px = max(20, int(round(item.get("size", 0.025) * h)))
    font = _font("cjk" if _has_cjk(text) else "speech", px)
    sp_font = _font("narration", max(14, int(px * 0.56)))
    max_w = int(w * item.get("max_w", 0.78))
    pad_x, pad_y = int(px * 0.85), int(px * 0.65)
    lines = _wrap(text, font, max_w - 2 * pad_x)
    line_h = int(px * 1.28)
    tw = max((int(math.ceil(font.getlength(l))) for l in lines), default=px)
    bw = min(max_w, max(int(px * 4.5), tw + 2 * pad_x))
    bh = len(lines) * line_h + 2 * pad_y

    variant = item.get("variant", "normal")  # "normal" (white) or "jagged" (dark menacing)
    is_dark = variant == "jagged" or item.get("bg", "").lower() in ("#0d0f18", "#12101a", "#14101c")
    bg = _hex_rgba(item.get("bg", "#120d1a" if is_dark else "#fcfbf8"), 246)
    fg = _hex_rgba(item.get("color", "#f7e6e6" if is_dark else "#101218"), 255)
    border = _hex_rgba(item.get("border", "#d93848" if is_dark else "#0e1016"), 255)
    speaker = item.get("speaker")
    sp_color = _hex_rgba(item.get("speaker_color", "#38bdf8" if not is_dark else "#ef4444"), 255)

    tail = item.get("tail", "bottom_left")
    tail_h = int(px * 0.9) if tail != "none" else 0
    spike_amp = max(12, int(px * 0.58)) if variant == "jagged" else 0
    margin = int(px * 1.1) + spike_amp
    sp_h = int(px * 0.95) if speaker else 0
    cw, ch = bw + 2 * margin, bh + 2 * margin + tail_h + sp_h
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bx0 = margin
    by0 = margin + sp_h + (tail_h if tail.startswith("top") else 0)
    bx1, by1 = bx0 + bw, by0 + bh

    def _jagged_polygon(ox: float = 0.0, oy: float = 0.0) -> list[tuple[float, float]]:
        # Dynamic spiky comic-burst polygon radiating around the bubble perimeter
        cx_b = (bx0 + bx1) / 2.0 + ox
        cy_b = (by0 + by1) / 2.0 + oy
        rx = bw / 2.0 + max(6, int(px * 0.22))
        ry = bh / 2.0 + max(6, int(px * 0.24))
        n_spikes = max(14, min(26, int((bw + bh) / max(18, px * 1.35)) * 2))
        pts_out: list[tuple[float, float]] = []
        for i in range(n_spikes * 2):
            ang = (2.0 * math.pi * i) / (n_spikes * 2)
            ca, sa = math.cos(ang), math.sin(ang)
            # Superellipse base keeps text comfortably inside while corners flare sharply
            norm = (abs(ca) ** 2.6 + abs(sa) ** 2.6) ** (-1.0 / 2.6)
            base_x = rx * ca * norm
            base_y = ry * sa * norm
            if i % 2 == 1:
                # Outward jagged spike with deterministic organic length variation
                jitter = 0.82 + 0.36 * (((i * 7) % 5) / 4.0)
                dist = math.hypot(base_x, base_y) or 1.0
                sx = base_x + (base_x / dist) * spike_amp * jitter
                sy = base_y + (base_y / dist) * spike_amp * jitter
                pts_out.append((cx_b + sx, cy_b + sy))
            else:
                pts_out.append((cx_b + base_x * 0.94, cy_b + base_y * 0.94))
        return pts_out

    # Soft drop shadow
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    rad = int(min(bh * 0.42, px * 1.15))
    if variant == "jagged":
        sd.polygon(_jagged_polygon(4, 8), fill=(0, 0, 0, 165))
    else:
        sd.rounded_rectangle([bx0 + 4, by0 + 8, bx1 + 4, by1 + 8], radius=rad, fill=(0, 0, 0, 145))
    sh = sh.filter(ImageFilter.GaussianBlur(max(3, px // 5)))
    canvas.alpha_composite(sh)

    d = ImageDraw.Draw(canvas)
    stroke = max(3, int(px * 0.11))

    # Draw tail first so bubble body merges cleanly over its base
    if tail != "none":
        if tail == "bottom_left":
            pts = [(bx0 + int(bw * 0.22), by1 - 4), (bx0 + int(bw * 0.34), by1 - 4), (bx0 + int(bw * 0.16), by1 + tail_h)]
        elif tail == "bottom_right":
            pts = [(bx0 + int(bw * 0.66), by1 - 4), (bx0 + int(bw * 0.78), by1 - 4), (bx0 + int(bw * 0.84), by1 + tail_h)]
        elif tail == "top_left":
            pts = [(bx0 + int(bw * 0.22), by0 + 4), (bx0 + int(bw * 0.34), by0 + 4), (bx0 + int(bw * 0.16), by0 - tail_h)]
        else:  # top_right
            pts = [(bx0 + int(bw * 0.66), by0 + 4), (bx0 + int(bw * 0.78), by0 + 4), (bx0 + int(bw * 0.84), by0 - tail_h)]
        d.polygon(pts, fill=bg)
        d.line([pts[0], pts[2], pts[1]], fill=border, width=stroke)

    if variant == "jagged":
        jpts = _jagged_polygon()
        d.polygon(jpts, fill=bg, outline=border, width=stroke)
    else:
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=rad, fill=bg, outline=border, width=stroke)
        if tail != "none":
            # Mask seam where tail joins bubble
            if tail == "bottom_left":
                d.line([(bx0 + int(bw * 0.22) + stroke, by1 - 1), (bx0 + int(bw * 0.34) - stroke, by1 - 1)], fill=bg, width=stroke + 3)
            elif tail == "bottom_right":
                d.line([(bx0 + int(bw * 0.66) + stroke, by1 - 1), (bx0 + int(bw * 0.78) - stroke, by1 - 1)], fill=bg, width=stroke + 3)
            elif tail == "top_left":
                d.line([(bx0 + int(bw * 0.22) + stroke, by0 + 1), (bx0 + int(bw * 0.34) - stroke, by0 + 1)], fill=bg, width=stroke + 3)
            else:
                d.line([(bx0 + int(bw * 0.66) + stroke, by0 + 1), (bx0 + int(bw * 0.78) - stroke, by0 + 1)], fill=bg, width=stroke + 3)

    if speaker:
        sp_txt = speaker.upper()
        sp_w = int(math.ceil(sp_font.getlength(sp_txt))) + int(px * 0.8)
        sp_box_h = int(px * 0.82)
        sx0, sy0 = bx0 + int(px * 0.5), by0 - int(sp_box_h * 0.68)
        d.rounded_rectangle([sx0, sy0, sx0 + sp_w, sy0 + sp_box_h], radius=6, fill=sp_color, outline=(10, 12, 18, 255), width=max(2, stroke // 2))
        d.text((sx0 + sp_w / 2, sy0 + sp_box_h / 2), sp_txt, font=sp_font, fill=(10, 12, 18, 255) if not is_dark else (255, 255, 255, 255), anchor="mm")

    ty = by0 + pad_y + line_h / 2
    for line in lines:
        d.text((bx0 + bw / 2, ty), line, font=font, fill=fg, anchor="mm")
        ty += line_h

    arr = np.asarray(canvas, np.uint8)
    bgra = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)
    cx = int(round(item.get("x", 0.5) * w))
    cy = int(round(item.get("y", 0.78) * h))
    return bgra, cx, cy


def _render_narration(w: int, h: int, item: dict) -> tuple[np.ndarray, int, int]:
    text = item["text"]
    px = max(18, int(round(item.get("size", 0.023) * h)))
    font = _font("cjk" if _has_cjk(text) else "narration", px)
    max_w = int(w * item.get("max_w", 0.82))
    pad_x, pad_y = int(px * 0.9), int(px * 0.65)
    lines = _wrap(text, font, max_w - 2 * pad_x)
    line_h = int(px * 1.32)
    tw = max((int(math.ceil(font.getlength(l))) for l in lines), default=px)
    bw = min(max_w, max(int(px * 5), tw + 2 * pad_x))
    bh = len(lines) * line_h + 2 * pad_y

    bg = _hex_rgba(item.get("bg", "#0b0e17"), 228)
    fg = _hex_rgba(item.get("color", "#f4f1e8"), 255)
    accent = _hex_rgba(item.get("accent_color", "#38bdf8"), 255)
    border = _hex_rgba(item.get("border", "#cbd5e1"), 235)

    margin = int(px * 0.8)
    cw, ch = bw + 2 * margin, bh + 2 * margin
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bx0, by0, bx1, by1 = margin, margin, margin + bw, margin + bh

    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([bx0 + 4, by0 + 6, bx1 + 4, by1 + 6], fill=(0, 0, 0, 155))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, px // 6))))

    d = ImageDraw.Draw(canvas)
    d.rectangle([bx0, by0, bx1, by1], fill=bg, outline=border, width=max(2, px // 12))
    d.rectangle([bx0, by0, bx0 + max(6, px // 4), by1], fill=accent)

    ty = by0 + pad_y + line_h / 2
    for line in lines:
        d.text((bx0 + bw / 2 + px * 0.1, ty), line, font=font, fill=fg, anchor="mm")
        ty += line_h

    bgra = cv2.cvtColor(np.asarray(canvas, np.uint8), cv2.COLOR_RGBA2BGRA)
    return bgra, int(round(item.get("x", 0.5) * w)), int(round(item.get("y", 0.16) * h))


def _render_system(w: int, h: int, item: dict) -> tuple[np.ndarray, int, int]:
    text = item["text"]
    px = max(18, int(round(item.get("size", 0.023) * h)))
    font = _font("system", px)
    hdr_font = _font("system", max(14, int(px * 0.65)))
    max_w = int(w * item.get("max_w", 0.84))
    pad_x, pad_y = int(px * 0.9), int(px * 0.65)
    lines = _wrap(text, font, max_w - 2 * pad_x)
    line_h = int(px * 1.32)
    header = item.get("header", "SYSTEM")
    hdr_h = int(px * 1.15)
    tw = max((int(math.ceil(font.getlength(l))) for l in lines), default=px)
    bw = min(max_w, max(int(px * 7), tw + 2 * pad_x))
    bh = hdr_h + len(lines) * line_h + 2 * pad_y

    cyan = _hex_rgba(item.get("accent_color", "#38e8ff"), 255)
    bg = _hex_rgba(item.get("bg", "#051324"), 215)
    fg = _hex_rgba(item.get("color", "#e0faff"), 255)

    margin = int(px * 1.2)
    cw, ch = bw + 2 * margin, bh + 2 * margin
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bx0, by0, bx1, by1 = margin, margin, margin + bw, margin + bh

    # Neon outer glow
    glow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([bx0, by0, bx1, by1], outline=(cyan[0], cyan[1], cyan[2], 190), width=max(5, px // 4))
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(6, px // 3))))

    d = ImageDraw.Draw(canvas)
    d.rectangle([bx0, by0, bx1, by1], fill=bg, outline=cyan, width=max(2, px // 12))
    d.rectangle([bx0 + 6, by0 + 6, bx1 - 6, by1 - 6], outline=(cyan[0], cyan[1], cyan[2], 90), width=1)
    d.rectangle([bx0, by0, bx1, by0 + hdr_h], fill=(cyan[0], cyan[1], cyan[2], 42))
    d.line([(bx0, by0 + hdr_h), (bx1, by0 + hdr_h)], fill=cyan, width=2)

    # Corner L-brackets
    cl = max(12, int(px * 0.55))
    cw_l = max(3, px // 8)
    for (x, y, dx, dy) in ((bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)):
        d.line([(x, y), (x + dx * cl, y)], fill=(255, 255, 255, 240), width=cw_l)
        d.line([(x, y), (x, y + dy * cl)], fill=(255, 255, 255, 240), width=cw_l)

    d.text((bx0 + bw / 2, by0 + hdr_h / 2), f"[ {header.upper()} ]", font=hdr_font, fill=cyan, anchor="mm")
    ty = by0 + hdr_h + pad_y + line_h / 2
    for line in lines:
        d.text((bx0 + bw / 2, ty), line, font=font, fill=fg, anchor="mm")
        ty += line_h

    bgra = cv2.cvtColor(np.asarray(canvas, np.uint8), cv2.COLOR_RGBA2BGRA)
    return bgra, int(round(item.get("x", 0.5) * w)), int(round(item.get("y", 0.24) * h))


def _render_sfx(w: int, h: int, item: dict) -> tuple[np.ndarray, int, int]:
    text = item["text"]
    px = max(32, int(round(item.get("size", 0.068) * h)))
    font = _font("cjk" if _has_cjk(text) else "sfx", px)
    fg = _hex_rgba(item.get("color", "#ffea56"), 255)
    glow_c = _hex_rgba(item.get("accent_color", "#ff3b30"), 220)
    stroke_w = max(5, int(px * 0.11))

    bbox = font.getbbox(text, stroke_width=stroke_w)
    tw, th = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
    pad = int(px * 0.9)
    cw, ch = tw + 2 * pad, th + 2 * pad
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

    glow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((cw / 2, ch / 2), text, font=font, fill=glow_c, anchor="mm", stroke_width=stroke_w + 4, stroke_fill=glow_c)
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(6, px // 8))))

    ImageDraw.Draw(canvas).text((cw / 2, ch / 2), text, font=font, fill=fg, anchor="mm", stroke_width=stroke_w, stroke_fill=(8, 10, 16, 255))
    angle = float(item.get("angle", -10.0))
    if abs(angle) > 0.1:
        canvas = canvas.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    bgra = cv2.cvtColor(np.asarray(canvas, np.uint8), cv2.COLOR_RGBA2BGRA)
    return bgra, int(round(item.get("x", 0.5) * w)), int(round(item.get("y", 0.45) * h))


@functools.lru_cache(maxsize=256)
def _cached_overlay(style: str, w: int, h: int, key: tuple) -> tuple[np.ndarray, int, int]:
    item = dict(key)
    if style == "speech":
        return _render_speech(w, h, item)
    if style == "narration":
        return _render_narration(w, h, item)
    if style == "system":
        return _render_system(w, h, item)
    if style == "sfx":
        return _render_sfx(w, h, item)
    raise ValueError(f"unknown manhwa overlay style: {style!r}")


def draw_overlay(img: np.ndarray, t: float, item: dict, default_fade_out: float = 0.12) -> None:
    """Composite a styled manhwa overlay (speech, narration, system, sfx) onto BGR img in place."""
    since = t - item["at"]
    fade_in = item.get("fade", 0.08)
    fade_out = item.get("fade_out", default_fade_out)
    o_in = since / fade_in if fade_in > 0 else float(since >= 0)
    o_out = (item["to"] - t) / fade_out if fade_out > 0 else float(t <= item["to"])
    o = min(o_in, o_out, 1.0)
    if o <= 0:
        return

    h, w = img.shape[:2]
    style = item.get("style", "speech")
    key = tuple(sorted((k, v) for k, v in item.items() if k not in ("at", "to", "fade", "fade_out") and isinstance(v, (str, int, float, bool))))
    el, cx, cy = _cached_overlay(style, w, h, key)

    # Punchy pop-in scale for SFX and speech bubbles
    if style == "sfx":
        u = min(1.0, max(0.0, since / 0.14))
        s = 1.28 - 0.28 * (1 - (1 - u) ** 3)
    else:
        u = min(1.0, max(0.0, since / 0.12))
        s = 0.94 + 0.06 * (1 - (1 - u) ** 2)

    eh, ew = el.shape[:2]
    rw, rh = max(1, int(round(ew * s))), max(1, int(round(eh * s)))
    scaled = cv2.resize(el, (rw, rh), interpolation=cv2.INTER_LINEAR) if (rw, rh) != (ew, eh) else el

    x0 = cx - rw // 2
    y0 = cy - rh // 2
    # Clamp cleanly inside frame
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(w, x0 + rw), min(h, y0 + rh)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sx0, sy0 = dx0 - x0, dy0 - y0
    patch = scaled[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)].astype(np.float32)
    alpha = (patch[..., 3:] / 255.0) * o
    img[dy0:dy1, dx0:dx1] = np.clip(img[dy0:dy1, dx0:dx1] * (1.0 - alpha) + patch[..., :3] * alpha, 0, 255).astype(np.uint8)
