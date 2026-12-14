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
    Path(f"{name}-V29.srt").write_text("\n".join(subs))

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

    if theme == "field" and plan.get("scene", theme) == "field":
        for n in range(320):
            at = rng.uniform(0, 17)
            note(
                at,
                rng.uniform(2200, 8400),
                0.035 * (1 - at / 19),
                rng.uniform(0.012, 0.058),
                rng.uniform(-0.73, 0.73),
                noise=True,
            )
        for k in range(2):
            note(k * 6, 680, 0.051, 3.8, 0.4 - k * 0.8, hit=1, noise=True)
        for at in [0.82, 2.24, 4.89]:
            note(at, 1450, 0.14, 0.087, -0.16, 620)
        for at in [12.37, 12.92, 13.19, 13.45, 13.74, 14.01, 14.24, 14.57, 15.05]:
            note(at, 1920, 0.18, 0.021, 0.27, -780, 0.001)
            note(at, 4230, 0.16, 0.026, 0.19, noise=True)
        for at in [4.89, 16.11, 20.03]:
            for i, f in enumerate([392, 587.3, 784]):
                note(at + i * 0.17, f, 0.073, 0.59, 0.34 - i * 0.26)
    if theme == "cost" and plan.get("scene", theme) == "cost":
        for i in range(56):
            at = i * 0.25
            note(
                at,
                980 if i % 2 else 650,
                0.137,
                0.023,
                0.18 if i % 2 else -0.18,
                -240,
                0.002,
            )
            note(at, 3600, 0.116, 0.024, 0.31, noise=True)
        for at in [13.24, 16.78]:
            note(at, 212, 0.31, 0.23, 0, -150, 0.002)
            note(at, 2200, 0.32, 0.063, 0.03, noise=True)
    if theme == "paper" and plan.get("scene", theme) == "paper":
        for at in [0.1, 0.63, 1.08, 4.1, 16.41, 17.29, 18.76]:
            note(at, 2900, 0.132, 0.164, 0.3 * sin(at), hit=0.089, noise=True)
        note(7.51, 420, 0.055, 1.12, -0.2, 517)
        for at in [8.31, 9.16, 10.33]:
            note(at, 1260, 0.113, 0.138, 0.29)
        if plan.get("revision"):
            note(12.12, 470, 0.094, 0.48, 0.39, -322, 0.24)
            note(13.42, 2940, 0.155, 0.215, 0.19, noise=True)
            note(14.39, 721, 0.11, 0.22, -0.22, 346)
        note(13.95, 139, 0.33, 0.18, 0, -84, 0.002)
        note(13.96, 1760, 0.381, 0.059, 0.08, noise=True)
        note(14.99, 660, 0.11, 0.16)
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
