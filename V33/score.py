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
        line = c["text"]
        stop = min(
            cues[i + 1]["start"] - 0.04 if i + 1 < len(cues) else 11.99,
            max(c["end"] + 0.19, c["start"] + len(line) / 16),
        )
        subs.append(f"{i + 1}\n{stamp(c['start'])} --> {stamp(stop)}\n{line}\n")
    Path(f"{name}-V33.srt").write_text("\n".join(subs))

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

    for at, fx, pan in plan["effects"]:
        if fx == "heart":
            note(at, 89, 0.144, 0.082, pan, -37)
            note(at + 0.16, 72, 0.097, 0.071, pan, -28)
        elif fx == "whale":
            note(at, 278, 0.10, 0.76, pan, -138, 0.29)
            note(at + 0.21, 442, 0.061, 0.51, pan, -120, 0.26)
        elif fx == "bubble":
            for j in range(6):
                note(at + 0.09 * j, rng.uniform(440, 960), 0.073, 0.042, pan, 510)
        elif fx == "chime":
            for j in range(3):
                note(at + 0.124 * j, 784 * 1.26**j, 0.067, 0.46, pan)
        elif fx in ("sputter", "launch"):
            launch = fx == "launch"
            note(at, 74, 0.18, 0.85 if launch else 0.11, pan, 85 if launch else -43)
            note(
                at,
                1180,
                0.27,
                1 if launch else 0.093,
                pan,
                hit=0.14 if launch else 0.01,
                noise=True,
            )
        elif fx in ("click", "tap"):
            note(at, 1204 if fx == "click" else 651, 0.129, 0.049, pan, -320)
            note(at, 3000, 0.18, 0.035, pan, noise=True)
        elif fx == "spring":
            for j in range(5):
                note(
                    at + 0.043 * j,
                    190 + 340 * abs(sin(j * 1.11)),
                    0.11,
                    0.066,
                    pan,
                    -130,
                )
        elif fx == "croak":
            for j in range(7):
                note(at + 0.039 * j, 177 - j * 8, 0.104, 0.035, pan, -46)
        else:
            raise ValueError(fx)
    base, notes, period = plan["music"]
    for i, at in enumerate(np.arange(0.02, 12, period)):
        f = base * 2 ** (notes[i % len(notes)] / 12)
        note(at, f, 0.079, period * 0.76, 0.24 * sin(i), hit=0.06 * period)
        note(at + 0.12, 2 * f, 0.035, 0.33, -0.22 * sin(i))
        if i % 3 == 0:
            note(at, base * 0.5, 0.064, 1.15, hit=0.18)
    note(0, 660, 0.053, 14, hit=0.65, noise=True)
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
