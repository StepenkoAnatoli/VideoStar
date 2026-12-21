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
import json, math, os, re, subprocess

FORMATS = {"short": (1080, 1920), "portrait": (1080, 1350), "cinematic": (1920, 1080), "square": (1080, 1080)}
TIERS = {"preview": 0.25, "draft": 0.5, "final": 1.0}   # draft: for judges and close looks
ID = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def frames_of(duration: float, fps: int) -> int:
    """The frames a shot of this duration has: a whole number, at least one, that a frame index
    in JavaScript holds exactly. A duration of 1e-10 s gave none, and one of 1e308 s overflowed
    when rounded and stopped the validation with an OverflowError (GPT's review R17-F3)."""
    try:
        n = float(duration) * fps
    except OverflowError:
        n = math.inf
    if not math.isfinite(n) or n > 2 ** 53 - 1:
        raise ValueError(f"duration {duration}s is more frames at {fps} fps than a render can count")
    if abs(n - round(n)) > 1e-6:
        raise ValueError(f"duration {duration}s is not a whole number of frames at {fps} fps")
    if round(n) < 1:
        raise ValueError(f"duration {duration}s is less than one frame at {fps} fps")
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
# The filters FFmpeg 6.1 has whose work is to change frames in time: to drop, repeat, reorder or
# retime them, to weave or split fields, or to make a frame from others. A grade the cut refuses
# with one of these is said to hold frames; one refused for any other filter (hflip, crop, geq)
# may or may not, and the timing checks say they cannot tell (grade_timing). Pad, tile or untile
# frames, pick one of many, zoom over several, or mix a frame with those around it: each of tpad
# to tlut2 below changes frames in time too (the breaker's review of 981f6d7).
FRAME_FILTERS = frozenset({
    "amplify", "atadenoise", "bwdif", "decimate", "dedot", "deflicker", "dejudder", "detelecine", "doubleweave",
    "estdif", "fieldhint", "fieldmatch", "fps", "framerate", "framestep", "freezeframes", "hqdn3d", "interlace",
    "lagfun", "loop", "mcdeint", "minterpolate", "mpdecimate", "phase", "photosensitivity", "pullup", "random",
    "repeatfields", "reverse", "select", "separatefields", "setpts", "shuffleframes", "telecine", "tblend",
    "thumbnail", "tile", "tinterlace", "tlut2", "tmedian", "tmidequalizer", "tmix", "tpad", "trim", "untile",
    "w3fdif", "weave", "yadif", "zoompan"})


_SPACE = " \n\t\r"   # FFmpeg's WHITESPACES


def _token(text: str, i: int, term: str, whole: bool = True) -> tuple[str, int]:
    """FFmpeg's av_get_token: the text from i up to the first character of term outside quotes,
    unquoted, and where it stopped. White space at the start is skipped; a backslash takes the
    next character as it is; a quote runs to the next quote, and a backslash inside it is just a
    backslash; white space at the end that neither protects is dropped. Read over the whole
    grade (whole), a backslash at the end or a quote that is not closed is refused: joined to
    the filters that follow it (",format=..."), it would take their comma."""
    while i < len(text) and text[i] in _SPACE:
        i += 1
    out, kept = [], 0
    while i < len(text) and text[i] not in term:
        c = text[i]
        i += 1
        if c == "\\" and i < len(text):
            out.append(text[i])
            i += 1
            kept = len(out)
        elif c == "\\" and whole:
            raise ValueError("ends with a backslash")
        elif c == "'":
            end = text.find("'", i)
            if end < 0 and whole:
                raise ValueError("has a quote that is not closed")
            out.extend(text[i:] if end < 0 else text[i:end])
            i = len(text) if end < 0 else end + 1
            kept = len(out) if end >= 0 else kept
        else:
            out.append(c)
    while len(out) > kept and out[-1] in _SPACE:
        out.pop()
    return "".join(out), i


