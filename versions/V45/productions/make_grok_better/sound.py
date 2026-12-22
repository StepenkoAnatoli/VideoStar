"""Trailer score, effects and narration, built in code. Every hit sits on the frame of its cut."""
from __future__ import annotations
import os
import numpy as np
from videostar import audio

SR = audio.SR
HERE = os.path.dirname(os.path.abspath(__file__))
R = np.random.default_rng


def T(d): return np.arange(int(d * SR)) / SR
def band(n, lo, hi, seed):
    x = audio._fft_band(R(seed).standard_normal(int(n)), lo, hi); return x / (np.abs(x).max() + 1e-9)
def env(t, a, d, r): return np.clip(t / a, 0, 1) * np.exp(-np.clip(t - a, 0, None) / d) * np.clip((t[-1] - t) / r, 0, 1)
def f_(n): return audio.hz(n)


def tone(f, t, cut, det=(-.08, 0, .09), roll=.9, vib=0., seed=0, kmax=48):
    """Bowed or blown tone: harmonics that open and close with cut (in hertz, per sample)."""
    out = np.zeros(len(t)); g = R(seed)
    for d in det:
        ph0 = 2 * np.pi * (f * 2 ** (d / 12)) * t + vib * np.sin(2 * np.pi * 5.3 * t + g.random() * 6)
        for k in range(1, min(kmax, int(9000 / f)) + 1):
            out += np.sin(k * ph0 + g.random() * 6.28) * k ** -roll * np.exp(-(k * f / cut) ** 1.4)
    return out / (len(det) * 2.2)


def braam(notes, d=2.6, seed=0, open_=1700):
    t = T(d); cut = 180 + open_ * np.clip(t / .07, 0, 1) * np.exp(-t / (d * .32))
    x = sum(tone(f_(n), t, cut, (-.13, -.05, .04, .12), .62, .02, seed + i, 60) * (1.25 if i < 2 else .8) for i, n in enumerate(notes))
    x = np.tanh(x * 1.9) * (1 + .10 * np.sin(2 * np.pi * 27 * t) * np.exp(-t * 2))
    return x * env(t, .018, d * .62, .5) * .55


def taiko(seed=0, f=62, d=1.1, hard=1.):
    t = T(d); p = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t * 38))) / SR
    x = np.sin(p) * np.exp(-t * 5) + .5 * np.sin(1.59 * p) * np.exp(-t * 11)
    x += hard * (.75 * band(len(t), 160, 1400, seed) * np.exp(-t * 34) + .28 * band(len(t), 2000, 8000, seed + 1) * np.exp(-t * 80)); return x * np.clip(t / .001, 0, 1) * .8


def impact(seed=0, d=4., low=31):
    t = T(d); p = 2 * np.pi * np.cumsum(low * (1 + 3.2 * np.exp(-t * 16))) / SR
    x = 1.25 * np.sin(p) * np.exp(-t * 1.35) + .9 * band(len(t), 40, 900, seed) * np.exp(-t * 5.5) + .42 * band(len(t), 1200, 9000, seed + 1) * np.exp(-t * 19)
    return np.tanh(x * 1.5) * np.clip(t / .0012, 0, 1)


def thunder(seed, d=4.5):
    t = T(d); g = R(seed); e = np.zeros(len(t))
    for at, a, dc in [(0, 1, .22), (.16, .7, .4), (.45, .8, .6), (1.0, .5, .9), (1.7, .35, 1.1)]:
        q = t - at; e += np.where(q > 0, a * np.exp(-q / dc) * np.clip(q / .01, 0, 1), 0)
    return (band(len(t), 25, 240, seed) * e + .5 * band(len(t), 200, 3000, seed + 1) * np.exp(-t * 7) * np.clip(t / .002, 0, 1)) * .95


def spic(f, d=.24, seed=0, bright=2600):
    t = T(d); return tone(f, t, 300 + bright * np.exp(-t * 16), (-.10, -.03, .05, .11), .85, .01, seed, 30) * np.clip(t / .008, 0, 1) * np.exp(-t * 9) * np.clip((d - t) / .03, 0, 1)


