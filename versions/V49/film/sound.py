"""The sound of a street fight in the rain, made from nothing: fists, wood, water, breath, current, drums, strings.
Every sound belongs to a frame of a take, so it stays on the blow when the cut moves."""
import os, sys
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import synth as P

SR = P.SR; lin = P.lin
STREET = P.room_ir(.75, .016, 21, lo=250, hi=5200, taps=(16, 23, 31, 44, 61, 83))


def start(seed, d):
    n = int(d * SR); return np.random.default_rng(seed), n, np.arange(n) / SR


def noise(g, n, lo, hi): return P.bp(g.standard_normal(n), lo, hi)


def punch(seed, body=0):
    """The weight, the smack of skin (less through clothes), the meat, and the cloth that follows."""
    g, n, t = start(seed, .7); low = np.sin(2 * np.pi * np.cumsum((46 if body else 54) + 130 * np.exp(-t / .014)) / SR) * np.exp(-t / (.10 if body else .075))
    smack = P.norm(noise(g, n, 700 if body else 1100, 3200 if body else 6500) * np.exp(-t / .007) * (1 - np.exp(-t / .0004))); k = int(.011 * SR); again = np.r_[np.zeros(k), smack[:-k]]
    x = P.norm(low) + (.40 if body else .85) * smack + .75 * P.norm(noise(g, n, 160, 900) * np.exp(-t / .032)) + .14 * again + .10 * P.norm(noise(g, n, 500, 2600) * np.exp(-((t - .05) / .05) ** 2))
    return P.norm(np.tanh(1.7 * x))


def splash(seed, big=0):
    d = .55 if big else .28; g, n, t = start(seed, d); x = noise(g, n, 900, 7500) * np.exp(-t / (.10 if big else .045)) * (1 - np.exp(-t / .004))
    for _ in range(26 if big else 9):
        q = np.maximum(t - g.uniform(.02, d * .75), 0); x += .55 * np.sin(2 * np.pi * g.uniform(700, 2600) * q * (1 + q * 9)) * np.exp(-q / .011) * (q > 0) * g.uniform(.3, 1)
    return P.norm(P.norm(x) + .7 * np.sin(2 * np.pi * 78 * t) * np.exp(-t / .03))


def wood(seed, size=1.0):
    """One plank that knocks or breaks: the bending modes of a free bar, short, and the crack of the fibres."""
    g, n, t = start(seed, .45); f = g.uniform(150, 420) / size; x = np.zeros(n)
    for r, a, d in ((1, 1, .055), (2.76, .75, .036), (5.40, .5, .022), (8.93, .3, .014)): x += a * g.uniform(.5, 1) * np.sin(2 * np.pi * f * r * t + g.uniform(0, 6)) * np.exp(-t / d / size ** .5)
    x += 1.1 * noise(g, n, 900, 7000) * np.exp(-t / .005)
    if g.random() < .45:
        for a in g.uniform(0, .05, 7): i = int(a * SR); x[i:] += .8 * noise(g, n, 1500, 9000)[:n - i] * np.exp(-t[:n - i] / .0016)
    return P.norm(x)


def crash(seed, d=1.1, n=34):
    g = np.random.default_rng(seed); o = np.zeros((int((d + .8) * SR), 2)); P.place(o, punch(seed, 1), 0, -2)
    for i, a in enumerate(np.sort(g.exponential(d * .30, int(n)).clip(0, d))): P.place(o, wood(seed * 50 + i, g.uniform(.7, 1.7)), a, -4 - 13 * (a / d) + g.uniform(-5, 3), g.uniform(-.6, .8))
    return o / np.abs(o).max()


def drum(seed, f0=46):
    g, n, t = start(seed, 1.7); o = sum(a * np.sin(2 * np.pi * np.cumsum(f0 * r * (1 + .4 * np.exp(-t / .02))) / SR) * np.exp(-t / d) for r, a, d in ((1, 1, .46), (1.59, .5, .26), (2.14, .35, .17), (2.65, .2, .12)))
    return P.norm(np.tanh(1.2 * (o + noise(g, n, 180, 1600) * np.exp(-t / .014) * .8)))


def volts(seed, d=2.0):
    """Current: a hum with teeth that flutters, and sparks that crackle. It swells and stops."""
    g, n, t = start(seed, d); hum = P.norm(P.bp(signal.sawtooth(2 * np.pi * 100 * t), 280, 5200)); flutter = np.interp(t, np.arange(int(d * 60) + 2) / 60, g.random(int(d * 60) + 2) ** 2.2)
    sparks = signal.lfilter([1], [1, -np.exp(-1 / (.0022 * SR))], (g.random(n) < 60 / SR) * g.uniform(.3, 1, n)) * noise(g, n, 1800, 12000)
    return P.norm((hum * .32 * (.3 + flutter) + .9 * sparks / (np.abs(sparks).max() + 1e-9)) * np.interp(t / d, [0, .12, .9, 1], [.15, .6, 1, 0]))


def grunt(seed, f=105, d=.24):
    """An effort: air pressed through a tight throat."""
    g, n, t = start(seed, d); src = signal.sawtooth(2 * np.pi * np.cumsum(f * (1.16 - .42 * t / d) * (1 + 6e-3 * g.standard_normal(n))) / SR) * .8 + .55 * noise(g, n, 300, 5000); x = np.zeros(n)
    for c, w, a in ((560, 120, 1), (980, 150, .55), (2350, 260, .22), (3300, 400, .10)): x += a * signal.lfilter(*signal.iirpeak(c, c / w, fs=SR), src)
    return P.norm(x * np.sin(np.pi * (t / d) ** .55) ** 1.2)


