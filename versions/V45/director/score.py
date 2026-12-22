"""A trailer score in code: instruments, sections that carry a mood, and the final mix.

A cue sheet is a list of sections, {"mood", "at", "to", ...}, laid one after another over the film.
Moods: dark (a drone and lone piano notes), hit (one great impact and brass), drive (strings and drums
that build), wide (everything, over four chords), quiet (piano), hope (piano and strings in a major
key) and resolve (the last chord, left to ring). mix() puts narration on top and lowers the rest
under it. Nothing is sampled or downloaded, and the same sheet always makes the same sound.
"""
from __future__ import annotations
from functools import lru_cache
import numpy as np
from . import sound
from .files import seconds
from videostar import audio

SR = sound.SR
put, hz = audio.place, audio.hz
MINOR = (("D1", "D2", "A2", "D3 F3 A3", "A4"), ("A#0", "A#1", "F2", "D3 F3 A#3", "A#4"),
         ("F1", "F2", "C3", "C3 F3 A3", "C5"), ("C1", "C2", "G2", "C3 E3 G3", "E5"))
MAJOR = (("D1", "D2", "A2", "D3 F#3 A3 D4", "F#5"), ("A0", "A1", "E2", "E3 A3 C#4", "E5"),
         ("B0", "B1", "F#2", "F#3 B3 D4", "F#5"), ("G0", "G1", "D2", "G3 B3 D4", "A5"))


def _t(d: float) -> np.ndarray:
    return np.arange(max(2, int(d * SR))) / SR


def _noise(n: int, lo: float, hi: float, seed: int) -> np.ndarray:
    x = sound.band(np.random.default_rng(seed).standard_normal(n), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def _tone(f, t, cut, det, roll, vib=0.0, seed=0, top=48):
    """A bowed or blown note: harmonics that open and close with cut (hertz)."""
    out, g = np.zeros(len(t)), np.random.default_rng(seed)
    for d in det:
        ph = 2 * np.pi * f * 2 ** (d / 12) * t + vib * np.sin(2 * np.pi * 5.3 * t + g.random() * 6)
        for k in range(1, min(top, int(9000 / f)) + 1):
            out += np.sin(k * ph + g.random() * 6.28) * k ** -roll * np.exp(-(k * f / cut) ** 1.4)
    return out / (len(det) * 2.2)


def brass(notes, d, seed=0, open_=1700):
    t = _t(d)
    cut = 180 + open_ * np.clip(t / 0.07, 0, 1) * np.exp(-t / (d * 0.32))
    x = sum(_tone(hz(n), t, cut, (-0.13, -0.05, 0.04, 0.12), 0.62, 0.02, seed + i, 60) for i, n in enumerate(notes))
    return np.tanh(x * 1.9) * np.clip(t / 0.018, 0, 1) * np.exp(-t / (d * 0.62)) * np.clip((t[-1] - t) / 0.4, 0, 1) * 0.55


@lru_cache(maxsize=64)
def drum(seed=0, f=62.0, hard=1.0):
    t = _t(1.1)
    p = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t * 38))) / SR
    x = np.sin(p) * np.exp(-t * 5) + 0.5 * np.sin(1.59 * p) * np.exp(-t * 11)
    x += hard * (0.75 * _noise(len(t), 160, 1400, seed) * np.exp(-t * 34) + 0.28 * _noise(len(t), 2000, 8000, seed + 1) * np.exp(-t * 80))
    return x * np.clip(t / 0.001, 0, 1) * 0.8


def impact(seed=0, d=4.0, low=31.0):
    t = _t(d)
    p = 2 * np.pi * np.cumsum(low * (1 + 3.2 * np.exp(-t * 16))) / SR
    x = 1.25 * np.sin(p) * np.exp(-t * 1.35) + 0.9 * _noise(len(t), 40, 900, seed) * np.exp(-t * 5.5)
    return np.tanh((x + 0.42 * _noise(len(t), 1200, 9000, seed + 1) * np.exp(-t * 19)) * 1.5) * np.clip(t / 0.0012, 0, 1) * np.clip((t[-1] - t) / 0.2, 0, 1)


