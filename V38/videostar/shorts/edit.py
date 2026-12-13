"""Finish five-second portrait takes, including imports with burned-in titles."""

import os, subprocess, tempfile
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .. import mix, audio, qc

W, H = 1080, 1920


def soundtrack(path, out, design):
    n = 5 * audio.SR
    if qc.probe(str(path))["audio"]:
        data = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(path),
                "-vn",
                "-t",
                "5",
                "-ar",
                str(audio.SR),
                "-ac",
                "2",
                "-f",
                "f32le",
                "-",
            ]
        )
        x = np.frombuffer(data, np.float32).reshape(-1, 2).astype(float)
        x = np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0)))
    else:
        x = np.zeros((n, 2))
    # Retain the supplied stereo mix. Tame peaks before adding the three-note signature.
    level = max(0.01, np.mean(x * x) ** 0.5)
    x = np.tanh(0.30 * x / level) * 0.48
    notes, start = audio.motif(design["notes"], 3.41, step=0.155)
    audio.place(x, notes, start, gain=0.66)
    if level == 0.01:
        x += audio.pad(5, [(0, design["notes"])]) * 0.32
    x[-6000:] *= np.linspace(1, 0, 6000)[:, None]
    with tempfile.TemporaryDirectory() as tmp:
        pre = Path(tmp) / "pre.wav"
        audio.write_wav(str(pre), x)
        mix.master(str(pre), str(out), -14, -1.7)


def font(size, mono=False):
    name = "DejaVuSansMono.ttf" if mono else "DejaVuSans-Bold.ttf"
    return ImageFont.truetype(
        str(Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/dejavu")) / name),
        size,
    )


def overlay(spec, index, legacy):
    d = spec["design"]
    accent = "#" + d["accent"]
    im = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(im)

    def label(y, text, size, color="white", mono=False):
        while font(size, mono).getlength(text) > 920:
            size -= 1
        draw.text((W / 2, y), text, fill=color, font=font(size, mono), anchor="mm")

    if not legacy:
        label(158, "G I T H U B    /    " + d["name"].upper(), 34, accent, True)
        label(249, spec["captions"][index][2], 70)
        label(333, spec["captions"][index][3], 68, accent)
        label(1586, d["tagline"], 51, "white")
        label(1668, "github.com/StepenkoAnatoli/" + d["name"], 34, accent, True)
    else:
        label(1364, d["name"], 88)
        label(1462, d["status"][index], 46, accent, True)
        label(1577, "github.com/StepenkoAnatoli/" + d["name"], 34, "white", True)
    for j in range(3):
        draw.rounded_rectangle(
            (107 + 290 * j, 1730, 373 + 290 * j, 1738),
            4,
            fill=accent if j <= index else "#484950",
        )
    return np.array(im)


def caption_index(spec, t, report, legacy):
    idx = next(i for i, (a, b, *_) in enumerate(spec["captions"]) if a <= t < b)
    if legacy and "signal" in spec["checks"]:
        intervals = report["metrics"].get("signal_intervals", [])
        if intervals and t >= intervals[0][0]:
            return 2
        return min(1, idx)
    return idx


def compose(img, t, spec, report, imported, layers):
    d = spec["design"]
    legacy = imported and d.get("keep_upper", False)
    idx = caption_index(spec, t, report, legacy)
    dup = next((x for x in report["issues"] if x["code"] == "extra_prop"), None)
    close = dup and "closing_crop" in d and t >= dup["intervals"][0][0] - 0.085
    # Punch into the reaction once the duplicate is about to enter the frame.
    top, bottom = (
        d["closing_crop"] if close else (d["crop"] if imported else [0.0, 1.0])
    )
    if legacy:
        top = 0
    frame = img[int(top * len(img)) : int(bottom * len(img))]
    dest = 1010
    high = round(frame.shape[0] * W / frame.shape[1])
    if close:
        high = max(1030, high)
        w = round(frame.shape[1] * high / frame.shape[0])
        frame = cv.resize(frame, (w, high))[:, (w - W) // 2 : (w - W) // 2 + W]
    else:
        frame = cv.resize(frame, (W, high))
    start = 0 if legacy else max(0, dest - high // 2)
    end = min(start + high, H)
    bg = np.array(list(bytes.fromhex(d["background"]))[::-1], dtype=np.uint8)
    canvas = np.full((H, W, 3), bg, np.uint8)
    y = np.arange(start, end)
    mask = np.clip((end - y) / 155, 0, 1)
    if not legacy:
        mask *= np.clip((y - start) / 105, 0, 1)
    if not imported:
        mask *= np.clip((y - 280) / 210, 0, 1) * np.clip((1540 - y) / 220, 0, 1)
    if legacy:
        mask *= np.clip((1390 - y) / 290, 0, 1)
    mask = mask[:, None, None].astype("float32")
    canvas[start:end] = frame[: end - start] * mask + bg * (1 - mask)
    layer = layers[idx]
    for lo, hi in [(90, 410), (1280, 1760)]:
        alpha = layer[lo:hi, :, 3:].astype("float32") / 255
        canvas[lo:hi] = canvas[lo:hi] * (1 - alpha) + layer[lo:hi, :, 2::-1] * alpha
    return canvas


def finish(path, target, spec, report, imported=True):
    if Path(target).resolve() == Path(path).resolve():
        raise ValueError("Keep the source")
    if report["metrics"]["frames"] < 1 + int(119 / 24 * report["info"]["fps"]):
        raise ValueError("Need a five-second take")
    d = spec["design"]
    layers = [
        overlay(spec, i, imported and d.get("keep_upper", False)) for i in range(3)
    ]
    cap = cv.VideoCapture(str(path))
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "mix.wav"
        soundtrack(path, wav, d)
        args = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1080x1920",
            "-r",
            "24",
            "-i",
            "-",
            "-i",
            str(wav),
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:v",
            "libx264",
            "-threads",
            "5",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            "-c:a",
            "aac",
            "-b:a",
            "224k",
            "-movflags",
            "+faststart",
            str(target),
        ]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
            try:
                current = -1
                for i in range(120):
                    while current < int(i / 24 * report["info"]["fps"]):
                        ok, img = cap.read()
                        if not ok:
                            raise ValueError("Truncated take")
                        current += 1
                    proc.stdin.write(
                        compose(img, i / 24, spec, report, imported, layers).tobytes()
                    )
            finally:
                cap.release()
                proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Encode failed")
