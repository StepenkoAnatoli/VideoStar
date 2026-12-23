"""The film spec: footage, code scenes and black, in one list of shots.

film.json: {title, slug, format, fps, brief, sound, media, shots: [...], titles: [...], look: {...}}
Paths are relative to V45's folder. A shot is one of
  {"id", "beat", "kind": "clip",  "duration", "take", "in", "crop_y", "zoom", "sound"}
  {"id", "beat", "kind": "scene", "duration", "scene", "params", "crop_y"}
  {"id", "beat", "kind": "black", "duration"}
with optional "dissolve" (from the shot before), "fade_in" and "fade_out" (black), in seconds.
Every shot names the brief's beat it tells, and the beats must come in the brief's order.
"""
from __future__ import annotations
import os, re, unicodedata
from . import ROOT, brief as briefs
from .files import load, seconds
from .voice import words
from studio import film as v40

# size, and V40's format a code scene is rendered in before it is cropped to that size
FORMATS = {**{k: (v, k) for k, v in v40.FORMATS.items()}, "scope": ((1920, 804), "cinematic")}
TIERS = v40.TIERS
PHONE_W, PHONE_MIN_PX = 390, 11.0     # a phone held upright, and the smallest capitals it can show
DESKTOP_MIN_PX = 7.5                  # gentler floor for widescreen cinematic/scope editorial type
MOBILE_FORMATS = {"short", "square"}
FADE_OUT_S = 0.18                     # how long every title takes to go
TITLE_MIN_S = 0.5                     # shorter than this, a title is a flicker
KINDS = {"clip", "scene", "black", "timeskip"}
TITLE_STYLES = {"title", "speech", "narration", "system", "sfx"}
ID = re.compile(r"[a-z0-9][a-z0-9_-]*")


def at(path: str, root: str = ROOT) -> str:
    return os.path.normpath(os.path.join(root, path))


def message(text: str) -> str:
    """A text as it is compared with the brief: as written. Only the shape of quotation marks and dots
    and the width of spaces may differ. Guessing what else does not matter let "- 20%" pass for "20%"
    and "$10M" for "$10m"."""
    t = unicodedata.normalize("NFC", text)
    t = re.sub("[“”„]", '"', re.sub("[‘’ʼ]", "'", t.replace("…", "...")))
    return " ".join(t.split())


def _seen(text: str) -> set[str]:
    """What the lines of a text say, each alone or with those that follow it. Lines, not sentences: no
    rule about full stops is safe ("Never trust Dr. Smith."), so whoever writes the brief says which
    pieces may stand alone."""
    lines = [x for x in text.splitlines() if x.strip()]
    return {message(" ".join(lines[i:j])) for i in range(len(lines)) for j in range(i + 1, len(lines) + 1)}


def size(film: dict, tier: str) -> tuple[int, int]:
    (w, h), k = FORMATS[film["format"]][0], TIERS[tier]
    return int(round(w * k / 2)) * 2, int(round(h * k / 2)) * 2


def timeline(film: dict) -> list[dict]:
    out, f = [], 0
    for s in film["shots"]:
        n = round(s["duration"] * film["fps"])
        out.append({**s, "start_frame": f, "frames": n, "start_t": f / film["fps"]})
        f += n
    return out


def duration(film: dict) -> float:
    return sum(x["frames"] for x in timeline(film)) / film["fps"]


def _whole(v, fps) -> bool:
    return seconds(v) and abs(v * fps - round(v * fps)) < 1e-6


