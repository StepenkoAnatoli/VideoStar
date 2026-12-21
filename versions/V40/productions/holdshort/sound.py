"""Holdshort sound, built from the film's telemetry and story events (no samples, no music
library). Everything that moves on screen drives its own sound: tyre rumble follows the
aircraft's speed, a joint thump sounds each time the nose wheel crosses a slab joint, the
relays click on the frames where the checks pass, and the chord resolves at clearance.

design(film, tel, duration) -> (n, 2) float array at videostar.audio.SR.
"""
from __future__ import annotations
import numpy as np
from videostar import audio

SR = audio.SR
SLAB = 5.0                                   # concrete slab length: one joint every 5 m
CHIMES = ["A4", "C#5", "E5", "A5", "C#6"]    # one note per check, rising


def _band(n, lo, hi, seed):
    x = audio._fft_band(np.random.default_rng(seed).standard_normal(n), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def _tone(f, dur, decay, seed=0):
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t + 0.3) + 0.08 * np.sin(6 * np.pi * f * t)
    return x * np.exp(-t * decay) * np.clip(t / 0.004, 0, 1)


def design(film: dict, tel: list[dict], duration: float) -> np.ndarray:
    n = int(round(duration * SR))
    ts = np.arange(n) / SR
    ft = np.array([r["t"] for r in tel])
    jet = [r["bodies"]["jet"] for r in tel]
    v = np.interp(ts, ft, [b["speed"] for b in jet])
    # inside the cockpit the engines and tyres are muffled; outside the fan whine is open.
    # A shot whose params say "exterior" is heard from outside.
    exterior = {s["id"] for s in film["shots"] if (s.get("params") or {}).get("exterior")}
    inside = np.interp(ts, ft, [0.0 if r["shot"] in exterior else 1.0 for r in tel])
    events = sorted(({**e, "t": r["t"] + e.get("dt", 0.0)} for r in tel for e in r.get("events", [])), key=lambda e: e["t"])
    t_go = next((e["t"] for e in events if e["id"] == "go"), duration)
    t_clear = next((e["t"] for e in events if e["id"] == "clear"), None)
    out = np.zeros((n, 2))

    # Engines: a low roar and a fan whine that spools up after the go.
    spool = np.clip((ts - t_go) / 2.5, 0, 1)
    spool = spool * spool * (3 - 2 * spool)
    roar = _band(n, 40, 260, 11) * (0.16 + 0.10 * spool)
    f0 = 1850 * (1 + 0.22 * spool) * (1 + 0.004 * np.sin(2 * np.pi * 0.37 * ts))
    phase = 2 * np.pi * np.cumsum(f0) / SR
    whine = (np.sin(phase) + 0.4 * np.sin(1.5 * phase + 0.7)) * (0.018 + 0.02 * spool)
    whine_in = audio._fft_band(whine, 200, 1400) * 0.6
    eng = roar * (1 - 0.35 * inside) + whine * (1 - inside) + whine_in * inside
    out[:, 0] += eng
    out[:, 1] += np.roll(eng, 180)

    # Tyres: rumble in proportion to speed, and a thump at every slab joint the nose wheel crosses.
    rumble = _band(n, 30, 180, 12) * 0.22 * np.clip(v / 6.0, 0, 1) ** 1.2
    out += rumble[:, None]
    s = [b["s"] for b in jet]
    thump = _band(int(0.12 * SR), 25, 120, 13) * np.exp(-np.arange(int(0.12 * SR)) / (0.025 * SR))
    for k in range(1, len(tel)):
        a, b = s[k - 1] / SLAB, s[k] / SLAB
        if np.floor(b) > np.floor(a) and jet[k]["speed"] > 0.2:
            # interpolate the crossing time inside the frame
            frac = (np.floor(b) - a) / (b - a)
            t = tel[k - 1]["t"] + frac * (tel[k]["t"] - tel[k - 1]["t"])
            audio.place(out, thump, t, pan=0.0, gain=0.35 * min(1.0, jet[k]["speed"] / 4.0) * (0.6 if inside[min(n - 1, int(t * SR))] else 1.0))

    # Brakes set once stopped, released at the go: a short pneumatic sigh each time.
    stop_t = next((r["t"] for r, b in zip(tel, jet) if r["t"] > 1.0 and b["speed"] < 0.02), None)
    if stop_t is not None:
        hiss = _band(int(0.5 * SR), 2500, 9000, 14) * np.exp(-np.arange(int(0.5 * SR)) / (0.12 * SR)) * 0.05
        audio.place(out, hiss, stop_t + 0.25, pan=-0.2)
        if t_go < duration:
            audio.place(out, hiss * 0.8, t_go, pan=-0.2)

    # Checks: a relay click and a soft rising chime on the frame each one passes.
    checks = [e for e in events if e["id"].startswith("check_")]
    for i, e in enumerate(checks):
        pan = -0.5 + 0.25 * i
        audio.place(out, audio.click(seed=20 + i), e["t"], pan=pan, gain=0.55)
        audio.place(out, _tone(audio.hz(CHIMES[i % len(CHIMES)]), 1.2, 4.0), e["t"], pan=pan, gain=0.08)
    if t_clear is not None:
        # the lead-on lights' contactor closes on the frame of clearance, then a two-note chime
        audio.place(out, audio.click(seed=30), t_clear, pan=0.0, gain=0.7)
        for k, nm in enumerate(["E5", "A5"]):
            audio.place(out, _tone(audio.hz(nm), 1.8, 2.2), t_clear + 0.12 * k, pan=0.0, gain=0.07)

    # Held breath, then release: a suspended chord that resolves at clearance.
    chords = [(0.0, ["A2", "E3", "B3"]), ((t_clear or duration), ["A2", "E3", "C#4"])]
    out += audio.pad(duration, chords, swell_at=t_clear)[:n] * 1.4

    out += _band(n, 80, 6000, 15)[:, None] * 0.004   # room tone
    out = audio.reverb(out, rt=0.9, mix=0.12)
    return out
