"""Footage from a video model: prompts that keep the world the same, and a check on what comes back.

A shot list has a "world": things that appear in more than one shot, each described once. A shot
writes {tower}, and its prompt gets the whole description, word for word, every time. That, and one
"style" for all, is what kept three towers and one figure the same over fourteen separate clips.

Nothing here talks to a provider. compile_() gives prompts and a plan for the spending guard; the
person or agent sends each one after spend reserve; receive() then takes the file into the film.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess
import cv2
from . import ROOT  # noqa: F401
from .files import load, publish, seconds
from .spend import Book
from studio.ledger import locked

NAME = re.compile(r"\{([a-z0-9_]+)\}")
ALWAYS = "One continuous take, no cuts. No text, letters, numbers, logos or captions. Any people are fictional, not a real person's likeness. No music, no speech."


def compile_(shots: dict) -> list[dict]:
    """shots: {style, world: {name: description}, max_chars, seconds: [least, most], price: {...
    currency, unit_price (a second), price_source, priced_on}, takes: [{id, shot, seconds}]}.
    Returns [{id, prompt, seconds}]; raises ValueError naming every fault."""
    errs, out, used, ids = [], [], {}, set()
    world_raw = shots.get("world") or {}
    characters = shots.get("characters") or {}
    locations = shots.get("locations") or {}
    props = shots.get("props") or {}
    world = {**world_raw}
    refs_map: dict[str, str] = {}
    for group in (characters, locations, props):
        for k, v in group.items():
            if isinstance(v, dict):
                if v.get("prompt"):
                    world[k] = v["prompt"]
                if v.get("sheet_ref"):
                    refs_map[k] = v["sheet_ref"]
            elif isinstance(v, str):
                world[k] = v
    style = shots.get("style")
    if not isinstance(style, str) or not style.strip():
        errs.append("style is required: one look for every shot")
        style = ""
    cap = shots.get("max_chars", 1000)
    lo, hi = shots.get("seconds", [1, 60])
    style_clean = style.strip()
    if style_clean and style_clean[-1] not in ".!?":
        style_clean += "."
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
        left = {n: d for n, d in world.items() if n in names and set("{}") & set(str(d))}
        if set("{}") & set(NAME.sub("", text)):
            errs.append(f"{i}: a brace is left in the prompt; names are written {{like_this}}, in lower case")
        for n in left:
            errs.append(f"world: {n} has a brace in its description: one description cannot use another")
        body = NAME.sub(lambda m: str(world.get(m[1], '')), text).strip()
        if body and body[-1] not in ".!?":
            body += "."
        prompt = " ".join(f"{style_clean} {body} {ALWAYS}".split())
        if len(prompt) > cap:
            errs.append(f"{i}: the prompt has {len(prompt)} characters; the model takes {cap}")
        rec: dict = {"id": i, "prompt": prompt, "seconds": t.get("seconds")}
        take_refs: list[str] = []
        for n in list(t.get("character_refs") or []) + sorted(names):
            ref = refs_map.get(n)
            if ref and ref not in take_refs:
                take_refs.append(ref)
        for ref in t.get("reference_images") or []:
            if ref not in take_refs:
                take_refs.append(ref)
        if take_refs:
            rec["reference_images"] = take_refs
        out.append(rec)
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
            "jobs": [{"id": t["id"], "what": f"{t['seconds']} s of video", "units": int(t["seconds"]), "seconds": t["seconds"], "unit_price": p.get("unit_price")}
                     for t in compile_(shots)]}


def probe(path: str) -> dict:
    """Size, frame rate, frames and whether there is sound. The frames are decoded and counted: a
    header, or the packets of a clip trimmed without re-encoding, can promise more than can be shown."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", path], capture_output=True, text=True)
    streams = json.loads(r.stdout or "{}").get("streams", []) if r.returncode == 0 else []
    v = next((s for s in streams if s["codec_type"] == "video"), None)
    fps, times = _shown(path) if v else (0.0, [])
    if not fps > 0 or not times:
        raise ValueError(f"{path}: not a video that can be read")
    return {"width": v["width"], "height": v["height"], "fps": round(fps, 4), "frames": len(times), "seconds": round(len(times) / fps, 4),
            "sound": any(s["codec_type"] == "audio" for s in streams)}