def validate(film: dict, root: str = ROOT) -> list[str]:
    errs = []
    if not isinstance(film.get("title"), str) or not film["title"].strip():
        errs.append("title is required")
    if not isinstance(film.get("slug"), str) or not ID.fullmatch(film["slug"]):
        errs.append("slug must be lower-case letters, digits, - and _")
    if film.get("format") not in FORMATS:
        return errs + [f"format must be one of {', '.join(sorted(FORMATS))}"]
    fps = film.get("fps")
    if isinstance(fps, bool) or not isinstance(fps, int) or not 12 <= fps <= 60:
        return errs + ["fps must be a whole number from 12 to 60"]
    if not isinstance(film.get("brief"), str) or not os.path.isfile(at(film["brief"], root)):
        errs.append("brief: the file is missing; a film starts from one")
        story = None
    else:
        story = load(at(film["brief"], root))
        errs += [f"brief: {e}" for e in briefs.validate(story)]
        story = story if not errs else None
    shots = film.get("shots")
    if not isinstance(shots, list) or not shots:
        return errs + ["at least one shot is required"]
    ids, bad = set(), False
    for i, s in enumerate(shots):
        n = s.get("id") if isinstance(s.get("id"), str) and ID.fullmatch(s["id"]) else None
        if not n or n in ids:
            errs.append(f"shot {i + 1}: id is missing, used twice or not lower-case letters, digits, - and _")
            n = f"shot {i + 1}"
        ids.add(n)
        if not _whole(s.get("duration"), fps) or not s["duration"]:
            errs.append(f"{n}: duration must be a whole number of frames, in seconds")
            bad = True
        if s.get("kind") not in KINDS:
            errs.append(f"{n}: kind must be clip, scene, black or timeskip")
        if s.get("kind") == "clip" and (not isinstance(s.get("take"), str) or not film.get("media")):
            errs.append(f"{n}: a clip needs take, and the film needs media")
        if s.get("kind") == "scene" and (not isinstance(s.get("scene"), str) or not os.path.isfile(at(s["scene"], root))):
            errs.append(f"{n}: scene {s.get('scene')!r} is missing")
        if not seconds(s.get("in", 0)):
            errs.append(f"{n}: in must be seconds")
        for zk in ("zoom", "zoom_from", "zoom_to"):
            if zk in s and (isinstance(s[zk], bool) or not isinstance(s[zk], (int, float)) or not 1 <= s[zk] <= 2):
                errs.append(f"{n}: {zk} must be from 1 to 2")
        for ck in ("crop_y", "crop_x", "pan_x_from", "pan_x_to", "pan_y_from", "pan_y_to"):
            if ck in s and (isinstance(s[ck], bool) or not isinstance(s[ck], (int, float)) or not 0 <= s[ck] <= 1):
                errs.append(f"{n}: {ck} must be from 0 to 1")
        if "ease" in s and s["ease"] not in ("linear", "in_out", "out", "in"):
            errs.append(f"{n}: ease must be linear, in_out, out or in")
        if "transition" in s and s["transition"] not in ("dissolve", "whip_pan", "zoom_punch"):
            errs.append(f"{n}: transition must be dissolve, whip_pan or zoom_punch")
        if "shake" in s:
            sh = s["shake"]
            if not isinstance(sh, dict) or not seconds(sh.get("at", 0)) or not isinstance(sh.get("intensity", 10), (int, float)):
                errs.append(f"{n}: shake must be an object with at and intensity")
        for k in ("dissolve", "fade_in", "fade_out"):
            if not _whole(s.get(k, 0), fps) or (seconds(s.get("duration")) and s.get(k, 0) > s["duration"]):
                errs.append(f"{n}: {k} must be whole frames, no longer than the shot")
        if s.get("dissolve") and (i == 0 or shots[i - 1].get("kind") != "clip"):
            errs.append(f"{n}: a dissolve needs a clip before it, with footage left over")
    if bad:
        return errs
    end = duration(film)
    shown, said = [], []
    for i, t in enumerate(film.get("titles") or [], 1):
        if not isinstance(t.get("text"), str) or not t["text"].strip():
            errs.append(f"title {i}: text is required")
            continue
        style = t.get("style", "title")
        if style not in TITLE_STYLES:
            errs.append(f"title {i}: style must be one of {', '.join(sorted(TITLE_STYLES))}")
            continue
        if style != "sfx":
            shown += words(t["text"])
            said.append(t["text"])
        if not seconds(t.get("at")) or not seconds(t.get("to")) or not t["at"] < t["to"] <= end + 1e-6:
            errs.append(f"title {i}: at and to must be inside the film, in order")
        odd = [f"{k} must be from {a:g} to {b:g}" for k, d, a, b in (("size", 0.11, 0.01, 1), ("fade", 0.2 if style == "title" else 0.08, 0, 60), ("tracking", 0.12, -0.1, 2), ("y", 0.87, 0, 1))
               if isinstance(t.get(k, d), bool) or not isinstance(t.get(k, d), (int, float)) or not a <= t.get(k, d) <= b]
        if style == "title" and any(c.isspace() and c != " " for c in t["text"]):
            odd.append("a title is one line, with ordinary spaces")
        if odd:
            errs.append(f"title {i}: {'; '.join(odd)}")
            continue
        if seconds(t.get("at")) and seconds(t.get("to")) and style != "sfx":
            fade_in = t.get("fade", 0.2 if style == "title" else 0.08)
            fade_out = t.get("fade_out", FADE_OUT_S if style == "title" else 0.12)
            need = max(TITLE_MIN_S, len(t["text"].split()) / briefs.READ_WPS)
            # while it fades, a title counts as readable from half its strength
            if t["to"] - t["at"] - (fade_in + fade_out) / 2 < need - 1e-6 or fade_in > (t["to"] - t["at"]) / 2:
                errs.append(f"title {i} ({t['text']!r}): too short to read: show it for {need:.2g} s beside its fades, and fade it in within half its time")
        if not isinstance(t.get("color", "#ffffff"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", t.get("color", "#ffffff")):
            errs.append(f"title {i}: color must be written as #rrggbb")
        if style == "title":
            w, h = FORMATS[film["format"]][0]
            from . import picture                     # picture reads films, so it comes in here
            min_px = PHONE_MIN_PX if film["format"] in MOBILE_FORMATS else DESKTOP_MIN_PX
            px = picture.type_size(t["text"], w, h, t.get("size", 0.11), t.get("tracking", 0.12)) * 0.7 * PHONE_W / w
            if px < min_px:
                errs.append(f"title {i} ({t['text']!r}): {px:.0f} px tall on a phone as drawn; at least {min_px:g}. Larger, or fewer words")
            if picture.outside(t["text"], w, h, t.get("size", 0.11), t.get("tracking", 0.12), t.get("y", 0.87)):
                errs.append(f"title {i} ({t['text']!r}): y {t.get('y', 0.87):g} puts part of it outside the picture")
            if picture.missing(t["text"]):
                errs.append(f"title {i} ({t['text']!r}): the font has no {' '.join(picture.missing(t['text']))}")
    if story:
        want, got = [b["id"] for b in story["beats"]], []
        for s in shots:
            if s.get("beat") not in want:
                errs.append(f"{s['id']}: beat {s.get('beat')!r} is not in the brief")
            elif not got or got[-1] != s["beat"]:
                got.append(s["beat"])
        if not [e for e in errs if "is not in the brief" in e] and got != want:
            errs.append(f"the film tells {', '.join(got)}; the brief's beats are {', '.join(want)}")
        if film.get("sound") and os.path.isfile(at(film["sound"], root)):
            for l in (load(at(film["sound"], root)).get("script") or {}).get("lines") or []:
                shown += words(str(l.get("text", "")))
                said.append(str(l.get("text", "")))
                if l.get("say") and not l.get("phonemes") and message(str(l["say"])) != message(said[-1]):
                    errs.append(f"line {l.get('id')!r}: its text is {said[-1]!r}, but the voice is told to say {str(l['say'])!r}. "
                                "They must say the same; to change only how a word sounds, write \"say\" in phonemes")
        seen = set().union(*(_seen(x) for x in [b.get("words", "") for b in story["beats"]] + (story.get("also") or [])))
        for x in said:
            if message(x) not in seen:
                errs.append(f"{x!r} is not in the brief the owner saw: only whole lines of it may be shown or said, as they are written, capitals too. "
                            "Put it on a line of its own in a beat's words, or in the brief's \"also\"")
        for b in story["beats"]:
            lost = [w for w in words(b.get("words", "")) if w not in shown]
            if lost:
                errs.append(f"beat {b['id']}: the film never says {' '.join(lost)!r}")
        if abs(end - story["length_s"]) > max(0.5, 0.05 * story["length_s"]):
            errs.append(f"the film is {end:g} s; the brief says {story['length_s']:g} s")
    if "intended" in film:
        from .checks import validate as marks      # checks reads films' timelines, so it comes in here
        errs += marks(film["intended"], end)
    if film.get("sound") and not os.path.isfile(at(film["sound"], root)):
        errs.append(f"sound {film['sound']!r} is missing")
    return errs


def read(path: str, root: str = ROOT) -> dict:
    film = load(path)
    errs = validate(film, root)
    if errs:
        raise ValueError("film: " + "; ".join(errs))
    return film
