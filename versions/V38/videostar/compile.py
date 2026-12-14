"""Compile a Production into backend job requests.

Prompts are generated from plan data plus learned lessons; nothing is story-specific.
"""
from __future__ import annotations
from .spec import Production, Shot
from .styles import get_style


def beat_lines(shot: Shot) -> str:
    return " ".join(f"{b.start:g}-{b.end:g}s: {b.action}{' (' + b.emotion + ')' if b.emotion else ''}." for b in shot.beats)


def sound_line(shot: Shot) -> str:
    cues = sorted({c for b in shot.beats for c in b.sound})
    return ("Sound: " + ", ".join(c.replace("_", " ") for c in cues) + ".") if cues else ""


def keyframe_prompt(prod: Production, style: dict) -> str:
    who = "; ".join(f"{c.description}{', wearing ' + c.wardrobe if c.wardrobe else ''}" for c in prod.characters)
    props = ", ".join(prod.props)
    return " ".join(x for x in [
        style["keyframe"] + ".",
        f"Original character: {who}." if who else "",
        f"Setting: {prod.environment}." if prod.environment else "",
        f"Visible in frame: {props}." if props else "",
        f"Opening moment: {prod.shots[0].beats[0].action}.",
        "Leave room in frame for the action that follows. No text, no captions, no watermark.",
    ] if x)


def video_prompt(prod: Production, shot: Shot, style: dict, lessons: list[str] | None = None) -> str:
    parts = [
        style["look"] + ".",
        f"One continuous {shot.duration:g}-second shot, no cuts." if shot.continuous else "",
        "Same characters, props and setting throughout, consistent identity.",
        beat_lines(shot),
        f"Camera: {shot.camera}." if shot.camera else "",
        f"Lens: {shot.lens}." if shot.lens else "",
        f"Lighting: {shot.lighting}." if shot.lighting else "",
        " ".join(lessons or []),
        "Natural anatomy, five fingers per hand, no text, no captions.",
        sound_line(shot),
    ]
    return " ".join(p for p in parts if p)


def compile_jobs(prod: Production, lessons: list[str] | None = None, resolution: str = "1080p") -> list[dict]:
    problems = prod.validate()
    if problems:
        raise ValueError("invalid production: " + "; ".join(problems))
    style = get_style(prod.style)
    jobs = [{"kind": "keyframe", "backend": "image", "aspect_ratio": "16:9" if prod.format == "cinematic" else "9:16",
             "prompt": keyframe_prompt(prod, style)}]
    for s in prod.shots:
        jobs.append({"kind": "shot", "shot": s.id, "backend": style["backend"], "duration": s.duration,
                     "resolution": resolution, "image": "keyframe", "prompt": video_prompt(prod, s, style, lessons)})
    return jobs
