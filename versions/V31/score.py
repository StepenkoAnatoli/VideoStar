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
    theme = {"star": "field", "bee": "cost", "butterfly": "paper"}[plan["prop"]]
    p = Path("work") / name
    cues = json.load(open(p / "timing.json"))
    t = np.arange(12 * sr) / sr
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
    Path(f"{name}-V31.srt").write_text("\n".join(subs))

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

    if plan["prop"] == "star":
        for j in range(6):
            note(0.13 + j * 0.44, 1568 * 2 ** (-j / 7), 0.049, 0.46, 0.46 * sin(j))
        note(4, 320, 0.12, 0.11, 0, -110)
        note(4.1, 1900, 0.11, 0.24, 0, hit=0.045, noise=True)
    elif plan["prop"] == "bee":
        note(4.46, 460, 0.15, 0.087, 0, -163)
        note(11.35, 822, 0.17, 0.15, 0, 304)
        v = t[6 * sr :]
        bed[6 * sr :] += (
            np.sin(2 * np.pi * 194 * v + 4 * np.sin(v * 31))
            * 0.032
            * np.clip(11.3 - v, 0, 1)
            * np.clip(v - 6, 0, 1)
        )[:, None]
    else:
        for j in range(25):
            note(5.9 + j * 0.236, 1980, 0.048, 0.061, 0.42 * sin(j), noise=True)
    if plan.get("ember"):
        note(6.97, 1200, 0.15, 0.52, hit=0.39, noise=True)
        note(7.7, 1320, 0.105, 0.73, 0.12, hit=0.17)
    note(8.55, 1390, 0.092, 0.45, -0.23, hit=0.16, noise=True)
    for j in range(4):
        note(
            8.65 + j * 0.21,
            660 * 2 ** ([0, 4, 7, 12][j] / 12),
            0.058,
            0.66,
            0.24 * sin(j),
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
    audio = voice[:, None] + bed * duck[:, None]
    audio *= np.clip((12 - t) * 1.42, 0, 1)[:, None]
    wavfile.write(
        p / "mix.wav", sr, np.int16(28200 * audio / max(0.8, abs(audio).max()))
    )


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        mix(name)
