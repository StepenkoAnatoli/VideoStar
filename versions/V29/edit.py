"""Composite full-bleed Cycles footage. Never estimate motion across a cut."""

import sys, json, math, os, subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
import cv2 as cv
from PIL import Image, ImageDraw, ImageFont
from score import mix

cv.setNumThreads(2)
fonts = Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
W, H = 1080, 1920


def ease(u):
    return 1 - (1 - min(1, max(0, u))) ** 4


def motions(a, b):
    dis = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    dis.setFinestScale(1)
    x, y = [cv.cvtColor(q, cv.COLOR_BGR2GRAY) for q in (a, b)]
    return dis.calc(x, y, None), dis.calc(y, x, None)


def frames(folder, j, count, number=96, native=None):
    first = j * count
    last = -1
    for n in range(number):
        if native:
            override = native / f"{number * j + n:04d}.png"
            if override.exists():
                img = cv.imread(str(override))
                if img is None:
                    raise IOError(override)
                yield img
                continue
        k = n * (count - 1) / (number - 1)
        idx = min(count - 2, int(k))
        if idx != last:
            a, b = [
                cv.imread(str(folder / "clean" / f"{first + idx + r:04d}.png"))
                for r in (0, 1)
            ]
            if a is None or b is None:
                raise FileNotFoundError((folder, first + idx))
            if last == -1:
                grid = np.stack(
                    np.meshgrid(np.arange(a.shape[1]), np.arange(a.shape[0])), axis=-1
                ).astype("float32")
            if count != number:
                ab, ba = motions(a, b)
            last = idx
        t = k - idx
        if t <= 0.001:
            yield a.copy()
        elif t >= 0.999:
            yield b.copy()
        else:
            f = cv.remap(
                a, grid - ab * t, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
            )
            g = cv.remap(
                b,
                grid - ba * (1 - t),
                None,
                cv.INTER_LINEAR,
                borderMode=cv.BORDER_REPLICATE,
            )
            yield cv.addWeighted(f, 1 - t, g, t, 0)


@lru_cache(None)
def shade(w, h, top):
    y, x = np.ogrid[0:h, 0:w]
    v = y / h if not top else 1 - y / h
    edge = 0.16 * ((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2)
    f = 1 - edge - 0.78 * np.clip((v - 0.615) / 0.22, 0, 1)
    return np.repeat(np.uint8(np.clip(f, 0, 1) * 255)[:, :, None], 3, axis=2)


@lru_cache(None)
def title(main, minor, accent, family):
    im = Image.new("RGBA", (975, 283))
    d = ImageDraw.Draw(im)
    face = {
        "field": "space-grotesk/SpaceGrotesk_700Bold.ttf",
        "cost": "barlow-condensed/BarlowCondensed_700Bold.ttf",
        "paper": "inter/Inter_700Bold.ttf",
    }.get(family, "inter/Inter_700Bold.ttf")
    size = 134 if family == "cost" else 110
    f = ImageFont.truetype(str(fonts / face), size)
    if f.getlength(main) > 890:
        f = ImageFont.truetype(str(fonts / face), int(size * 890 / f.getlength(main)))
    sm = ImageFont.truetype(str(fonts / "dm-mono/DMMono_400Regular.ttf"), 32)
    d.rounded_rectangle((4, 32, 68, 42), radius=5, fill=accent)
    d.text(
        (98, 36),
        minor,
        "#fff7e4",
        font=sm,
        anchor="lm",
        stroke_width=1,
        stroke_fill="#161414",
    )
    d.text(
        (0, 142),
        main,
        "#fff9ec",
        font=f,
        anchor="lm",
        stroke_width=1,
        stroke_fill="#252321",
    )
    return im


rng = np.random.default_rng(12)
rain = rng.random((85, 4))


def finish(img, plan, j, n):
    family = plan["theme"]
    time = (j * 96 + n) / 24
    if family == "field" and j < 5 and plan.get("weather", True):
        layer = img.copy()
        h, w = img.shape[:2]
        for x, y, z, s in rain:
            px = int((x - time * 0.15) % 1 * w)
            py = int((y + time * (1.41 + s)) % 1 * h)
            dy = round(h * (0.008 + z * 0.038))
            cv.line(
                layer, (px, py), (px - dy // 5, py + dy), (250, 234, 211), 1, cv.LINE_AA
            )
        density = 0.31 * max(0, 1 - time / 17)
        img = cv.addWeighted(img, 1 - density, layer, density, 0)
    top = family == "field" and j in (1, 5)
    img = cv.multiply(img, shade(img.shape[1], img.shape[0], top), scale=1 / 255)
    img = cv.resize(img, (W, H), interpolation=cv.INTER_CUBIC)
    im = Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB))
    rise = ease((n + (4 if j == 0 else 1)) / 17)
    x = 74
    y = (224 if top else 1368) + round(54 * (1 - rise))
    block = title(plan["titles"][j], plan["kickers"][j], plan["color"], family)
    width = round(975 * ease((n + (8 if j == 0 else 1)) / 19))
    crop = block.crop((0, 0, width, block.height))
    im.paste(crop, (x, y), crop)
    return im


def export(name, folder, target, proof=False):
    plan = json.loads(Path("scripts.json").read_text())[name]
    count = json.loads(Path(name + ".json").read_text())["samples"]
    mix(name)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-framerate",
        "24",
        "-i",
        "-",
        "-i",
        f"work/{name}/mix.wav",
        "-filter_threads",
        "2",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        f"{target}-temp.mp4",
    ]
    Path(target + "-V29.srt").write_bytes(Path(name + "-V29.srt").read_bytes())
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for j in range(6):
            for n, img in enumerate(
                frames(Path(folder), j, count, native=Path("native") / name / "clean")
            ):
                proc.stdin.write(finish(img, plan, j, n).tobytes())
                if proof and j == 1 and n == 23:
                    break
            if proof and j == 1:
                break
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(name)
    Path(target + "-temp.mp4").replace(target + "-V29.mp4")


if __name__ == "__main__":
    export(*sys.argv[1:4], proof="--proof" in sys.argv)