@lru_cache(maxsize=256)
def spiccato(f, bright, seed):
    t = _t(0.26)
    return _tone(f, t, 300 + bright * np.exp(-t * 16), (-0.10, -0.03, 0.05, 0.11), 0.85, 0.01, seed, 30) * np.clip(t / 0.008, 0, 1) * np.exp(-t * 9) * np.clip((0.26 - t) / 0.03, 0, 1)


def strings(n, d, seed=0, cut=2600.0):
    t = _t(d)
    return _tone(hz(n), t, cut, (-0.12, -0.04, 0.05, 0.13), 0.95, 0.07, seed, 28) * np.clip(t / 0.12, 0, 1) * np.clip((t[-1] - t) / 0.25, 0, 1)


def choir(notes, d, seed=0):
    t, g = _t(d), np.random.default_rng(seed)
    out = np.zeros(len(t))
    for n in notes:
        for _ in range(4):
            f = hz(n) * 2 ** (g.normal(0, 0.07) / 12)
            ph = 2 * np.pi * f * t + 0.10 * np.sin(2 * np.pi * (4.7 + g.random()) * t + g.random() * 6) * np.clip(t, 0, 1)
            for k in range(1, int(3600 / f) + 1):
                a = sum(q * np.exp(-((k * f - c) / b) ** 2) for c, b, q in ((660, 170, 1), (1120, 190, 0.6), (2850, 350, 0.2))) + 0.05
                out += np.sin(k * ph + g.random() * 6.28) * a / k ** 0.35
    return out / (len(notes) * 9) * np.clip(t / 0.35, 0, 1) * np.clip((t[-1] - t) / 0.6, 0, 1)


@lru_cache(maxsize=64)
def piano(n, d=3.2):
    f, t = hz(n), _t(d)
    return sum(np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) * k ** -1.35 * np.exp(-t * (0.9 + 0.55 * k)) for k in range(1, 12)) * np.clip(t / 0.003, 0, 1) * np.clip((d - t) / 0.3, 0, 1) * 0.5


def riser(d, seed=0):
    t = _t(d)
    u, x = t / d, np.zeros(len(t))
    for i in range(7):
        c = 250 * 32 ** (i / 6)
        x += _noise(len(t), c * 0.7, c * 1.4, seed + i) * np.exp(-((u * 6 - i) / 1.5) ** 2)
    return (x * 0.55 + 0.16 * np.sin(2 * np.pi * np.cumsum(hz("D3") * 2 ** (2 * u ** 1.5)) / SR)) * u ** 2.2


def _bar(m, t0, d, chord, seed, low, mid, top, voices):
    a, b, c, notes, tune = chord
    ns = notes.split()
    if low:
        put(m, brass((a, b, c), d + 0.3, seed, 2200), t0, gain=low)
    put(m, sum(strings(n, d + 0.2, seed + 3 + j) for j, n in enumerate(ns)), t0, gain=mid)
    if top:
        put(m, strings(tune, d + 0.2, seed + 11, 4200), t0, gain=top)
    if voices:
        put(m, choir(ns, d + 0.35, seed + 20), t0, gain=voices)


def _ostinato(m, a, b, roots, g0, g1, seed, step, third=3):
    pat = (0, 0, 12, 0, 7, 0, 12, third)
    for i in range(int(round((b - a) / step))):
        u = i * step / (b - a)
        f = round(hz(roots[min(len(roots) - 1, int(u * len(roots)))]) * 2 ** (pat[i % 8] / 12), 3)
        bright = 1800 + 650 * int(u * 4)
        put(m, spiccato(f, bright, seed + i % 7) + 0.55 * spiccato(f / 2, 1200, seed + 9 + i % 7), a + i * step,
            pan=-0.35 if i % 2 else 0.35, gain=(g0 + (g1 - g0) * u) * (1.25 if i % 4 == 0 else 0.85))