def _shown(path: str) -> tuple[float, list[float]]:
    """The frame rate, and the time of each frame, as the picture edit will read them."""
    cap, times = cv2.VideoCapture(path), []
    fps = cap.get(cv2.CAP_PROP_FPS) if cap.isOpened() else 0.0
    while fps > 0:
        if not cap.grab():
            break
        times.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000)
    cap.release()
    return fps, times


def _steady(path: str) -> int:
    """How many frames, from the first, are shown within a frame of their place at a steady rate. The
    edit finds a frame by its number, so one after a hole would come too early for its sound."""
    fps, times = _shown(path)
    return next((i for i, t in enumerate(times) if abs((t - times[0]) * fps - i) > 1), len(times))


def picture_starts(path: str) -> float:
    """How long after the file's own start its first picture is shown, in seconds. A clip trimmed by
    copying can begin with sound and wait for its first whole picture."""
    first, d = None, {}
    for part in (["-read_intervals", "%+#1"], []):         # one packet is enough, unless it shows nothing: then read on
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", *part, "-show_entries",
                            "frame=best_effort_timestamp_time:format=start_time", "-of", "json", path], capture_output=True, text=True, check=True)
        d = json.loads(r.stdout)
        first = next((f.get("best_effort_timestamp_time") for f in d.get("frames", [])), None)
        if first is not None:
            break
    return max(0.0, float(first or 0) - float(d.get("format", {}).get("start_time") or 0))


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def receive(media: str, take: str, path: str, want_s: float | None = None, book: Book | None = None, source: str = "") -> dict:
    """Copy a finished clip into the media folder and record it in media.json. With a book, the
    take must be one the guard let through, and its length must be known: from the plan's "seconds",
    which want_s cannot change, or from want_s where the plan has none. A clip shorter than
    it was ordered is refused, and so is one with an uneven frame rate."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", take):
        raise ValueError(f"take id {take!r}")
    if want_s is not None and not (seconds(want_s) and want_s):
        raise ValueError(f"{take}: the length ordered must be a positive number of seconds")
    if book is not None:
        job = book.read()["jobs"].get(take, {})
        if job.get("state") not in ("reserved", "settled"):
            raise ValueError(f"{take}: the spending guard never let this job through")
        ordered = job.get("seconds")
        if ordered and want_s is not None and want_s != ordered:
            raise ValueError(f"{take}: the book says {ordered:g} s was ordered, not {want_s:g} s")
        want_s = ordered or want_s
        if not want_s:
            raise ValueError(f"{take}: say how many seconds were ordered; the book does not have it")
    if book is None and not source.strip():
        raise ValueError(f"{take}: say where the clip is from")
    p = probe(path)
    steady = _steady(path)
    if steady < p["frames"] - max(3, 0.02 * p["frames"]):
        raise ValueError(f"{take}: its frames come at uneven times, or the file does not say when, so it could play at the wrong speed. Make them even first: "
                         f"ffmpeg -i IN -fps_mode cfr -r {round(p['fps'])} OUT.mp4")
    # trimming by copying can leave a hole near the end: the clip counts as ending there, and the cut uses nothing after it
    p.update(frames=steady, seconds=round(steady / p["fps"], 4))
    if want_s and p["seconds"] < want_s - 1 / p["fps"] - 1e-6:
        raise ValueError(f"{take}: {p['seconds']:g} s arrived; {want_s:g} s was ordered")
    index = os.path.join(media, "media.json")
    with locked(index + ".lock", f"another clip is being received into {media}: waiting for it"):
        known = load(index) if os.path.isfile(index) else {}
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
