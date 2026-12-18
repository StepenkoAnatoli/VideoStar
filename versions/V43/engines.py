"""Offline speech engines that turn audio into timed words. Each import is lazy, so only the
engine you use needs installing.

| engine       | package (licence)                       | model (licence)                              | words timed |
|--------------|-----------------------------------------|----------------------------------------------|-------------|
| pocketsphinx | pocketsphinx 5.1.1 (BSD-2-Clause style) | en-us, inside the wheel (BSD-style)          | yes; also forced alignment to a known script |
| vosk         | vosk 0.3.45 (Apache-2.0)                | VOSK_MODEL folder, e.g. small-en-us-0.15 (Apache-2.0) | yes |
| moonshine    | moonshine-voice 0.1.6 (MIT)             | English models MIT; some older non-English models non-commercial | yes |
| whisper      | faster-whisper 1.2.1 (MIT)              | Whisper weights (MIT), WHISPER_MODEL name or folder; covers Hebrew | yes |

PocketSphinx is the only one whose model ships in its pip package, so it works with no download.
Its accuracy on open speech is low; its strength is aligning a script you already have (the
narration text) to the audio, which is what VideoStar captions need most. Use Whisper or
Moonshine for speech without a script.
"""
from __future__ import annotations

import math
import os
import re
import subprocess
from array import array

from captions import Word

SR = 16000


