from timing import CLICKS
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
    Path(f"{name}-V28.srt").write_text("\n".join(subs))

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

    key = {"budget": 110, "hardware": 146.83, "invoices": 164.81}[theme]
    steps = {
        "budget": [0, 7, 12, 14, 19, 12, 7, 3],
        "hardware": [12, 16, 19, 11, 7, 4, 2, 7],
        "invoices": [12, 19, 16, 7, 11, 14, 19, 21],
    }[theme]
    for j in range(6):
        at = j * 4
        base = key * 2 ** ([0, -3, 2, -5, 0, 5][j] / 12)
        note(at, base / 2, 0.142, 1.18, hit=0.107)
        note(at + 0.01, base, 0.058, 1.35, hit=0.083)
        for i, n in enumerate(steps):
            if i > 4 and j == 5:
                continue
            note(
                at + 0.5 * i,
                base * 2 ** (n / 12),
                0.063,
                0.22 if theme != "hardware" else 0.58,
                0.33 * np.sin(i * 1.3),
                hit=0.016,
            )
            if i % 2 == 0:
                note(at + i * 0.5, 92, 0.106, 0.112, 0, -57, 0.003)
            if i % 2 == 1:
                note(at + i * 0.5, 5800, 0.026, 0.047, 0.26, noise=True)
        if j > 0:
            note(at - 0.178, 1920, 0.12, 0.117, -0.21, hit=0.143, noise=True)
    if theme == "budget":
        for at in [4.19, 8.19, 16.21]:
            for i in range(5):
                note(at + i * 0.34, 560 + 98 * i, 0.095, 0.048, -0.32 + 0.12 * i)
        note(12, 254, 0.156, 0.38, 0.01, -124)
    if theme == "hardware":
        for n in range(14):
            at = 12 + (
                CLICKS[n] if plan.get("revision") else 3.26 * (1 - (1 - n / 14) ** 0.25)
            )
            note(at, 2050, 0.163, 0.021, 0.3, -812, 0.002)
            note(at, 4100, 0.183, 0.016, 0.23, noise=True)
        for at in (16, 17.08, 17.83, 19.1):
            note(at, 880, 0.13, 0.26, 0, 220)
    if theme == "invoices":
        for at in [0.02, 0.48, 4.1, 4.66, 8.37, 9.1, 9.8]:
            note(at, 3600, 0.127, 0.073, 0.28, hit=0.036, noise=True)
        note(12.45, 141, 0.267, 0.12, 0, -71)
        note(12.47, 2250, 0.2, 0.043, 0.1, noise=True)
        note(16.1, 658, 0.13, 0.29)
        note(16.29, 983, 0.127, 0.32)
    bed[7600:] += 0.17 * bed[:-7600, ::-1]
    audio = voice[:, None] + bed * duck[:, None]
    audio *= np.clip((24 - t) * 1.63, 0, 1)[:, None]
    wavfile.write(
        p / "mix.wav", sr, np.int16(28800 * audio / max(0.83, abs(audio).max()))
    )
