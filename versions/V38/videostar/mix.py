"""Layered sound mixing from licensed recordings plus procedural cues, and loudness mastering.

A mix spec is data:
{
  "duration": 8.0,
  "layers": [{"source": "<id in licenses.json>", "file": "path", "src_start": 5.0, "at": 0.0,
              "length": 8.0, "gain_db": -6, "pan": 0.0, "pan_to": null, "fade_in": 0.3, "fade_out": 0.5,
              "highpass": 0, "lowpass": 0}],
  "procedural": {"cues": [...], "ambience": "", "music": {...}, "gain_db": -10}
}
Every layer must name a source whose licence is listed as commercial-safe (CC0 or public domain).
"""
from __future__ import annotations
import json, re, subprocess
import numpy as np
from . import audio

SR = audio.SR
SAFE = ("CC0", "Public domain")


def check_licenses(spec: dict, registry: dict) -> list[str]:
    errs = []
    for L in spec.get("layers", []):
        src = registry.get(L.get("source"))
        if not src:
            errs.append(f"layer {L.get('file')} has no licence entry")
        elif not any(src.get("license", "").startswith(s) for s in SAFE):
            errs.append(f"{L['source']}: licence {src.get('license')} is not CC0/public domain")
        elif not src.get("url", "").startswith("https://"):
            errs.append(f"{L['source']}: missing verifiable source URL")
    return errs


def load(path: str, start: float, length: float) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", path,
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def _filter(x: np.ndarray, hp: float, lp: float) -> np.ndarray:
    if not hp and not lp:
        return x
    return audio._fft_band(x, hp or 1.0, lp or SR / 2 / 1.27)


def render(spec: dict) -> np.ndarray:
    dur = spec["duration"]
    n = int(dur * SR)
    out = np.zeros((n, 2))
    for L in spec.get("layers", []):
        length = L.get("length", dur - L.get("at", 0.0))
        x = _filter(load(L["file"], L.get("src_start", 0.0), length), L.get("highpass", 0), L.get("lowpass", 0))
        if len(x) == 0:
            continue
        x = x * audio.env_adsr(len(x), min(L.get("fade_in", 0.05), len(x) / SR / 2), min(L.get("fade_out", 0.1), len(x) / SR / 2))
        x *= 10 ** (L.get("gain_db", 0.0) / 20)
        p0 = L.get("pan", 0.0)
        pan = np.linspace(p0, L["pan_to"], len(x)) if L.get("pan_to") is not None else p0
        audio.place(out, x, L.get("at", 0.0), pan)
    P = spec.get("procedural")
    if P:
        proc = audio.design(P.get("cues", []), dur, P.get("ambience", ""), P.get("music"))
        out += proc[:n] * 10 ** (P.get("gain_db", 0.0) / 20)
    return audio.reverb(out, 0.9, P.get("room", 0.06) if P else 0.06)


def measure_lufs(path: str) -> dict:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S).group(0))


def master(src_wav: str, out_wav: str, lufs: float = -14.0, tp: float = -1.0) -> dict:
    """Two-pass EBU R128 loudnorm (linear) to the target; returns the measured result."""
    m = measure_lufs(src_wav)
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src_wav, "-af", af, "-ar", str(SR), out_wav], check=True)
    return measure_lufs(out_wav)