def grade_chain(grade: str) -> list[tuple[str, str | None]]:
    """The filters in a grade, each with the option text FFmpeg's filter-graph parser hands it
    (None for none), read the way that parser reads them: a name up to '=', ',', ';' or '[',
    its options up to ',', ';', '[' or ']'. A name must be a plain word (no instance id after
    '@', no quote, no backslash), and the grade one chain, with no labels and no second chain.
    Raises ValueError otherwise."""
    chain, i = [], 0
    while True:
        _, end = _token(grade, i, "=,;[")
        name = grade[i:end].strip(_SPACE)
        if not re.fullmatch(r"[a-z0-9_]+", name):
            raise ValueError(f"has a filter name that is not a plain word: {name!r}" if name else "has an empty filter")
        i, args = end, None
        if i < len(grade) and grade[i] == "=":
            args, i = _token(grade, i + 1, "[],;")
        chain.append((name, args))
        while i < len(grade) and grade[i] in _SPACE:
            i += 1
        if i == len(grade):
            return chain
        if grade[i] != ",":
            raise ValueError("must be one chain of filters, without labels or a second chain")
        i += 1


def grade_filters(grade: str) -> list[str]:
    """The filter names in a grade (grade_chain)."""
    return [name for name, _ in grade_chain(grade)]


_KEY = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_/.")


def _settings(args: str) -> list[tuple[str | None, str]]:
    """A filter's options as FFmpeg reads its option text (av_opt_get_key_value): each runs to
    the next ':' outside quotes and is unquoted once more; it is named when it starts with a
    name (letters, digits, '-', '_', '/', '.', or none) and '=', and unnamed otherwise."""
    out, i = [], 0
    while i < len(args):
        j = i
        while j < len(args) and args[j] in _SPACE:
            j += 1
        k = j
        while k < len(args) and args[k] in _KEY:
            k += 1
        m = k
        while m < len(args) and args[m] in _SPACE:
            m += 1
        key = args[j:k] if m < len(args) and args[m] == "=" else None
        value, i = _token(args, m + 1 if key is not None else i, ":", whole=False)
        out.append((key, value))
        i += i < len(args)
    return out


# The grade filters with options that can change from frame to frame, as FFmpeg 6.1 lists them:
# in the order an unnamed value takes them (an alias, which takes no place, is mapped to the
# option it names), and which of them are expressions (evaluated with the frame's number and
# time, the picture's size and so on). Every other grade filter does the same to every frame.
_TIMED = {
    "eq": (("contrast", "brightness", "saturation", "gamma", "gamma_r", "gamma_g", "gamma_b", "gamma_weight", "eval"),
           {}, {"contrast", "brightness", "saturation", "gamma", "gamma_r", "gamma_g", "gamma_b", "gamma_weight"}),
    "hue": (("h", "s", "H", "b"), {}, {"h", "s", "H", "b"}),
    "vignette": (("angle", "x0", "y0", "mode", "eval", "dither", "aspect"), {"a": "angle"}, {"angle", "x0", "y0"}),
}
# FFmpeg's expression functions that give the same answer every time for the same arguments
# (not time, random, randomi, st, ld, while, root, taylor, integral or print)
_PURE = frozenset({
    "abs", "acos", "asin", "atan", "atan2", "between", "bitand", "bitor", "ceil", "clip", "cos", "cosh", "eq", "exp",
    "floor", "gauss", "gcd", "gt", "gte", "hypot", "if", "ifnot", "isinf", "isnan", "lerp", "log", "lt", "lte", "max",
    "min", "mod", "not", "pow", "round", "sgn", "sin", "sinh", "sqrt", "squish", "tan", "tanh", "trunc"})
_NUMBER = re.compile(r"(?:0[xX][0-9a-fA-F]+|(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)(?:dB|[yzafpnumcdhkKMGTPEZY]i?)?B?")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_OFF = re.compile(r"[+-]?0+|false|no|n|off|disable|disabled", re.I)   # a boolean FFmpeg reads as off


def _not_constant(expr: str) -> str | None:
    """The first word of an FFmpeg expression that is neither a constant (PI, E, PHI) nor a pure
    function, or the first character no expression has; None if it is numbers, PI, E, PHI,
    arithmetic and pure functions of them alone. FFmpeg drops all white space from an
    expression before it reads it, so this does too."""
    s = "".join(c for c in expr if c not in " \t\n\v\f\r")
    i = 0
    while i < len(s):
        m = _NUMBER.match(s, i) or _WORD.match(s, i)
        if m:
            i = m.end()
            word = m.group()
            if not (word[0] in "0123456789." or word in (_PURE if s[i:i + 1] == "(" else ("PI", "E", "PHI"))):
                return word
        elif s[i] in "+-*/^(),;":
            i += 1
        else:
            return s[i]
    return None


