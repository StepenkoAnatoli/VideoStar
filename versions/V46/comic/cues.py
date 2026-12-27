"""The cue sheet of a finished comic film, as the attention checks read it: what is on screen and heard when.
It says only what the story file and the renderer know; the rest the report lists as not checked."""
from __future__ import annotations
import json
import os
from . import cast, film, lettering
from .spec import lines as film_lines, timeline

LARGE = 66              # letters this high at 1080 wide are WCAG's "large" on a phone 390 points wide


def _face(spec: dict, at: float) -> list | None:
    """The biggest face on screen at a moment, as shares of the frame."""
    w, h = spec["size"]
    b = max(film.keep_clear(spec, at, zones=cast.HEADS), key=lambda b: b[3] - b[1], default=None)
    return b and [round(v, 4) for v in (b[0] / w, b[1] / h, (b[2] - b[0]) / w, (b[3] - b[1]) / h)]


def sheet(spec: dict, out: str) -> dict:
    said, path = {}, os.path.join(out, "voice", "lines.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            said = json.load(f)["lines"]
    w, h = spec["size"]
    shots, sounds, lines, texts = [], [], [], []
    for s in timeline(spec):
        a = s["start"]
        shots.append({"id": s["id"], "from": a, "to": a + s["frames"] / spec["fps"], **({"new": s["new"]} if "new" in s else {})})
        lettered = {P["text"]: a + P["show"][0] for P in s.get("post", []) if P["fx"] == "word"}
        for x in s.get("sounds", []):
            if "word" in x:              # a sound the page spells out carries the plot
                sounds.append({"id": f"{x['word']} ({s['id']})", "at": a + x["at"], "job": "information", "hit": True,
                               **({"picture_at": lettered[x["word"]]} if x["word"] in lettered else {})})
    if _face(spec, 0.0):
        shots[0]["look_at"] = {"what": "the biggest face", "box": _face(spec, 0.0)}
    for l in film_lines(spec):
        face = _face(spec, l["at"] + 0.4)
        lines.append({"id": l["id"], "text": l["text"], "from": l["at"], "to": round(l["at"] + said.get(l["id"], 0.075 * len(l["text"])), 3), **({"face": face} if face else {})})
    for e in film.captions(spec, out):
        b = lettering.box(lettering.caption(e["text"], e["loud"], e["color"], w), e["y"], w)
        texts.append({"text": e["text"], "from": e["at"], "to": e["to"], "line": e["line"], "kind": "caption", "color": e["color"], "large": lettering.fitted(e["text"], e["loud"], w)[0] >= LARGE - 1e-6,
                      "box": [round(v, 4) for v in (b[0] / w, b[1] / h, (b[2] - b[0]) / w, (b[3] - b[1]) / h)]})
    keep = {k: spec[k] for k in ("title", "premise", "loud_at") if k in spec}
    qs = [{**q, "close": q.get("close")} for q in spec.get("questions", [])]
    return {**keep, "size": spec["size"], "shots": shots, "lines": lines, "texts": texts, "sounds": sounds, **({"questions": qs} if qs else {})}
