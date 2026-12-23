"""Sound files as arrays: 48 kHz stereo WAV in and out, resampling and band filters."""
from __future__ import annotations
import os, wave
import numpy as np
from . import ROOT  # noqa: F401  puts videostar on the path
from videostar import audio

SR = audio.SR


def write(path: str, x: np.ndarray) -> None:
    """16-bit PCM at the level given. Anything over full scale is an error, not a quiet clip."""
    x = np.asarray(x, float)
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    if not np.isfinite(x).all() or np.abs(x).max(initial=0) > 1:
        raise ValueError(f"{path}: the sound passes full scale")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.round(x * 32767).astype("<i2").tobytes())
    os.replace(tmp, path)


def read(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        if (w.getframerate(), w.getsampwidth()) != (SR, 2):
            raise ValueError(f"{path}: expected {SR} Hz, 16-bit")
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()) / 32767
    return np.repeat(x, 2, 1) if x.shape[1] == 1 else x


def resample(x: np.ndarray, rate_in: float, rate_out: float) -> np.ndarray:
    """One channel to another rate, band-limited (through its spectrum, with quiet ends added so
    the end does not wrap onto the start)."""
    x = np.asarray(x, float)
    if rate_in == rate_out or not len(x):
        return x.copy()
    pad = int(rate_in * 0.05)
    p = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    n = int(round(len(p) * rate_out / rate_in))
    f = np.fft.rfft(p)
    g = np.zeros(n // 2 + 1, complex)
    k = min(len(f), len(g))
    g[:k] = f[:k]
    y = np.fft.irfft(g, n) * n / len(p)
    a = int(round(pad * rate_out / rate_in))
    return y[a:a + int(round(len(x) * rate_out / rate_in))]


def band(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return audio._fft_band(x, lo, hi)


def hall(x: np.ndarray, rt: float = 3.0, wet: float = 0.24, seed: int = 5) -> np.ndarray:
    """A large room: a decaying noise tail per channel, darker as it dies."""
    n = int(rt * SR)
    t = np.arange(n) / SR
    out = []
    for c in range(2):
        w = np.random.default_rng(seed + c).standard_normal(n)
        ir = band(w, 120, 5200) * np.exp(-6.9 * t / rt) + 0.5 * band(w, 120, 1500) * np.exp(-4.6 * t / rt)
        ir *= np.clip(t / 0.018, 0, 1)
        ir /= np.sqrt((ir ** 2).sum())
        m = len(x) + n
        out.append(np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m), m)[:len(x)])
    return x * (1 - wet * 0.4) + np.stack(out, 1) * wet