_SAME = "; a grade must do the same to every frame, or a picture that froze could read as moving"


def grade_problem(grade: str) -> str | None:
    """Why a grade cannot be the film's, read from the grade itself as FFmpeg reads it, or None.
    A grade may use only the filters in GRADE_FILTERS, which keep every frame where it is. And it
    must do the same to every frame, or a picture that froze could read as moving: an expression
    in eq, hue or vignette (eq's and hue's values, vignette's angle, x0 and y0) may use only
    numbers, PI, E, PHI and pure functions of them (no t, n, pts, pos, w, h..., no time() or
    random()), vignette's dither must be off, and no filter may have enable= or read an option
    from a file ('/' before its name, FFmpeg 6.1). The other options of those filters (eval,
    mode, aspect) are worked out once, when FFmpeg sets them, so they are the same on every
    frame. Such a grade would turn a held picture into one that changes on every frame, so its
    hold would not be found; a still picture run through the grade (grade_changes_a_still)
    cannot see all of them: time() depends on how fast the run is, and a vignette's dither on
    what the grade leaves of the picture. Raises ValueError if the grade is not one chain of
    plain filter names (grade_chain)."""
    fault = _grade_fault(grade)
    return fault and fault[1] + fault[2]


def grade_timing(grade: str) -> tuple[str, str] | None:
    """What a grade the cut refuses can do to the frames the timing checks watch, read from the
    grade alone, with why, or None for a grade the film spec allows: "holds" where it has a
    filter that drops, repeats, reorders, retimes or mixes frames (FRAME_FILTERS); "varies"
    where every filter in it keeps every frame where it is but it may not do the same to every
    frame (an expression of time or of the frame, enable=, a vignette's dither), which holds
    none but can step or take the change away for a time; "unknown" where it has a filter the
    cut does not know (hflip), an option it cannot read, or cannot be read at all: it may hold
    frames or not, and the cut cannot tell which."""
    try:
        fault = _grade_fault(grade)
    except ValueError as e:
        return "unknown", f"it {e}"
    return fault and fault[:2]


def _grade_fault(grade: str) -> tuple[str, str, str] | None:
    """grade_problem's reason, as grade_timing's kind, a short reason and the rest of it."""
    chain = grade_chain(grade)
    held = [name for name, _ in chain if name in FRAME_FILTERS]
    odd = [name for name, _ in chain if name not in GRADE_FILTERS]
    if odd:
        return ("holds" if held else "unknown",
                f"{', '.join(odd)} {'is' if len(odd) == 1 else 'are'} not among the filters a grade may use",
                f" ({', '.join(sorted(GRADE_FILTERS))}): each keeps every frame where it is, made from that frame "
                "alone, and the cut can read it for anything that changes from frame to frame")
    for name, args in chain:
        order, alias, exprs = _TIMED.get(name, ((), {}, set()))
        place, named, dither = 0, False, True
        for key, value in _settings(args or ""):
            if key is None and name in _TIMED:
                if named or place == len(order):
                    return ("unknown", f"{name} has a value without an option name after a named one or after its "
                            "last option", f", which FFmpeg gives to an option the grade does not name{_SAME}")
                key, place = order[place], place + 1
            elif key is not None:
                named = True
            if key is None:
                continue          # one of the filter's own options, which do the same to every frame
            if key.startswith("/"):
                return "unknown", f"{name} reads {key[1:]} from a file ({key}=)", f", which the film spec does not show{_SAME}"
            if key == "enable":
                return "varies", f"{name} has enable=", f", which turns it on and off over time{_SAME}"
            if name not in _TIMED:
                continue
            key = alias.get(key, key)
            if key not in order:
                return "unknown", f"{name} has an option the cut does not know: {key!r}", _SAME
            word = _not_constant(value) if key in exprs else None
            if word:
                return ("varies", f"{name}'s {key} uses {word!r}", f": an expression in eq, hue or vignette may use "
                        f"only numbers, PI, E, PHI and functions of them such as sin or if{_SAME}")
            if key == "dither":
                dither = not _OFF.fullmatch(value)
        if name == "vignette" and dither:
            return "varies", "vignette dithers every frame", f" unless its dither is off (dither=0){_SAME}"
    return None


