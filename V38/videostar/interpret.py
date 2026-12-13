"""Prompt interpretation: one sentence or paragraph -> Production draft.

A deterministic baseline that works offline. A language model can replace
draft_production via the director hook in cli.py; its output must still pass
Production.validate(), which is what keeps the rest of the pipeline generic.
"""
from __future__ import annotations
import re
from .spec import Production, Shot, Beat, Character
from .styles import match_style

# Relative time weights: slow, careful actions get more screen time.
SLOW = ("slowly", "carefully", "gently", "breath", "raises", "extends", "follows", "watches")
FAST = ("notices", "glances", "blinks", "turns", "takes flight", "jumps", "snaps")
SOUND_HINTS = {
    "breath": "breath", "flight": "wing_flutter", "flutter": "wing_flutter", "garden": "birds",
    "forest": "birds", "wind": "breeze", "rain": "rain", "city": "traffic", "smile": "music_swell",
    "delight": "music_swell", "footstep": "footstep", "walks": "footstep", "door": "door", "type": "keyboard",
}
CHAR_WORDS = r"(woman|man|girl|boy|child|developer|engineer|grandmother|grandfather|robot|cat|dog|person)"


def split_actions(text: str) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    parts = []
    for s in sents:
        for p in re.split(r",\s*(?:and\s+)?|\s+and\s+(?=[a-z]+s\b)", s):
            p = p.strip(" .")
            if len(p.split()) >= 2:
                parts.append(p)
    return parts


def weight(action: str) -> float:
    a = action.lower()
    w = 1.0
    w += 0.5 * sum(k in a for k in SLOW)
    w -= 0.3 * sum(k in a for k in FAST)
    return max(0.4, w)


def allocate(actions: list[str], duration: float) -> list[Beat]:
    ws = [weight(a) for a in actions]
    total = sum(ws)
    beats, t = [], 0.0
    for i, (a, w) in enumerate(zip(actions, ws)):
        end = duration if i == len(actions) - 1 else round(t + duration * w / total, 2)
        sounds = sorted({v for k, v in SOUND_HINTS.items() if k in a.lower()})
        beats.append(Beat(start=t, end=end, action=a, sound=sounds))
        t = end
    return beats


def detect_format(prompt: str) -> str:
    p = prompt.lower()
    if any(k in p for k in ("vertical", "short", "tiktok", "reel", "9:16")):
        return "short"
    return "cinematic"


def detect_duration(prompt: str, default: float = 8.0) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*-?\s*(?:s|sec|second)s?\b", prompt.lower())
    if m:
        return float(m.group(1))
    words = {"eight": 8, "six": 6, "ten": 10, "twelve": 12, "fifteen": 15, "five": 5}
    m = re.search(r"\b(" + "|".join(words) + r")[- ]second", prompt.lower())
    return float(words[m.group(1)]) if m else default


def draft_production(prompt: str, style: str | None = None, title: str = "Untitled") -> Production:
    duration = detect_duration(prompt)
    actions = split_actions(prompt) or [prompt.strip()]
    first = actions[0]
    env = ""
    m = re.search(r"\b(?:in|on|at)\s+(?:a|an|the)\s+([^,.]+)", prompt)
    if m:
        env = m.group(1).strip()
    chars = []
    cm = re.search(r"((?:a|an)\s+(?:[a-z-]+\s+){0,3}" + CHAR_WORDS + r")", prompt.lower())
    if cm:
        chars.append(Character(name="lead", description=cm.group(1)))
    beats = allocate(actions[1:] if env and len(actions) > 2 and first.lower().startswith(("a ", "an ")) else actions, duration)
    shot = Shot(id="s01", duration=duration, beats=beats)
    return Production(title=title, logline=first, style=style or match_style(prompt),
                      format=detect_format(prompt), characters=chars, environment=env, shots=[shot],
                      constraints=["one continuous shot", "no captions or on-screen text", "consistent identity"])