def choir(notes, d, seed=0):
    t = T(d); out = np.zeros(len(t)); g = R(seed)
    for n in notes:
        for v in range(4):
            f = f_(n) * 2 ** (g.normal(0, .07) / 12); ph = 2 * np.pi * f * t + .10 * np.sin(2 * np.pi * (4.7 + g.random()) * t + g.random() * 6) * np.clip(t, 0, 1)
            for k in range(1, int(3600 / f) + 1):
                h = k * f; w = sum(a * np.exp(-((h - c) / b) ** 2) for c, b, a in ((660, 170, 1), (1120, 190, .6), (2850, 350, .20))) + .05
                out += np.sin(k * ph + g.random() * 6.28) * w / k ** .35
    return out / (len(notes) * 9) * np.clip(t / .35, 0, 1) * np.clip((d - t) / .8, 0, 1)


def strings(n, d, seed=0, cut=2600):
    t = T(d); return tone(f_(n), t, np.full(len(t), float(cut)), (-.12, -.04, .05, .13), .95, .07, seed, 28) * np.clip(t / .12, 0, 1) * np.clip((d - t) / .25, 0, 1)


def piano(n, d=3.2):
    f = f_(n); t = T(d); return sum(np.sin(2 * np.pi * f * k * (1 + .0004 * k * k) * t) * k ** -1.35 * np.exp(-t * (.9 + .55 * k)) for k in range(1, 12)) * np.clip(t / .003, 0, 1) * np.clip((d - t) / .3, 0, 1) * .5


def riser(d, lo=300, hi=7000, seed=0):
    t = T(d); u = t / d; x = np.zeros(len(t))
    for i in range(7):
        c = lo * (hi / lo) ** (i / 6); x += band(len(t), c * .7, c * 1.4, seed + i) * np.exp(-((u * 6 - i) / 1.5) ** 2)
    s = np.sin(2 * np.pi * np.cumsum(f_("D3") * 2 ** (2 * u ** 1.5)) / SR) + .6 * np.sin(2 * np.pi * np.cumsum(f_("D3") * 1.007 * 2 ** (2 * u ** 1.5)) / SR)
    return (x * .55 + .16 * s) * u ** 2.2


def hall(x, rt=3.2, mix=.24, seed=5):
    n = int(rt * SR); t = np.arange(n) / SR; o = []
    for c in range(2):
        w = R(seed + c).standard_normal(n); ir = audio._fft_band(w, 120, 5200) * np.exp(-6.9 * t / rt) + .5 * audio._fft_band(w, 120, 1500) * np.exp(-4.6 * t / rt); ir *= np.clip(t / .018, 0, 1); ir /= np.sqrt((ir ** 2).sum())
        m = len(x) + n; o.append(np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(ir, m), m)[:len(x)])
    return x * (1 - mix * .4) + np.stack(o, 1) * mix