# The largest integer the scene reads as itself: JavaScript's numbers are doubles
SAFE_INT = 2 ** 53 - 1
# the renderer waits for a frame with a Node timer, which holds at most 2^31 - 1 ms and runs one
# that asks for more after 1 ms, so a longer frame_timeout_s failed every frame (GPT's review
# R17-F3); and below 1 ms the timer cannot wait less
FRAME_TIMEOUT_RANGE_S = (0.001, (2 ** 31 - 1) / 1000)


def _shown(x) -> str:
    """repr, short of an integer too long to write (Python refuses past 4300 digits)."""
    if isinstance(x, int) and not isinstance(x, bool) and abs(x) > 10 ** 30:
        return f"an integer of {len(str(abs(x))) if x.bit_length() < 14000 else 'over 4000'} digits"
    return repr(x)


# A string of a surrogate code point (U+D800 to U+DFFF) is not Unicode text: it cannot be written
# as UTF-8, and JSON and JavaScript, which count UTF-16 units, join a high one and a low one into
# one character. So "\U0001f600" and "\ud83d\ude00", two keys to Python, were one key to the
# scene and the cache, and one value was dropped unseen (GPT's review R19-F5).
UNPAIRED = "that holds a surrogate code point (U+D800 to U+DFFF), which is not text: give the character itself"


# the folders the page's server serves from elsewhere (render.ROUTES): a file under V40 whose
# address starts with one of them is never served, so a scene saved as fonts/intro.js was taken
# and hashed, and then the page fetched V18's fonts folder for it (GPT's review R20-F4)
ROUTED = ("three", "three-addons", "fonts")


def scene_path(scene: str, pathmod=os.path) -> str:
    """A path from V40's root as the page's address writes it: its parts, as this system's paths
    split them, joined with /. On Windows, scenes\\intro.js was sent to the page as it was, and
    its backslash, URL-encoded, was read as part of the file's name, so an import of ./helper.js
    beside it was fetched from the root (GPT's review R20-F5). A backslash in a name on Linux
    or macOS is part of the name, and stays."""
    parts = [pathmod.normpath(scene)]
    for sep in {pathmod.sep, pathmod.altsep or pathmod.sep}:
        parts = [q for part in parts for q in part.split(sep)]
    return "/".join(parts)


def scene_problem(scene: str, pathmod=os.path) -> str | None:
    """Why a scene's path cannot name the one file that is validated, hashed and rendered, or
    None. It must be given from V40's folder, with no "..": an absolute path became an address the
    browser reads as another host (//project/...), and one with a drive (C:\\...) one outside the
    snapshot (GPT's review R21-F5); and the system follows a symlink before "..", where the key and
    the page take it away first, so alias/../intro.js was validated as one file and hashed and
    rendered as another (GPT's review R21-F4)."""
    if pathmod.isabs(scene) or pathmod.splitdrive(scene)[0] or scene.startswith((pathmod.sep, pathmod.altsep or pathmod.sep)):
        return "is absolute or names a drive: give it from V40's folder, as scenes/intro.js"
    parts = [scene]
    for sep in {pathmod.sep, pathmod.altsep or pathmod.sep}:
        parts = [q for part in parts for q in part.split(sep)]
    if ".." in parts:
        return "has a \"..\": give it from V40's folder without one, as scenes/intro.js"
    return None


def routed(rel: str) -> str | None:
    """The route a path from V40's root, written with /, falls under, or None."""
    first = rel.split("/", 1)[0]
    return first if first in ROUTED else None


def has_surrogate(s: str) -> bool:
    return any("\ud800" <= c <= "\udfff" for c in s)