def _drums(m, a, b, g0, g1, step=0.25):
    n = int(round((b - a) / step))
    for i in range(n):
        put(m, drum(i % 5, 58.0 + (i % 3) * 7), a + i * step, pan=0.35 * np.sin(i * 1.3),
            gain=(g0 + (g1 - g0) * i / max(1, n)) * (1.3 if i % 4 == 0 else 0.8))


def dark(m, a, b, s):
    t = _t(b - a + 0.6)
    put(m, _tone(hz("D1"), t, 150 + 120 * np.clip(t / 4, 0, 1), (-0.1, 0, 0.1), 0.7, 0, s, 14) * np.clip(t / 1.2, 0, 1) * np.clip((t[-1] - t) / 0.6, 0, 1), a, gain=0.42)
    for i, n in enumerate(("A4", "D5")):
        put(m, piano(n), a + 0.35 + 0.85 * i, gain=0.16)


def hit(m, a, b, s):
    put(m, impact(s, min(4.2, b - a + 1.5)), a, gain=1.1)
    put(m, brass(("D1", "D2", "A2", "D3", "A3"), min(2.6, b - a + 0.6), s, 3000), a, gain=0.72)
    put(m, choir(("D3", "A3", "D4", "F4"), b - a + 0.2, s + 3), a, gain=0.75)


def drive(m, a, b, s):
    _ostinato(m, a, b, ("D3", "F3", "G3", "A3"), 0.30, 0.95, s, 0.125)
    _drums(m, a, b, 0.18, 0.62)
    put(m, riser(b - a, s), a, gain=0.6)


def _four(m, a, b, s, chords, roots, low, voices, third):
    d = (b - a) / 4
    _ostinato(m, a, b, roots, 0.65, 0.85, s, 0.125, third)
    _drums(m, a, b, 0.45, 0.6)
    put(m, impact(s + 5, 3.4), a)
    for i, c in enumerate(chords):
        _bar(m, a + i * d, d, c, s + 30 * (i + 1), low, 0.45, 0.55 + 0.05 * i, voices)


def wide(m, a, b, s):
    _four(m, a, b, s, MINOR, ("D3", "A#2", "F3", "C3"), 0.78, 0.85, 3)


def bright(m, a, b, s):
    _four(m, a, b, s, MAJOR, ("D3", "A2", "B2", "G2"), 0.62, 1.2, 4)


def quiet(m, a, b, s):
    for i, n in enumerate(("D3", "A3", "F4", "E4", "D4", "A#2", "C4", "A3")):
        if a + i * 0.62 < b - 0.3:
            put(m, piano(n), a + i * 0.62, pan=0.15 * np.sin(i * 2), gain=0.24)
    put(m, strings("D4", b - a, s, 900), a, gain=0.07)


def hope(m, a, b, s):
    d = (b - a) / 3
    for i, (root, notes, tune) in enumerate((("A#1", "F3 A#3 D4", "F4 A#4 D5"), ("F1", "F3 A3 C4", "C5 A4 F4"), ("C2", "G3 C4 E4", "E5 G5 E5"))):
        put(m, piano(root), a + i * d, gain=0.45)
        put(m, sum(strings(n, d + 0.3, s + i * 9 + j, 1500 + 700 * i) for j, n in enumerate(notes.split())), a + i * d, gain=0.24 + 0.12 * i)
        put(m, choir(notes.split(), d + 0.4, s + 40 + i), a + i * d, gain=0.30 + 0.25 * i)
        for j, n in enumerate(tune.split()):
            put(m, piano(n, 2.6), a + i * d + j * d / 3, pan=0.2 * (-1) ** j, gain=0.34)


