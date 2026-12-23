"""Make the film: check the owner's yes, render code scenes, edit, soundtrack, master, check.

Nothing here draws a film before its storyboard is approved; V40's renderer, called directly, does not
ask. Code scenes go through that renderer and its cache; footage is only used if it is the file that
was received.
"""
from __future__ import annotations
import contextlib, json, os, re, shutil, subprocess
import cv2
import numpy as np
from . import ROOT, brief, checks, film as films, picture, sound, soundtrack, takes
from .files import load, publish
from studio import cut as v40cut, film as v40film, perception, render
from studio.ledger import Ledger, locked


def need_yes(film: dict, root: str = ROOT) -> None:
    why = brief.approved(films.at(film["brief"], root))
    if why:
        raise ValueError(f"no picture yet: {why}. Make it with: python -m director brief board {film['brief']}")


def sources(film: dict, tier: str, work: str, root: str = ROOT) -> dict[str, str | None]:
    """The video of every shot, rendering the code scenes that are not cached. Clips are looked up
    first: a missing one stops the cut before anything is rendered. It asks for the owner's yes
    itself, as make() and stills() do, so calling it alone is no way round."""
    need_yes(film, root)
    out: dict[str, str | None] = {}
    fps = film["fps"]
    tl = films.timeline(film)
    for i, s in enumerate(tl):
        if s["kind"] == "clip":
            t = takes.find(films.at(film["media"], root), s["take"])
            tail = tl[i + 1].get("dissolve", 0) if i + 1 < len(tl) else 0
            last = int((s.get("in", 0) + (s["frames"] - 1) / fps + tail) * t["fps"] + 1e-6)
            if last >= t["frames"]:
                raise ValueError(f"{s['id']}: needs frame {last} of {s['take']}, which has {t['frames']}")
            out[s["id"]] = t["path"]
        else:
            out[s["id"]] = None
    ledger = Ledger(os.path.join(work, "ledger.json"), film.get("budget", {}))
    base = {"title": film["title"], "format": films.FORMATS[film["format"]][1], "fps": fps}
    for s in tl:
        if s["kind"] == "scene":
            shot = {"id": s["id"], "scene": s["scene"], "duration": s["duration"], "params": s.get("params", {})}
            out[s["id"]] = render.render_shot(root, {**base, "shots": [shot]}, shot, tier, work, ledger)["video"]
    return out


def stills(path: str, out: str, root: str = ROOT, where: float = 0.6) -> list[str]:
    """One finished frame of every shot at the final size, with its titles, before any full render:
    grids, stripes, cut-off heads and unreadable words show here in seconds. where: how far into
    each shot. A code scene is drawn from that frame, so one that carries state from frame to frame
    can differ from the film."""
    film = films.read(path, root)
    need_yes(film, root)
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):              # stills of an earlier edit would sit among the new ones
        if re.fullmatch(r"\d\d-[a-z0-9][a-z0-9_-]*-\d+\.\d\ds\.png", old):
            os.remove(os.path.join(out, old))
    tl, fps = films.timeline(film), film["fps"]
    w, h = films.size(film, "final")
    pick = {s["id"]: s["start_frame"] + min(s["frames"] - 1, int(s["frames"] * where)) for s in tl}
    clips = {s["id"]: takes.find(films.at(film["media"], root), s["take"])["path"] for s in tl if s["kind"] == "clip"}
    done = dict(picture.frames({**film, "shots": [{**s, "dissolve": 0} for s in film["shots"]]}, "final", lambda s: clips.get(s["id"]),
                               {pick[s["id"]] for s in tl if s["kind"] != "scene"}))
    look = picture.Look(w, h, film.get("look"))
    for s in tl:
        if s["kind"] == "scene":
            img = _one_frame(film, s, pick[s["id"]] - s["start_frame"], os.path.join(out, s["id"]), root)
            img = picture.fade(picture.fit(img, w, h, s.get("crop_y", 0.5), s.get("zoom", 1.0)), s, pick[s["id"]] - s["start_frame"], fps)
            done[pick[s["id"]]] = picture.finish(img, pick[s["id"]], film, look)
    names = []
    for i, s in enumerate(tl, 1):
        names.append(os.path.join(out, f"{i:02d}-{s['id']}-{pick[s['id']] / fps:.2f}s.png"))
        cv2.imwrite(names[-1], done[pick[s["id"]]])
    return names


