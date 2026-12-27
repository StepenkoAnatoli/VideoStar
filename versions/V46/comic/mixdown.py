"""The soundtrack: weather, the sound words, V45's composed score and the voices, mixed, mastered to
-14 LUFS and listened to. The listening is V45's: a recogniser writes down what it hears in the
finished mix where each line is, with no hint of the words."""
from __future__ import annotations
import json
import os
import numpy as np
from . import soundfx, voices
from .anim import Clock, resolve
from .film import file_hash
from .spec import duration, lines as film_lines, timeline
from .voices import V45  # noqa: F401  (puts V45's director on the path)
from director import score, sound, voice
from director.files import digest
from videostar import audio, mix as mastering
from studio.cut import loudness

SR = sound.SR


def effects(spec: dict) -> tuple[np.ndarray, np.ndarray]:
    """Weather for the whole film, and each shot's sounds at their moments: two tracks."""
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
    return soundfx.weather(total, level)[:len(out)], out


def compose(cues: list[dict], total: float) -> np.ndarray:
    """V45's score.compose with its last two steps the other way round. V45 cuts the short silence before a strong
    section and then adds the hall, whose tail fills it again (7 to 13 dB deep, not 26). Here the hall comes first."""
    errs = score.validate(cues, total)
    if errs:
        raise ValueError("score: " + "; ".join(errs))
    m = np.zeros((int(round(total * SR)), 2))
    for i, c in enumerate(cues):
        score.MOODS[c["mood"]](m, c["at"], c["to"], 1000 * (i + 1))
    m = sound.hall(m, 3.0, 0.26)
    for c in cues:
        score.breath(m, c["at"], 0.12 if c["mood"] in score.STRONG else 0)
    return m


def mix(music: np.ndarray, spoken: list, weather: np.ndarray, hits: np.ndarray, duck: float) -> dict:
    """V45's score.mix, kept in its parts: what voice, music, ambience and effects each put into the mix, so that one
    can be measured against another. The bed is squeezed and ducked as one; each part takes its share. Their sum is
    score.mix's own output, and a test holds them to that."""
    vo = np.zeros_like(music)
    for x, at in spoken:
        x = sound.band(x.mean(1) if x.ndim == 2 else x, 70, 12000)
        x = x + 0.25 * sound.band(x, 80, 220) + 0.5 * sound.band(x, 1800, 6500)
        audio.place(vo, np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6), at, gain=0.68)
    level = np.clip(score._average(np.abs(vo).max(1), int(0.06 * SR)) / 0.12, 0, 1)
    level = score._average(level, int(0.12 * SR))
    parts = {"music": music * 0.6, "ambience": weather, "effects": hits}
    bed = sum(parts.values()) * 1.05
    gain = 1.05 * np.divide(np.tanh(bed), bed, out=np.ones_like(bed), where=np.abs(bed) > 1e-12) * (1 - duck * level)[:, None]
    out = {"voice": sound.hall(vo, 1.9, 0.12, 11) if spoken else vo, **{k: v * gain for k, v in parts.items()}}
    n = min(len(vo), int(0.6 * SR))
    fade = np.concatenate([np.ones(len(vo) - n), np.linspace(1, 0, n)])[:, None]
    out = {k: v * fade for k, v in out.items()}
    peak = max(1.0, np.abs(sum(out.values())).max() / 0.97)
    return {k: v / peak for k, v in out.items()}


def script(spec: dict) -> dict:
    """The lines as V45's listening check wants them."""
    return {"lines": [{"id": l["id"], "text": l["text"], "at": l["at"], "by": max(l["by"], l["at"] + 0.5), "critical": l.get("critical", []),
                       **({"accept": l["accept"]} if "accept" in l else {})} for l in film_lines(spec)]}


def made_for(spec: dict) -> str:
    """The digest of what the story gives the sound: its words, who says them and how, their moments, the music, the weather, the sounds and the length."""
    heard = [[s["start"], s["seconds"], s.get("rain"), s.get("sounds", [])] for s in timeline(spec)]
    return digest([script(spec), voices.made_for(spec), spec.get("music"), spec.get("music_gain", 1.0), heard, duration(spec)])


def make(spec: dict, out: str, hear=None, lufs: float = -14.0) -> dict:
    """Writes out/sound/master.wav, the mix's parts in out/sound/stems/ and out/sound/sound.json. Needs out/voice/ from the voice step."""
    folder, vdir = os.path.join(out, "sound"), os.path.join(out, "voice")
    if not os.path.exists(os.path.join(vdir, "lines.json")):
        raise ValueError("there are no voices yet: run voice first")
    with open(os.path.join(vdir, "lines.json"), encoding="utf-8") as f:
        said = json.load(f)
    if said.get("made_for") != voices.made_for(spec):
        raise ValueError("the voices were made for another version of the story: run voice again")
    if said["problems"]:
        raise ValueError("voice: " + "; ".join(said["problems"]))
    total = duration(spec)
    music = compose(spec["music"], total) if spec.get("music") else np.zeros((int(round(total * SR)), 2))
    spoken = [(sound.read(os.path.join(vdir, l["id"] + ".wav")), l["at"]) for l in film_lines(spec)]
    raw, master, report = (os.path.join(folder, n) for n in ("mix.wav", "master.wav", "sound.json"))
    if os.path.exists(report):                      # it speaks for the mix before this one
        os.unlink(report)
    parts = mix(music * spec.get("music_gain", 1.0), spoken, *effects(spec), duck=0.55)
    loudest = max(1.0, *(np.abs(x).max() for x in parts.values()))      # a part alone may pass full scale; all are lowered alike
    for name, x in parts.items():
        sound.write(os.path.join(folder, "stems", name + ".wav"), x / loudest)
    sound.write(raw, sum(parts.values()))
    mastering.master(raw, master, lufs=lufs)
    lost = voice.listen(sound.read(master), script(spec), said["lines"], hear or voice.whisper()) if spoken else []
    rep = {"made_for": made_for(spec), "master": master, "heard": file_hash(master), "duration": total, "loudness": loudness(master), "lines": said["lines"], "lost": lost}
    with open(report, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1)
    return rep
