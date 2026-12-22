"""The narrator, and a check that its words survive the mix.

make() speaks each line of a script with a local, free voice, trims it and says whether it fits the
time it has. listen() cuts each line's stretch out of the FINISHED mix and has a speech recogniser
write down what it hears, with no hint of what was said. In the trailer this version grew from,
"This could be Grok" was clear alone and came back from the mix as "This could be wrong"; only
listening to the mix found it.

A recogniser is not an ear: a line it gets right can still sound bad, and it can misspell a name it
heard well (give those spellings in "accept"). It finds words that are lost, not a poor performance.

The voice and the recogniser are handed in, so tests need neither. The ones used by the command
line are Kokoro (kokoro-onnx) and faster-whisper; both run on the CPU and are optional installs.
"""
from __future__ import annotations
import difflib, os, re
from typing import Callable
import numpy as np
from . import sound
from .files import seconds

SR = sound.SR
PEAK = 0.9
GAP_S = 0.1               # between one line's end and the next one's start
MISSED = 0.34             # share of a line's words the recogniser may miss before it is reported
Speak = Callable[[str, dict], tuple[np.ndarray, int]]       # text (or phonemes), line -> mono, rate
Hear = Callable[[np.ndarray], str]                          # 16 kHz mono -> what it heard


def validate(script: dict) -> list[str]:
    errs, ids = [], set()
    lines = script.get("lines")
    if not isinstance(lines, list) or not lines:
        return ["a script needs lines"]
    for i, l in enumerate(lines, 1):
        n = l.get("id") if isinstance(l.get("id"), str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", l["id"]) else None
        if not n:
            errs.append(f"line {i}: id must be lower-case letters, digits, - or _")
            n = f"line {i}"
        if n in ids:
            errs.append(f"{n}: used twice")
        ids.add(n)
        if not isinstance(l.get("text"), str) or not words(l["text"]):
            errs.append(f"{n}: text is required")
        if not seconds(l.get("at")) or not seconds(l.get("by")) or l["by"] <= l["at"]:
            errs.append(f"{n}: at and by (when it starts, and when it must have ended) are seconds, by after at")
        for w in l.get("critical", []):
            if not set(words(w)) <= set(words(l.get("text") or "")):
                errs.append(f"{n}: critical word {w!r} is not in the line")
    return errs


def words(text: str) -> list[str]:
    return [w.replace("’", "'") for w in re.findall(r"[^\W_]+(?:['’][^\W_]+)?", text.lower())]


def trim(x: np.ndarray, floor: float = 0.004) -> np.ndarray:
    on = np.flatnonzero(np.abs(x) > floor * max(np.abs(x).max(initial=0), 1e-9) / PEAK)
    return x[on[0]:on[-1] + 1] if len(on) else x[:0]


def make(script: dict, out: str, speak: Speak) -> dict:
    """Speak every line into out/ID.wav. "semitones" lowers (or raises) the voice by playing it at
    another speed, so it lengthens it too. Returns {"lines": {id: seconds}, "problems": [...]}: a
    line that is silent, or that ends after its "by" or into the next line."""
    errs = validate(script)
    if errs:
        raise ValueError("script: " + "; ".join(errs))
    got, problems, shift = {}, [], float(script.get("semitones", 0))
    for l in script["lines"]:
        x, rate = speak(l.get("say") or l["text"], {**script.get("voice", {}), **l})
        x = trim(np.asarray(x, float).reshape(-1))
        if not len(x) or np.abs(x).max() < 1e-4:
            problems.append(f"{l['id']}: the voice made no sound")
            continue
        x = sound.resample(x, rate * 2 ** (shift / 12), SR)
        sound.write(os.path.join(out, l["id"] + ".wav"), x / np.abs(x).max() * PEAK)
        got[l["id"]] = round(len(x) / SR, 3)
    order = sorted((l for l in script["lines"] if l["id"] in got), key=lambda l: l["at"])
    for i, l in enumerate(order):
        end = l["at"] + got[l["id"]]
        if end > l["by"] + 1e-6:
            problems.append(f"{l['id']}: ends at {end:.2f} s, {end - l['by']:.2f} s after its limit: shorten it or speak faster")
        elif i + 1 < len(order) and end + GAP_S > order[i + 1]["at"]:
            problems.append(f"{l['id']}: ends at {end:.2f} s, on top of {order[i + 1]['id']} at {order[i + 1]['at']:g} s")
    return {"lines": got, "problems": problems}


def compare(line: dict, heard: str) -> dict | None:
    """What the recogniser lost of a line, or None. A critical word must be there, or one of its
    accepted spellings; the rest of the line may lose a word or so."""
    want, got = words(line["text"]), words(heard)
    alike = {w: {w, *(a for x in line.get("accept", {}).get(w, []) for a in words(x))} for w in want}
    alike.update({words(k)[0]: {words(k)[0], *(a for x in v for a in words(x))} for k, v in line.get("accept", {}).items() if words(k)})
    norm = [next((w for w, ok in alike.items() if g in ok), g) for g in got]
    lost = [w for c in line.get("critical", []) for w in words(c) if w not in norm]
    kept = sum(m.size for m in difflib.SequenceMatcher(None, want, norm, autojunk=False).get_matching_blocks())
    missed = 1 - kept / len(want)
    if not lost and missed <= MISSED:
        return None
    return {"line": line["id"], "severity": 3 if lost else 2, "said": line["text"], "heard": heard.strip(), "lost": lost,
            "missed": round(missed, 2)}


def listen(mix: np.ndarray, script: dict, lengths: dict[str, float], hear: Hear, before: float = 0.25, after: float = 0.4) -> list[dict]:
    """Every line the recogniser cannot get back out of the finished mix, worst first."""
    out = []
    for l in script["lines"]:
        if l["id"] not in lengths:
            raise ValueError(f"{l['id']}: not spoken, so it cannot be listened for")
        a, b = max(0.0, l["at"] - before), l["at"] + lengths[l["id"]] + after
        x = mix[int(a * SR):int(b * SR)].mean(1)
        p = compare(l, hear(sound.resample(x, SR, 16000)) if len(x) else "")
        if p:
            out.append({**p, "t": l["at"]})
    return sorted(out, key=lambda p: (-p["severity"], p["t"]))


def kokoro(models: str) -> Speak:
    """The Kokoro voice. models: the folder with kokoro-v1.0.onnx and voices-v1.0.bin. A line's
    settings: "blend" ({voice: weight}), "speed", and "phonemes": true when "say" is in IPA."""
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(models, "kokoro-v1.0.onnx"), os.path.join(models, "voices-v1.0.bin"))

    def speak(text: str, o: dict) -> tuple[np.ndarray, int]:
        blend = o.get("blend") or {"am_onyx": 1.0}
        total = sum(blend.values())
        v = sum(k.get_voice_style(n) * (w / total) for n, w in blend.items())
        return k.create(text, voice=v, speed=o.get("speed", 1.0), lang=o.get("lang", "en-us"),
                        is_phonemes=bool(o.get("phonemes") and o.get("say")))
    return speak


def whisper(model: str = "base.en") -> Hear:
    """The faster-whisper recogniser, given no prompt: a hint of the names would let it hear them."""
    from faster_whisper import WhisperModel
    m = WhisperModel(model, compute_type="int8", cpu_threads=2)

    def hear(x: np.ndarray) -> str:
        return " ".join(s.text for s in m.transcribe(x.astype("float32"), condition_on_previous_text=False)[0])
    return hear
