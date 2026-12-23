"""Values that move. Anywhere the comic file gives a number, it may give instead:

  {"keys": [[t, v], [t, v], ...], "ease": "smooth"}   keyframes in the shot's seconds (ease: smooth, linear, in, out, snap)
  {"wave": amp, "hz": f, "phase": p, "base": b}    a restless sway: two sines that never quite repeat
  {"ramp": rate, "base": b, "hold": s}              b + rate x the film's seconds: something that runs on (held s seconds at a time)
  {"lip": "who"} / {"lip": "who", "part": "wide"}  that character's mouth, from the voice track
  {"blink": "who"}                                  that character's eyelids

resolve() walks a whole layer or camera and returns plain numbers for one moment.
"""
from __future__ import annotations
import math

EASE = {"linear": lambda u: u, "smooth": lambda u: u * u * (3 - 2 * u), "in": lambda u: u * u, "out": lambda u: 1 - (1 - u) ** 2,
        "snap": lambda u: 1 - (1 - u) ** 4}


def key(keys, t: float, ease: str = "smooth"):
    """The value at t of [[t, v], ...]; v may be a number or a list of numbers."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = EASE[ease]((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return [x + (y - x) * u for x, y in zip(a, b)] if isinstance(a, list) else a + (b - a) * u
    return keys[-1][1]


def wave(t: float, amp: float, hz: float = 0.5, phase: float = 0.0, base: float = 0.0) -> float:
    return base + amp * (0.7 * math.sin(2 * math.pi * (hz * t + phase)) + 0.3 * math.sin(2 * math.pi * (hz * 2.37 * t + phase * 1.7)))


def blink(t: float, seed: int = 0, every: float = 3.1) -> float:
    """Eyelids: 0 open, 1 shut. A blink of four frames every few seconds, at times fixed by the seed."""
    period = every * (0.75 + 0.5 * ((seed * 0.6180339887) % 1))
    u = (t + period * ((seed * 0.3819660113) % 1)) % period
    return (0.0, 0.6, 1.0, 1.0, 0.5)[int(u * 24)] if u < 5 / 24 else 0.0


class Clock:
    """What a moment of the film knows: its time in the shot and in the film, and who is speaking."""

    def __init__(self, t: float, start: float = 0.0, mouths: dict | None = None, seeds: dict | None = None):
        self.t, self.film, self.mouths, self.seeds = t, start + t, mouths or {}, seeds or {}

    def lip(self, who: str, part: str = "open") -> float:
        """The mouth of `who` now, held for two frames at a time as drawn animation is."""
        t = math.floor(self.film * 12) / 12
        for line in self.mouths.get(who, []):
            i = int((t - line["at"]) * line["rate"])
            if 0 <= i < len(line[part]):
                return line[part][i]
        return 0.0


def resolve(v, clock: Clock):
    if isinstance(v, dict):
        if isinstance(v.get("keys"), list):
            return key(v["keys"], clock.t, v.get("ease", "smooth"))
        if isinstance(v.get("wave"), (int, float)):
            return wave(clock.film, v["wave"], v.get("hz", 0.5), v.get("phase", 0.0), v.get("base", 0.0))
        if isinstance(v.get("ramp"), (int, float)):                    # "hold": the value stands still for that long at a time (a run on twos)
            t = math.floor(clock.film / v["hold"] + 1e-6) * v["hold"] if v.get("hold") else clock.film
            return v.get("base", 0.0) + v["ramp"] * t
        if isinstance(v.get("lip"), str):
            return clock.lip(v["lip"], v.get("part", "open")) * v.get("gain", 1.0)
        if isinstance(v.get("blink"), str):
            return blink(clock.film, clock.seeds.get(v["blink"], 0))
        return {k: resolve(x, clock) for k, x in v.items()}
    if isinstance(v, list):
        return [resolve(x, clock) for x in v]
    return v