def design(film, tel, duration):
    n = int(round(duration * SR)); ts = np.arange(n) / SR; put = audio.place
    mus, fx, vo = np.zeros((n, 2)), np.zeros((n, 2)), np.zeros((n, 2))
    at, s = {}, 0.
    for q in film["shots"]: at[q["id"]] = s; s += q["duration"]
    ev = {e["id"]: r["t"] + e.get("dt", 0.) for r in tel for e in r.get("events", [])}
    G, C, V, I, K, W, Y, Q, H, X = (at[k] for k in ("gpt", "claude", "river", "ignite", "chip", "row", "city", "review", "hero", "card")); hit = ev["ignite"]

    # weather: rain that belongs to each place
    rn = np.stack([band(n, 900, 9500, 11), band(n, 900, 9500, 12)], 1) * .055 + np.stack([band(n, 200, 1200, 13), band(n, 200, 1200, 14)], 1) * .03
    lvl = np.interp(ts, [0, .1, G, V, V + 3.8, I, hit, K - .3, K, Q - .02, Q, Q + .5, H - .02, H, X - .02, X], [0, .9, 1, 1.2, 1.5, .5, 1.6, .7, 0, 0, .0, .10, .12, .9, .7, 0]); fx += rn * lvl[:, None]
    wind = band(n, 90, 420, 15) * (.5 + .5 * np.sin(2 * np.pi * .13 * ts)) * .10; fx += (wind * np.interp(ts, [0, G, K, K + .1, Y, Y + 1, Q, Q + .1, H, X, X + .2], [1, 1, .6, 0, 0, .8, .8, .1, .8, .7, 0]))[:, None]
    put(fx, thunder(21), ev["strike1"], pan=-.4, gain=.75); put(fx, thunder(23), ev["elon"], pan=.35, gain=.95)

    # act one: a drone, one word, two machines
    d = T(G + .6); dr = tone(f_("D1"), d, 150 + 120 * np.clip(d / 4, 0, 1), (-.1, 0, .1), .7, 0, 3, 14) * np.clip(d / 1.2, 0, 1) * np.clip((d[-1] - d) / .6, 0, 1); put(mus, dr, 0, gain=.42)
    put(mus, impact(31), ev["elon"], gain=.60); put(mus, braam(["D1", "D2", "A2"], 2.2, 40, 900), ev["elon"], gain=.42)
    for t0, nn, sd, pn in ((G, ["D1", "D2", "A2", "D3", "F3"], 50, -.12), (C, ["Bb0" if False else "A#0", "A#1", "F2", "A#2", "D3"], 60, .12)):
        put(mus, impact(sd), t0, gain=.72); put(mus, braam(nn, 2.6, sd), t0, pan=pn, gain=.80)
    put(fx, riser(1.0, 400, 6000, 70), G - 1.0, gain=.30); put(fx, riser(1.2, 300, 4000, 75), C - 1.2, gain=.22)
    # the machine climbs: a rising electric whine with it
    t = T(1.6); put(fx, np.sin(2 * np.pi * np.cumsum(90 * 2 ** (2.3 * (t / 1.6) ** .8)) / SR) * env(t, .1, 2, .4) * .16, G, pan=-.1)

    # the engine: string ostinato and drums, building through the river, back for the city and the end
    def ost(a, b, root, dens, g0, g1, seed):
        st = .125 if dens == 2 else .25; i = 0; t0 = a; pat = [0, 0, 12, 0, 7, 0, 12, 3]
        while t0 < b - .02:
            u = (t0 - a) / (b - a); r = root[min(len(root) - 1, int(u * len(root)))]; q = pat[i % 8]
            f = f_(r) * 2 ** (q / 12); g = (g0 + (g1 - g0) * u) * (1.25 if i % 4 == 0 else .85)
            put(mus, spic(f, .26, seed + i % 7, 1800 + 2600 * u) + .55 * spic(f / 2, .26, seed + 9 + i % 7, 1200), t0, pan=-.35 if i % 2 else .35, gain=g); t0 += st; i += 1
    ost(G, V, ["D3", "D3", "A#2", "A#2"], 1, .30, .52, 100)
    ost(V, I - .12, ["D3", "F3", "G3", "A3"], 2, .34, .95, 200)
    for i in range(16):
        t0 = V + i * .25
        if i % 2 == 0 or i > 9: put(mus, taiko(300 + i, 58 + (i % 4) * 5, hard=.7 + i * .03), t0, pan=.3 * np.sin(i * 1.7), gain=.26 + .045 * i)
    for i, (nn, t0) in enumerate(((["D2", "A2", "D3"], V), (["F2", "C3", "F3"], V + 1), (["G2", "D3", "G3"], V + 2), (["A2", "E3", "A3"], V + 3))):
        put(mus, sum(strings(m, 1.25 if i < 3 else .95, 400 + i * 5 + j, 1400 + 500 * i) for j, m in enumerate(nn)), t0, gain=.34 + .13 * i)
    put(fx, riser(4 - .12, 200, 9000, 80), V, gain=.75)
    for i in range(15):   # pylons rush past, closer together as the lens speeds up
        t0 = V + 4 * ((i + 1) / 16) ** .62; w = T(.22); put(fx, band(len(w), 200, 2600, 500 + i) * np.sin(np.pi * w / .22) ** 2, t0 - .11, pan=(-1) ** i * .85, gain=.10 + .012 * i)

    # it hangs, then it splits open
    t = T(.42); put(fx, (np.sign(np.sin(2 * np.pi * 50 * t)) * .3 + band(len(t), 900, 6000, 90)) * (np.sin(2 * np.pi * 13 * t) > 0) * .10, I + .02)
    put(mus, impact(91, 4.2, 28), hit, gain=1.15); put(mus, braam(["D1", "D2", "A2", "D3", "A3", "D4"], 1.5, 92, 3200), hit, gain=.80); put(mus, choir(["D3", "A3", "D4", "F4"], 1.45, 93), hit, gain=.62)

    # small and close: a relay, a glassy bloom, then the row
    put(fx, audio.click(95), ev["chip"], gain=1.0)
    for j, m in enumerate(["D5", "A5", "D6", "F6"]): put(mus, piano(m, 1.6) * .8, ev["chip"] + .045 * j, pan=-.5 + .33 * j, gain=.24)
    t = T(1.2); put(fx, tone(110, t, np.full(len(t), 700.), (-.05, .05), .8, 0, 96, 12) * np.clip(t / .3, 0, 1) * np.clip((1.2 - t) / .3, 0, 1), ev["chip"], gain=.12)
    put(mus, impact(97, 1.6), W, gain=.55); put(mus, taiko(98), W + .5, gain=.42); put(mus, taiko(99), W + 1.0, gain=.5); put(mus, taiko(100, 70), W + 1.25, gain=.55); put(mus, taiko(101, 74), W + 1.375, gain=.6)
    put(fx, riser(1.42, 300, 9000, 110), W, gain=.70)
    for i in range(22): put(fx, audio.click(600 + i), W + .05 + 1.4 * (i / 22) ** .7, pan=.7 * np.sin(i * 2.1), gain=.10 + .012 * i)

    # act two in full voice: the city
    ost(Y, Q - .1, ["D3", "A#2", "F3", "C3"], 2, .72, .98, 700); beat = 4.5 / 4
    for i, (b, mid, top) in enumerate(((["D1", "D2", "A2"], ["D3", "F3", "A3"], "A4"), (["A#0", "A#1", "F2"], ["D3", "F3", "A#3"], "A#4"), (["F1", "F2", "C3"], ["C3", "F3", "A3"], "C5"), (["C1", "C2", "G2"], ["C3", "E3", "G3"], "E5"))):
        t0 = Y + i * beat; put(mus, braam(b, 1.5, 720 + i * 9, 2200), t0, gain=.85 + .08 * i); put(mus, sum(strings(m, beat + .18, 760 + i * 7 + j, 2600) for j, m in enumerate(mid)), t0, gain=.42 + .06 * i)
        put(mus, strings(top, beat + .2, 790 + i, 4200) + .6 * strings(top, beat + .2, 795 + i, 3000), t0, gain=.55 + .08 * i); put(mus, choir(mid, beat + .3, 800 + i), t0, gain=.85 + .1 * i)
    put(mus, impact(820, 3.4), Y, gain=1.0)
    for i in range(18): put(mus, taiko(830 + i, 60 + (i % 3) * 7), Y + i * .25, pan=.35 * np.sin(i * 1.3), gain=(.62 if i % 4 == 0 else .38) * (1 + .03 * i))

    # quiet: the reviewers
    for t0, m, g in ((.0, "D3", .5), (.02, "A3", .34), (1.25, "F4", .36), (1.75, "E4", .34), (2.75, "D4", .4), (2.77, "A#2", .5), (3.75, "C4", .32), (4.1, "A3", .3)): put(mus, piano(m, 3.4), Q + t0, pan=.15 * np.sin(t0 * 5), gain=g * .62)
    put(mus, strings("D4", 4.6, 850, 900) + .8 * strings("A3", 4.6, 851, 900), Q + .2, gain=.055)
    for i in (1, 2, 3): put(fx, audio.click(860 + i), ev[f"tab{i}"], pan=[-.35, -.1, .3][i - 1], gain=.42); put(fx, np.sin(2 * np.pi * 1480 * T(.10)) * np.exp(-T(.10) * 40), ev[f"tab{i}"], pan=[-.35, -.1, .3][i - 1], gain=.07)
    put(fx, impact(870, 2.2)[::-1], H - 2.2, gain=.36); put(fx, riser(1.8, 300, 9000, 880), H - 1.8, gain=.62)

    # everything on
    put(mus, impact(900, 4.4, 29), H, gain=1.2); ost(H, X - .5, ["D3", "A#2", "F3", "A2"], 2, .80, 1.05, 910); beat = 1.0
    for i, (b, mid, top) in enumerate(((["D1", "D2", "A2"], ["D3", "A3", "D4", "F4"], "D5"), (["A#0", "A#1", "F2"], ["D3", "A#3", "D4", "F4"], "F5"), (["F1", "F2", "C3"], ["F3", "A3", "C4", "F4"], "A5"), (["A0", "A1", "E2"], ["E3", "A3", "C#4", "E4"], "E5"))):
        t0 = H + i; put(mus, braam(b, 1.3, 920 + i * 9, 2800), t0, gain=.92 + .08 * i); put(mus, sum(strings(m, 1.15, 960 + i * 7 + j, 3000) for j, m in enumerate(mid)), t0, gain=.46)
        put(mus, strings(top, 1.15, 990 + i, 4600) + .7 * strings(top, 1.15, 995 + i, 3600), t0, gain=.66 + .06 * i); put(mus, choir(mid, 1.3, 1000 + i), t0, gain=1.15)
    for i in range(16): put(mus, taiko(1030 + i, 58 + (i % 3) * 8), H + i * .25, pan=.35 * np.sin(i * 1.3), gain=(.70 if i % 4 == 0 else .42) * (1 + .03 * i))
    # black: one last hit, and it rings
    put(mus, impact(1060, 3.5, 27), X, gain=1.15); put(mus, braam(["D1", "D2", "A2", "D3"], 3.2, 1061, 1300), X, gain=.62)
    for j, m in enumerate(["D3", "A3", "D4", "F#4"]): put(mus, piano(m, 3.4), X + 1.0 + .03 * j, gain=.24)

    # a held breath before the big cuts
    for h, k in ((G, .10), (hit, .42), (Y, .10), (H, .12), (X, .45)):
        i = int(h * SR); w = int(k * SR); r = int(.05 * SR); g = np.ones(w) * .05; g[:r] = np.linspace(1, .05, r)
        for b in (mus, fx): b[i - w:i] *= g[:, None]
    mus = hall(mus, 3.0, .26, 5); fx = hall(fx, 2.2, .14, 8)

    # the narrator
    import soundfile as sf
    for name, t0, g in (("elon", ev["elon"] + .12, 1.), ("gpt", G + .22, 1.), ("claude", C + .22, 1.), ("learn", V + .35, 1.), ("give", W + .10, 1.), ("millions", Y + .15, 1.05), ("review", Q + .55, .9), ("indep", Q + 2.85, .92), ("better", H + .95, 1.08), ("happen", X + .25, 1.)):
        x, sr = sf.read(os.path.join(HERE, "vo", name + ".wav")); x = audio._fft_band(x, 70, 12000); x = x + .45 * audio._fft_band(x, 80, 220) + .25 * audio._fft_band(x, 2500, 6000)
        x = np.tanh(x / (np.abs(x).max() + 1e-9) * 2.2); put(vo, x, t0, gain=.62 * g)
    lev = np.abs(vo).max(1); w = int(.06 * SR); lev = np.convolve(lev, np.ones(w) / w, "same"); lev = np.convolve(np.clip(lev / .12, 0, 1), np.ones(int(.12 * SR)) / int(.12 * SR), "same")
    vo = hall(vo, 1.9, .13, 11); duck = 1 - .50 * np.clip(lev, 0, 1)
    out = np.tanh((mus * .62 + fx * .62) * 1.05) * duck[:, None] + vo
    return out * np.clip((duration - ts) / .7, 0, 1)[:, None]