def _one_frame(film: dict, s: dict, frame: int, stem: str, root: str) -> np.ndarray:
    """One frame of a code scene, from V40's renderer, outside its cache."""
    fmt = {"format": films.FORMATS[film["format"]][1]}
    w, h = v40film.size(fmt, "final")
    snap, routes = render._snapshot(root, render.sources(root, s["scene"]), os.path.abspath(stem + ".src"))
    job = {"root": snap, "routes": routes, "resolve_from": render.RENDERER, "scene": v40film.scene_path(s["scene"]),
           "params": render.canonical_params(s.get("params", {})), "width": w, "height": h, "fps": film["fps"], "scale": 1.0,
           "start_frame": frame, "frames": 1, "crf": 1, "out": stem + ".mp4", "telemetry": stem + ".jsonl", "frame_timeout_s": 120}
    publish(stem + ".job.json", json.dumps(job))
    try:
        render._node(stem + ".job.json", 600, render.RENDERER)
        foot = picture.Footage(stem + ".mp4")
        img = foot.at(0).copy()
        foot.close()
        return img
    finally:
        shutil.rmtree(stem + ".src", ignore_errors=True)
        for x in (".mp4", ".jsonl", ".job.json"):
            if os.path.exists(stem + x):
                os.remove(stem + x)


def places(film: dict, src: dict[str, str | None], root: str = ROOT, level: float = 0.055) -> np.ndarray | None:
    """The sound recorded with the footage, one stretch per clip, each brought to the same level and
    then to the shot's "sound" (0 is silent). Hard ends are softened, so a cut does not click."""
    total = np.zeros((int(round(films.duration(film) * sound.SR)), 2))
    heard = False
    for s in films.timeline(film):
        gain = s.get("sound", 0.8)
        if s["kind"] != "clip" or not gain or not takes.find(films.at(film["media"], root), s["take"])["sound"]:
            continue
        # aresample: sound that starts after its picture keeps its place, with silence before it
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", src[s["id"]], "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0", "-ar", str(sound.SR), "-ac", "2", "-f", "f32le", "-"],
                           capture_output=True, check=True)
        x = np.frombuffer(r.stdout, "<f4").reshape(-1, 2).astype(float)
        a = int((s.get("in", 0) + takes.picture_starts(src[s["id"]])) * sound.SR)       # film time 0 of a clip is its first picture
        x = x[a:a + int(s["frames"] / film["fps"] * sound.SR)].copy()
        rms = np.sqrt((x ** 2).mean()) if len(x) else 0
        if rms < 1e-5:
            continue
        x *= min(8.0, level / rms) * gain
        n = min(len(x) // 2, int(0.03 * sound.SR))
        x[:n] *= np.linspace(0, 1, n)[:, None]
        x[-n:] *= np.linspace(1, 0, n)[:, None]
        i = int(round(s["start_t"] * sound.SR))
        x = x[:len(total) - i]
        total[i:i + len(x)] += x
        heard = True
    return total if heard else None


def make(path: str, tier: str, work: str, speak=None, hear=None, root: str = ROOT, deliver: str | None = None) -> dict:
    with locked(os.path.join(work, tier, ".cut.lock"), f"another {tier} cut is running in {work}: waiting for it"):
        film = films.read(path, root)
        need_yes(film, root)
        d = os.path.join(work, tier)
        src = sources(film, tier, work, root)
        rep = None
        if film.get("sound"):
            spec = load(films.at(film["sound"], root))
            if abs(spec.get("duration", 0) - films.duration(film)) > 1e-6:
                raise ValueError(f"the soundtrack is {spec.get('duration')} s and the film {films.duration(film):g} s")
            rep = soundtrack.make(spec, os.path.join(d, "sound"), speak, hear, places(film, src, root))
        silent = os.path.join(d, "picture.mp4")
        picture.encode(film, tier, lambda s: src[s["id"]], silent + ".partial.mp4", deliver=deliver)
        os.replace(silent + ".partial.mp4", silent)
        master = os.path.join(d, f"{film['slug']}-{tier}.mp4")
        for old in ("checks.md", "cut.json"):       # they are about the film this one replaces
            with contextlib.suppress(FileNotFoundError):
                os.remove(os.path.join(d, old))
        if rep:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", rep["master"], "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", master + ".partial.mp4"], check=True)
            os.replace(master + ".partial.mp4", master)
        else:
            os.replace(silent, master)
        out = {"master": master, "tier": tier, "seconds": films.duration(film), "sound": rep,
               "loudness": v40cut.loudness(master) if rep else None, "frames": len(perception.frame_times(master)),
               "want_frames": sum(s["frames"] for s in films.timeline(film)), "sha256": takes.sha256(master)}
        publish(os.path.join(d, "cut.json"), json.dumps(out, indent=1) + "\n")
        if out["frames"] != out["want_frames"]:
            raise RuntimeError(f"the master has {out['frames']} frames; the film has {out['want_frames']}")
        left_out = [] if rep else [s["id"] for s in film["shots"] if s["kind"] == "clip" and s.get("sound", 0.8)
                                   and takes.find(films.at(film["media"], root), s["take"])["sound"]]
        out["checks"] = {**checks.run(film, master, rep, left_out), "film_sha256": out["sha256"]}
        publish(os.path.join(d, "checks.md"), checks.markdown(out["checks"], film["title"]))
        return out
