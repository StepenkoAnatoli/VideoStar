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
import json, os, re, subprocess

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


# A grade runs on the master and on the picture the timing checks watch, so it must keep every
# frame where it is: one frame out for each frame in, at the same time and size, made from that
# frame alone. A filter that drops, repeats, reorders, retimes, mixes or moves frames (fps,
# setpts, reverse, select, tmix, crop, hflip...) would put the master out of step with the
# telemetry and the sound, so a grade may only use these.
GRADE_FILTERS = frozenset({
    "avgblur", "boxblur", "cas", "colorbalance", "colorchannelmixer", "colorcontrast", "colorcorrect",
    "colorize", "colorlevels", "colortemperature", "curves", "eq", "exposure", "format", "gblur", "hue",
    "huesaturation", "lut", "lut1d", "lut3d", "lutrgb", "lutyuv", "monochrome", "negate", "selectivecolor",
    "unsharp", "vibrance", "vignette"})


_SPACE = " \n\t\r"   # FFmpeg's WHITESPACES


def _token(text: str, i: int, term: str) -> int:
    """Where FFmpeg's av_get_token, reading text from i, stops: at the first character of term
    outside quotes. A backslash outside quotes takes the next character as it is; a quote runs
    to the next quote, and a backslash inside it is just a backslash."""
    while i < len(text) and text[i] not in term:
        c = text[i]
        if c == "\\":
            if i + 1 == len(text):
                # joined to the filters that follow it (",format=..."), it would take their comma
                raise ValueError("ends with a backslash")
            i += 2
        elif c == "'":
            end = text.find("'", i + 1)
            if end < 0:
                raise ValueError("has a quote that is not closed")
            i = end + 1
        else:
            i += 1
    return i


def grade_filters(grade: str) -> list[str]:
    """The filter names in a grade, read the way FFmpeg's filter-graph parser reads them: a name
    up to '=', ',', ';' or '[', its options up to ',', ';', '[' or ']'. A name must be a plain
    word (no instance id after '@', no quote, no backslash), and the grade one chain, with no
    labels and no second chain. Raises ValueError otherwise."""
    names, i = [], 0
    while True:
        end = _token(grade, i, "=,;[")
        name = grade[i:end].strip(_SPACE)
        if not re.fullmatch(r"[a-z0-9_]+", name):
            raise ValueError(f"has a filter name that is not a plain word: {name!r}" if name else "has an empty filter")
        names.append(name)
        i = end
        if i < len(grade) and grade[i] == "=":
            i = _token(grade, i + 1, "[],;")
        while i < len(grade) and grade[i] in _SPACE:
            i += 1
        if i == len(grade):
            return names
        if grade[i] != ",":
            raise ValueError("must be one chain of filters, without labels or a second chain")
        i += 1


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
    # a missing finish is no finish; null, [], false or "" is a mistake, and the cut would read
    # its grade with .get()
    finish = film.get("finish", {})
    grade = finish.get("grade", "") if isinstance(finish, dict) else ""
    if not isinstance(finish, dict):
        errs.append("finish must be an object")
    elif not isinstance(grade, str):
        errs.append("finish.grade must be text")
    elif grade:
        try:
            odd = [n for n in grade_filters(grade) if n not in GRADE_FILTERS]
            if odd:
                errs.append(f"finish.grade: {', '.join(odd)} can move, drop, repeat or reshape frames; "
                            f"a grade may use {', '.join(sorted(GRADE_FILTERS))}")
        except ValueError as e:
            errs.append(f"finish.grade {e}")
    # the final cut writes the grain into the filter graph as noise=alls=<grain>: anything but a
    # whole number in FFmpeg's range for it could carry a filter of its own, such as reverse
    grain = finish.get("grain", 0) if isinstance(finish, dict) else 0
    if isinstance(grain, bool) or not isinstance(grain, int) or not 0 <= grain <= 100:
        errs.append("finish.grain must be a whole number from 0 to 100")
    if film.get("subject") is not None and not isinstance(film["subject"], str):
        errs.append("subject must be a body id")
    return errs


def grade_changes_a_still(grade: str, fps: int, frames: int, size: tuple[int, int]) -> int | None:
    """The first frame at which the grade changes a still picture, or None if it never does.

    A still picture (colour bars, in the picture's own format and at its size, as the grade sees
    it in the mux) is held for the film's frames at its frame rate and run through the grade. A
    grade that changes it (vignette's dither, which is on by default and new on every frame; an
    eq, hue or vignette driven by t or n) changes a picture that froze as well, and a contrast or
    a blur after the dither turns it into a texture that changes, so the frozen picture reads as
    moving and its hold is not found. The whole length is run, since a grade can change only late
    in the film. Raises CalledProcessError (with FFmpeg's message) if FFmpeg cannot run the
    grade."""
    vf = f"format=yuv420p,{grade},format=yuv420p"
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", f"smptehdbars=size={size[0]}x{size[1]}:rate={fps}",
                        "-vf", vf, "-frames:v", str(frames), "-f", "framemd5", "-"],
                       capture_output=True, text=True, check=True)
    sums = [line.rsplit(",", 1)[1].strip() for line in r.stdout.splitlines() if line and not line.startswith("#")]
    if len(sums) != frames:
        raise ValueError(f"the grade gave {len(sums)} frames of a still picture's {frames}")
    return next((k for k, m in enumerate(sums) if m != sums[0]), None)


def grain(film: dict, tier: str) -> int:
    """The grain the cut adds to the master: the final tier's only."""
    finish = film.get("finish", {})
    return finish.get("grain", 0) if tier == "final" and isinstance(finish, dict) else 0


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
