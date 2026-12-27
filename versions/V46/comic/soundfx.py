"""The comic's sound words as sounds, and the weather under them. All made here from noise and
sines: nothing is sampled, and the same seed gives the same sound.

Each sound returns mono at 48 kHz, peaking near 1; the mix sets its level.
"""
from __future__ import annotations
import os
import sys
import numpy as np

V45 = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "V45")
if V45 not in sys.path:
    sys.path.append(V45)
from director import sound  # noqa: E402

SR = sound.SR
SOUNDS: dict = {}


def word(fn):
    SOUNDS[fn.__name__] = fn
    return fn


def _t(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def _noise(d: float, lo: float, hi: float, seed: int) -> np.ndarray:
    x = sound.band(np.random.default_rng(seed).standard_normal(int(d * SR)), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def _norm(x: np.ndarray) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-9)


@word
def thunder(seed: int = 1) -> np.ndarray:
    """KRA-KOOM: a tearing crack, then the gorge rolling it round."""
    t = _t(4.6)
    crack = _noise(4.6, 500, 7000, seed) * np.exp(-t * 16) + 0.6 * _noise(4.6, 200, 3000, seed + 1) * np.exp(-np.abs(t - 0.09) * 30)
    g = np.random.default_rng(seed + 2)
    roll = _noise(4.6, 28, 190, seed + 3) * (np.clip(t / 0.05, 0, 1) * np.exp(-t * 0.95))
    swell = 1 + 0.6 * np.interp(t, np.linspace(0, 4.6, 14), g.random(14))
    boom = np.sin(2 * np.pi * np.cumsum(46 * (1 + 0.8 * np.exp(-t * 7))) / SR) * np.exp(-t * 2.4)
    return _norm(0.8 * crack + 1.3 * roll * swell + 0.9 * boom)


@word
def clang(seed: int = 2) -> np.ndarray:
    """CLANG: iron on stone, and the little bell on the pole's hook answering."""
    t = _t(2.2)
    bar = sum(a * np.sin(2 * np.pi * f * t + i) * np.exp(-t * d) for i, (f, a, d) in enumerate(((412, 1.0, 3.2), (1137, 0.7, 4.5), (2225, 0.5, 6.5), (3680, 0.3, 9), (5490, 0.2, 13))))
    bell = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1660, 0.5, 2.2), (2490, 0.3, 3.0), (4410, 0.2, 4.5))) * np.clip((t - 0.03) / 0.01, 0, 1)
    thud = np.sin(2 * np.pi * np.cumsum(70 * (1 + 1.2 * np.exp(-t * 40))) / SR) * np.exp(-t * 14)
    hit = _noise(2.2, 900, 9000, seed) * np.exp(-t * 90)
    return _norm(bar + 0.6 * bell + 1.1 * thud + 0.9 * hit)


@word
def tik(seed: int = 3) -> np.ndarray:
    """TIK: a small hand on glass."""
    t = _t(0.22)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((2850, 1.0, 55), (4630, 0.6, 70), (7100, 0.35, 90)))
    return _norm(x + 0.5 * _noise(0.22, 3000, 10000, seed) * np.exp(-t * 400))


@word
def step(seed: int = 4) -> np.ndarray:
    """A running foot in standing water."""
    t = _t(0.4)
    thump = np.sin(2 * np.pi * np.cumsum(95 * (1 + np.exp(-t * 60))) / SR) * np.exp(-t * 30)
    splash = _noise(0.4, 1400, 8000, seed) * np.clip(t / 0.004, 0, 1) * np.exp(-t * 17)
    return _norm(thump + 0.8 * splash)


@word
def whoosh(seed: int = 5) -> np.ndarray:
    """FWSH: the pole coming round."""
    d = 0.42
    t, n = _t(d), int(d * SR)
    x = np.random.default_rng(seed).standard_normal(n)
    out, bands = np.zeros(n), (250, 420, 700, 1150, 1900, 3000)
    for i, lo in enumerate(bands):
        centre = 0.18 + 0.5 * i / len(bands)
        out += sound.band(x, lo, lo * 1.7) * np.exp(-((t / d - centre) / 0.16) ** 2)
    return _norm(out)


