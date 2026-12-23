"""Procedural foley & SFX layer for VideoStar V45 soundtracks (pure NumPy, zero external deps)."""
from __future__ import annotations
import os
import numpy as np
from . import ROOT, sound
from .files import seconds

KINDS = {"rain", "sword_draw", "clang", "impact", "system_chime", "whoosh", "shatter", "power_surge", "file"}
SR = sound.SR


def _bandpass(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    spec = np.fft.rfft(x)
    mask = ((f >= lo) & (f <= hi)).astype(np.float32)
    return np.fft.irfft(spec * mask, n=len(x))


def _rain(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    env = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (dur - t) / 0.8)
    l = _bandpass(rng.normal(0, 1, n).astype(np.float32), 700, 5200) * 0.25
    r = _bandpass(rng.normal(0, 1, n).astype(np.float32), 750, 5400) * 0.25
    wind = _bandpass(rng.normal(0, 1, n).astype(np.float32), 90, 320) * (0.28 + 0.1 * np.sin(2 * np.pi * 0.22 * t))
    return np.column_stack([(l + wind) * env, (r + wind) * env]) * 0.35


def _sword_draw(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    scrape = _bandpass(rng.normal(0, 1, n).astype(np.float32), 2600, 7800) * np.exp(-t * 6.5) * np.minimum(1.0, t / 0.04)
    ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * g
               for f, d, g in ((1480, 3.2, 0.35), (2965, 4.1, 0.28), (4430, 5.5, 0.18), (6120, 7.0, 0.12)))
    mono = (scrape * 0.6 + ring * 0.7) * np.minimum(1.0, t / 0.008)
    return np.column_stack([mono, mono]) * 0.75


def _clang(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    hit = _bandpass(rng.normal(0, 1, n).astype(np.float32), 1200, 9500) * np.exp(-t * 28.0)
    steel = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * g
                for f, d, g in ((920, 4.5, 0.35), (1735, 3.8, 0.4), (2610, 4.8, 0.3), (3890, 6.2, 0.22), (5340, 8.0, 0.15)))
    thud = np.sin(2 * np.pi * (140 * np.exp(-t * 9.0) + 45) * t) * np.exp(-t * 14.0) * 0.45
    mono = (hit * 0.8 + steel * 0.7 + thud) * np.minimum(1.0, t / 0.003)
    return np.column_stack([mono, mono]) * 0.85


def _impact(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    freq = 115.0 * np.exp(-t * 4.5) + 32.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-t * 2.2) * 0.9
    crack = _bandpass(rng.normal(0, 1, n).astype(np.float32), 400, 4200) * np.exp(-t * 16.0) * 0.75
    rumble = _bandpass(rng.normal(0, 1, n).astype(np.float32), 40, 180) * np.exp(-t * 2.8) * 0.65
    mono = (sub + crack + rumble) * np.minimum(1.0, t / 0.004)
    return np.column_stack([mono, mono]) * 0.9


def _system_chime(dur: float, seed: int) -> np.ndarray:
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    mono = np.zeros(n, dtype=np.float32)
    for idx, f in enumerate((880.0, 1318.5, 1760.0)):
        t0 = idx * 0.075
        u = np.maximum(0.0, t - t0)
        on = (t >= t0).astype(np.float32)
        mono += on * (np.sin(2 * np.pi * f * u) + 0.35 * np.sin(2 * np.pi * f * 2.0 * u)) * np.exp(-u * 6.5) * np.minimum(1.0, u / 0.006)
    return np.column_stack([mono, mono]) * 0.48


def _whoosh(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur, 1e-3)
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.6
    noise = _bandpass(rng.normal(0, 1, n).astype(np.float32), 250, 2400) * env
    return np.column_stack([noise * (1.0 - 0.5 * u), noise * (0.5 + 0.5 * u)]) * 0.7


def _shatter(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    burst = _bandpass(rng.normal(0, 1, n).astype(np.float32), 2200, 11000) * np.exp(-t * 9.5) * 0.7
    shards = np.zeros(n, dtype=np.float32)
    for i in range(12):
        t0 = rng.uniform(0.0, min(0.45, dur * 0.5))
        f = rng.uniform(2400, 7600)
        u = np.maximum(0.0, t - t0)
        shards += (t >= t0) * np.sin(2 * np.pi * f * u) * np.exp(-u * 18.0) * 0.14
    mono = (burst + shards) * np.minimum(1.0, t / 0.003)
    return np.column_stack([mono, mono]) * 0.75


def _power_surge(dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = max(1, int(round(dur * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur, 1e-3)
    freq = 65.0 + 185.0 * (u ** 1.8)
    hum = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.5 + 0.25 * np.sin(2 * np.pi * np.cumsum(freq * 2.01) / SR)
    crackle = _bandpass(rng.normal(0, 1, n).astype(np.float32), 1800, 8500) * (0.25 + 0.55 * u)
    env = np.minimum(1.0, u / 0.15) * np.minimum(1.0, (1.0 - u) / 0.18)
    mono = (hum + crackle) * env
    return np.column_stack([mono, mono]) * 0.65


_SYNTH = {
    "rain": (_rain, 4.0),
    "sword_draw": (_sword_draw, 1.1),
    "clang": (_clang, 1.2),
    "impact": (_impact, 1.6),
    "system_chime": (_system_chime, 0.9),
    "whoosh": (_whoosh, 0.7),
    "shatter": (_shatter, 1.3),
    "power_surge": (_power_surge, 2.2),
}


def validate(items, duration: float) -> list[str]:
    if not isinstance(items, list):
        return ["sfx must be a list"]
    errs = []
    for i, s in enumerate(items, 1):
        if not isinstance(s, dict):
            errs.append(f"sfx {i}: must be an object")
            continue
        k = s.get("kind")
        if k not in KINDS:
            errs.append(f"sfx {i}: kind must be one of {', '.join(sorted(KINDS))}")
        if not seconds(s.get("at")) or s["at"] > duration + 1e-6:
            errs.append(f"sfx {i}: at must be seconds inside the film")
        if "duration" in s and (not seconds(s["duration"]) or not s["duration"]):
            errs.append(f"sfx {i}: duration must be positive seconds")
        if k == "file":
            p = s.get("file")
            if not isinstance(p, str) or not os.path.isfile(os.path.normpath(os.path.join(ROOT, p)) if not os.path.isabs(p) else p):
                errs.append(f"sfx {i}: file {p!r} is missing")
    return errs


def render(items: list[dict], duration: float) -> np.ndarray:
    """Render all SFX entries into a stereo float array matching duration at SR."""
    total = int(round(duration * SR))
    out = np.zeros((total, 2), np.float32)
    for idx, s in enumerate(items or []):
        k = s["kind"]
        if k == "file":
            p = s["file"]
            path = p if os.path.isabs(p) else os.path.normpath(os.path.join(ROOT, p))
            x = sound.read(path)
            clip = np.column_stack([x, x]) if x.ndim == 1 else x[:, :2]
        else:
            fn, def_d = _SYNTH[k]
            clip = fn(float(s.get("duration", def_d)), seed=1000 + idx * 31)
        gain = float(s.get("gain", 0.55))
        pan = float(np.clip(s.get("pan", 0.0), -1.0, 1.0))
        lg, rg = gain * np.sqrt(0.5 * (1.0 - pan)), gain * np.sqrt(0.5 * (1.0 + pan))
        i0 = int(round(s["at"] * SR))
        i1 = min(total, i0 + len(clip))
        if i1 > i0:
            n = i1 - i0
            out[i0:i1, 0] += clip[:n, 0] * lg
            out[i0:i1, 1] += clip[:n, 1] * rg
    return out
