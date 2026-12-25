"""The models on this machine, loaded when they are first needed, and where their files are.

models.json (or the file MAKER_MODELS names) says where: {"painter", "painter_int8", "cutout", "distance", "voice"},
and "painter_python" if the painter's packages live in another Python.
None of them is in Git: README.md says what each one is and where it comes from."""
from __future__ import annotations
import functools
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import cv2
import numpy as np
from . import HERE, folder, paint

PLACES = os.environ.get("MAKER_MODELS") or os.path.join(os.path.dirname(HERE), "models.json")
NEED = {"painter": "the picture model (a folder)", "painter_int8": "a folder for its small copy", "cutout": "isnet-general-use.onnx", "distance": "depth_anything_v2_vits.onnx",
        "voice": "a folder with kokoro-v1.0.onnx and voices-v1.0.bin"}


def places() -> dict:
    if not os.path.isfile(PLACES):
        return {}
    with open(PLACES, encoding="utf-8") as f:
        return json.load(f)


def _there(p: dict, key: str) -> bool:
    """The painter makes the folder for its small copy itself."""
    return bool(p.get(key)) and (not os.path.isfile(p[key]) if key == "painter_int8" else os.path.exists(p[key]))


def missing() -> list[str]:
    p = places()
    out = [f"{k}: {what}" for k, what in NEED.items() if not _there(p, k)]
    out += [f"{x}: a program, for making the film" for x in ("ffmpeg", "ffprobe") if not shutil.which(x)]
    out += [f"{x}: a file in the voice folder" for x in ("kokoro-v1.0.onnx", "voices-v1.0.bin") if p.get("voice") and os.path.isdir(p["voice"]) and not os.path.isfile(os.path.join(p["voice"], x))]
    out += [f"{mod}: a Python package, for {why}" for mod, why in (("onnxruntime", "cut-outs and distances"), ("kokoro_onnx", "the voices"), ("faster_whisper", "listening to the mix")) if not importlib.util.find_spec(mod)]
    code = "import importlib.util as u, sys; sys.exit(not all(u.find_spec(m) for m in ('torch', 'diffusers', 'transformers', 'accelerate')))"
    if subprocess.run([p.get("painter_python", sys.executable), "-c", code]).returncode:
        out.append("torch, diffusers, transformers and accelerate: Python packages, for the painter (name their Python as painter_python)")
    return out


class Tools:
    """What the maker needs from outside. The tests hand in stand-ins with the same names."""
    def __init__(self):
        self.p = places()

    def where(self, key: str) -> str:
        if not _there(self.p, key):
            raise folder.Trouble(f"{NEED[key]} is not on this machine, or {PLACES} does not say where. See: python -m maker doctor")
        return self.p[key]

    def _net(self, key):
        path = self.where(key)
        import onnxruntime as ort
        return ort.InferenceSession(path, providers=["CPUExecutionProvider"])

    @functools.cached_property
    def paint(self):
        return paint.Klein(self.where("painter"), self.where("painter_int8"), self.p.get("painter_python", sys.executable))

    @functools.cached_property
    def _cut(self):
        return self._net("cutout")

    @functools.cached_property
    def _far(self):
        return self._net("distance")

    def cut(self, img: np.ndarray) -> np.ndarray:
        x = cv2.resize(img, (1024, 1024), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255 - .5
        m = self._cut.run(None, {self._cut.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
        return cv2.resize((m - m.min()) / (m.max() - m.min() + 1e-9), img.shape[1::-1])

    def depth(self, img: np.ndarray) -> np.ndarray:
        x = (cv2.resize(img, (518, 518), interpolation=cv2.INTER_AREA)[..., ::-1] / 255.0 - [.485, .456, .406]) / [.229, .224, .225]
        return self._far.run(None, {self._far.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].reshape(518, 518)

    @functools.cached_property
    def speak(self):
        path = self.where("voice")
        from director import voice
        return voice.kokoro(path)

    @functools.cached_property
    def _ipa(self):
        from kokoro_onnx.tokenizer import Tokenizer
        return Tokenizer()

    def to_ipa(self, text: str) -> str:
        return self._ipa.phonemize(text, "en-us")

    @functools.cached_property
    def hear(self):
        from director import voice
        return voice.whisper()

    def rest(self) -> None:
        """Let go of everything before the painter starts."""
        import gc
        for k in ("_cut", "_far", "speak", "_ipa", "hear"):
            self.__dict__.pop(k, None)
        gc.collect()
