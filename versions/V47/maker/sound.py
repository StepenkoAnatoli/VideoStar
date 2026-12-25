"""Voices, music and the mix. The narrator and the other voices are Kokoro's, free and on this machine; the music is
V45's score; the parts are mixed by V46's comic mixer, which keeps the silence before a hit silent."""
from __future__ import annotations
import difflib
import os
import re
import numpy as np
from comic import mixdown
from director import sound, voice
from videostar import mix as mastering

SR = sound.SR
LUFS = -14.0
TAKES = ((1.0, True), (1.0, False), (1.08, True), (.93, False), (.88, True))       # pace, and whether the full stop is spoken: without it the last word is held less
CAST = {"narrator": ({"am_michael": .5, "bm_george": .5}, .88, -1), "man": ({"am_michael": 1}, .95, 0), "older man": ({"bm_george": 1}, .86, -1.5), "young man": ({"am_puck": 1}, 1.0, 0),
        "woman": ({"af_heart": 1}, 1.0, 0), "calm woman": ({"af_heart": .6, "bf_emma": .4}, .9, 0), "young woman": ({"af_bella": 1}, 1.02, 0)}


def role(b: dict, by: str) -> str:
    return b.get("voices", {}).get(by, "narrator")


def phonemes(text: str, says: dict, to_ipa) -> str | None:
    """The line in sounds, where a name in it is said the owner's way. says: {"Aidal": "ˈeɪdˌɑːl"}. None: nothing special in it."""
    names = [n for n in says if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text, re.I)]
    if not names:
        return None
    out = []
    for part in re.split("(" + "|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in sorted(names, key=len, reverse=True)) + ")", text, flags=re.I):
        own = next((says[n] for n in names if n.lower() == part.lower()), None)
        out.append(own if own else " ".join(to_ipa(part).split()) if part.strip(" .,!?;:") else part.strip())
    return re.sub(r"\s+([.,!?;:])", r"\1", " ".join(x for x in out if x))


def speak(line: dict, b: dict, says: dict, names, tools, out: str) -> str:
    """Say one line into out (a wave file). A take that a recogniser does not understand is said again another way.
    Returns a note if no take was clear."""
    blend, pace, shift = CAST[role(b, line["by"])]
    ipa, first, heard = phonemes(line["say"], says, tools.to_ipa), None, ""
    for speed, stop in TAKES:
        text = ipa or line["say"]
        text = text if stop else text.rstrip(". ")
        x, rate = tools.speak(text, {"blend": blend, "speed": pace * speed, **({"phonemes": True, "say": text} if ipa else {})})
        x = voice.trim(np.asarray(x, float).reshape(-1))
        if not len(x) or np.abs(x).max() < 1e-4:
            raise ValueError(f"the voice made no sound for: {line['say']!r}")
        x = sound.resample(x, rate * 2 ** (shift / 12), SR)
        x = x / np.abs(x).max() * voice.PEAK
        got = tools.hear(alone(x))
        if first is None:
            first, heard = x, got
        if not heard_wrong(line["say"], got, names):
            sound.write(out, x)
            return ""
    sound.write(out, first)
    return f"not clear in {len(TAKES)} takes: I hear {heard.strip()!r}"


def alone(x: np.ndarray) -> np.ndarray:
    """A line as the recogniser wants it: 16 kHz, with a little silence round it."""
    return sound.resample(np.pad(x, (SR // 4, SR // 4)), SR, 16000)


NUMBER = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty
ninety hundred thousand million billion first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth twentieth thirtieth""".split())
UNITS = {"dollar", "dollars", "euro", "euros", "pound", "pounds", "cent", "cents", "percent"}


def counted(ws: list[str]) -> list[str]:
    """Words with each number as one sign: a recogniser writes $3 for three dollars, and 7.30 for seven thirty. That a
    number was said is checked, and not which one."""
    is_n = [w in NUMBER or w[0].isdigit() for w in ws]
    out = []
    for i, w in enumerate(ws):
        near = i > 0 and out and out[-1] == "#"
        if is_n[i] or near and (w in UNITS or w in ("and", "point") and i + 1 < len(ws) and is_n[i + 1]):
            if not near:
                out.append("#")
        else:
            out.append(w)
    return out


def heard_wrong(text: str, heard: str, names) -> bool:
    """Whether a line alone was not understood. What was heard in the place of a name does not count: a recogniser has never met it."""
    want, got = counted(voice.words(text)), counted(voice.words(heard))
    own = {w for n in names for w in voice.words(n)}
    if all(w in own for w in want):
        return not got
    wrong = 0
    for tag, a, b, c, d in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if tag != "equal" and not any(w in own for w in want[a:b]) and not (tag == "insert" and (a and want[a - 1] in own or a < len(want) and want[a] in own)):
            wrong += max(b - a, d - c)
    return wrong > len(want) // voice.ONE_IN


def air(n: int, seed: int = 5) -> np.ndarray:
    """The sound of a quiet room, so that no silence is dead."""
    g = np.random.default_rng(seed)
    x = np.stack([sound.band(g.standard_normal(n), 120, 1400) for _ in range(2)], 1)
    return x / (np.abs(x).max() + 1e-9) * .010


def make(times: dict, cues: list[dict], voice_file, out: str, stems: str) -> dict:
    """The mix, mastered, and its parts."""
    n = int(round(times["seconds"] * SR))
    music = mixdown.compose(cues, times["seconds"])[:n]
    spoken = [(sound.read(voice_file(x["id"])), x["at"]) for x in times["spoken"]]
    hits = np.zeros((n, 2))
    parts = mixdown.mix(music * .85, spoken, air(n), hits, duck=.58)
    loudest = max(1.0, *(np.abs(x).max() for x in parts.values()))
    for name, x in parts.items():
        sound.write(os.path.join(stems, name + ".wav"), x / loudest)
    raw = out[:-4] + ".raw.wav"
    sound.write(raw, sum(parts.values()))
    got = mastering.master(raw, out, lufs=LUFS, tp=-1.5)
    os.unlink(raw)
    return got


def listen(times: dict, voice_file, master: str, hear, names, fine=()) -> list[str]:
    """Lines the mix covers: what a recogniser hears in the finished mix against what it hears in the voice alone.
    fine: the lines somebody listened to and understood."""
    mix, out = sound.read(master), []
    for x in times["spoken"]:
        if x["id"] in fine:
            continue
        dry = hear(alone(sound.read(voice_file(x["id"])).mean(1)))
        if heard_wrong(x["text"], dry, names):
            out.append(f"{x['id']} {x['text']!r} is not clear: I hear {dry.strip()!r}")
            continue
        a, z = max(0.0, x["at"] - .25), x["at"] + x["seconds"] + .35
        got = hear(sound.resample(mix[int(a * SR):int(z * SR)].mean(1), SR, 16000))
        if heard_wrong(x["text"], got, names):
            out.append(f"{x['id']} {x['text']!r} gets lost in the music: I hear {got.strip()!r}")
    return out
