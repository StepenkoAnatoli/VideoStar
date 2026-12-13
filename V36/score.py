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
    t = np.arange(16 * sr) / sr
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
            f"{i + 1}\n{stamp(c['start'])} --> {stamp(min(cues[i+1]['start']-.025 if i+1<len(cues) else 16, c['start'] + 2.57, max(c['end'] + 0.23, c['start'] + len(c['text']) / 16)))}\n{line}\n"
        )
    Path(f"{name}-V36.srt").write_text("\n".join(subs))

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
        note(0, 1600, 0.018, 17, 0.23, hit=0.8, noise=True)
        for start, count in [(1.07, 3), (4.61, 5), (7.42, 2), (12.43, 3)]:
            for k in range(count):
                a = start + k * 0.088
                note(a, 275 + k * 35, 0.131, 0.037, 0.22 * sin(k), -93)
                note(a, 2910, 0.097, 0.025, 0.24 * sin(k), noise=True)
        for a, h in [(5.23, 493), (7.75, 330), (12.8, 493), (13.08, 660)]:
            note(a, h, 0.095, 0.28, 0, -13)
        for j, f in enumerate([98, 123.47, 116.54, 146.83]):
            note(4 * j, f, 0.067, 3.45, -0.26, hit=0.62)
            note(4 * j, f * 1.506, 0.046, 2.54, 0.32, hit=0.47)
        note(9.66, 91, 0.18, 0.67, 0, -44)
    if theme == 1:
        # Air over the water, a broken call signal and a resolving interval.
        note(0.01, 1420, 0.046, 17, 0.14, hit=0.6, noise=True)
        for j, root in enumerate([220, 174.61, 146.83, 196]):
            for i, semitones in enumerate([0, 7, 14, 12, 16, 19, 23, 7]):
                a = j * 4 + i * 0.48
                if 7.27 < a < 9.2:
                    continue
                note(a, root * 2 ** (semitones / 12), 0.067, 0.47, 0.4 * sin(i * 0.7))
            note(4 * j, root / 2, 0.108, 1.76, -0.3, hit=0.26)
        for at in [2.53, 2.76, 7.51]:
            note(at, 938, 0.11, 0.103, 0.24, -550)
        for at in [1.35, 1.85, 4.27, 10.21, 10.79, 11.41, 11.95, 12.31, 12.68]:
            note(at, 2810, 0.116, 0.181, 0.29 * sin(at + 1.57), hit=0.093, noise=True)
        for j in range(4):
            note(
                13.04 + 0.118 * j,
                523.25 * 2 ** ([0, 4, 7, 14][j] / 12),
                0.096,
                0.57,
                0.21 * sin(j),
            )
    if theme == 2:
        for i in range(40):
            a = i * 0.385
            note(a, 1180, 0.071, 0.047, 0.32 * (-1) ** i, noise=True)
            note(
                a,
                92 * 2 ** ([0, 7, 12, 7, 3, 7, 12, 15][i % 8] / 12),
                0.092,
                0.194,
                -0.24,
            )
        for a in [2.98, 5.55, 8.28, 11.41]:
            note(a, 111, 0.184, 0.244, 0.05, -58)
            note(a, 2660, 0.162, 0.127, -0.22, noise=True)
        for j in range(17):
            note(3.21 + j * 0.113, 920 + j * 63, 0.11, 0.035, 0.17, -201)
        for a in [10.91, 11.26, 13.96]:
            note(a, 553, 0.076, 0.683, 0.18)
    if plan.get("revision"):
        for j in range(14):
            note(j + 0.015, 1950, 0.074, 0.034, 0.19 * (-1) ** j, noise=True)
        for x in [3.92, 4.27]:
            note(x, 79, 0.143, 0.112, 0, -32)
        for j in range(4):
            note(
                11.79 + j * 0.104, 440 * 2 ** ([0, 5, 9, 12][j] / 12), 0.085, 0.37, 0.19
            )
        for j in range(132):
            note(
                14.02 + 1.93 * rng.random(),
                rng.uniform(890, 3700),
                0.028,
                0.062,
                rng.uniform(-0.57, 0.57),
                noise=True,
            )
    bed[5800:] += 0.168 * bed[:-5800, ::-1]
    audio = voice + 0.88 * bed * duck[:, None]
    audio *= np.clip((16 - t) * 1.68, 0, 1)[:, None]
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
