"""Sounds made from nothing: steel, armour, feet, breath, drums, strings, light. 48 kHz, stereo where it says so.

The models were measured against recordings of real steel (V48/README.md); no recording is used."""
from __future__ import annotations
import os, wave
import numpy as np
from scipy import signal

SR = 48000
lin = lambda d: 10 ** (d / 20)


# ---------------------------------------------------------------- small tools
def write(path: str, x: np.ndarray) -> None:
    x = np.asarray(x, float)
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    assert np.abs(x).max() <= 1, "passes full scale"
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.round(x * 32767).astype("<i2").tobytes())


def read(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()) / 32767


def bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    """Butterworth band (lo <= 0: low-pass, hi >= 23 kHz: high-pass), causal."""
    if lo <= 0:
        sos = signal.butter(order, hi, "lp", fs=SR, output="sos")
    elif hi >= 23000:
        sos = signal.butter(order, lo, "hp", fs=SR, output="sos")
    else:
        sos = signal.butter(order, [lo, hi], "bp", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def peak_eq(x, f0, gain_db, q=1.0):
    """RBJ peaking filter."""
    a, w = 10 ** (gain_db / 40), 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = [1 + al * a, -2 * np.cos(w), 1 - al * a]
    c = [1 + al / a, -2 * np.cos(w), 1 - al / a]
    return signal.lfilter(np.array(b) / c[0], np.array(c) / c[0], x, axis=0)


def shelf(x, f0, gain_db, high=False):
    """RBJ shelf, slope 1."""
    a, w = 10 ** (gain_db / 40), 2 * np.pi * f0 / SR
    cs, al = np.cos(w), np.sin(w) / 2 * np.sqrt(2)
    s = -1 if high else 1
    b = [a * ((a + 1) - s * (a - 1) * cs + 2 * np.sqrt(a) * al), s * 2 * a * ((a - 1) - s * (a + 1) * cs), a * ((a + 1) - s * (a - 1) * cs - 2 * np.sqrt(a) * al)]
    c = [(a + 1) + s * (a - 1) * cs + 2 * np.sqrt(a) * al, -s * 2 * ((a - 1) + s * (a + 1) * cs), (a + 1) + s * (a - 1) * cs - 2 * np.sqrt(a) * al]
    return signal.lfilter(np.array(b) / c[0], np.array(c) / c[0], x, axis=0)


def norm(x: np.ndarray, peak: float = 1.0) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-12) * peak


def follow(x: np.ndarray, att_ms: float, rel_ms: float, step: int = 16) -> np.ndarray:
    """Envelope with its own attack and release, worked out at SR/step and laid back over the samples."""
    m = np.abs(x).reshape(len(x), -1).max(1)
    pad = (-len(m)) % step
    blocks = np.pad(m, (0, pad)).reshape(-1, step).max(1)
    a, r = np.exp(-step / (SR * att_ms / 1000)), np.exp(-step / (SR * rel_ms / 1000))
    out, e = np.empty(len(blocks)), 0.0
    for i, v in enumerate(blocks):
        e = a * e + (1 - a) * v if v > e else r * e + (1 - r) * v
        out[i] = e
    return np.interp(np.arange(len(m)), np.arange(len(blocks)) * step + step / 2, out)


def place(out: np.ndarray, x: np.ndarray, at: float, gain_db: float = 0.0, pan: float = 0.0) -> None:
    """Add x (mono or stereo) into the stereo track at a time in seconds; pan -1..1, equal power."""
    i = int(round(at * SR))
    x = x[:max(0, len(out) - i)]
    if x.ndim == 1:
        th = (pan + 1) * np.pi / 4
        x = np.stack([x * np.cos(th), x * np.sin(th)], 1) * np.sqrt(2)
    out[i:i + len(x)] += x * lin(gain_db)


