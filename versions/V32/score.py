from math import sin
from pathlib import Path
import numpy as np, json
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

sr = 48000


def stamp(x):
    t = round(x * 1000)
    return f"00:00:{t // 1000:02d},{t % 1000:03d}"


def mix(name):
    plan = json.load(open("scripts.json"))[name]
    theme = {"star": "field", "lantern": "cost", "flower": "paper"}[plan["prop"]]
    p = Path("work") / name
    cues = json.load(open(p / "timing.json"))
    t = np.arange(12 * sr) / sr
    voice = np.zeros((len(t), 2))
    bed = np.zeros((len(t), 2))
    duck = np.ones(len(t))
    rng = np.random.default_rng(33)
    subs = []
    for i, c in enumerate(cues):
        a = int(c["start"] * sr)
        rate, w = wavfile.read(p / f"{i}.wav")
        assert rate == sr
        voice[a : a + len(w)] = (
            w.astype(float)[:, None]
            / 32768
            * ([1.06, 0.90] if c["speaker"] == 0 else [0.90, 1.06])
        )
        duck = np.minimum(
            duck,
            0.38
            + 0.62 * np.clip(np.maximum(c["start"] - t, t - c["end"]) / 0.29, 0, 1),
        )
        line = (
            plan.get("names", plan["animals"])[c["speaker"]].title() + ": " + c["text"]
        )
        if len(line) > 37:
            mid = min(
                (k for k, v in enumerate(line) if v == " "),
                key=lambda x: abs(x - len(line) / 2),
            )
            if line[mid - 5 : mid + 4] == "Field One":
                mid -= 6
            if line[mid - 3 : mid + 6] == "Two point":
                mid -= 4
            line = line[:mid] + "\n" + line[mid + 1 :]
        subs.append(
            f"{i + 1}\n{stamp(c['start'])} --> {stamp(min(c['start'] + 2.57, max(c['end'] + 0.23, c['start'] + len(c['text']) / 16)))}\n{line}\n"
        )
    Path(f"{name}-V32.srt").write_text("\n".join(subs))

    def note(at, hz, level, dur, pan=0, decay=0, hit=0.009, noise=False):
        a = int(at * sr)
        v = t[a : a + int(sr * dur * 5)] - at
        if noise:
            signal = (
                sosfilt(
                    butter(2, [hz * 0.38, hz], fs=sr, btype="bandpass", output="sos"),
                    rng.normal(size=len(v)),
                )
                * 2.7
            )
        else:
            phase = 2 * np.pi * (hz * v + decay * (v - dur * (1 - np.exp(-v / dur))))
            signal = (
                np.sin(phase)
                + 0.236 * np.sin(phase * 2.003)
                + 0.086 * np.sin(phase * 3.996)
            )
        signal *= np.minimum(1, v / hit) * level * np.exp(-v / dur)
        bed[a : a + len(v)] += signal[:, None] * [1 - pan, 1 + pan]

    for actor, begin, count, period in [(0, 0, 6, plan.get("pace", 0.43))] + (
        [(0, 9.46, 5, 0.451), (1, 9.58, 5, 0.451)] if plan["prop"] == "lantern" else []
    ):
        for j in range(count):
            at = begin + (j + 0.94) * period
            pan = 0.22 if actor else -0.22
            note(at, 163, 0.106, 0.059, pan, -71)
            note(
                at,
                1940 if plan["setting"] == "forest" else 820,
                0.106,
                0.077,
                pan,
                hit=0.014,
                noise=True,
            )
    if plan["prop"] == "lantern":
        note(5.04, 1430, 0.091, 0.26)
        note(5.12, 2135, 0.049, 0.43)
    else:
        note(7.87, 1340, 0.113, 0.48, -0.21, hit=0.21, noise=True)
        for i in range(5):
            note(
                8 + i * 0.23,
                523 * 2 ** ([0, 4, 7, 12, 16][i] / 12),
                0.067,
                0.46,
                0.31 * sin(i * 3),
            )
    base = {"field": 146.83, "paper": 164.81, "cost": 110}[theme]
    chords = {
        "field": [0, -2, 3, -5, 5, 0],
        "paper": [0, 5, 2, -3, 5, 0],
        "cost": [0, -5, -2, -4, -5, 0],
    }[theme]
    for j, n in enumerate(chords[:3]):
        f = base * 2 ** (n / 12)
        at = j * 4
        if theme == "cost" and j == 4:
            continue
        for k, step in enumerate([0, 7, 14]):
            note(
                at + k * 0.12,
                f * 2 ** (step / 12),
                0.079 / (k + 1),
                1.58,
                k * 0.39 - 0.4,
                hit=0.34,
            )
        note(at, f / 2, 0.15, 1.05, hit=0.06)
        steps = {
            "field": [12, 14, 19, 16],
            "cost": [0, 12, 7, 15, 12, 14, 7, 3],
            "paper": [19, 7, 16, 24, 14, 19],
        }[theme]
        for i, step in enumerate(steps):
            if j == 5 and i >= 3:
                break
            note(
                at + 4 * i / len(steps),
                f * 2 ** (step / 12),
                0.058,
                0.37 if theme == "field" else 0.168,
                0.24 * sin(i),
                hit=0.014,
            )
        if j:
            note(at - 0.153, 1610, 0.108, 0.119, -0.32, hit=0.147, noise=True)
    bed[7600:] += 0.17 * bed[:-7600, ::-1]
    audio = voice + 0.86 * bed * duck[:, None]
    audio *= np.clip((12 - t) * 1.42, 0, 1)[:, None]
    wavfile.write(
        p / "mix.wav", sr, np.int16(28200 * audio / max(0.8, abs(audio).max()))
    )


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        mix(name)
