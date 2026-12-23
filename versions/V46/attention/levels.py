"""Sound as numbers: ITU-R BS.1770 loudness over any stretch, the start of a hit, holes of silence."""
from __future__ import annotations
import os
import subprocess
import tempfile
import numpy as np
from . import V45  # noqa: F401  puts V45's director on the path
from director import sound
from studio.cut import loudness

SR = sound.SR
QUIET = -120.0


def read(path: str) -> np.ndarray | None:
    """The first sound track as 48 kHz stereo, or None if there is none."""
    has = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=index", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    if not has.stdout.strip():
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def weighted(x: np.ndarray) -> np.ndarray:
    """The meter's K-weighting (BS.1770's two filters at 48 kHz), put on through the spectrum."""
    n = len(x) + SR // 10                                   # quiet at the end, so that it does not wrap onto the start
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(n))
    shelf = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2) / (1 - 1.69065929318241 * z + 0.73248077421585 * z ** 2)
    high = (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + 0.99007225036621 * z ** 2)
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * (shelf * high)[:, None], n, axis=0)[:len(x)]


def lufs(k: np.ndarray, a: float = 0.0, b: float | None = None) -> float:
    """Loudness of a K-weighted stretch from a to b seconds, without the meter's gates."""
    part = k[max(0, int(a * SR)):None if b is None else int(b * SR)]
    return float(-0.691 + 10 * np.log10((part ** 2).mean(0).sum() + 1e-12)) if len(part) else QUIET


def track(k: np.ndarray, win: float = 0.4, hop: float = 0.05) -> np.ndarray:
    """Momentary loudness: one value per hop, for the window that starts there."""
    c = np.concatenate([[0.0], np.cumsum((k ** 2).sum(1))])
    a = np.arange(0, max(1, len(k) - int(win * SR)), int(hop * SR))
    return -0.691 + 10 * np.log10((c[np.minimum(a + int(win * SR), len(k))] - c[a]) / (win * SR) + 1e-12)


def db(x: np.ndarray) -> float:
    return float(10 * np.log10((x ** 2).mean() + 1e-12)) if len(x) else QUIET


def through_phone(x: np.ndarray, hz: float) -> np.ndarray:
    """What is left above hz: a hard high-pass, close enough to a phone's speaker for a warning about bass."""
    return np.stack([sound.band(x[:, c], hz, SR / 2) for c in range(2)], 1)


def mono_loss(path: str) -> float:
    """How much quieter the mix gets when both channels carry its mono fold (LU)."""
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "mono.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-af", "pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1", out], check=True)
        a, b = loudness(path)["integrated_lufs"], loudness(out)["integrated_lufs"]
    return 0.0 if a is None else a - (QUIET if b is None else b)


def onset(x: np.ndarray, at: float, reach: float = 0.2, rise: float = 6.0) -> float | None:
    """When the sound near `at` starts: the steepest rise over 10 ms against the 40 ms before it. None if nothing
    within `reach` seconds rises by `rise` dB."""
    step = SR // 200
    a = max(0, int((at - reach) * SR) - 8 * step)
    part = x[a:int((at + reach) * SR) + 3 * step]
    n = len(part) // step
    if n < 11:
        return None
    e = (part[:n * step].reshape(n, -1) ** 2).mean(1)
    # A sound at the very start of the film has nothing before it to rise from.
    if a == 0:
        e = np.concatenate([np.full(8, 1e-9), e])
        a -= 8 * step
    up = np.array([10 * np.log10((e[i:i + 2].mean() + 1e-9) / (e[i - 8:i].mean() + 1e-9)) for i in range(8, len(e) - 1)])
    if not len(up) or up.max() < rise:
        return None
    i = int(np.flatnonzero(up >= 0.8 * up.max())[0])         # the first of the steepest steps: where it starts, not where it peaks
    return (a + (i + 8) * step) / SR


def holes(x: np.ndarray, floor_db: float, least: float) -> list[tuple[float, float]]:
    """Stretches of at least `least` seconds with every 10 ms under floor_db (dBFS)."""
    step = SR // 100
    n = len(x) // step
    low = 10 * np.log10((x[:n * step].reshape(n, -1) ** 2).mean(1) + 1e-12) < floor_db
    edge = np.flatnonzero(np.diff(np.concatenate([[0], low.astype(int), [0]])))
    return [(a / 100, b / 100) for a, b in zip(edge[::2], edge[1::2]) if (b - a) / 100 >= least - 1e-9]


def spoken(voice: np.ndarray) -> list[tuple[float, float]]:
    """Where a voice stem speaks: louder than 25 dB under its loudest 50 ms, with gaps under 0.3 s closed."""
    step = SR // 20
    n = len(voice) // step
    e = 10 * np.log10((voice[:n * step].reshape(n, -1) ** 2).mean(1) + 1e-12)
    out: list[list[float]] = []
    for i in np.flatnonzero(e > max(e.max(initial=QUIET) - 25, -60)):
        if out and i / 20 - out[-1][1] < 0.3:
            out[-1][1] = (i + 1) / 20
        else:
            out.append([i / 20, (i + 1) / 20])
    return [(a, b) for a, b in out if b - a >= 0.2]
