"""Film spec: the shot list as data, with frame-exact timing.

{
  "title": "...", "format": "short", "fps": 30,
  "subject": "jet",                       # body the continuity checks follow across cuts
  "shots": [{"id": "s1", "scene": "productions/x/scenes/s1.js", "duration": 3.0,
             "params": {...}, "priority": 1}],
  "sound": "productions/x/sound.py",      # optional: design(film, telemetry, duration) -> (n, 2)
  "never": ["purple glow", "text that types itself"],
  "budget": {"max_attempts_per_shot": 3, "max_render_seconds": {"preview": 600, "final": 3600},
             "deadline_hours": 6},
  "frame_timeout_s": 60                   # optional: a frame that takes longer fails the render
}
Shots are joined by cuts. A shot's duration must be a whole number of frames.
"""
from __future__ import annotations
import json, os, re

FORMATS = {"short": (1080, 1920), "portrait": (1080, 1350), "cinematic": (1920, 1080), "square": (1080, 1080)}
TIERS = {"preview": 0.25, "draft": 0.5, "final": 1.0}   # draft: for judges and close looks
ID = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def frames_of(duration: float, fps: int) -> int:
    n = duration * fps
    if abs(n - round(n)) > 1e-6:
        raise ValueError(f"duration {duration}s is not a whole number of frames at {fps} fps")
    return int(round(n))


def validate(film: dict, root: str) -> list[str]:
    errs = []
    if not film.get("title"):
        errs.append("title is required")
    if film.get("format") not in FORMATS:
        errs.append(f"format must be one of {sorted(FORMATS)}")
    fps = film.get("fps")
    if not isinstance(fps, int) or not 12 <= fps <= 120:
        errs.append("fps must be an integer from 12 to 120")
        fps = None
    ft = film.get("frame_timeout_s", 60)
    if isinstance(ft, bool) or not isinstance(ft, (int, float)) or ft <= 0:
        errs.append("frame_timeout_s must be a positive number of seconds")
    shots = film.get("shots") or []
    if not shots:
        errs.append("at least one shot is required")
    seen = set()
    for s in shots:
        sid = s.get("id", "")
        if not ID.match(sid):
            errs.append(f"shot id {sid!r} must match {ID.pattern}")
        if sid in seen:
            errs.append(f"duplicate shot id {sid}")
        seen.add(sid)
        scene = s.get("scene", "")
        if not scene.endswith(".js") or not os.path.isfile(os.path.join(root, scene)):
            errs.append(f"{sid}: scene {scene!r} is not a .js file under {root}")
        d = s.get("duration")
        if not isinstance(d, (int, float)) or d <= 0:
            errs.append(f"{sid}: duration must be positive")
        elif fps:
            try:
                frames_of(d, fps)
            except ValueError as e:
                errs.append(f"{sid}: {e}")
        if s.get("transition", "cut") != "cut":
            errs.append(f"{sid}: only cuts are supported")
    # story_clock: every shot plays the one story clock, so a shot's params.t0 must be the
    # time it starts in the film; otherwise a cut would jump the aircraft or the lights.
    if film.get("story_clock") and fps and not errs:
        for x, s in zip(timeline(film), shots):
            t0 = (s.get("params") or {}).get("t0")
            if t0 is None or abs(t0 - x["start_t"]) > 1e-6:
                errs.append(f"{s['id']}: params.t0 is {t0}, but the shot starts at {x['start_t']:.6g}s on the story clock")
    sound = film.get("sound")
    if sound and not os.path.isfile(os.path.join(root, sound)):
        errs.append(f"sound module {sound!r} not found")
    if film.get("subject") is not None and not isinstance(film["subject"], str):
        errs.append("subject must be a body id")
    return errs


def timeline(film: dict) -> list[dict]:
    out, start = [], 0
    for s in film["shots"]:
        n = frames_of(s["duration"], film["fps"])
        out.append({"id": s["id"], "start_frame": start, "frames": n, "start_t": start / film["fps"]})
        start += n
    return out


def total_frames(film: dict) -> int:
    return sum(t["frames"] for t in timeline(film))


def size(film: dict, tier: str) -> tuple[int, int]:
    w, h = FORMATS[film["format"]]
    k = TIERS[tier]
    return max(2, int(round(w * k / 2)) * 2), max(2, int(round(h * k / 2)) * 2)