def _key(k) -> str:
    """A key as the path in a message names it: itself, or escaped where it is not text."""
    if not isinstance(k, str):
        return _shown(k)
    return ascii(k)[1:-1] if has_surrogate(k) else k


def _not_json(v, where: str) -> list[str]:
    """What in v JSON cannot hold as it is, so the key and the scene would see something other
    than the spec gave, or nothing (GPT's review R15-F6): an object's key that is not a string
    (two kinds cannot be sorted, and 1 and "1" become one key), a number that is not finite (JSON
    has no NaN or Infinity, so the renderer's JSON.parse refuses the job), or a value of no JSON
    kind (a set). A tuple is an array, as JSON writes it (R14-F3). An integer must also be one the
    scene reads as itself: JavaScript reads 9007199254740993 as 9007199254740992 and 10**400 as
    Infinity, which it writes as null, and Python will not write one of more than 4300 digits
    (GPT's review R16-F3), so an exact larger number is given as a string. A key or string that
    holds a surrogate code point is not text (GPT's review R19-F5)."""
    if isinstance(v, dict):
        out = [f"{where} has a key {_shown(k)} that is not a string" for k in v if not isinstance(k, str)]
        out += [f"{where} has a key {k!r} {UNPAIRED}" for k in v if isinstance(k, str) and has_surrogate(k)]
        # a key that is not text is named by its escaped form in the path to what is under it:
        # as it was, the message itself held the surrogate and could not be written out (GPT's
        # review R20-F6)
        return out + [e for k, x in v.items() for e in _not_json(x, f"{where}.{_key(k)}")]
    if isinstance(v, str) and has_surrogate(v):
        return [f"{where} is {v!r}, which {UNPAIRED[4:]}"]
    if isinstance(v, (list, tuple)):
        return [e for i, x in enumerate(v) for e in _not_json(x, f"{where}[{i}]")]
    if isinstance(v, float) and not math.isfinite(v):
        return [f"{where} is {v}, not a finite number"]
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) > SAFE_INT:
        return [f"{where} is {_shown(v)}, beyond the integers JavaScript holds exactly (±{SAFE_INT}); "
                f"give an exact larger number as a string"]
    if v is None or isinstance(v, (str, bool, int, float)):
        return []
    return [f"{where} is a {type(v).__name__}, which JSON cannot hold"]


def _seconds(v) -> bool:
    """A number of seconds the spec can give: not a boolean, which Python takes as 1 or 0, nor
    text, which cannot be compared with a time, nor NaN or Infinity, which JSON cannot hold
    (GPT's review R16-F4), nor an integer too large to be a float (10**400 passed, as an integer
    is never NaN: GPT's review R17-F3)."""
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return False
    try:
        return math.isfinite(float(v))
    except OverflowError:
        return False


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
    lo, hi = FRAME_TIMEOUT_RANGE_S
    if not _seconds(ft) or not lo <= ft <= hi:
        errs.append(f"frame_timeout_s must be a number of seconds from {lo:g} to {hi:.3f}")
    shots = film.get("shots") or []
    if not shots:
        errs.append("at least one shot is required")
    seen = set()
    for s in shots:
        sid = s.get("id", "")
        # the id as later messages name it: escaped where it is not text, so every message can
        # be written out (GPT's review R21-F6)
        name = _key(sid)
        if not ID.match(sid):
            errs.append(f"shot id {sid!r} must match {ID.pattern}")
        if sid in seen:
            errs.append(f"duplicate shot id {name}")
        seen.add(sid)
        scene = s.get("scene", "")
        if isinstance(scene, str) and scene_problem(scene):
            errs.append(f"{name}: scene {scene!r} {scene_problem(scene)}")
        elif not scene.endswith(".js") or not os.path.isfile(os.path.join(root, scene)):
            errs.append(f"{name}: scene {scene!r} is not a .js file under {root}")
        elif routed(scene_path(scene)):
            errs.append(f"{name}: scene {scene!r} is under {routed(scene_path(scene))}/, "
                        "which the renderer serves from elsewhere: move it to another folder")
        d = s.get("duration")
        if not _seconds(d) or d <= 0:
            errs.append(f"{name}: duration must be a positive number of seconds")
        elif fps:
            try:
                frames_of(d, fps)
            except ValueError as e:
                errs.append(f"{name}: {e}")
        if s.get("transition", "cut") != "cut":
            errs.append(f"{name}: only cuts are supported")
        if "params" in s:
            if not isinstance(s["params"], dict):
                errs.append(f"{name}: params must be an object")
            else:
                errs += [f"{name}: {e}" for e in _not_json(s["params"], "params")]
    # story_clock: every shot plays the one story clock, so a shot's params.t0 must be the
    # time it starts in the film; otherwise a cut would jump the aircraft or the lights.
    if film.get("story_clock") and fps and not errs:
        for x, s in zip(timeline(film), shots):
            t0 = (s.get("params") or {}).get("t0")
            if not _seconds(t0) or abs(t0 - x["start_t"]) > 1e-6:
                errs.append(f"{s['id']}: params.t0 is {t0!r}, but the shot starts at {x['start_t']:.6g}s on the story clock")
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
            problem = grade_problem(grade)
            if problem:
                errs.append(f"finish.grade: {problem}")
        except ValueError as e:
            errs.append(f"finish.grade {e}")
    grain = finish.get("grain", 0) if isinstance(finish, dict) else 0
    problem = grain_problem(grain)
    if problem:
        errs.append(f"finish.grain {problem}")
    if film.get("subject") is not None and not isinstance(film["subject"], str):
        errs.append("subject must be a body id")
    return errs


