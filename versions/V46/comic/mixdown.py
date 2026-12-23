"""The soundtrack: weather, the sound words, V45's composed score and the voices, mixed, mastered to
-14 LUFS and listened to. The listening is V45's: a recogniser writes down what it hears in the
finished mix where each line is, with no hint of the words."""
from __future__ import annotations
import json
import os
import numpy as np
from . import soundfx
from .anim import Clock, resolve
from .spec import duration, lines as film_lines, timeline
from .voices import V45  # noqa: F401  (puts V45's director on the path)
from director import score, sound, voice
from videostar import audio, mix as mastering
from studio.cut import loudness

SR = sound.SR


def effects(spec: dict) -> np.ndarray:
    """Weather for the whole film, and each shot's sounds at their moments."""
    total = duration(spec)
    level = np.ones(int(total * 20) + 1)
    out = np.zeros((int(round(total * SR)), 2))
    for s in timeline(spec):
        a, n = int(round(s["start"] * 20)), int(round(s["seconds"] * 20))
        if "rain" in s:
            level[a:a + n] = [resolve(s["rain"], Clock(i / 20, s["start"])) for i in range(len(level[a:a + n]))]
        for x in s.get("sounds", []):
            audio.place(out, soundfx.SOUNDS[x["sound"]](), s["start"] + x["at"], x.get("pan", 0.0), 0.5 * x.get("gain", 1.0))
    k = np.ones(5) / 5                                   # no step in the rain at a cut
    level = np.convolve(np.pad(level, 2, mode="edge"), k, "valid")
    return out + soundfx.weather(total, level)[:len(out)]


def script(spec: dict) -> dict:
    """The lines as V45's listening check wants them."""
    return {"lines": [{"id": l["id"], "text": l["text"], "at": l["at"], "by": max(l["by"], l["at"] + 0.5), "critical": l.get("critical", []),
                       **({"accept": l["accept"]} if "accept" in l else {})} for l in film_lines(spec)]}


def make(spec: dict, out: str, hear=None, lufs: float = -14.0) -> dict:
    """Writes out/sound/master.wav and out/sound/sound.json. Needs out/voice/ from the voice step."""
    folder, vdir = os.path.join(out, "sound"), os.path.join(out, "voice")
    with open(os.path.join(vdir, "lines.json"), encoding="utf-8") as f:
        said = json.load(f)
    if said["problems"]:
        raise ValueError("voice: " + "; ".join(said["problems"]))
    total = duration(spec)
    music = score.compose(spec["music"], total) if spec.get("music") else np.zeros((int(round(total * SR)), 2))
    spoken = [(sound.read(os.path.join(vdir, l["id"] + ".wav")), l["at"]) for l in film_lines(spec)]
    raw, master = os.path.join(folder, "mix.wav"), os.path.join(folder, "master.wav")
    sound.write(raw, score.mix(music * spec.get("music_gain", 1.0), spoken, effects(spec), duck=0.55))
    mastering.master(raw, master, lufs=lufs)
    hear = hear or voice.whisper()
    lost = voice.listen(sound.read(master), script(spec), said["lines"], hear)
    rep = {"master": master, "duration": total, "loudness": loudness(master), "lines": said["lines"], "lost": lost}
    with open(os.path.join(folder, "sound.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1)
    return rep
