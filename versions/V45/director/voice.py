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
import difflib, os, re, unicodedata
from collections import Counter
from typing import Callable
import numpy as np
from . import sound
from .files import seconds

SR = sound.SR
PEAK = 0.9
GAP_S = 0.1               # between one line's end and the next one's start
ONE_IN = 5                # the recogniser may get one word in this many wrong; a shorter line, none
NOT = {"not", "no", "never", "without", "nothing", "nobody", "none", "cannot"}      # and every ...n't: these turn a line round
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
        if len(words(l.get("text") or "")) >= ONE_IN and not isinstance(l.get("critical"), list):
            errs.append(f"{n}: a word of this line may be lost unseen, so name the critical ones, or write [] if none matters")
        for w in l.get("critical") or []:
            if not set(words(w)) <= set(words(l.get("text") or "")):
                errs.append(f"{n}: critical word {w!r} is not in the line")
        errs += [f"{n}: accept: {e}" for e in _bad_spellings(l)]
    return errs


def words(text: str) -> list[str]:
    return [w.replace("’", "'") for w in re.findall(r"[^\W_]+(?:['’][^\W_]+)?", unicodedata.normalize("NFC", text).lower())]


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
    speakers = script.get("speakers") or {}
    for l in script["lines"]:
        sp_opts = speakers.get(l.get("speaker"), {}) if l.get("speaker") else {}
        opts = {**script.get("voice", {}), **sp_opts, **l}
        line_shift = float(opts.get("semitones", shift))
        x, rate = speak(l.get("say") or l["text"], opts)
        x = trim(np.asarray(x, float).reshape(-1))
        if not len(x) or np.abs(x).max() < 1e-4:
            problems.append(f"{l['id']}: the voice made no sound")
            continue
        x = sound.resample(x, rate * 2 ** (line_shift / 12), SR)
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


def _bad_spellings(line: dict) -> list[str]:
    """Why a line's accepted spellings could hide a lost word. One is put back as the word it stands
    for, so it must not be anything else that can be heard there."""
    accept, line_words = line.get("accept", {}), words(line.get("text") or "")
    if not isinstance(accept, dict) or not all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in accept.values()):
        return ["write it as {word: [spellings]}"]
    errs, taken = [], {}
    for key, spellings in accept.items():
        k = words(key)
        spots = [i for i in range(len(line_words)) if k and line_words[i:i + len(k)] == k]
        if not spots:
            errs.append(f"{key!r} is not in the line")
            continue
        # what can be heard with nothing wrong, with all or part of one of the words lost, and with all of them lost
        heard = [line_words, [w for i, w in enumerate(line_words) if not any(a <= i < a + len(k) for a in spots)]]
        heard += [line_words[:a + i] + line_words[a + j:] for a in spots for i in range(len(k)) for j in range(i + 1, len(k) + 1)]
        for x in spellings:
            w = words(x)
            if not w or (set(w) <= set(k)):
                errs.append(f"{x!r} is empty, or only part of {key!r}")
            elif any(h[i:i + len(w)] == w for h in heard for i in range(len(h))):
                errs.append(f"{x!r} is what the line itself says, or would say with {key!r} lost")
            elif bool(_nots(w)) != bool(_nots(k)):
                errs.append(f"{x!r} turns {key!r} round")
            elif taken.setdefault(tuple(w), key) != key:
                errs.append(f"{x!r} stands for two words")
    return errs


def _spelled(got: list[str], accept: dict) -> list[str]:
    """What was heard, with each accepted spelling (one word or several) put back as the script has it."""
    for key, spellings in accept.items():
        for s in sorted((words(x) for x in spellings), key=len, reverse=True):
            out, i = [], 0
            while i < len(got):
                hit = bool(s) and got[i:i + len(s)] == s
                out += words(key) if hit else got[i:i + 1]
                i += len(s) if hit else 1
            got = out
    return got


def _nots(ws: list[str]) -> list[str]:
    return [w for w in ws if w in NOT or w.endswith("n't")]