@word
def thoom(seed: int = 6) -> np.ndarray:
    """THOOM: one beat of something very large, a long way down. Most of it lies under 100 Hz, which a phone
    cannot play, so the stone above knocks with it: a short blow at 400-1,200 Hz that carries the beat alone."""
    t = _t(2.6)
    sub = np.sin(2 * np.pi * np.cumsum(34 + 16 * np.exp(-t * 9)) / SR) * np.clip(t / 0.022, 0, 1) * np.exp(-t * 2.0)
    body = np.sin(2 * np.pi * np.cumsum(68 + 30 * np.exp(-t * 12)) / SR) * np.clip(t / 0.012, 0, 1) * np.exp(-t * 5.5)
    air = _noise(2.6, 60, 420, seed) * np.clip(t / 0.02, 0, 1) * np.exp(-t * 6)
    knock = _noise(2.6, 400, 1200, seed + 1) * np.clip(t / 0.004, 0, 1) * np.exp(-t * 16)
    knock += 0.8 * (np.sin(2 * np.pi * 470 * t) * np.exp(-t * 11) + 0.6 * np.sin(2 * np.pi * 760 * t + 1) * np.exp(-t * 15)) * np.clip(t / 0.003, 0, 1)
    settle = _noise(2.6, 500, 2400, seed + 2) * np.clip((t - 0.12) / 0.05, 0, 1) * np.exp(-(t - 0.12).clip(0) * 7) * 0.35      # grit shaken loose
    return _norm(np.tanh((1.2 * sub + 0.7 * body + 0.45 * air) * 1.4) + 1.5 * _norm(knock) + 0.5 * settle)


@word
def fwoom(seed: int = 7) -> np.ndarray:
    """FWOOM: a banked fire taking breath."""
    t = _t(2.0)
    env = np.clip(t / 0.09, 0, 1) * np.exp(-t * 1.9)
    low = _noise(2.0, 70, 900, seed) * env
    rush = _noise(2.0, 900, 5200, seed + 1) * np.clip(t / 0.05, 0, 1) * np.exp(-t * 4.5)
    g = np.random.default_rng(seed + 2)
    crackle = np.zeros(len(t))
    for at in g.uniform(0.05, 1.6, 46):
        i = int(at * SR)
        crackle[i:i + 240] += g.uniform(0.3, 1) * np.hanning(480)[240:] * g.choice((-1, 1))
    crackle = sound.band(crackle, 1500, 9000)
    lift = np.sin(2 * np.pi * np.cumsum(80 + 110 * np.clip(t / 0.5, 0, 1)) / SR) * env * 0.5
    return _norm(low + 0.55 * rush + 0.5 * _norm(crackle) * np.exp(-t * 1.5) + lift)


@word
def krrk(seed: int = 8) -> np.ndarray:
    """KRRRK: stone that has not moved in an age, moving."""
    d = 2.4
    t, g = _t(d), np.random.default_rng(seed)
    grind = _noise(d, 90, 700, seed) * (0.4 + 0.6 * np.interp(t, np.linspace(0, d, 40), g.random(40))) * np.clip(t / 0.15, 0, 1) * np.clip((d - t) / 0.5, 0, 1)
    clicks = np.zeros(len(t))
    for at in np.sort(g.uniform(0, 1, 150) ** 0.7 * (d - 0.3)):
        i = int(at * SR)
        n = int(g.uniform(60, 500))
        clicks[i:i + n] += g.uniform(0.2, 1.0) * g.standard_normal(n)[:len(clicks[i:i + n])] * np.exp(-np.arange(n) / (n / 5))[:len(clicks[i:i + n])]
    clicks = sound.band(clicks, 250, 4200)
    low = _noise(d, 30, 110, seed + 1) * np.clip(t / 0.3, 0, 1) * np.clip((d - t) / 0.4, 0, 1)
    return _norm(0.9 * grind + 0.9 * _norm(clicks) + 0.8 * low)


def weather(duration: float, level: np.ndarray, seed: int = 11) -> np.ndarray:
    """Rain on stone and wind in the gorge for the whole film, stereo. level: the rain's gain, one value per
    1/20 s (the shots set it: a held breath is a shot that turns the rain down)."""
    n = int(round(duration * SR))
    g = np.interp(np.arange(n) / SR, np.arange(len(level)) / 20, level)
    out = np.zeros((n, 2))
    for c in range(2):
        hiss = sound.band(np.random.default_rng(seed + c).standard_normal(n), 1800, 9500)
        patter = sound.band(np.random.default_rng(seed + 10 + c).standard_normal(n), 350, 1500)
        t = np.arange(n) / SR
        flutter = 1 + 0.18 * np.sin(2 * np.pi * (0.31 + 0.07 * c) * t + c) + 0.1 * np.sin(2 * np.pi * 1.3 * t + 2 * c)
        wind = sound.band(np.random.default_rng(seed + 20 + c).standard_normal(n), 90, 420) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t + 1.7 * c))
        out[:, c] = (0.55 * _norm(hiss) + 0.45 * _norm(patter)) * flutter * g * 0.11 + _norm(wind) * 0.05 * (0.35 + 0.65 * g)
    return out