STILL_SECONDS = 120


def grade_changes_a_still(grade: str, fps: int, frames: int, size: tuple[int, int]) -> int | None:
    """The first frame at which the grade changes a still picture, or None if it never does.

    The grade is read first (grade_problem), and one the film spec refuses raises ValueError
    without reaching FFmpeg: put into the filter graph unread, "reverse" held back every frame
    of a source that did not end, and FFmpeg read it for ever (GPT's review R10-F3). A still
    picture (colour bars, in the picture's own format and at its size, as the grade sees it in
    the mux) is then held for the film's frames, at most STILL_SECONDS of them, at its frame
    rate and run through the grade; the source ends with those frames. A grade that changes it
    changes a picture that froze as well, and a contrast or a blur after it turns the change into
    a texture that changes, so the frozen picture reads as moving and its hold is not found. What
    grade_problem lets through does the same to every frame, so a change FFmpeg makes that
    reading cannot see is expected to show from the start, not late; a long film's whole length
    at its tier's size could take longer than its renders. This backs up grade_problem, which reads the grade for what can
    change from frame to frame; a run cannot see all of it (grade_problem says what). Raises
    CalledProcessError (with FFmpeg's message) if FFmpeg cannot run the grade."""
    problem = grade_problem(grade)
    if problem:
        raise ValueError(f"finish.grade {problem}")
    return _still_run(grade, fps, min(frames, STILL_SECONDS * fps), size)


def _still_run(grade: str, fps: int, frames: int, size: tuple[int, int]) -> int | None:
    """grade_changes_a_still's run, with the grade unread: only for a grade grade_problem allows,
    or to show what a run alone cannot see."""
    vf = f"format=yuv420p,{grade},format=yuv420p"
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                        f"smptehdbars=size={size[0]}x{size[1]}:rate={fps}:duration={frames / fps!r}",
                        "-vf", vf, "-frames:v", str(frames), "-f", "framemd5", "-"],
                       capture_output=True, text=True, check=True)
    sums = [line.rsplit(",", 1)[1].strip() for line in r.stdout.splitlines() if line and not line.startswith("#")]
    if len(sums) != frames:
        raise ValueError(f"the grade gave {len(sums)} frames of a still picture's {frames}")
    return next((k for k, m in enumerate(sums) if m != sums[0]), None)


def grain_problem(grain) -> str | None:
    """What is wrong with a grain, or None. The final cut writes the grain into the filter graph
    as noise=alls=<grain>: anything but a whole number in FFmpeg's range for it could carry a
    filter of its own, such as reverse."""
    if isinstance(grain, bool) or not isinstance(grain, int) or not 0 <= grain <= 100:
        return "must be a whole number from 0 to 100"
    return None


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