def rain(n, seed=2):
    """The hiss of the street and the drops that fall near."""
    g = np.random.default_rng(seed); o = np.zeros((n, 2)); t = np.arange(n) / SR; L = n / SR
    for c in range(2):
        q = np.zeros(n); i = g.integers(0, n, int(L * 150)); q[i] = g.uniform(.2, 1, len(i)) ** 3
        o[:, c] = noise(g, n, 900, 9500) * (1 + .12 * np.sin(2 * np.pi * .31 * t + c)) + .7 * noise(g, n, 240, 900) + 4.5 * signal.lfilter([1], [1, -np.exp(-1 / (.0009 * SR))], q) * g.standard_normal(n)
    u = np.arange(int(.05 * SR)) / SR
    for a in g.uniform(0, L, int(L * 5)): P.place(o, np.sin(2 * np.pi * g.uniform(900, 2400) * u * (1 + u * 6)) * np.exp(-u / .008), a, g.uniform(-10, 2), g.uniform(-.9, .9))
    return o / np.sqrt((o ** 2).mean())


# name: (how it is made, what may be set, is it music, does it shake the picture and push the music down: how much)
WHAT = {"punch": (punch, set(), 0, 1.0), "body": (lambda s: punch(s, 1), set(), 0, .8), "crash": (crash, {"d", "n"}, 0, 1.3),
        "splash": (splash, {"big"}, 0, 0), "wood": (wood, {"size"}, 0, 0), "volts": (volts, {"d"}, 0, 0), "grunt": (grunt, {"f", "d"}, 0, 0),
        "breath": (lambda s, d=.5, out=True: P.breath(s, out, d), {"d", "out"}, 0, 0), "whoosh": (lambda s, d=.26: P.norm(P.whoosh(np.random.default_rng(s), d, 300, 3000)), {"d"}, 0, 0), "drum": (drum, {"f0"}, 1, 0)}


# What a number may be: so far the sounds are sounds.
RANGE = {"frame": (0, 81), "at": (-1, 60), "db": (-60, 12), "pan": (-1, 1), "d": (.05, 10), "n": (1, 200), "size": (.2, 5), "f": (40, 600), "f0": (20, 300), "big": (0, 1), "out": (0, 1)}


def put(track, x, at, db, pan):
    """P.place, with sounds of two channels moved to a side too."""
    if np.ndim(x) == 2: x = x * [min(1, 1 - pan), min(1, 1 + pan)]
    P.place(track, x, at, db, pan)


def cues(film):
    """Every sound of the film with its time: [(seconds, what, db, pan, settings)]."""
    from . import plan
    R = []
    for t, c in zip(plan.starts(film), film["cut"]):
        for q in c.get("sound", []):
            if "at" not in q and not c["from"] <= q["frame"] <= c["to"]: continue                      # its picture was cut away, and it goes with it
            at = t + (q["at"] if "at" in q else (q["frame"] - c["from"]) / c.get("fps", plan.FPS))
            R.append((max(0, at), q["what"], q.get("db", -6), q.get("pan", 0), {k: v for k, v in q.items() if k not in ("what", "at", "frame", "db", "pan")}))
    return R


def mix(film, path):
    """The whole track: sounds in the street, two low strings that lean on each other, rain. Returns its length in seconds."""
    from . import plan
    end = plan.starts(film)[-1]; L = end + film.get("tail", 1.25); n = round(L * SR); t = np.arange(n) / SR; fx = np.zeros((n, 2)); mus = np.zeros((n, 2)); duck = np.ones(n)
    for i, (at, what, db, pan, k) in enumerate(cues(film)):
        make, _, music, hit = WHAT[what]; x = make(i + 11, **k); put(mus if music else fx, x, at, db, pan)
        if hit: duck *= 1 - .55 * np.exp(-np.maximum(t - at, 0) / .11) * (t >= at)
    fx = P.in_room(fx, STREET, -11)[:n]
    if film.get("score"):
        e = np.interp(t, *zip(*film["score"])) * (t < end + .2); dr = np.zeros((n, 2))
        for i, (f, a) in enumerate(((43.6, 1), (43.95, 1), (65.4, .6), (87.3, .4), (103.8, .18), (174.6, .08))):
            for c in range(2): dr[:, c] += a * (2 * (np.cumsum(f * (1 + .0022 * np.sin(2 * np.pi * (4.4 + i * .2) * t + c * 1.3 + i))) / SR % 1) - 1)
        for c in range(2): dr[:, c] = P.bp(dr[:, c], 36, 760) * e * (.62 + .38 * np.abs(np.sin(np.pi * t * film.get("beat", 2.5))) ** 6)
        mus += dr / (np.abs(dr).max() + 1e-9) * lin(-11)
    if film.get("high"):
        hi = sum(a * np.sin(2 * np.pi * np.cumsum(f * (1 + .003 * np.sin(2 * np.pi * 5.1 * t + f))) / SR) for f, a in ((587.3, .5), (622.3, .5), (1174.7, .18)))
        mus += (hi * np.interp(t, *zip(*film["high"])) * (t < end + .12) * lin(-23))[:, None]
    m = (P.in_room(mus, P.HALL, -16)[:n]) * duck[:, None] + fx
    if film.get("rain") is not None: m += rain(n) * lin(film["rain"]) * (duck * np.interp(t, [0, end, end + .1, L], [1, 1, .42, 0]))[:, None]
    m *= np.interp(t, [0, .05, L - .35, L], [0, 1, 1, 0])[:, None]; m = signal.sosfiltfilt(signal.butter(2, 30, "hp", fs=SR, output="sos"), m, axis=0)
    P.write(path, P.limit(m * min(lin(4) / (np.abs(m).max() + 1e-9), lin(8)), -1.5)); return L
