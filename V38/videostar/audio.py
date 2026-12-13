"""Procedural sound design driven by beat cues. Original, offline and license-free.

Layers: breeze bed, distant birdsong, breath, wing flutter, footstep/keyboard clicks,
and an adaptive pad whose swell and motif follow the emotional beats.
"""
from __future__ import annotations
import wave
import numpy as np

SR = 48000


def _rng(seed):
    return np.random.default_rng(seed)


def _fft_band(x, lo, hi, sr=SR):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    # raised-cosine skirts (one third octave) instead of a brick wall
    w = np.ones_like(f)
    lo2, hi2 = lo / 1.26, hi * 1.26
    w[f < lo2] = 0
    m = (f >= lo2) & (f < lo)
    w[m] = 0.5 - 0.5 * np.cos(np.pi * (f[m] - lo2) / (lo - lo2))
    w[f > hi2] = 0
    m = (f > hi) & (f <= hi2)
    w[m] = 0.5 + 0.5 * np.cos(np.pi * (f[m] - hi) / (hi2 - hi))
    return np.fft.irfft(X * w, len(x))


def pink(n, seed=0):
    X = np.fft.rfft(_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    y = np.fft.irfft(X / np.sqrt(f), n)
    return y / (np.abs(y).max() + 1e-9)


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def place(buf, sig, t, pan=0.0, gain=1.0):
    """Add mono sig into stereo buf at time t with constant-power pan (-1..1 or array)."""
    i = int(t * SR)
    if i >= buf.shape[0]:
        return
    sig = sig[: buf.shape[0] - i]
    p = np.broadcast_to(np.asarray(pan, dtype=float), sig.shape)
    th = (p + 1) * np.pi / 4
    buf[i:i + len(sig), 0] += gain * sig * np.cos(th)
    buf[i:i + len(sig), 1] += gain * sig * np.sin(th)


def chirp(dur, f0, f1, seed):
    t = np.arange(int(dur * SR)) / SR
    f = np.linspace(f0, f1, len(t)) * (1 + 0.03 * np.sin(2 * np.pi * _rng(seed).uniform(20, 40) * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env_adsr(len(t), 0.005, dur * 0.6)


def birds(dur, seed=1, density=1.6):
    out = np.zeros((int(dur * SR), 2))
    r = _rng(seed)
    t = r.uniform(0, 0.6)
    while t < dur - 0.3:
        pan, base = r.uniform(-0.9, 0.9), r.uniform(2400, 4200)
        for k in range(r.integers(2, 6)):
            d = r.uniform(0.04, 0.12)
            place(out, chirp(d, base * r.uniform(0.9, 1.2), base * r.uniform(1.1, 1.6), seed + k), t, pan, 0.08 * r.uniform(0.5, 1))
            t += d + r.uniform(0.02, 0.07)
        t += r.exponential(1 / density)
    return out


def breeze(dur, seed=2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    l, rr = _fft_band(pink(n, seed), 80, 1200), _fft_band(pink(n, seed + 1), 80, 1200)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * t + 1) * np.sin(2 * np.pi * 0.05 * t)
    leaves = _fft_band(pink(n, seed + 2), 2000, 5000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t)) ** 3
    s = np.stack([l * lfo + 0.12 * leaves, rr * lfo + 0.12 * np.roll(leaves, 977)], 1)
    return 0.12 * s / (np.abs(s).max() + 1e-9)


def breath(dur=0.9, seed=3):
    n = int(dur * SR)
    x = _fft_band(_rng(seed).standard_normal(n), 400, 2500)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return 0.5 * x * e / (np.abs(x).max() + 1e-9)


def wing_flutter(dur=0.8, rate=14.0, seed=4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = _fft_band(_rng(seed).standard_normal(n), 150, 3000)
    beats = np.clip(np.sin(2 * np.pi * rate * t), 0, 1) ** 4
    return 0.6 * x * beats * env_adsr(n, 0.05, dur * 0.7) / (np.abs(x).max() + 1e-9)


def click(seed=5):
    n = int(0.03 * SR)
    x = _fft_band(_rng(seed).standard_normal(n), 800, 6000)
    return x * np.exp(-np.arange(n) / (0.004 * SR)) / (np.abs(x).max() + 1e-9)


NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name: str) -> float:
    return 440.0 * 2 ** ((NOTE[name[0]] + (1 if "#" in name else 0) + 12 * (int(name[-1]) - 4) - 9) / 12)


def pad(dur, chords, swell_at=None, seed=6):
    """Soft detuned pad. chords: list of (start_s, [notes])."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for i, (st, notes) in enumerate(chords):
        en = chords[i + 1][0] if i + 1 < len(chords) else dur
        m = (t >= st) & (t < en + 0.6)
        for k, nm in enumerate(notes):
            f = hz(nm)
            v = sum(np.sin(2 * np.pi * f * d * t[m] + k) for d in (0.997, 1.0, 1.003)) / 3
            fade = np.clip((t[m] - st) / 0.8, 0, 1) * np.clip((en + 0.6 - t[m]) / 0.6, 0, 1)
            out[m] += v * fade / len(notes)
    amp = 0.35 + 0.0 * t
    if swell_at is not None:
        amp += 0.45 * np.clip((t - swell_at) / 1.5, 0, 1)
    out *= amp * env_adsr(n, 1.2, 1.0)
    return np.stack([out, np.roll(out, 240)], 1) * 0.12


def motif(notes, start, step=0.18, seed=7):
    n = int((len(notes) * step + 1.5) * SR)
    out = np.zeros(n)
    for i, nm in enumerate(notes):
        f = hz(nm)
        k = int(i * step * SR)
        tt = np.arange(n - k) / SR
        out[k:] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 3.5) * np.clip(tt / 0.006, 0, 1)
    return out * 0.06, start


def reverb(x, rt=1.2, mix=0.18, seed=8):
    n = int(rt * SR)
    ir = _rng(seed).standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir /= np.sqrt((ir ** 2).sum())
    wet = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], len(x) + n) * np.fft.rfft(np.roll(ir, 37 * c), len(x) + n))[: len(x)] for c in range(2)], 1)
    return (1 - mix) * x + mix * wet


def design(cues: list[dict], dur: float, ambience: str = "garden", music: dict | None = None) -> np.ndarray:
    """cues: [{"t": seconds, "type": "breath"|"wing_flutter"|"click"|..., "pan": -1..1, "pan_to": optional}]."""
    n = int(dur * SR)
    mix = np.zeros((n, 2))
    if ambience in ("garden", "park", "forest"):
        mix += breeze(dur)[:n] + birds(dur)[:n]
    elif ambience:
        mix += breeze(dur)[:n] * 0.6
    fx = np.zeros((n, 2))
    for c in cues:
        kind, pan = c["type"], c.get("pan", 0.0)
        sig = {"breath": breath, "wing_flutter": wing_flutter, "click": click}.get(kind)
        if sig is None:
            continue
        s = sig()
        p = np.linspace(pan, c.get("pan_to", pan), len(s))
        place(fx, s, c["t"], p, c.get("gain", 1.0))
    mix += reverb(fx, 0.8, 0.12)
    if music:
        mix += pad(dur, music["chords"], music.get("swell_at"))[:n]
        if music.get("motif"):
            m, st = motif(music["motif"]["notes"], music["motif"]["t"])
            place(mix, m, st, 0.2)
    mix = reverb(mix, 1.4, 0.1)
    fade = env_adsr(n, 0.25, 0.6)
    mix *= fade[:, None]
    return mix


def loudness_db(x: np.ndarray) -> float:
    """Simple RMS level in dBFS (the finisher applies EBU R128 loudnorm)."""
    return float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12))


def write_wav(path: str, x: np.ndarray, peak_db: float = -3.0):
    pk = np.abs(x).max() + 1e-12
    x = x / pk * 10 ** (peak_db / 20)
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