def compare(line: dict, heard: str, before: str = "", after: str = "") -> dict | None:
    """What the recogniser got wrong in a line, or None. A critical word must be there each time the
    line says it, in its own or an accepted spelling, and no "not" may be lost or added. Of the other
    words, one in ONE_IN may be missing, replaced or added; a shorter line must be whole.

    before and after: the words of the lines whose sound reaches into what was heard. Words added at
    the line's ends do not count, except a "not": that is a fault unless the neighbour on that side
    says that same word, that close to the edge."""
    want, got = words(line["text"]), _spelled(words(heard), line.get("accept") or {})
    critical = {w for c in line.get("critical") or [] for w in words(c)}
    lost, wrong, turned = [], 0, False
    for tag, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        n, first, last = d - c, a == 0, b == len(want)
        wrong += b - a if first or last else max(b - a, n)
        near = (words(before)[-n:] if first and n else []) + (words(after)[:n] if last else [])
        was, now = _nots(want[a:b]), _nots(got[c:d])
        turned = turned or len(now) < len(was) or (Counter(now) - Counter(_nots(near))).total() > len(was)
        lost += [w for w in want[a:b] if w not in lost and (w in critical or (w in was and len(now) < len(was)))]
    if not lost and not turned and wrong <= len(want) // ONE_IN:
        return None
    return {"line": line["id"], "severity": 3 if lost or turned else 2, "said": line["text"], "heard": heard.strip(), "lost": lost,
            "missed": round(wrong / len(want), 2)}


def listen(mix: np.ndarray, script: dict, lengths: dict[str, float], hear: Hear, before: float = 0.25, after: float = 0.4) -> list[dict]:
    """Every line the recogniser cannot get back out of the finished mix, worst first."""
    errs = validate(script)
    if errs:
        raise ValueError("script: " + "; ".join(errs))
    lines = sorted(script["lines"], key=lambda l: l["at"])
    for l in lines:
        if l["id"] not in lengths:
            raise ValueError(f"{l['id']}: not spoken, so it cannot be listened for")
    out = []
    for i, l in enumerate(lines):
        a, b = max(0.0, l["at"] - before), l["at"] + lengths[l["id"]] + after
        x = mix[int(a * SR):int(b * SR)].mean(1)
        p = compare(l, hear(sound.resample(x, SR, 16000)) if len(x) else "",
                    " ".join(o["text"] for o in lines[:i] if o["at"] + lengths[o["id"]] > a),
                    " ".join(o["text"] for o in lines[i + 1:] if o["at"] < b))
        if p:
            out.append({**p, "t": l["at"]})
    return sorted(out, key=lambda p: (-p["severity"], p["t"]))


def _kokoro_blend(o: dict) -> dict[str, float]:
    """Resolve a Kokoro voice blend from either 'blend' ({name: weight}) or string 'voice'."""
    if o.get("blend"):
        return dict(o["blend"])
    if isinstance(o.get("voice"), str) and o["voice"].strip():
        return {o["voice"].strip(): 1.0}
    return {"am_onyx": 1.0}


def kokoro(models: str) -> Speak:
    """The Kokoro voice. models: the folder with kokoro-v1.0.onnx and voices-v1.0.bin. A line's
    settings: "voice" (name) or "blend" ({voice: weight}), "speed", and "phonemes": true when "say" is in IPA."""
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(models, "kokoro-v1.0.onnx"), os.path.join(models, "voices-v1.0.bin"))

    def speak(text: str, o: dict) -> tuple[np.ndarray, int]:
        blend = _kokoro_blend(o)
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


def edge_tts(default_voice: str = "en-US-AndrewNeural") -> Speak:
    """Neural TTS voice via Microsoft edge-tts + ffmpeg decoding to mono float PCM at 24 kHz.
    Per-speaker/line options: 'edge_voice', 'rate' (e.g. '+10%'), 'pitch' (e.g. '-8Hz')."""
    import asyncio, subprocess, tempfile, edge_tts as _edge

    def speak(text: str, o: dict) -> tuple[np.ndarray, int]:
        vname = o.get("edge_voice") or default_voice
        rate = o.get("rate", "+0%")
        pitch = o.get("pitch", "+0Hz")
        with tempfile.TemporaryDirectory() as td:
            mp3 = os.path.join(td, "line.mp3")
            wav = os.path.join(td, "line.wav")
            async def _run():
                comm = _edge.Communicate(text, voice=vname, rate=rate, pitch=pitch)
                await comm.save(mp3)
            asyncio.run(_run())
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "24000", wav], check=True)
            return sound.read(wav), 24000
    return speak
