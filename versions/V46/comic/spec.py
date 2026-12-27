"""The comic file: one JSON that lists the characters and their voices, the shots (layers, camera,
effects, lines, sounds) and the panels of the page. load() reads and checks it."""
from __future__ import annotations
import json
import re

KINDS = {"upright", "floor", "wall"}


def timeline(spec: dict) -> list[dict]:
    """The shots in order, each with its start (seconds) and its length in frames."""
    out, start = [], 0
    for s in spec["shots"]:
        n = int(round(s["seconds"] * spec["fps"]))
        out.append({**s, "start": start / spec["fps"], "frames": n})
        start += n
    return out


def duration(spec: dict) -> float:
    tl = timeline(spec)
    return tl[-1]["start"] + tl[-1]["frames"] / spec["fps"]


def lines(spec: dict) -> list[dict]:
    """Every spoken line with its place in the film: {"id", "who", "text", "at" (film seconds), "by", "place", ...}."""
    out = []
    for s in timeline(spec):
        for i, l in enumerate(s.get("lines", []), 1):
            end = s["start"] + s["frames"] / spec["fps"]
            out.append({**l, "id": f"{s['id']}-{i}", "shot": s["id"], "at": round(s["start"] + l["at"], 3), "by": round(end + l.get("over", 0.0), 3)})
    return out


def validate(spec: dict, painters=(), layers=(), posts=(), sounds=()) -> list[str]:
    errs = []
    for k in ("title", "size", "fps", "characters", "shots", "panels"):
        if k not in spec:
            errs.append(f"the comic file needs {k!r}")
    if errs:
        return errs
    if not spec["shots"]:
        errs.append("a film needs at least one shot")
    who, ids = set(spec["characters"]), set()
    for name, c in spec["characters"].items():
        if not isinstance(c.get("look"), dict):
            errs.append(f"character {name}: needs a look (its colours)")
        if "voice" in c and not isinstance(c["voice"].get("blend"), dict):
            errs.append(f"character {name}: voice needs a blend, {{voice name: weight}}")
    for s in spec["shots"]:
        n = s.get("id")
        if not isinstance(n, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_]*", n) or n in ids:
            errs.append(f"shot {n!r}: id must be lower-case letters, digits or _, and used once")
        ids.add(n)
        if not isinstance(s.get("seconds"), (int, float)) or s["seconds"] <= 0:
            errs.append(f"shot {n}: seconds must be above 0")
            continue
        for name in s.get("sets", []):
            if name not in spec.get("sets", {}):
                errs.append(f"shot {n}: no set called {name!r}")
        for L in [x for name in s.get("sets", []) for x in spec.get("sets", {}).get(name, [])] + s.get("layers", []):
            if "fx" in L:
                if layers and L["fx"] not in layers:
                    errs.append(f"shot {n}: no effect layer called {L['fx']!r}")
                continue
            if painters and L.get("art") not in painters:
                errs.append(f"shot {n}: no painter called {L.get('art')!r}")
            if L.get("kind", "upright") not in KINDS:
                errs.append(f"shot {n}: layer kind must be one of {', '.join(sorted(KINDS))}")
            if "who" in L and L["who"] not in who:
                errs.append(f"shot {n}: layer of unknown character {L['who']!r}")
        for P in s.get("post", []):
            if posts and P.get("fx") not in posts:
                errs.append(f"shot {n}: no effect called {P.get('fx')!r}")
        for l in s.get("lines", []):
            if l.get("who") not in who:
                errs.append(f"shot {n}: a line by unknown character {l.get('who')!r}")
            elif "voice" not in spec["characters"][l["who"]]:
                errs.append(f"shot {n}: {l['who']} speaks but has no voice")
            if not isinstance(l.get("text"), str) or not re.search(r"\w", l["text"]):
                errs.append(f"shot {n}: a line needs text, with a word in it")
            if not isinstance(l.get("at"), (int, float)) or not 0 <= l["at"] < s["seconds"]:
                errs.append(f"shot {n}: a line's at must be inside the shot")
            y = l.get("caption_y")
            if y is not None and (not isinstance(y, (int, float)) or not 0 < y < 1080 * spec["size"][1] / spec["size"][0]):
                errs.append(f"shot {n}: a line's caption_y must be inside the picture, counted as if it were 1080 wide")
        for x in s.get("sounds", []):
            if sounds and x.get("sound") not in sounds:
                errs.append(f"shot {n}: no sound called {x.get('sound')!r}")
            if not isinstance(x.get("at"), (int, float)) or not 0 <= x["at"] < s["seconds"]:
                errs.append(f"shot {n}: a sound's at must be inside the shot")
    for i, p in enumerate(spec["panels"], 1):
        if p.get("shot") not in ids:
            errs.append(f"panel {i}: no shot called {p.get('shot')!r}")
        for b in p.get("balloons", []):
            if b.get("who") not in who:
                errs.append(f"panel {i}: a balloon by unknown character {b.get('who')!r}")
    return errs


def load(path: str, **known) -> dict:
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    errs = validate(spec, **known)
    if errs:
        raise ValueError("comic file: " + "; ".join(errs))
    return spec
