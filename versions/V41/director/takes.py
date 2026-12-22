"""Footage from a video model: prompts that keep the world the same, and a check on what comes back.

A shot list has a "world": things that appear in more than one shot, each described once. A shot
writes {tower}, and its prompt gets the whole description, word for word, every time. That, and one
"style" for all, is what kept three towers and one figure the same over fourteen separate clips.

Nothing here talks to a provider. compile_() gives prompts and a plan for the spending guard; the
person or agent sends each one after spend reserve; receive() then takes the file into the film.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess
from . import ROOT  # noqa: F401
from .files import load, publish, seconds
from .spend import Book

NAME = re.compile(r"\{([a-z0-9_]+)\}")
ALWAYS = "One continuous take, no cuts. No text, letters, numbers, logos or captions. Any people are fictional, not a real person's likeness. No music, no speech."


def compile_(shots: dict) -> list[dict]:
    """shots: {style, world: {name: description}, max_chars, seconds: [least, most], price: {...
    currency, unit_price (a second), price_source, priced_on}, takes: [{id, shot, seconds}]}.
    Returns [{id, prompt, seconds}]; raises ValueError naming every fault."""
    errs, out, used, ids = [], [], {}, set()
    world, style = shots.get("world") or {}, shots.get("style")
    if not isinstance(style, str) or not style.strip():
        errs.append("style is required: one look for every shot")
        style = ""
    cap = shots.get("max_chars", 1000)
    lo, hi = shots.get("seconds", [1, 60])
    for t in shots.get("takes") or []:
        i, text = t.get("id"), t.get("shot")
        if not isinstance(i, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", i) or i in ids:
            errs.append(f"take id {i!r} is missing, used twice or not lower-case letters, digits, - and _")
            continue
        ids.add(i)
        if not isinstance(text, str) or not text.strip():
            errs.append(f"{i}: shot is required")
            continue
        names = set(NAME.findall(text))
        for n in sorted(names - set(world)):
            errs.append(f"{i}: {{{n}}} is not in the world")
        for n in names & set(world):
            used.setdefault(n, []).append(i)
        if not seconds(t.get("seconds")) or t["seconds"] != int(t["seconds"]) or not lo <= t["seconds"] <= hi:
            errs.append(f"{i}: seconds must be a whole number from {lo} to {hi}")
        prompt = " ".join(f"{style.strip()} {NAME.sub(lambda m: str(world.get(m[1], '')), text).strip()} {ALWAYS}".split())
        if len(prompt) > cap:
            errs.append(f"{i}: the prompt has {len(prompt)} characters; the model takes {cap}")
        out.append({"id": i, "prompt": prompt, "seconds": t.get("seconds")})
    if not out and not errs:
        errs.append("no takes")
    for n in world:
        if n not in used:
            errs.append(f"world: {n} is in no shot")
    if errs:
        raise ValueError("shots: " + "; ".join(errs))
    return out


def plan(shots: dict) -> dict:
    """The same takes as a plan the spending guard can price."""
    p = shots.get("price") or {}
    return {"currency": p.get("currency"), "price_source": p.get("price_source"), "priced_on": p.get("priced_on"),
            "jobs": [{"id": t["id"], "what": f"{t['seconds']} s of video", "units": int(t["seconds"]), "unit_price": p.get("unit_price")}
                     for t in compile_(shots)]}


def probe(path: str) -> dict:
    """Size, frame rate, frames (counted, not taken from the header) and whether there is sound."""
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate,nb_read_packets", "-of", "json", path],
                       capture_output=True, text=True)
    streams = json.loads(r.stdout or "{}").get("streams", []) if r.returncode == 0 else []
    v = next((s for s in streams if s["codec_type"] == "video"), None)
    n, d = (int(x) for x in v["avg_frame_rate"].split("/")) if v else (0, 0)
    if not v or not n or not d or not int(v.get("nb_read_packets") or 0):
        raise ValueError(f"{path}: not a video that can be read")
    fps, frames = n / d, int(v["nb_read_packets"])
    return {"width": v["width"], "height": v["height"], "fps": round(fps, 4), "frames": frames, "seconds": round(frames / fps, 4),
            "sound": any(s["codec_type"] == "audio" for s in streams)}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def receive(media: str, take: str, path: str, want_s: float | None = None, book: Book | None = None, source: str = "") -> dict:
    """Copy a finished clip into the media folder and record it in media.json. With a book, the
    take must be one the guard let through. A clip shorter than it was ordered is refused."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", take):
        raise ValueError(f"take id {take!r}")
    if book is not None and book.read()["jobs"].get(take, {}).get("state") not in ("reserved", "settled"):
        raise ValueError(f"{take}: the spending guard never let this job through")
    if book is None and not source.strip():
        raise ValueError(f"{take}: say where the clip is from")
    p = probe(path)
    if want_s and p["seconds"] < want_s - 1 / p["fps"] - 1e-6:
        raise ValueError(f"{take}: {p['seconds']:g} s arrived; {want_s:g} s was ordered")
    index = os.path.join(media, "media.json")
    known = load(index) if os.path.isfile(index) else {}
    os.makedirs(media, exist_ok=True)
    name = take + (os.path.splitext(path)[1].lower() or ".mp4")
    dest = os.path.join(media, name)
    if os.path.abspath(path) != os.path.abspath(dest):
        shutil.copyfile(path, dest + ".tmp")
        os.replace(dest + ".tmp", dest)
    known[take] = {"file": name, "sha256": sha256(dest), "source": source.strip() or "generated: see the spending book", **p}
    publish(index, json.dumps(known, indent=1, sort_keys=True) + "\n")
    return known[take]


def find(media: str, take: str) -> dict:
    """A received clip, with its path, if the file is still the one that was received."""
    index = os.path.join(media, "media.json")
    rec = (load(index) if os.path.isfile(index) else {}).get(take)
    if not rec:
        raise ValueError(f"{take}: no such take in {index}")
    path = os.path.join(media, rec["file"])
    if not os.path.isfile(path):
        raise ValueError(f"{take}: {rec['file']} is not in {media} (footage is kept out of Git)")
    if sha256(path) != rec["sha256"]:
        raise ValueError(f"{take}: {rec['file']} is not the file that was received")
    return {**rec, "path": path}