# ---------------------------------------------------------------- the place
def room_ir(rt: float, pre: float, seed: int, lo: float = 300, hi: float = 7000, taps=(13, 19, 29, 37, 53, 71)) -> np.ndarray:
    """A stone hall as a stereo impulse response WITHOUT the direct sound: six early reflections, then a noise tail
    that dies faster at the top (rt at 300-1000 Hz, 0.75 rt at 1-3 kHz, 0.45 rt above), starting `pre` seconds late."""
    n = int((pre + rt * 1.15 + .1) * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for c in range(2):
        g = np.random.default_rng(seed + c)
        w = g.standard_normal(n)
        tail = sum(bp(w, a, b) * np.exp(-6.91 * t / (rt * k)) for a, b, k in ((lo, 1000, 1), (1000, 3000, .75), (3000, hi, .45)))
        tail = np.roll(tail * np.clip(t / .03, 0, 1), int(pre * SR))
        tail[:int(pre * SR)] = 0
        tail /= np.sqrt((tail ** 2).sum())
        for k, ms in enumerate(taps):
            ms = ms * (1.0 if c == 0 else 1.09) + pre * 1000 * .5
            ir[int(ms / 1000 * SR), c] += (-1) ** (k + c) * lin(-5 - 1.6 * k) * .55
        ir[:, c] += tail
    return ir / np.sqrt((ir ** 2).sum(0).mean())                      # unit energy: wet_db below is then exact for a click


def in_room(dry: np.ndarray, ir: np.ndarray, wet_db: float, duck_db: float = 0.0, send: np.ndarray | None = None) -> np.ndarray:
    """dry (stereo) plus the room. duck_db < 0: the room is held down by that much while the dry sound is present and
    comes up in 250 ms when it stops, so the words stay clear and the size is heard in the gaps."""
    tail = np.zeros((len(ir), 2))
    x = np.concatenate([dry, tail])
    to_room = x if send is None else x * np.concatenate([send, np.zeros(len(tail))])[:, None]      # send: how much of each moment goes to the room
    wet = np.stack([signal.fftconvolve(to_room[:, c], ir[:, c])[:len(x)] for c in range(2)], 1) * lin(wet_db)
    if duck_db:
        e = follow(x.mean(1), 5, 250)
        wet *= (1 - (1 - lin(duck_db)) * np.clip(e / (.25 * e.max() + 1e-9), 0, 1))[:, None]
    return x + wet


# ---------------------------------------------------------------- steel
def bar_modes(f1: float, pos: float, t60_low: float, t60_high: float, g, n0: int = 5, n1: int = 31):
    """Bending modes of a free steel bar: f_n = f1 ((2n+1)/3)^2, so they lie wide apart low down and crowd together
    upwards, which is what tells a blade from a bell. pos: where along the blade it is struck (0..1), which decides
    how much of each mode there is. Each mode has a twin a few hertz away, so the ring shimmers."""
    n = np.arange(n0, n1)
    f = f1 * ((2 * n + 1) / 3.0) ** 2 * (1 + g.normal(0, .008, len(n)))
    keep = f < 16000
    n, f = n[keep], f[keep]
    a = (np.abs(np.sin((n + 1) * np.pi * pos)) + .12) * (f / (f + 900.0)) / (1 + (f / 9000.0) ** 2) * g.uniform(.45, 1, len(f))
    t60 = t60_low * (t60_high / t60_low) ** (np.log(f / 400) / np.log(16000 / 400)).clip(0, 1)
    return f, a, t60


def ring(f, a, t60, dur: float, g, width: float = .5) -> np.ndarray:
    """The impulse response of those modes, stereo: every mode and its twin sit at a place of their own."""
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros((len(t), 2))
    for fi, ai, ti in zip(f, a, t60):
        for fj, aj in ((fi, ai), (fi * (1 + g.uniform(.0008, .0035)), ai * .6)):
            s = aj * np.exp(-6.91 * t / (ti * g.uniform(.85, 1.15))) * np.sin(2 * np.pi * fj * t + g.uniform(0, 6.28))
            th = (g.uniform(-width, width) + 1) * np.pi / 4
            out[:, 0] += s * np.cos(th); out[:, 1] += s * np.sin(th)
    return out


def contact(g, hard_ms: float = .2, bounces: int = 4, scrape_db: float = -15, scrape_ms: float = 45, n: float = .35) -> np.ndarray:
    """What the steel is excited with: one hard contact 0.2 ms long (energy up to 15 kHz and more), the edges
    chattering 2-7 ms apart as they bite, then a short stick-slip scrape as the blades slide."""
    e = np.zeros(int(n * SR))
    w = int(hard_ms / 1000 * SR)
    e[:w] = np.sin(np.pi * np.arange(w) / w)
    at = 0.0
    for k in range(bounces):
        at += g.uniform(.002, .007)
        i = int(at * SR)
        e[i:i + w] += (-1) ** k * .5 ** (k + 1) * g.uniform(.6, 1) * np.sin(np.pi * np.arange(w) / w)
    t = np.arange(len(e)) / SR
    rate = 1400 * np.exp(-t / .12) + 500                                # the slip slows as the blades part
    ph = np.cumsum(rate * (1 + .35 * g.standard_normal(len(t)))) / SR
    teeth = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    grit = bp(teeth * g.uniform(.4, 1, len(t)) + .25 * g.standard_normal(len(t)), 2500, 12000)
    env = np.clip((t - .006) / .014, 0, 1) * np.exp(-(t - .02).clip(0) / (scrape_ms / 1000))
    return e + norm(grit * env) * lin(scrape_db)


def whoosh(g, d: float = .24, lo: float = 450, hi: float = 3800, end_gap: float = .012) -> np.ndarray:
    """The blade through the air before the blow: noise whose pitch climbs, loudest 45 ms before the end, and cut
    12 ms before the steel meets, so that the ear gets a hole just before the hit."""
    n = int(d * SR)
    t, x = np.arange(n) / SR, g.standard_normal(n)
    out, cs = np.zeros(n), np.geomspace(lo, hi, 7)
    for i, c in enumerate(cs):
        out += bp(x, c * .75, c * 1.33) * np.exp(-((t / d - (.35 + .5 * i / 6)) / .17) ** 2)
    env = np.clip(t / .05, 0, 1) ** 2 * np.clip((d - end_gap - t) / .006, 0, 1)
    out = norm(out * env)
    th = np.linspace(.2, 1.35, n)                                       # it crosses from left to right
    return np.stack([out * np.cos(th), out * np.sin(th)], 1)


def knock(g, lo: float, hi: float, tau_ms: float, thump=(150, 65, 12, 32)) -> np.ndarray:
    """The weight of a blow: a noise knock that a phone can play (it lies above 180 Hz), and under it a falling
    thump (from, to hertz; fall and decay in ms) for speakers that reach down."""
    t = np.arange(int(.25 * SR)) / SR
    k = norm(bp(g.standard_normal(len(t)), lo, hi) * np.clip(t / .0015, 0, 1) * np.exp(-t / (tau_ms / 1000)))
    f0, f1, fall, dec = thump
    th = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / (fall / 1000))) / SR) * np.exp(-t / (dec / 1000))
    return k + lin(-3) * th


