"""The cast's voices. Each character has its own Kokoro voice (a blend, a speed, a pitch), and each
line is put in a place: close, near, far down the bridge, inside the lantern's glass, or over the
picture. make() also writes what each mouth does over the film, for the picture to follow.

Kokoro runs on the CPU, with the models in the folder VOICE_MODELS names. V45's director is used for
the speaking and trimming and, in mixdown, for the check that the words survive the mix.
"""
from __future__ import annotations
import json
import os
import sys
import numpy as np
from .spec import lines as film_lines

V45 = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "V45")
if V45 not in sys.path:
    sys.path.append(V45)
from director import sound, voice  # noqa: E402
from director.files import digest  # noqa: E402

SR = sound.SR
MODELS = os.environ.get("VOICE_MODELS", "/home/claude/x/tts")
RATE = 24               # mouth positions a second


def _echo(x: np.ndarray, delay: float, gain: float, lo: float, hi: float) -> np.ndarray:
    out = np.concatenate([x, np.zeros(int(delay * SR))])
    out[int(delay * SR):] += gain * sound.band(x, lo, hi)
    return out


def _room(x: np.ndarray, rt: float, wet: float, seed: int = 21) -> np.ndarray:
    tail = np.concatenate([x, np.zeros(int(rt * SR * 0.8))])
    return sound.hall(np.stack([tail, tail], 1), rt, wet, seed)


def place(x: np.ndarray, where: str) -> np.ndarray:
    """A dry mono voice set in its place, as stereo. The places are this film's: a wet stone bridge over a gorge."""
    x = x / (np.abs(x).max() + 1e-9)
    if where == "far":                    # thirty paces off: thinner, quieter, and the gorge answers after the words are out
        y = sound.band(x, 220, 4200) * 0.7
        y = _echo(_echo(y, 0.38, 0.26, 300, 2200), 0.79, 0.13, 300, 1500)
        return _room(y, 2.8, 0.3)
    if where == "near":                   # a few steps away in the open: a short slap off the parapet
        y = sound.band(x, 110, 7000) * 0.85
        return _room(_echo(y, 0.085, 0.16, 300, 3000), 1.6, 0.16)
    if where == "lantern":                # a small voice in a glass: narrow and ringing
        y = sound.band(x, 380, 6800)
        for d, g in ((0.0011, 0.5), (0.0019, 0.36), (0.0031, 0.22)):
            y = _echo(y, d, g, 900, 6000)
        y = y / (np.abs(y).max() + 1e-9) * 0.8
        return _room(y, 0.5, 0.3, 33)
    if where == "over":                   # laid over the picture: close, with the hall of the gorge under it
        return _room(x + 0.25 * sound.band(x, 80, 220), 2.6, 0.22)
    y = x + 0.3 * sound.band(x, 90, 240)  # close: dry and warm
    return _room(y, 0.9, 0.06)


SHOUT = {"speed": 1.1, "semitones": 1.7}      # a raised voice is faster and higher


def shout(x: np.ndarray) -> np.ndarray:
    """A spoken line pushed towards a shout: the chest taken out, the bite of the voice (1-4 kHz) brought forward,
    and the whole driven until its peaks flatten, as a throat does. The model still only speaks; this is the rest."""
    x = sound.band(x, 190, 9000)
    x = np.tanh(2.0 * x / (np.abs(x).max() + 1e-9))
    x = x + 3.0 * sound.band(x, 1100, 4200)
    x = np.tanh(3.0 * x / (np.abs(x).max() + 1e-9))               # on the warden's first line: twice the share at 1-4 kHz, 7 dB denser
    return x / (np.abs(x).max() + 1e-9)


def mouth(x: np.ndarray) -> dict:
    """What a mouth does while a dry voice sounds, RATE times a second: how open (from loudness) and how wide
    (from how much of the sound is high: s and ee pull the lips wide, oo and oh do not)."""
    n = SR // RATE
    frames = len(x) // n
    seg = x[:frames * n].reshape(frames, n)
    rms = np.sqrt((seg ** 2).mean(1))
    open_ = np.clip(rms / (np.percentile(rms, 92) + 1e-9), 0, 1) ** 0.6
    open_[rms < 0.04 * rms.max()] = 0
    spec = np.abs(np.fft.rfft(seg * np.hanning(n), axis=1))
    f = np.fft.rfftfreq(n, 1 / SR)
    high = spec[:, f > 2500].sum(1) / (spec.sum(1) + 1e-9)
    return {"open": [round(float(v), 2) for v in open_], "wide": [round(float(v), 2) for v in np.clip(high * 2.5, 0, 1)]}


def made_for(spec: dict) -> str:
    """The digest of what the story gives the voices: every line, and the voice of whoever says it."""
    return digest([[l, spec["characters"][l["who"]].get("voice")] for l in film_lines(spec)])


def make(spec: dict, out: str, speak=None) -> dict:
    """Speak every line: out/voice/ID.wav (stereo, in its place), lines.json and mouths.json. Returns
    {"lines": {id: seconds}, "problems": [...]}: a line that runs past its shot, or into the next line."""
    folder = os.path.join(out, "voice")
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(os.path.join(folder, "lines.json")):          # it speaks for the voices before these
        os.unlink(os.path.join(folder, "lines.json"))
    got, mouths, problems, ends = {}, {}, [], []
    for l in film_lines(spec):
        v = spec["characters"][l["who"]]["voice"]
        loud = bool(l.get("shout"))
        opts = {**v, **{k: l[k] for k in ("speed", "blend") if k in l}}
        if loud:
            opts["speed"] = opts.get("speed", 1.0) * SHOUT["speed"]
        speak = speak or voice.kokoro(MODELS)           # not before there is something to say
        x, rate = speak(l.get("say") or l["text"], opts)
        x = voice.trim(np.asarray(x, float).reshape(-1))
        if not len(x) or np.abs(x).max() < 1e-4:
            problems.append(f"{l['id']}: the voice made no sound")
            continue
        x = sound.resample(x, rate * 2 ** ((v.get("semitones", 0) + (SHOUT["semitones"] if loud else 0)) / 12), SR)
        x = x / np.abs(x).max()
        y = place(shout(x) if loud else x, l.get("place", "close"))
        sound.write(os.path.join(folder, l["id"] + ".wav"), y / max(1.0, np.abs(y).max()) * voice.PEAK)
        got[l["id"]] = round(len(x) / SR, 3)
        mouths.setdefault(l["who"], []).append({"at": l["at"], "rate": RATE, **mouth(x)})
        end = l["at"] + got[l["id"]]
        if end > l["by"] + 1e-6:
            problems.append(f"{l['id']}: ends at {end:.2f} s, {end - l['by']:.2f} s after its shot")
        ends.append((l["at"], end, l["id"]))
    for (a0, e0, i0), (a1, e1, i1) in zip(sorted(ends), sorted(ends)[1:]):
        if e0 + 0.08 > a1:
            problems.append(f"{i0}: ends at {e0:.2f} s, on top of {i1} at {a1:.2f} s")
    rep = {"made_for": made_for(spec), "lines": got, "problems": problems}
    for name, data in (("mouths.json", mouths), ("lines.json", rep)):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
    return rep
