"""Automatic render checks. These catch technical failures, not artistic quality.

- probe: duration, size, fps, audio
- motion windows: flags slideshow-like static stretches
- cut detection: luma-histogram jumps that betray hidden cuts
- flicker: frame-to-frame brightness oscillation
"""
from __future__ import annotations
import json, subprocess
import numpy as np


def probe(path: str) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = v["r_frame_rate"].split("/")
    return {"width": v["width"], "height": v["height"], "fps": float(num) / float(den),
            "duration": float(d["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def frames(path: str, width: int = 160, fps: float | None = None) -> np.ndarray:
    """Decode grayscale frames at a small size: (n, h, w) float32 in 0..1."""
    info = probe(path)
    h = int(round(info["height"] * width / info["width"] / 2) * 2)
    vf = f"scale={width}:{h},format=gray" + (f",fps={fps}" if fps else "")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width).astype(np.float32) / 255.0


def motion_windows(fr: np.ndarray, fps: float, window: float = 1.5) -> list[float]:
    """Mean absolute change between each window's first frame and later frames."""
    n = max(1, int(round(window * fps)))
    out = []
    for i in range(0, len(fr), n):
        seg = fr[i:i + n]
        out.append(float(np.abs(seg - seg[0]).mean()) if len(seg) > 1 else 0.0)
    return out


def cut_times(fr: np.ndarray, fps: float, z: float = 6.0, min_jump: float = 0.25) -> list[float]:
    """Return times where the luma histogram changes abruptly relative to the clip's norm."""
    hist = np.stack([np.histogram(f, bins=32, range=(0, 1))[0] for f in fr]).astype(np.float32)
    hist /= hist.sum(1, keepdims=True)
    d = 0.5 * np.abs(np.diff(hist, axis=0)).sum(1)
    if len(d) < 3:
        return []
    med = float(np.median(d))
    mad = float(np.median(np.abs(d - med))) + 1e-4
    return [round((i + 1) / fps, 3) for i, v in enumerate(d) if v > max(min_jump, med + z * mad)]


def flicker(fr: np.ndarray) -> float:
    """Std of second difference of mean brightness; high values mean pumping or strobing."""
    m = fr.reshape(len(fr), -1).mean(1)
    return float(np.std(np.diff(m, 2))) if len(m) > 3 else 0.0


def check(path: str, min_height: int = 1080, min_fps: float = 24.0, duration: float | None = None,
          static_threshold: float = 0.004) -> dict:
    info = probe(path)
    fr = frames(path)
    mw = motion_windows(fr, info["fps"])
    cuts = cut_times(fr, info["fps"])
    fl = flicker(fr)
    fails = []
    if min(info["width"], info["height"]) < min_height:
        fails.append(f"resolution {info['width']}x{info['height']} below {min_height}p")
    if info["fps"] + 1e-3 < min_fps:
        fails.append(f"fps {info['fps']:.2f} below {min_fps}")
    if duration is not None and abs(info["duration"] - duration) > 0.1:
        fails.append(f"duration {info['duration']:.2f}s != {duration}s")
    static = [round(i * 1.5, 2) for i, v in enumerate(mw[:-1]) if v < static_threshold]
    if static:
        fails.append(f"near-static windows at {static}s")
    if cuts:
        fails.append(f"possible cuts at {cuts}s")
    if fl > 0.01:
        fails.append(f"flicker {fl:.4f}")
    if not info["audio"]:
        fails.append("no audio stream")
    return {"info": info, "motion": [round(x, 4) for x in mw], "cuts": cuts, "flicker": round(fl, 5), "fails": fails}