HALL = room_ir(1.3, .022, 7)           # the fight's place: stone, RT60 1.3 s, the tail starts 22 ms late


def clash(seed: int = 1, hall: bool = True, pre: float = .25) -> np.ndarray:
    """One sword blow, blade on blade; the steel meets `pre` seconds into the returned sound.

    layer                              level (peak, dB re the hit)   starts (ms re the hit)   length
    whoosh 450 -> 3,800 Hz                     -12                   -240 .. -12               228 ms
    tick: the contact itself, 3-14 kHz          -4                     0                        3 ms
    blade A rings (struck 0.31 along)           -5                     0                        T60 0.9 s at 400 Hz, 0.28 s at 16 kHz
    blade B, held and choked (0.62 along)       -9                     0                        T60 0.22 s -> 0.07 s
    scrape of the edges, 2.5-12 kHz            -15 (inside A and B)   +6, loudest +20          tau 45 ms
    knock 180-650 Hz + thump 150 -> 65 Hz       -7                     0                        tau 12 ms / 32 ms
    stone hall, RT60 1.3 s, 300 Hz-7 kHz       -15 (energy)           +22 (early from +17)
    """
    g = np.random.default_rng(seed)
    base = g.uniform(.92, 1.08)                                         # no two blows at the same pitch
    exc = contact(g)
    a = ring(*bar_modes(31.0 * base, g.uniform(.27, .36), .9, .28, g), 1.5, g)
    b = ring(*bar_modes(36.5 * base, g.uniform(.55, .68), .22, .07, g), .5, g)
    con = lambda ir: np.stack([signal.fftconvolve(exc, ir[:, c]) for c in range(2)], 1)
    out = np.zeros((int((pre + 1.9) * SR), 2))
    place(out, whoosh(g), pre - .24, -12)
    place(out, norm(con(a)), pre, -5)
    place(out, norm(con(b)), pre, -9)
    place(out, norm(bp(exc[:int(.003 * SR)], 3000, 14000)), pre, -4)
    place(out, norm(knock(g, 180, 650, 12)), pre, -7)
    hit = slice(int(pre * SR), int((pre + .03) * SR))                    # density on the first 30 ms only: a soft clip
    out[hit] = np.tanh(out[hit] * 1.4) / np.tanh(1.4)
    out = norm(out, .89)
    return norm(in_room(out, HALL, -15), .89) if hall else out


