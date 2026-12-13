"""Short, line-aligned local English voice tracks."""

import os, ctypes as c, re, sys, json
from pathlib import Path
import espeakng_loader as ng
import numpy as np, onnxruntime as ort
from scipy.io import wavfile
from scipy.signal import resample_poly

root = Path(os.environ.get("VOICE_DIR", "models"))
lib = c.CDLL(ng.get_library_path())
assert lib.espeak_Initialize(2, 0, os.fsencode(Path(ng.get_data_path()).parent), 0) > 0
assert lib.espeak_SetVoiceByName(b"en-us") == 0
lib.espeak_TextToPhonemes.restype = c.c_char_p


def phones(s):
    s = (
        s.replace("Holdshort", "Hold short")
        .replace("AI", "A I")
        .replace("Field One", "Field one")
    )
    raw = c.c_char_p(s.encode())
    phon = []
    for _ in range(15):
        if not raw.value:
            break
        phon.append(lib.espeak_TextToPhonemes(c.byref(raw), 1, 2).decode())
    txt = ", ".join(phon) + (s[-1] if s[-1] in ".!?" else ".")
    for k, v in [
        ("tʃ", "ʧ"),
        ("dʒ", "ʤ"),
        ("oʊ", "O"),
        ("aɪ", "I"),
        ("aʊ", "W"),
        ("eɪ", "A"),
        ("ɔɪ", "Y"),
        ("ɹ̩", "ɚ"),
        ("ɬ", "l"),
        ("ɂ", "ʔ"),
        ("ɾ", "ɾ"),
        ("ɐ", "ə"),
        ("ɜː", "ɜɹ"),
    ]:
        txt = txt.replace(k, v)
    return txt


def build(name):
    script = json.load(open("scripts.json"))[name]
    dest = Path("work") / name
    dest.mkdir(exist_ok=True, parents=True)
    lines = []
    for i, (start, caption, reading) in enumerate(script["lines"]):
        gap = (
            script["lines"][i + 1][0]
            if i + 1 < len(script["lines"])
            else script["length"]
        ) - start
        ph = phones(reading)
        idx = [vocab[q] for q in ph if q in vocab]
        speed = script["speed"]
        for _ in range(4):
            wave = model.run(
                None,
                dict(
                    tokens=np.array([[0] + idx + [0]], np.int64),
                    style=bank[script["voice"]][len(idx)],
                    speed=np.array([speed], np.float32),
                ),
            )[0].flatten()
            nz = np.flatnonzero(abs(wave) > 0.004)
            wave = wave[max(0, nz[0] - 600) : nz[-1] + 1260]
            length = len(wave) / 24000
            if length < gap - 0.14:
                break
            speed *= length / (gap - 0.25)
        assert length < gap - 0.07, (name, i, length)
        wave = resample_poly(wave, 2, 1)
        wave = 0.67 * np.tanh(wave * (0.145 / np.sqrt(np.mean(wave**2))) / 0.67)
        wave[:220] *= np.linspace(0, 1, 220)
        wave[-490:] *= np.linspace(1, 0, 490)
        wavfile.write(dest / f"{i}.wav", 48000, np.int16(wave * 32767))
        lines.append(
            dict(
                start=start,
                end=round(start + length, 3),
                text=caption,
                rate=round(speed, 3),
            )
        )
        print(name, i, round(length, 2), round(speed, 2), ph, flush=True)
    (dest / "timing.json").write_text(json.dumps(lines, indent=2))


if __name__ == "__main__":
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 3
    model = ort.InferenceSession(
        str(root / "kokoro-v1.0.int8.onnx"), cfg, providers=["CPUExecutionProvider"]
    )
    vocab = json.loads((root / "config.json").read_text())["vocab"]
    bank = np.load(root / "voices-v1.0.bin")
    for name in sys.argv[1:]:
        build(name)
