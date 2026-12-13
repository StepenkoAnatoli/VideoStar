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
    theme = plan["style"]
    p = Path("work") / name
    cues = json.load(open(p / "timing.json"))
    t = np.arange(14 * sr) / sr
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
        line = plan["names"][c["speaker"]].title() + ": " + c["text"]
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
    Path(f"{name}-V35.srt").write_text("\n".join(subs))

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

    if theme == 0:
        note(0, 1600, 0.019, 13, 0.19, hit=0.2, noise=True)
        for at in [0.02, 1.62, 4.27, 6.79, 9.81, 10.04]:
            note(at, 1870, 0.123, 0.032, 0.17, noise=True)
            note(at, 193, 0.14, 0.047, -0.2, -110)
        note(4.34, 121, 0.17, 1.83, 0, -77)
        for i in range(14):
            note(i + 0.1, 112, 0.067, 0.14, -0.14, -61)
        if plan.get("revision"):
            for j in range(6):
                note(2.75 + j * 0.125, 930 + 90 * j, 0.11, 0.058, 0.24, noise=True)
        for i, pitch in enumerate([146, 155, 110, 98]):
            note(i * 3.44, pitch, 0.072, 2.58, -0.3, hit=0.48)
            note(i * 3.44, pitch * 1.504, 0.054, 2.43, 0.3, hit=0.37)
        note(9.86, 680, 0.09, 0.15, 0, -375)
    if theme == 1:
        for j in range(32):
            at = 0.04 + j * 0.417
            if 7.62 < at < 9.09:
                continue
            note(at, 141, 0.18, 0.111, -0.1, -96)
            note(at + 0.21, 4600, 0.071, 0.059, 0.21 * (-1) ** j, noise=True)
            for k in range(2):
                note(
                    at + k * 0.208,
                    207 * 2 ** ([0, 7, 12, 3, 2, 7, 15, 14][(2 * j + k) % 8] / 12),
                    0.064,
                    0.153,
                    0.34 * sin(j),
                )
        for at in [1.9, 4.66, 7.47]:
            note(at, 1860, 0.16, 0.32, -0.24, hit=0.24, noise=True)
        note(7.84, 215, 0.31, 0.44, 0, -166)
        note(7.86, 3010, 0.22, 0.128, 0, noise=True)
        note(10.62, 1240, 0.102, 0.18, -0.17, 410)
    if theme == 2:
        for j in range(11):
            a = 3.61 + j * 0.31 if j < 6 else 5.81 + (j - 6) * 0.48
            note(a, 1810 + 56 * j, 0.13, 0.168, 0.31 * sin(j))
            note(a, 3680 - 25 * j, 0.078, 0.118, -0.2)
            note(a, 159, 0.19, 0.05, 0.08, -68)
        for i in range(24):
            a = i * 0.51
            note(a, 935, 0.053, 0.054, 0.22 * (-1) ** i, noise=True)
            note(a, 98 * 2 ** ([0, 7, 12, 15, 12, 7][i % 6] / 12), 0.088, 0.315, -0.17)
        for a in [0.18, 8.46, 10.04]:
            note(a, 126, 0.31, 0.35, 0, -91)
            note(a, 2140, 0.18, 0.178, 0.21, noise=True)
    bed[5800:] += 0.168 * bed[:-5800, ::-1]
    audio = voice + 0.88 * bed * duck[:, None]
    audio *= np.clip((14 - t) * 1.68, 0, 1)[:, None]
    if theme == 2:
        audio *= 0.79
    wavfile.write(
        p / "mix.wav",
        sr,
        np.int16(
            27000 * audio / max(0.78, abs(audio).max() / (0.79 if theme == 2 else 1))
        ),
    )


if __name__ == "__main__":
    import sys

    for n in sys.argv[1:]:
        mix(n)