def armour(seed: int = 2, hall: bool = True, pre: float = .25) -> np.ndarray:
    """A blade landing on plate with a body in it. The plate has many close, short modes (padded steel does not sing);
    the weight comes from the knock; buckles and mail answer 25-140 ms later.

    whoosh -12 dB (-220 ms) | plate modes 280-5,200 Hz, T60 60-220 ms, 0 dB | blade ring -11 dB, T60 0.5 s |
    knock 90-420 Hz tau 28 ms + thump 120 -> 48 Hz, -2 dB | 5-9 rattles of 1 ms at 2-9 kHz, -17 dB, +25..+140 ms"""
    g = np.random.default_rng(seed)
    f = np.sort(np.exp(g.uniform(np.log(280), np.log(5200), 34)))
    amp, t60 = g.uniform(.3, 1, 34) / (1 + (f / 3000) ** 2), g.uniform(.06, .22, 34) * (1 - .5 * (f / 5200))
    exc = contact(g, hard_ms=.6, bounces=2, scrape_db=-22, scrape_ms=25)
    plate, blade = ring(f, amp, t60, .5, g, .3), ring(*bar_modes(33.0 * g.uniform(.93, 1.07), .4, .5, .15, g), .8, g)
    con = lambda ir: np.stack([signal.fftconvolve(exc, ir[:, c]) for c in range(2)], 1)
    out = np.zeros((int((pre + 1.9) * SR), 2))
    place(out, whoosh(g, .22, 350, 2800), pre - .22, -12)
    place(out, norm(con(plate)), pre, 0)
    place(out, norm(con(blade)), pre, -11)
    place(out, norm(knock(g, 90, 420, 28, (120, 48, 18, 55))), pre, -2)
    for at in g.uniform(.025, .14, g.integers(5, 10)):
        click = bp(g.standard_normal(96), 2000, 9000) * np.hanning(96)
        place(out, norm(click), pre + at, -17 - 40 * at, g.uniform(-.6, .6))
    hit = slice(int(pre * SR), int((pre + .04) * SR))
    out[hit] = np.tanh(out[hit] * 1.6) / np.tanh(1.6)
    out = norm(out, .89)
    return norm(in_room(out, HALL, -15), .89) if hall else out


# ---------------------------------------------------------------- the voice of an AI king
def compress(x: np.ndarray, thr_db: float, ratio: float, att_ms: float, rel_ms: float, knee_db: float = 6.0) -> np.ndarray:
    """A soft-knee compressor on the peak envelope. No make-up gain."""
    lev = 20 * np.log10(follow(x, att_ms, rel_ms) + 1e-9)
    over = lev - thr_db
    red = np.where(over <= -knee_db / 2, 0, np.where(over >= knee_db / 2, over * (1 - 1 / ratio), (over + knee_db / 2) ** 2 / (2 * knee_db) * (1 - 1 / ratio)))
    return x * (lin(-red) if x.ndim == 1 else lin(-red)[:, None])