def resolve(m, a, b, s):
    put(m, impact(s, min(3.8, b - a + 0.5), 29.0), a, gain=0.6)
    _bar(m, a, b - a - 0.2, MAJOR[0], s + 5, 0, 0.30, 0.28, 0.6)
    for j, n in enumerate(("D2", "D3", "A3", "D4", "F#4", "A4")):
        put(m, piano(n, 3.9), a + 0.05 * j, pan=-0.4 + 0.16 * j, gain=0.34)


MOODS = {f.__name__: f for f in (dark, hit, drive, wide, bright, quiet, hope, resolve)}
STRONG = {"hit", "wide", "bright"}


def validate(cues: list[dict], duration: float) -> list[str]:
    errs, end = [], 0.0
    if not isinstance(cues, list) or not cues:
        return ["a cue sheet needs at least one section"]
    for i, c in enumerate(cues, 1):
        if c.get("mood") not in MOODS:
            errs.append(f"section {i}: mood must be one of {', '.join(MOODS)}")
        if not seconds(c.get("at")) or not seconds(c.get("to")) or c["to"] - c["at"] < 0.5:
            errs.append(f"section {i}: at and to are seconds, at least half a second apart")
            continue
        if c["at"] < end - 1e-6:
            errs.append(f"section {i}: starts at {c['at']:g} s, before the section ahead of it ends")
        end = c["to"]
    if end > duration + 1e-6:
        errs.append(f"the last section ends at {end:g} s; the film is {duration:g} s long")
    return errs


def compose(cues: list[dict], duration: float) -> np.ndarray:
    """The music for a film of that length. A short silence is cut before each strong section."""
    errs = validate(cues, duration)
    if errs:
        raise ValueError("score: " + "; ".join(errs))
    m = np.zeros((int(round(duration * SR)), 2))
    for i, c in enumerate(cues):
        MOODS[c["mood"]](m, c["at"], c["to"], 1000 * (i + 1))
    for c in cues:
        breath(m, c["at"], 0.12 if c["mood"] in STRONG else 0)
    return sound.hall(m, 3.0, 0.26)


def breath(x: np.ndarray, at: float, length: float) -> None:
    """Almost silence just before a moment, in place, so that the moment lands."""
    b = int(at * SR)
    a = max(0, b - int(length * SR))
    if b > a:
        g = np.full(b - a, 0.05)
        r = min(b - a, int(0.05 * SR))
        g[:r] = np.linspace(1, 0.05, r)
        x[a:b] *= g[:, None]


def _average(x: np.ndarray, n: int) -> np.ndarray:
    """A centred moving average over n samples, taking the ends as silence."""
    c = np.cumsum(np.concatenate([np.zeros(n // 2 + 1), x, np.zeros(n - n // 2)]))
    return (c[n:] - c[:-n])[:len(x)] / n


def mix(music: np.ndarray, voice: list[tuple[np.ndarray, float]] = (), places: np.ndarray | None = None, duck: float = 0.52) -> np.ndarray:
    """Music, the sound of the places (from footage), and the narrator's lines (sound, start) on top.
    duck: how much of the music and places is taken away while the narrator speaks."""
    vo = np.zeros_like(music)
    for x, at in voice:
        x = x.mean(1) if x.ndim == 2 else x
        x = sound.band(x, 70, 12000)
        x = x + 0.25 * sound.band(x, 80, 220) + 0.5 * sound.band(x, 1800, 6500)   # weight, and the consonants
        put(vo, np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6), at, gain=0.68)
    level = np.abs(vo).max(1)
    for w, scale in ((0.06, 0.12), (0.12, None)):
        level = _average(level, int(w * SR))
        level = np.clip(level / scale, 0, 1) if scale else level
    bed = np.tanh((music * 0.6 + (0 if places is None else places)) * 1.05) * (1 - duck * level)[:, None]
    out = bed + (sound.hall(vo, 1.9, 0.12, 11) if len(voice) else 0)
    n = min(len(out), int(0.6 * SR))
    out[-n:] *= np.linspace(1, 0, n)[:, None]
    return out / max(1.0, np.abs(out).max() / 0.97)
