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
    theme = plan["theme"]
    p = Path("work") / name
    cues = json.load(open(p / "timing.json"))
    t = np.arange(24 * sr) / sr
    voice = np.zeros(len(t))
    bed = np.zeros((len(t), 2))
    duck = np.ones(len(t))
    rng = np.random.default_rng(33)
    subs = []
    for i, c in enumerate(cues):
        a = int(c["start"] * sr)
        rate, w = wavfile.read(p / f"{i}.wav")
        assert rate == sr
        voice[a : a + len(w)] = w.astype(float) / 32768
        duck = np.minimum(
            duck,
            0.38
            + 0.62 * np.clip(np.maximum(c["start"] - t, t - c["end"]) / 0.29, 0, 1),
        )
        line = c["text"]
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
            f"{i + 1}\n{stamp(c['start'])} --> {stamp(min(4 * i + 3.95, max(c['end'] + 0.23, c['start'] + len(c['text']) / 16)))}\n{line}\n"
        )
    Path(f"{name}-V30.srt").write_text("\n".join(subs))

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

    if plan["kind"] == "bloom":
        if plan.get("translucent"):
            note(3.3, 659.26, 0.061, 2.6, -0.25, hit=0.74)
        for k in range(plan["n"]):
            at = plan.get("opening", 5.6) + 0.32 * k
            note(at, 1900, 0.039, 0.26, 0.45 * sin(k), hit=0.076, noise=True)
            note(
                at,
                440 * 2 ** ([0, 4, 7, 12, 14, 12, 7, 4][k % 8] / 12),
                0.058,
                0.59,
                0.25 * sin(k),
                hit=0.064,
            )
        for k in range(3):
            note(
                12.05 + k * 0.49,
                294 * 2 ** (k * 7 / 12),
                0.087,
                1.6,
                0.19 * k,
                hit=0.17,
            )
    if plan["kind"] == "gauge":
        for k in range(24):
            note(k * 0.99, 1800, 0.078, 0.026, 0.24 * (-1) ** k, -950, 0.001)
        for k in range(4):
            note(
                0.2 + k * 5.1, 1170, 0.061, 1.36, 0.49 * (-1) ** k, hit=1.13, noise=True
            )
    if plan["kind"] == "pendulum":
        for k in range(22):
            at = 0.68 + 1.08 * k
            pan = 0.48 * (-1) ** k
            note(at, 1920, 0.22, 0.032, pan, -752, 0.001)
            note(at, 3720, 0.13, 0.069, pan, -345, 0.002)
            note(at, 427, 0.162, 0.117, -pan, -150, 0.001)
    base = {"field": 146.83, "paper": 164.81, "cost": 110}[theme]
    chords = {
        "field": [0, -2, 3, -5, 5, 0],
        "paper": [0, 5, 2, -3, 5, 0],
        "cost": [0, -5, -2, -4, -5, 0],
    }[theme]
    for j, n in enumerate(chords):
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
    audio = voice[:, None] + bed * duck[:, None]
    audio *= np.clip((24 - t) * 1.42, 0, 1)[:, None]
    wavfile.write(
        p / "mix.wav", sr, np.int16(28200 * audio / max(0.8, abs(audio).max()))
    )


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        mix(name)