def limit(x: np.ndarray, ceil_db: float = -3.0, look_ms: float = 2.0, rel_ms: float = 60.0) -> np.ndarray:
    """A look-ahead limiter: the gain is down before the peak arrives, so nothing is clipped or folded."""
    c, m = lin(ceil_db), np.abs(x).reshape(len(x), -1).max(1)
    need = np.minimum(1, c / np.maximum(m, 1e-9))
    k = int(look_ms / 1000 * SR)
    need = np.minimum.reduce([np.roll(need, -j) for j in range(0, k + 1, max(1, k // 8))])      # the lowest gain needed in the next 2 ms
    r, g, out = np.exp(-1 / (SR * rel_ms / 1000)), 1.0, np.empty(len(need))
    for i, v in enumerate(need):
        g = v if v < g else r * g + (1 - r) * v
        out[i] = g
    out = np.minimum(out, c / np.maximum(m, 1e-9))
    return x * (out if x.ndim == 1 else out[:, None])




# ---------------------------------------------------------------- people, drums, strings, light
def noise(g, n): return g.standard_normal(n)
def secs(n): return np.arange(n) / SR
def step(seed: int) -> np.ndarray:
    """A foot in armour: heel, grit, plates, and the toe a tenth of a second later. Stereo."""
    g = np.random.default_rng(seed); n = int(.5 * SR); t = secs(n); o = np.zeros((n, 2))
    heel = bp(noise(g, n), 60, 200) * np.exp(-t / .030)
    place(o, norm(heel), 0, -1); place(o, norm(bp(noise(g, n), 200, 650) * np.exp(-t / .018)), 0, -5); place(o, norm(bp(noise(g, n), 1500, 6000) * np.exp(-t / .015)), 0, -15)
    place(o, norm(heel) * .5, .10 + g.uniform(0, .02), -5)
    plates = sum(np.sin(2 * np.pi * q * t + g.uniform(0, 6)) * np.exp(-t / g.uniform(.012, .035)) * g.uniform(.3, 1) for q in g.uniform(320, 4200, 22))
    place(o, norm(plates), .012, -11, g.uniform(-.3, .3)); return o
def drum(seed: int, f0: float = 62) -> np.ndarray:
    """A big skin drum: the ratios of a round membrane, and the stick."""
    g = np.random.default_rng(seed); n = int(1.6 * SR); t = secs(n); o = np.zeros(n)
    for r, a, d in ((1, 1, .42), (1.59, .55, .26), (2.14, .4, .18), (2.30, .3, .15), (2.65, .25, .12), (3.6, .2, .08)):
        o += a * np.sin(2 * np.pi * np.cumsum(f0 * r * (1 + .35 * np.exp(-t / .022))) / SR) * np.exp(-t / d)
    return np.tanh(1.1 * (o + bp(noise(g, n), 900, 5000) * np.exp(-t / .006) * .9 + bp(noise(g, n), 180, 600) * np.exp(-t / .03) * 1.3))
def breath(seed: int, out: bool = True, d: float = .5) -> np.ndarray:
    g = np.random.default_rng(seed); n = int(d * SR); t = secs(n) / d
    x = bp(noise(g, n), 300 if out else 700, 2300 if out else 3400) * np.sin(np.pi * t ** (.6 if out else 1.3)) ** 1.5
    k = int(.0019 * SR); y = x.copy(); y[k:] += .6 * x[:-k]; return norm(y)
def string(seed: int, f: float = 220, d: float = 2.2, bright: float = .5) -> np.ndarray:
    """A plucked string."""
    g = np.random.default_rng(seed); n = int(d * SR); m = int(SR / f); x = np.zeros(n)
    x[:m] = signal.lfilter([bright], [1, -(1 - bright)], g.uniform(-1, 1, m))
    return norm(bp(signal.lfilter([1], np.r_[1, np.zeros(m - 1), -.4985, -.4985], x), 60, 9000))
def grind(seed: int, d: float = 1.5) -> np.ndarray:
    """Edge on edge, under load."""
    g = np.random.default_rng(seed); n = int(d * SR); q = secs(n)
    e = np.interp(q, [0, .15, d * .8, d], [.8, .5, 1, 1.1]) * np.clip((.5 + .5 * np.abs(bp(noise(g, n), 3, 18))) / .02, 0, 1.8)
    return norm(bp(noise(g, n), 2100, 8800) * e)
def current(seed: int, d: float = 2.5) -> np.ndarray:
    """Light that runs through steel: sparks that come thicker, and a tone that climbs an octave."""
    g = np.random.default_rng(seed); n = int(d * SR); u = (secs(n) / d) ** 1.6; c = np.zeros(n)
    for at in d * (np.sort(g.uniform(0, 1, int(100 * d))) ** .8):
        i = int(at * SR); w = int(g.uniform(.001, .012) * SR); b = bp(noise(g, max(w, 400)), 1500, 12000)[:w] * g.gamma(1.3, 1); m = min(w, n - i); c[i:i + m] += b[:m]
    tone = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .95 * u)) / SR + f) * v for f, v in ((110, 1), (165, .6), (221, .5), (442, .25), (889, .1))) + .25 * np.sign(np.sin(2 * np.pi * 100 * secs(n)))
    return norm(c) * (.25 + .75 * u) + norm(bp(tone, 60, 4000) * u)
def wind(seed: int, d: float) -> np.ndarray:
    g = np.random.default_rng(seed); n = int(d * SR); t = secs(n)
    return np.stack([norm(bp(noise(g, n), 160, 700) * (1 + .6 * np.sin(2 * np.pi * (.31 * t + c * .25)))) for c in range(2)], 1)
