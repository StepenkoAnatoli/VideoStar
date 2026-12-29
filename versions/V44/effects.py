"""Particle effects (sparks, fire, magic ring, confetti) driven by keyframes.

    python effects.py render SCENE.json OUT.mov [--size 1080x1920] [--fps 30]
    python effects.py apply VIDEO SCENE.json OUT.mp4 [--at SECONDS]
    python effects.py presets

Two ideas, written here from scratch:
- Effekseer (github.com/effekseer/Effekseer, MIT) builds effects from emitters: each one spawns
  particles with a life, speed, spread, gravity, size and colour ramp. The presets below follow
  that model. No Effekseer code or effect file is used.
- Theatre.js (github.com/theatre-js/theatre; @theatre/core is Apache-2.0, its editor
  @theatre/studio is AGPL-3.0) animates any value with keyframes and easing curves. A scene here
  is a small JSON sequence in the same spirit: any emitter setting can be a number or a list of
  keyframes [time, value, easing]. No Theatre.js code is used.

A scene looks like this (times in seconds, positions as fractions of the frame):

    {"duration": 2.0, "seed": 7, "emitters": [
      {"preset": "sparks", "x": [[0, 0.2], [1.5, 0.8, "easeInOutCubic"]], "y": 0.6,
       "rate": [[0, 400], [1.2, 0, "linear"]]}]}

`render` writes an overlay with transparency (QuickTime Animation, .mov) that any editor can put
over a shot; `apply` puts it straight over a video with FFmpeg. The same seed always gives the
same frames.

Uses NumPy and FFmpeg.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from dataclasses import dataclass

import numpy as np

# ---------------------------------------------------------------- easing and keyframes
def _back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


EASINGS = {
    "linear": lambda t: t,
    "hold": lambda t: 0.0,
    "easeInQuad": lambda t: t * t,
    "easeOutQuad": lambda t: 1 - (1 - t) ** 2,
    "easeInOutQuad": lambda t: 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2,
    "easeInCubic": lambda t: t ** 3,
    "easeOutCubic": lambda t: 1 - (1 - t) ** 3,
    "easeInOutCubic": lambda t: 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2,
    "easeOutBack": _back,
    "easeInOutSine": lambda t: -(math.cos(math.pi * t) - 1) / 2,
}


class Track:
    """A value over time: a constant, or keyframes [[t, v], [t, v, easing], ...].

    The easing on a keyframe shapes the curve that arrives at it. Before the first key the value
    holds the first key's value; after the last it holds the last.
    """

    def __init__(self, spec):
        if isinstance(spec, (int, float)):
            self.keys = [(0.0, float(spec), "linear")]
            return
        if not isinstance(spec, list) or not spec:
            raise ValueError(f"track must be a number or a list of keyframes, got {spec!r}")
        keys = []
        for k in spec:
            if not isinstance(k, list) or len(k) not in (2, 3):
                raise ValueError(f"keyframe must be [time, value] or [time, value, easing]: {k!r}")
            ease = k[2] if len(k) == 3 else "linear"
            if ease not in EASINGS:
                raise ValueError(f"unknown easing {ease!r}; use one of {sorted(EASINGS)}")
            keys.append((float(k[0]), float(k[1]), ease))
        times = [k[0] for k in keys]
        if times != sorted(times) or len(set(times)) != len(times):
            raise ValueError("keyframe times must increase")
        self.keys = keys

    def __call__(self, t: float) -> float:
        k = self.keys
        if t <= k[0][0]:
            return k[0][1]
        if t >= k[-1][0]:
            return k[-1][1]
        # Half-open spans [t0, t1): at a keyframe's own time the value is that keyframe's value,
        # also when the curve arriving at it is a hold.
        for (t0, v0, _), (t1, v1, ease) in zip(k, k[1:]):
            if t0 <= t < t1:
                u = EASINGS[ease]((t - t0) / (t1 - t0))
                return v0 + (v1 - v0) * u
        return k[-1][1]  # not reached


# ---------------------------------------------------------------- presets
# Colours are RGB 0-255 ramps over a particle's life (start, middle, end).
PRESETS = {
    "sparks": dict(rate=300, life=0.7, speed=0.9, spread=70, direction=-90, gravity=1.6,
                   size=5, drag=0.6, colors=[(255, 250, 220), (255, 190, 60), (200, 60, 10)],
                   additive=True),
    "fire": dict(rate=500, life=0.9, speed=0.25, spread=25, direction=-90, gravity=-0.25,
                 size=18, drag=0.2, colors=[(255, 240, 180), (255, 120, 20), (90, 20, 10)],
                 additive=True, jitter=0.05),
    "magic": dict(rate=0, burst=260, life=1.1, speed=0.55, spread=360, direction=0, gravity=0.0,
                  size=7, drag=1.4, colors=[(230, 220, 255), (150, 90, 255), (40, 20, 120)],
                  additive=True),
    "confetti": dict(rate=0, burst=180, life=2.2, speed=0.9, spread=60, direction=-90,
                     gravity=0.9, size=9, drag=0.9, square=True, additive=False,
                     palette=[(255, 77, 77), (255, 200, 40), (60, 200, 120), (60, 140, 255),
                              (200, 90, 255)]),
}
ANIMATABLE = {"x", "y", "rate", "speed", "spread", "direction", "size", "gravity", "opacity"}


@dataclass
class Emitter:
    preset: str
    tracks: dict
    fixed: dict
    start: float = 0.0

    @classmethod
    def from_spec(cls, spec: dict) -> "Emitter":
        name = spec.get("preset")
        if name not in PRESETS:
            raise ValueError(f"unknown preset {name!r}; use one of {sorted(PRESETS)}")
        fixed = dict(PRESETS[name])
        tracks = {"x": Track(0.5), "y": Track(0.5), "opacity": Track(1.0)}
        for key, val in spec.items():
            if key in ("preset", "start"):
                continue
            if key in ANIMATABLE:
                tracks[key] = Track(val)
            elif key in fixed and key not in ("colors", "palette"):
                fixed[key] = val
            else:
                raise ValueError(f"{name}: unknown setting {key!r}")
        for key in ANIMATABLE - set(tracks):
            if key in fixed:
                tracks[key] = Track(float(fixed[key]))
        return cls(name, tracks, fixed, float(spec.get("start", 0.0)))


def _ramp(colors, u: np.ndarray) -> np.ndarray:
    c = np.asarray(colors, dtype=np.float64)
    pos = np.clip(u, 0, 1) * (len(c) - 1)
    i = np.minimum(pos.astype(int), len(c) - 2)
    f = (pos - i)[:, None]
    return c[i] * (1 - f) + c[i + 1] * f


class Simulation:
    """Steps every emitter frame by frame and paints RGBA frames."""

    def __init__(self, scene: dict, size=(1080, 1920), fps: int = 30):
        self.w, self.h = size
        self.fps = fps
        self.duration = float(scene.get("duration", 2.0))
        if not 0 < self.duration <= 60:
            raise ValueError("duration must be between 0 and 60 seconds")
        self.rng = np.random.default_rng(int(scene.get("seed", 0)))
        specs = scene.get("emitters") or []
        if not specs:
            raise ValueError("scene has no emitters")
        self.emitters = [Emitter.from_spec(s) for s in specs]
        self.parts = [self._empty() for _ in self.emitters]
        self.carry = [0.0 for _ in self.emitters]
        self.burst_done = [False for _ in self.emitters]
        self.scale = min(self.w, self.h)  # speeds are fractions of the short side per second
        yy, xx = np.mgrid[-24:25, -24:25]
        self._grid = (xx, yy)

    @staticmethod
    def _empty() -> dict:
        z = np.zeros(0)
        return {"x": z, "y": z, "vx": z, "vy": z, "age": z, "life": z, "size": z, "col": np.zeros((0, 3))}

    def frames(self) -> int:
        return int(round(self.duration * self.fps))

    def _spawn(self, k: int, em: Emitter, t: float, count: int):
        if count <= 0:
            return
        f, tr, rng = em.fixed, em.tracks, self.rng
        ang = np.radians(tr["direction"](t) + rng.uniform(-0.5, 0.5, count) * tr["spread"](t))
        spd = tr["speed"](t) * self.scale * rng.uniform(0.5, 1.0, count)
        x0 = tr["x"](t) * self.w + rng.normal(0, f.get("jitter", 0.01) * self.scale, count)
        y0 = tr["y"](t) * self.h + rng.normal(0, f.get("jitter", 0.01) * self.scale * 0.3, count)
        if "palette" in f:
            col = np.asarray(f["palette"], float)[rng.integers(0, len(f["palette"]), count)]
        else:
            col = np.full((count, 3), -1.0)  # -1 means use the colour ramp
        new = {"x": x0, "y": y0, "vx": np.cos(ang) * spd, "vy": np.sin(ang) * spd,
               "age": np.zeros(count), "life": f["life"] * rng.uniform(0.6, 1.0, count),
               "size": tr["size"](t) * rng.uniform(0.6, 1.2, count), "col": col}
        p = self.parts[k]
        self.parts[k] = {key: np.concatenate([p[key], new[key]]) for key in p}

    def step(self, t: float):
        dt = 1.0 / self.fps
        for k, em in enumerate(self.emitters):
            local = t - em.start
            if local >= 0:
                if em.fixed.get("burst") and not self.burst_done[k]:
                    self._spawn(k, em, local, int(em.fixed["burst"]))
                    self.burst_done[k] = True
                self.carry[k] += max(0.0, em.tracks["rate"](local)) * dt
                n = int(self.carry[k])
                self.carry[k] -= n
                self._spawn(k, em, local, n)
            p = self.parts[k]
            if not len(p["x"]):
                continue
            g = em.tracks["gravity"](max(local, 0)) * self.scale
            drag = math.exp(-em.fixed.get("drag", 0.0) * dt)
            p["vx"] = p["vx"] * drag
            p["vy"] = p["vy"] * drag + g * dt
            p["x"] = p["x"] + p["vx"] * dt
            p["y"] = p["y"] + p["vy"] * dt
            p["age"] = p["age"] + dt
            keep = p["age"] < p["life"]
            self.parts[k] = {key: v[keep] for key, v in p.items()}

    def paint(self, t: float) -> np.ndarray:
        """One RGBA frame (uint8, straight alpha)."""
        rgb = np.zeros((self.h, self.w, 3))
        alpha = np.zeros((self.h, self.w))
        xx, yy = self._grid
        for em, p in zip(self.emitters, self.parts):
            if not len(p["x"]):
                continue
            u = p["age"] / p["life"]
            col = np.where(p["col"] >= 0, p["col"], _ramp(em.fixed.get("colors", [(255, 255, 255)] * 2), u))
            fade = (1 - u) ** 1.5 * max(0.0, min(1.0, em.tracks["opacity"](max(t - em.start, 0))))
            radius = np.maximum(p["size"] * (1 - 0.5 * u), 1.0)
            for x, y, r, c, a in zip(p["x"], p["y"], radius, col, fade):
                ix, iy = int(round(x)), int(round(y))
                if ix < -25 or iy < -25 or ix > self.w + 25 or iy > self.h + 25:
                    continue
                ri = min(int(math.ceil(r * 1.5)), 24)
                x0, x1 = max(ix - ri, 0), min(ix + ri + 1, self.w)
                y0, y1 = max(iy - ri, 0), min(iy + ri + 1, self.h)
                if x0 >= x1 or y0 >= y1:
                    continue
                gx = xx[24 + y0 - iy:24 + y1 - iy, 24 + x0 - ix:24 + x1 - ix]
                gy = yy[24 + y0 - iy:24 + y1 - iy, 24 + x0 - ix:24 + x1 - ix]
                if em.fixed.get("square"):
                    m = ((np.abs(gx) <= r) & (np.abs(gy) <= r * 0.6)).astype(float) * a
                else:
                    m = np.exp(-(gx ** 2 + gy ** 2) / (2 * (r * 0.6) ** 2)) * a
                if em.fixed.get("additive"):
                    rgb[y0:y1, x0:x1] += m[..., None] * c
                    alpha[y0:y1, x0:x1] += m
                else:  # paint over
                    rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - m[..., None]) + m[..., None] * c
                    alpha[y0:y1, x0:x1] = alpha[y0:y1, x0:x1] * (1 - m) + m
        a = np.clip(alpha, 0, 1)
        # Straight alpha: colour divided by coverage, so bright additive cores stay bright.
        col = np.where(alpha[..., None] > 1e-6, rgb / np.maximum(alpha[..., None], 1e-6), 0)
        out = np.empty((self.h, self.w, 4), np.uint8)
        out[..., :3] = np.rint(np.clip(col, 0, 255)).astype(np.uint8)
        out[..., 3] = np.rint(a * 255).astype(np.uint8)
        return out

    def run(self):
        for i in range(self.frames()):
            t = i / self.fps
            self.step(t)
            yield self.paint(t)


# ---------------------------------------------------------------- output
def load_scene(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def render(scene: dict, out: str, size=(1080, 1920), fps: int = 30) -> int:
    """Write the overlay as QuickTime Animation with alpha. Returns the frame count."""
    sim = Simulation(scene, size, fps)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
           "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
           "-c:v", "qtrle", "-pix_fmt", "argb", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    n = 0
    try:
        for frame in sim.run():
            proc.stdin.write(frame.tobytes())
            n += 1
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode(errors="replace")
        proc.stderr.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {err.strip()[-400:]}")
    return n


VCODECS = {  # same choices as clips.py; libx264 is GPL, mpeg4 LGPL, libopenh264 BSD
    "libx264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"],
    "libopenh264": ["-c:v", "libopenh264", "-b:v", "8M"],
    "mpeg4": ["-c:v", "mpeg4", "-q:v", "3"],
}


def display_size(video: str) -> tuple[int, int, int]:
    """Width, height and whole frame rate of a video as it plays. FFmpeg turns a video by its
    rotation metadata before filters see it, so a phone clip stored as 1920x1080 with a 90°
    rotation is 1080x1920 here, the size its overlay must have."""
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                         "stream=width,height,r_frame_rate:stream_side_data=rotation"
                         ":stream_tags=rotate", "-of", "json", video],
                        capture_output=True, text=True)
    if pr.returncode != 0:
        raise RuntimeError(pr.stderr.strip())
    s = json.loads(pr.stdout)["streams"][0]
    rot = next((sd.get("rotation") for sd in s.get("side_data_list", []) if "rotation" in sd),
               s.get("tags", {}).get("rotate", 0))
    try:
        rot = int(round(float(rot)))
    except (TypeError, ValueError):
        rot = 0
    w, h = int(s["width"]), int(s["height"])
    if rot % 180 == 90 or rot % 180 == -90:
        w, h = h, w
    n, d = s["r_frame_rate"].split("/")
    return w, h, max(1, round(float(n) / float(d)))


def apply(video: str, scene: dict, out: str, at: float = 0.0, overlay_path: str | None = None,
          vcodec: str = "libx264") -> str:
    """Render the scene at the video's size and frame rate and lay it over the video from `at`.

    The overlay goes to `overlay_path` when given (and is kept); otherwise to a temporary folder
    that is removed afterwards, also when FFmpeg fails."""
    if vcodec not in VCODECS:
        raise ValueError(f"vcodec must be one of {sorted(VCODECS)}")
    import os
    import tempfile
    w, h, fps = display_size(video)
    fc = (f"[1:v]setpts=PTS+{at:.3f}/TB[fx];"
          f"[0:v][fx]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v]")
    with tempfile.TemporaryDirectory(prefix="v44fx-") as work:
        tmp = overlay_path or os.path.join(work, "overlay.mov")
        render(scene, tmp, (w, h), fps)
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", tmp,
                            "-filter_complex", fc, "-map", "[v]", "-map", "0:a?"] + VCODECS[vcodec]
                           + ["-c:a", "copy", "-movflags", "+faststart", out],
                           capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {r.stderr.strip()[-400:]}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("scene")
    r.add_argument("out")
    r.add_argument("--size", default="1080x1920")
    r.add_argument("--fps", type=int, default=30)
    a2 = sub.add_parser("apply")
    a2.add_argument("video")
    a2.add_argument("scene")
    a2.add_argument("out")
    a2.add_argument("--at", type=float, default=0.0)
    a2.add_argument("--vcodec", default="libx264", choices=sorted(VCODECS))
    sub.add_parser("presets")
    a = ap.parse_args(argv)
    if a.cmd == "presets":
        for name, p in PRESETS.items():
            print(f"{name}: " + ", ".join(f"{k}={v}" for k, v in p.items() if k not in ("colors", "palette")))
        print("easings:", ", ".join(EASINGS))
        return 0
    if a.cmd == "render":
        w, h = (int(x) for x in a.size.lower().split("x"))
        n = render(load_scene(a.scene), a.out, (w, h), a.fps)
        print(f"{n} frames -> {a.out}")
        return 0
    apply(a.video, load_scene(a.scene), a.out, a.at, vcodec=a.vcodec)
    print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
