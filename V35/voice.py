"""Expose the pinned local model's phone boundaries before audio trimming."""

from pathlib import Path
import sys, json, os
import numpy as np
import onnx, onnxruntime as ort
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.path.insert(0, str(Path("../V28").resolve()))
from speak import root, phones


def boundaries(ph, ends, count, trim, start, stop):
    if len(ends) != len(ph) + 2 or np.any(np.diff(ends) <= 0):
        raise ValueError("unexpected encoder alignment")
    times = np.clip(
        start + (np.asarray(ends) * count / ends[-1] - trim) / 24000, start, stop
    )
    return [
        [round(float(a), 5), round(float(b), 5), s]
        for s, a, b in zip(ph, times, times[1:])
        if b > a
    ]


def build(name, plan, model, vocab, bank):
    dest = Path("work") / name
    dest.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, (start, speaker, text) in enumerate(plan["lines"]):
        gap = (plan["lines"] + [[14]])[i + 1][0] - start
        ph = "".join(q for q in phones(text) if q in vocab)
        idx = [vocab[q] for q in ph]
        speed = 0.96
        for _ in range(4):
            wave, ends = model.run(
                None,
                dict(
                    tokens=np.array([[0] + idx + [0]], np.int64),
                    style=bank[plan["voices"][speaker]][len(idx)],
                    speed=np.array([speed], np.float32),
                ),
            )
            wave = wave.flatten()
            count = len(wave)
            nz = np.flatnonzero(abs(wave) > 0.004)
            trim = max(0, int(nz[0]) - 600)
            wave = wave[trim : nz[-1] + 1260]
            length = len(wave) / 24000
            if length < gap - 0.11:
                break
            speed *= length / (gap - 0.2)
        if length > gap - 0.07:
            raise ValueError("line too long")
        stamps = boundaries(ph, ends.flatten(), count, trim, start, start + length)
        wave = resample_poly(wave, 2, 1)
        wave = 0.67 * np.tanh(wave * (0.145 / np.sqrt(np.mean(wave**2))) / 0.67)
        wave[:220] *= np.linspace(0, 1, 220)
        wave[-490:] *= np.linspace(1, 0, 490)
        wavfile.write(dest / f"{i}.wav", 48000, np.int16(wave * 32767))
        lines.append(
            dict(
                start=start,
                end=start + length,
                speaker=speaker,
                text=text,
                phones=stamps,
            )
        )
        print(name, i, ph, len(ends), count, ends[-1], flush=True)
    (dest / "timing.json").write_text(json.dumps(lines, indent=2))


if __name__ == "__main__":
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 4
    m = onnx.load(root / "kokoro-v1.0.int8.onnx")
    m.graph.output.append(
        next(v for v in m.graph.value_info if v.name == "/encoder/CumSum_output_0")
    )
    model = ort.InferenceSession(
        m.SerializeToString(), cfg, providers=["CPUExecutionProvider"]
    )
    vocab = json.loads((root / "config.json").read_text())["vocab"]
    bank = np.load(root / "voices-v1.0.bin")
    scripts = json.loads(Path("scripts.json").read_text())
    for name in sys.argv[1:]:
        build(name, scripts[name], model, vocab, bank)