def decode(path: str, sr: int = SR) -> bytes:
    """Any audio or video file -> mono 16-bit PCM at sr, through FFmpeg."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-f", "s16le",
                          "-ac", "1", "-ar", str(sr), "-"], capture_output=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffmpeg could not read {path}: {out.stderr.decode(errors='replace').strip()}")
    return out.stdout


def drop_silent(words: list[Word], pcm: bytes, sr: int = SR, floor_db: float = -45.0) -> list[Word]:
    """Remove words whose stretch of audio is near silence.

    Recognisers trained to always output something will "hear" a word in digital silence or a
    room tone (PocketSphinx heard "dog" in 1.5 s of silence in testing). A word whose RMS level
    is below floor_db dBFS is dropped.
    """
    a = array("h")
    a.frombytes(pcm)
    out = []
    for w in words:
        seg = a[int(w.start * sr):max(int(w.end * sr), int(w.start * sr) + 1)]
        if not seg:
            continue
        rms = (sum(x * x for x in seg) / len(seg)) ** 0.5 / 32768.0
        if rms > 0 and 20 * math.log10(rms) >= floor_db:
            out.append(w)
    return out


def _floats(pcm: bytes) -> list[float]:
    a = array("h")
    a.frombytes(pcm)
    return [x / 32768.0 for x in a]


# ---------------------------------------------------------------- PocketSphinx

_FILLER = re.compile(r"^(<s>|</s>|<sil>|\[.*\]|\+\+.*\+\+)$")


def _ps_words(decoder, frame_rate: int) -> list[Word]:
    out = []
    for seg in decoder.seg():
        if _FILLER.match(seg.word):
            continue
        text = re.sub(r"\(\d+\)$", "", seg.word)          # was(2) -> was
        out.append(Word(text, seg.start_frame / frame_rate, (seg.end_frame + 1) / frame_rate,
                        round(float(seg.prob), 3)))
    return out


def _split_known(lookup, word: str, parts: int = 3) -> list[str] | None:
    """Split an out-of-dictionary word into the fewest dictionary words (at most `parts`), each
    at least two letters, preferring the split whose shortest piece is longest:
    holdshort -> hold short, videostar -> video star (not videos tar)."""
    if lookup(word):
        return [word]

    def splits(w, n):
        if lookup(w):
            yield [w]
        if n > 1:
            for i in range(2, len(w) - 1):
                if lookup(w[:i]):
                    for rest in splits(w[i:], n - 1):
                        yield [w[:i]] + rest
    found = [x for x in splits(word, parts) if all(len(p) >= 2 for p in x)]
    if not found:
        return None
    return min(found, key=lambda x: (len(x), -min(len(p) for p in x)))


def align_words(decoder, script: str) -> list[str]:
    """The script as words PocketSphinx can align. Names the dictionary does not know are split
    into words it does know (Holdshort -> hold short); anything else unknown is left out, and the
    audio for it is absorbed by its neighbours. Numbers are left out too: write them as words in
    the script to have them timed."""
    out = []
    for raw in re.findall(r"[a-z']+", script.lower().replace("’", "'")):
        parts = _split_known(decoder.lookup_word, raw.strip("'"))
        if parts:
            out += parts
    return out


def pocketsphinx(path: str, script: str | None = None) -> list[Word]:
    """Transcribe with PocketSphinx, or align `script` to the audio when it is given.

    Alignment fails (RuntimeError) when the script does not match what was said well enough to
    find a path through it.
    """
    from pocketsphinx import Decoder
    pcm = decode(path)
    d = Decoder(samprate=SR, loglevel="FATAL")
    frame_rate = int(d.config["frate"])
    if script is not None:
        text = " ".join(align_words(d, script))
        if not text:
            raise ValueError("script has no English words to align")
        d.set_align_text(text)
    d.start_utt()
    d.process_raw(pcm, full_utt=True)
    d.end_utt()
    if d.hyp() is None:
        if script is not None:
            raise RuntimeError("PocketSphinx could not align the script to this audio")
        return []
    words = _ps_words(d, frame_rate)
    # A forced alignment keeps every script word, so only open recognition is gated.
    return words if script is not None else drop_silent(words, pcm)


# ---------------------------------------------------------------- Vosk

def vosk(path: str, script: str | None = None, model: str | None = None) -> list[Word]:
    import json
    from vosk import KaldiRecognizer, Model, SetLogLevel
    model = model or os.environ.get("VOSK_MODEL")
    if not model:
        raise RuntimeError("set VOSK_MODEL to an unpacked Vosk model folder")
    SetLogLevel(-1)
    rec = KaldiRecognizer(Model(model), SR)
    rec.SetWords(True)
    pcm = decode(path)
    out: list[Word] = []
    step = SR * 2 * 4
    for i in range(0, len(pcm), step):
        if rec.AcceptWaveform(pcm[i:i + step]):
            out += _vosk_words(json.loads(rec.Result()))
    out += _vosk_words(json.loads(rec.FinalResult()))
    return drop_silent(out, pcm)


def _vosk_words(res: dict) -> list[Word]:
    return [Word(r["word"], r["start"], r["end"], r.get("conf")) for r in res.get("result", [])]


# ---------------------------------------------------------------- Moonshine

def moonshine(path: str, script: str | None = None, model: str | None = None) -> list[Word]:
    """English only here: its English models are MIT. Older non-English base models are under a
    non-commercial licence, so this adapter refuses to pick a language."""
    from moonshine_voice import Transcriber, get_model_for_language
    if model:
        from moonshine_voice import ModelArch
        root, arch = model, ModelArch[os.environ.get("MOONSHINE_ARCH", "BASE")]
    else:
        root, arch = get_model_for_language("en", include_word_timestamps=True)
    pcm = decode(path)
    t = Transcriber(root, arch, options={"word_timestamps": True})
    try:
        tr = t.transcribe_without_streaming(_floats(pcm), SR)
    finally:
        t.close()
    out = []
    for line in tr.lines:
        for w in line.words or []:
            out.append(Word(w.word, w.start, w.end, round(float(w.confidence), 3)))
    return drop_silent(out, pcm)


# ---------------------------------------------------------------- Whisper

def whisper(path: str, script: str | None = None, model: str | None = None,
            language: str | None = None) -> list[Word]:
    from faster_whisper import WhisperModel
    model = model or os.environ.get("WHISPER_MODEL", "small")
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _ = m.transcribe(path, word_timestamps=True, language=language,
                               initial_prompt=script, vad_filter=True)
    out = []
    for seg in segments:
        for w in seg.words or []:
            out.append(Word(w.word.strip(), w.start, w.end, round(float(w.probability), 3)))
    return out


ENGINES = {"pocketsphinx": pocketsphinx, "vosk": vosk, "moonshine": moonshine, "whisper": whisper}


def transcribe(path: str, engine: str = "pocketsphinx", script: str | None = None, **kw) -> list[Word]:
    if engine not in ENGINES:
        raise ValueError(f"unknown engine {engine!r}; choose from {', '.join(ENGINES)}")
    return ENGINES[engine](path, script=script, **kw)
