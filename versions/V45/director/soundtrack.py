"""One soundtrack from one file: speak the script, compose the cue sheet, mix, master, listen back.

sound.json: {"duration": s, "cues": [...score sections], "script": {...voice script}}
"""
from __future__ import annotations
import json, os
import numpy as np
from . import score, sfx, sound, voice
from .files import publish, seconds
from videostar import mix as mastering


def validate(spec: dict) -> list[str]:
    d = spec.get("duration")
    if not seconds(d) or not d:
        return ["duration must be a positive number of seconds"]
    errs = score.validate(spec.get("cues"), d)
    if "script" in spec:
        errs += voice.validate(spec["script"])
        errs += [f"{l['id']}: by is after the film's end" for l in spec["script"].get("lines") or []
                 if seconds(l.get("by")) and l["by"] > d + 1e-6]
    if "sfx" in spec:
        errs += sfx.validate(spec["sfx"], d)
    return errs


def make(spec: dict, out: str, speak: voice.Speak | None = None, hear: voice.Hear | None = None,
         places: np.ndarray | None = None, lufs: float = -14.0) -> dict:
    """Writes out/master.wav and out/sound.json. Problems with the voice's timing stop it before the
    music is composed. Without a recogniser the report says the mix was not listened to."""
    errs = validate(spec)
    if errs:
        raise ValueError("soundtrack: " + "; ".join(errs))
    script, lines = spec.get("script"), {}
    if script:
        if speak is None:
            raise ValueError("soundtrack: the script needs a voice")
        said = voice.make(script, os.path.join(out, "voice"), speak)
        if said["problems"]:
            raise ValueError("voice: " + "; ".join(said["problems"]))
        lines = said["lines"]
    music = score.compose(spec["cues"], spec["duration"])
    spoken = [(sound.read(os.path.join(out, "voice", l["id"] + ".wav")), l["at"]) for l in script["lines"]] if script else []
    raw, master = os.path.join(out, "mix.wav"), os.path.join(out, "master.wav")
    mixed = score.mix(music, spoken, places)
    if spec.get("sfx"):
        fx = sfx.render(spec["sfx"], spec["duration"])
        n = min(len(mixed), len(fx))
        mixed[:n] = mixed[:n] + fx[:n]
        peak = float(np.abs(mixed).max())
        if peak > 0.95:
            mixed = mixed * (0.95 / peak)
    sound.write(raw, mixed)
    mastering.master(raw, master, lufs=lufs)
    lost = voice.listen(sound.read(master), script, lines, hear) if script and hear else None
    rep = {"master": master, "duration": spec["duration"], "lines": lines,
           "listened": lost is not None or not script, "lost": lost or []}
    publish(os.path.join(out, "sound.json"), json.dumps(rep, indent=1, ensure_ascii=False) + "\n")
    return rep
