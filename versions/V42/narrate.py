"""Narration for a VideoStar cut, made on the CPU with Kokoro (the Apache-2.0 voice model Voicebox ships).

    python narrate.py cues.json out.wav [--video IN.mp4 --mux OUT.mp4] [--voice af_heart]

cues.json: {"duration": 4.0, "voice": "af_heart", "lines": [{"start": 0.3, "text": "Hold short."}, ...]}

Each line is spoken from its start time. The report (out.json beside out.wav) gives every line's
spoken length and whether it ends before the next line starts, or before the film ends, so an
editor sees at once which lines need a cut or more time. The track is mastered to -16 LUFS
integrated, a common target for speech, and can be muxed onto a picture with --mux.

Kokoro's model and voice files are not in Git. Get them as the README says and point
KOKORO_MODEL and KOKORO_VOICES at them. kokoro-onnx turns text into phonemes with espeak-ng and
phonemizer, which are GPL-3.0: run this as a separate, optional tool, as here, and do not bundle
those libraries into anything VideoStar sells (README, Licences).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

SR = 24000          # Kokoro's sample rate
TARGET_LUFS = -16.0


def load_cues(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        cues = json.load(f)
    lines = cues.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError("cues need a non-empty 'lines' list")
    dur = cues.get("duration")
    if not isinstance(dur, (int, float)) or not dur > 0:
        raise ValueError("cues need a positive 'duration' in seconds")
    last = -1.0
    for i, ln in enumerate(lines):
        s, t = ln.get("start"), ln.get("text")
        if not isinstance(s, (int, float)) or not 0 <= s < dur:
            raise ValueError(f"line {i}: start must be a number in [0, duration)")
        if s <= last:
            raise ValueError(f"line {i}: starts must increase")
        if not isinstance(t, str) or not t.strip():
            raise ValueError(f"line {i}: text is empty")
        last = s
    return cues


def place(cues: dict, speak) -> tuple[np.ndarray, list[dict]]:
    """Lay each spoken line at its start time. speak(text) -> mono float32 samples at SR."""
    total = int(round(cues["duration"] * SR))
    track = np.zeros(total, dtype=np.float32)
    report = []
    lines = cues["lines"]
    for i, ln in enumerate(lines):
        audio = np.asarray(speak(ln["text"]), dtype=np.float32)
        start = int(round(ln["start"] * SR))
        limit = lines[i + 1]["start"] if i + 1 < len(lines) else cues["duration"]
        end_s = ln["start"] + len(audio) / SR
        n = min(len(audio), total - start)
        track[start:start + n] += audio[:n]
        report.append({"start": ln["start"], "text": ln["text"], "spoken_s": round(len(audio) / SR, 3),
                       "ends_at": round(end_s, 3), "must_end_by": limit,
                       "fits": end_s <= limit, "cut_off": n < len(audio)})
    return track, report


def kokoro_speaker(model: str, voices: str, voice: str, speed: float = 1.0, lang: str = "en-us"):
    from kokoro_onnx import Kokoro   # optional dependency, see requirements-voice.txt
    k = Kokoro(model, voices)
    if voice not in k.get_voices():
        raise ValueError(f"unknown voice {voice!r}")

    def speak(text: str) -> np.ndarray:
        samples, sr = k.create(text, voice=voice, speed=speed, lang=lang)
        if sr != SR:
            raise RuntimeError(f"expected {SR} Hz from Kokoro, got {sr}")
        return samples
    return speak


def write_wav(path: str, samples: np.ndarray) -> None:
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", path],
                   input=pcm.tobytes(), check=True)


def loudness(path: str) -> dict:
    """Integrated loudness and true peak, measured by FFmpeg's EBU R128 meter."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    summary = out[out.rfind("Summary:"):]
    def grab(label):
        for line in summary.splitlines():
            if line.strip().startswith(label):
                return float(line.split(":")[1].split()[0])
        raise RuntimeError(f"no {label} in ebur128 output")
    return {"integrated_lufs": grab("I:"), "true_peak_dbfs": grab("Peak:")}


def master(raw: str, out: str) -> None:
    """Two-pass loudnorm to TARGET_LUFS, true peak at most -1.5 dBTP."""
    spec = f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11"
    first = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", spec + ":print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(first[first.rfind("{"):first.rfind("}") + 1])
    second = (f"{spec}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
              f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", second, "-ar", str(SR), out], check=True)


def mux(video: str, audio: str, out: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cues")
    ap.add_argument("out", help="mastered narration, .wav")
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--video", help="picture to put the narration on")
    ap.add_argument("--mux", help="output video with the narration as its sound")
    a = ap.parse_args(argv)
    if bool(a.video) != bool(a.mux):
        ap.error("--video and --mux go together")
    model, voices = os.environ.get("KOKORO_MODEL"), os.environ.get("KOKORO_VOICES")
    if not (model and voices and os.path.isfile(model) and os.path.isfile(voices)):
        ap.error("set KOKORO_MODEL and KOKORO_VOICES to the model and voices files (README, Narration)")
    cues = load_cues(a.cues)
    voice = a.voice or cues.get("voice") or "af_heart"
    track, report = place(cues, kokoro_speaker(model, voices, voice, a.speed))
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.wav")
        write_wav(raw, track)
        master(raw, a.out)
    level = loudness(a.out)
    if a.mux:
        mux(a.video, a.out, a.mux)
    result = {"voice": voice, "lines": report, **level,
              "all_fit": all(r["fits"] for r in report)}
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    for r in report:
        mark = "ok " if r["fits"] else "LONG"
        print(f"{mark} {r['start']:5.2f}s +{r['spoken_s']:.2f}s  {r['text']}")
    print(f"{level['integrated_lufs']:.1f} LUFS, true peak {level['true_peak_dbfs']:.1f} dBTP")
    return 0 if result["all_fit"] else 2


if __name__ == "__main__":
    sys.exit(main())
