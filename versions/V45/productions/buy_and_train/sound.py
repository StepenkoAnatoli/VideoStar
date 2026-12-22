"""Sound for Buy one, train Grok: made from the film's telemetry, no samples. Two heavy slabs
grind in and lock, Grok powers on, and a pulse climbs as the chips light until all are lit."""
from __future__ import annotations
import numpy as np
from videostar import audio

SR = audio.SR


def _band(n, lo, hi, seed):
    x = audio._fft_band(np.random.default_rng(seed).standard_normal(n), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def _boom(dur, f0, f1, seed, noise=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 14)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2 / dur * 1.6)
    x += noise * _band(n, 60, 2600, seed) * np.exp(-t * 26)
    return x * np.clip(t / 0.0015, 0, 1)


def _pluck(f, dur=0.42, bright=0.5):
    t = np.arange(int(dur * SR)) / SR
    x = sum(bright ** k * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (7 + 5 * k)) for k in range(5))
    return x * np.clip(t / 0.003, 0, 1) * np.clip((dur - t) / 0.05, 0, 1)


def design(film, tel, duration):
    n = int(round(duration * SR)); ts = np.arange(n) / SR
    ft = np.array([r["t"] for r in tel])
    ev = {e["id"]: r["t"] + e.get("dt", 0.0) for r in tel for e in r.get("events", [])}
    lit = np.interp(ts, ft, [np.log10(max(1, r["story"]["lit"])) for r in tel])
    slide = np.interp(ts, ft, [r["story"]["slide"] for r in tel])
    out = np.zeros((n, 2))
    # the room: a low hum
    hum = sum(a * np.sin(2 * np.pi * f * ts) for f, a in ((55, .05), (110.3, .022), (164.6, .012)))
    out += (hum * np.clip(ts / .6, 0, 1))[:, None] + _band(n, 70, 900, 1)[:, None] * .018
    # the slabs grind along the rails in proportion to their speed
    v = np.clip(np.gradient(slide, ts), 0, None); v = v / (v.max() + 1e-9)
    grind = _band(n, 45, 420, 2) * v ** .7 * .34 + _band(n, 1500, 5200, 3) * v ** 1.6 * .035
    out[:, 0] += grind; out[:, 1] += np.roll(grind, 420)
    lock, ign, wave, full = ev["lock"], ev["ignite"], ev["wave"], ev["full"]
    # Grok tries to start four times and fails
    for i, (at, g) in enumerate(((.12, .5), (.34, .6), (.62, 1.0), (1.02, .6))):
        k = int(.16 * SR); q = np.arange(k) / SR
        buzz = np.sign(np.sin(2 * np.pi * 100 * q)) * .4 + _band(k, 900, 6000, 80 + i)
        audio.place(out, buzz * np.exp(-q * 22), at, gain=.20 * g)
        audio.place(out, audio.click(seed=90 + i), at, gain=.6 * g)
    # they lock on
    audio.place(out, _boom(1.5, 150, 38, 4, .9), lock, gain=.95)
    clang = sum(np.sin(2 * np.pi * f * np.arange(int(.9 * SR)) / SR) * np.exp(-np.arange(int(.9 * SR)) / SR * d) for f, d in ((311, 7), (497, 9), (823, 13), (1290, 17)))
    audio.place(out, clang * .25, lock, gain=.3)
    # what they know pours in: a riser into Grok's name
    m = (ts >= lock + .25) & (ts < ign); u = (ts[m] - lock - .25) / (ign - lock - .25)
    out[m] += (_band(m.sum(), 500, 5000, 5) * u ** 2.2 * .10 + np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * u)) / SR) * u ** 1.5 * .07)[:, None]
    audio.place(out, _boom(1.1, 110, 55, 6, .6), ign, gain=.6)
    for k, nm in enumerate(["A3", "E4", "A4", "C#5"]):
        audio.place(out, _pluck(audio.hz(nm), 1.4, .45), ign, pan=-.5 + .33 * k, gain=.16)
    # the pulse: sixteenth notes that climb a chord as the chips light
    beat = 60 / 128 / 4; step = 0
    prog = [["A2", "E3", "A3", "C#4", "E4", "A4"], ["F#2", "C#3", "F#3", "A3", "C#4", "F#4"], ["D3", "A3", "D4", "F#4", "A4", "D5"], ["E3", "B3", "E4", "G#4", "B4", "E5"]]
    t = wave
    while t < full - .12:
        k = (t - wave) / (full - wave); ch = prog[min(3, int(k * 4))]
        nm = ch[[0, 2, 3, 1, 4, 3, 5, 4][step % 8]]
        audio.place(out, _pluck(audio.hz(nm) * (2 if k > .5 and step % 2 else 1), .34, .35 + .3 * k), t, pan=.45 * np.sin(step * 1.9), gain=.075 + .10 * k)
        if step % 4 == 0:
            audio.place(out, _boom(.34, 130, 47, 100 + step, .25), t, gain=.34 + .22 * k)
        if step % 4 == 2:
            audio.place(out, _band(int(.05 * SR), 5000, 12000, 300 + step) * np.exp(-np.arange(int(.05 * SR)) / (.012 * SR)), t, gain=.05 + .06 * k)
        t += beat; step += 1
    audio.place(out, _boom(.9, 140, 45, 7, .7), wave, gain=.6)
    # the air opens with the count
    m = (ts >= wave) & (ts < full); k = (lit[m] - 3) / 4
    out[m] += (_band(m.sum(), 900, 7000, 8) * np.clip(k, 0, 1) ** 2.2 * .085)[:, None]
    # all of them on
    audio.place(out, _boom(2.6, 120, 32, 9, .8), full, gain=1.0)
    chords = [(0.0, ["A2", "E3"]), (wave, ["A2", "E3", "C#4"]), (full, ["A2", "E3", "A3", "C#4", "E4"])]
    out += audio.pad(duration + .01, chords, swell_at=wave)[:n] * 1.7
    for i, nm in enumerate(["A3", "C#4", "E4", "A4", "C#5", "E5"]):
        audio.place(out, _pluck(audio.hz(nm), 2.8, .4), full, pan=-.6 + .24 * i, gain=.17)
    # three reviewers switch on, one after another, then the scan passes down the tower
    for i, nm in enumerate(["E4", "A4", "C#5"]):
        at = ev[f"review_{i + 1}"]
        audio.place(out, audio.click(seed=40 + i), at, pan=[-.6, 0, .6][i], gain=.9)
        audio.place(out, _boom(.5, 170, 70, 50 + i, .8), at, pan=[-.4, 0, .4][i], gain=.5)
        audio.place(out, _pluck(audio.hz(nm), 1.5, .3), at, pan=[-.5, 0, .5][i], gain=.17)
    s0 = ev["scan"]; m = (ts >= s0) & (ts < s0 + 1.9); u = (ts[m] - s0) / 1.9
    out[m] += (np.sin(2 * np.pi * np.cumsum(880 * 2 ** (-1.0 * u)) / SR) * np.sin(np.pi * u) ** .7 * .028 + _band(m.sum(), 1800, 6000, 60) * np.sin(np.pi * u) * .03)[:, None]
    audio.place(out, _boom(1.8, 110, 41, 61, .4), 15.7, gain=.7)
    for i, nm in enumerate(["A3", "C#4", "E4", "A4"]):
        audio.place(out, _pluck(audio.hz(nm), 2.6, .4), 15.7, pan=-.45 + .3 * i, gain=.17)
    out = audio.reverb(out, rt=1.5, mix=.16)
    # a held breath before the three big hits, so each one lands on its frame
    for at in (ign, full, 15.7):
        i = int(at * SR); k = int(.13 * SR); r = int(.07 * SR)
        out[i - k:i - k + r] *= np.linspace(1, .05, r)[:, None]; out[i - k + r:i] *= .05
        c = _band(int(.03 * SR), 1200, 9000, 70) * np.exp(-np.arange(int(.03 * SR)) / (.006 * SR))
        audio.place(out, c, at, gain=.4)
    return out * np.clip((duration - ts) / .9, 0, 1)[:, None]
