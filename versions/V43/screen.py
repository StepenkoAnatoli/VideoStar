"""Bring a screen recording into a VideoStar vertical cut.

    python screen.py fit IN OUT.mp4 [--size 1080x1920] [--focus X,Y,W,H] [--start S] [--end S]
                     [--fps 30] [--pad 40]

Screen recorders such as Cap (whose app is AGPL-3.0, so VideoStar only reads the files it
exports and does not include any of its code) save landscape MP4 or WebM, often with a variable
frame rate. `fit` turns one into a clip VideoStar can cut with:

- the picture, or the --focus rectangle of it, scaled to fit the frame width with --pad pixels
  each side, centred;
- the rest of the frame filled with a blurred, darkened copy of the whole recording, so there are
  no black bars;
- a constant frame rate (--fps), H.264 in yuv420p, AAC 48 kHz audio if the recording has sound,
  and fast start for the web.

Uses FFmpeg only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys


def probe(path: str) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate,avg_frame_rate:format=duration",
                          "-of", "json", path], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe could not read {path}: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if v is None:
        raise ValueError(f"{path} has no video stream")

    def rate(s):
        n, d = (s or "0/1").split("/")
        return float(n) / float(d) if float(d) else 0.0
    return {"width": v["width"], "height": v["height"], "fps": rate(v.get("r_frame_rate")),
            "avg_fps": rate(v.get("avg_frame_rate")),
            "duration": float(data.get("format", {}).get("duration", 0) or 0),
            "audio": any(s.get("codec_type") == "audio" for s in data["streams"])}


def parse_size(s: str) -> tuple[int, int]:
    w, h = (int(x) for x in s.lower().split("x"))
    if w <= 0 or h <= 0 or w % 2 or h % 2:
        raise ValueError("size must be two positive even numbers, like 1080x1920")
    return w, h


def parse_focus(s: str | None, src_w: int, src_h: int) -> tuple[int, int, int, int] | None:
    if not s:
        return None
    x, y, w, h = (int(v) for v in s.split(","))
    if w < 16 or h < 16 or x < 0 or y < 0 or x + w > src_w or y + h > src_h:
        raise ValueError(f"focus {s} is not inside the {src_w}x{src_h} recording")
    return x, y, w, h


def build_filter(size: tuple[int, int], focus, fps: int, pad: int) -> str:
    W, H = size
    if pad * 2 >= W:
        raise ValueError("pad leaves no room for the picture")
    crop = f"crop={focus[2]}:{focus[3]}:{focus[0]}:{focus[1]}," if focus else ""
    return (f"[0:v]split=2[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"gblur=sigma=40,eq=brightness=-0.18:saturation=0.8[bg];"
            f"[b]{crop}scale={W - 2 * pad}:{H - 2 * pad}:force_original_aspect_ratio=decrease:"
            f"force_divisible_by=2[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},format=yuv420p,setsar=1[v]")


def fit(src: str, out: str, *, size=(1080, 1920), focus: str | None = None, start: float | None = None,
        end: float | None = None, fps: int = 30, pad: int = 40) -> dict:
    info = probe(src)
    rect = parse_focus(focus, info["width"], info["height"])
    if start is not None and end is not None and end <= start:
        raise ValueError("end must be after start")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"]
    cmd += ["-i", src, "-filter_complex", build_filter(size, rect, fps, pad), "-map", "[v]"]
    if info["audio"]:
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(fps),
            "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return probe(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("input")
    f.add_argument("output")
    f.add_argument("--size", default="1080x1920")
    f.add_argument("--focus", help="X,Y,W,H of the part of the screen to show, in source pixels")
    f.add_argument("--start", type=float)
    f.add_argument("--end", type=float)
    f.add_argument("--fps", type=int, default=30)
    f.add_argument("--pad", type=int, default=40)
    a = p.parse_args(argv)
    try:
        info = fit(a.input, a.output, size=parse_size(a.size), focus=a.focus, start=a.start, end=a.end,
                   fps=a.fps, pad=a.pad)
    except (RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"{a.output}: {info['width']}x{info['height']} at {info['fps']:g} fps, {info['duration']:.2f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
