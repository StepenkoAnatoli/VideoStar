"""Checks on the finished film, with the effects the director meant set apart.

V40's checks called 39 things wrong in a storm trailer, and nearly all were its lightning, its cuts
and its camera. A film can now say so: "intended": [{"check", "from", "to", "why"}]. What it covers
is listed as intended, with the reason; a mark that covers nothing is reported, so old marks do not
hide new faults. Flashing light cannot be marked away: it can hurt people.
"""
from __future__ import annotations
import cv2
import numpy as np
from . import ROOT, film as films  # noqa: F401
from .files import seconds
from studio import perception

MARKABLE = {"pop", "loudness", "words"}
LUFS, LUFS_OFF = -14.0, 1.0
FLASH_STEP, FLASH_DARK, FLASH_AREA, FLASHES = 0.10, 0.80, 0.25, 3


def validate(marks, end: float) -> list[str]:
    errs = []
    if not isinstance(marks, list):
        return ["intended must be a list"]
    for i, m in enumerate(marks, 1):
        if m.get("check") not in MARKABLE:
            errs.append(f"intended {i}: check must be one of {', '.join(sorted(MARKABLE))}")
        if not seconds(m.get("from")) or not seconds(m.get("to")) or not m["from"] <= m["to"] <= end + 1e-6:
            errs.append(f"intended {i}: from and to must be inside the film, in order")
        if not isinstance(m.get("why"), str) or not m["why"].strip():
            errs.append(f"intended {i}: say why it is meant")
    return errs


def sort_out(faults: list[dict], marks: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Faults split into what is wrong and what was meant, and the marks that covered nothing."""
    wrong, meant, used = [], [], set()
    for f in faults:
        k = next((i for i, m in enumerate(marks) if m["check"] == f["check"] and m["from"] - 1e-6 <= f["t"] <= m["to"] + 1e-6), None)
        if k is None or f["check"] not in MARKABLE:
            wrong.append(f)
        else:
            used.add(k)
            meant.append({**f, "why": marks[k]["why"]})
    return wrong, meant, [m for i, m in enumerate(marks) if i not in used]


def flashes(grey_frames, fps: float) -> list[dict]:
    """Stretches with more than three flashes inside one second, after WCAG 2.2's general flash
    limit: a flash is a pair of opposing changes of at least 10% in relative luminance, the darker
    side below 0.80, over at least a quarter of an area a third of the screen wide and high. Turns
    are counted for each such area on its own. This is a careful reading of that rule on small
    frames, not a certified test (Harding FPA), and it does not look for saturated red."""
    lo = hi = way = last = turns = sign = age = None
    out: list[dict] = []
    keep = 2 * FLASHES + 2                   # the turns of one flash more than is allowed
    for i, g in enumerate(grey_frames):
        v = np.asarray(g, np.float32)
        v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)      # sRGB to relative luminance
        if lo is None:
            lo, hi, way, last = v.copy(), v.copy(), np.zeros(v.shape, np.int8), np.zeros(v.shape, np.int8)
            turns = np.full((keep, *v.shape), -np.inf)                           # each area's latest turns, newest first
            sign, age = np.zeros(v.shape, np.int8), np.zeros(v.shape, np.int32)     # each cell's latest turn, and how long ago
            box = (max(1, v.shape[1] // 3), max(1, v.shape[0] // 3))
            continue
        lo, hi = np.minimum(lo, v), np.maximum(hi, v)
        up = (v - lo >= FLASH_STEP) & (lo < FLASH_DARK) & (way <= 0)
        down = (hi - v >= FLASH_STEP) & (v < FLASH_DARK) & (way >= 0)
        way = np.where(up, 1, np.where(down, -1, way)).astype(np.int8)
        turned = up | down
        lo, hi = np.where(turned, v, lo), np.where(turned, v, hi)
        # Cells that turn within two frames of each other turn together. Only a cell's latest turn
        # counts: adding up its turns made a light that flashes every third frame cancel itself out.
        age = np.where(turned, 0, age + 1)
        sign = np.where(turned, way, np.where(age <= 2, sign, 0)).astype(np.int8)
        part = {k: cv2.boxFilter((sign == k).astype(np.float32), -1, box, borderType=cv2.BORDER_CONSTANT) for k in (1, -1)}
        new = np.where((part[1] >= FLASH_AREA) & (last != 1) & (part[1] >= part[-1]), 1,
                       np.where((part[-1] >= FLASH_AREA) & (last != -1), -1, 0)).astype(np.int8)
        hit = new != 0
        last = np.where(hit, new, last)
        turns = np.where(hit, np.concatenate([np.full((1, *v.shape), float(i)), turns[:-1]]), turns)
        bad = hit & (i - turns[-1] < fps)
        if bad.any():
            a = int(turns[-1][bad].min())
            if out and a <= out[-1]["f1"]:
                out[-1]["f1"] = i
            else:
                out.append({"f0": a, "f1": i})
    return [{"t": round(x["f0"] / fps, 3), "to": round(x["f1"] / fps, 3)} for x in out]


def small_grey(path: str, width: int = 48):
    cap = cv2.VideoCapture(path)
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                return
            h = max(3, round(img.shape[0] * width / img.shape[1]))
            yield cv2.cvtColor(cv2.resize(img, (width, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    finally:
        cap.release()


def run(film: dict, master: str, sound: dict | None, left_out: list[str] = ()) -> dict:
    """left_out: the shots whose own sound is not in the film, because it has no sound file."""
    fps, tl = film["fps"], films.timeline(film)
    seen = perception.watch(master, cut_frames={s["start_frame"] for s in tl[1:]})
    faults = [{"check": "pop", "severity": 2, "t": p["t"], "message": "the picture jumps inside a shot"} for p in seen["pops"]]
    faults += [{"check": "flash", "severity": 3, "t": f["t"], "message": f"more than {FLASHES} flashes in a second, until {f['to']:g} s: "
                "it can cause a seizure; slow the light down or show less of it"} for f in flashes(small_grey(master), fps)]
    if left_out:
        faults.append({"check": "silent", "severity": 2, "t": 0.0, "message": f"the film is silent, and these clips have sound: {', '.join(left_out)}. "
                       "Give the film a sound file, or these shots \"sound\": 0"})
    for p in (sound or {}).get("lost", []):
        faults.append({"check": "words", "severity": p["severity"], "t": p["t"], "message": f"{p['line']}: said {p['said']!r}, heard {p['heard']!r}"})
    if sound and not sound["listened"]:
        faults.append({"check": "listening", "severity": 1, "t": 0.0, "message": "nobody listened to the mix: its words may not be clear"})
    if sound:
        from studio.cut import loudness
        got = loudness(master)["integrated_lufs"]
        if got is None or abs(got - LUFS) > LUFS_OFF:
            faults.append({"check": "loudness", "severity": 2, "t": 0.0, "message": f"{got} LUFS; {LUFS:g} is expected"})
    for f in faults:
        f["shot"] = next((s["id"] for s in reversed(tl) if f["t"] * fps + 1e-6 >= s["start_frame"]), tl[0]["id"])
    wrong, meant, idle = sort_out(faults, film.get("intended") or [])
    return {"faults": sorted(wrong, key=lambda f: (-f["severity"], f["t"])), "intended": meant, "marks_with_nothing_there": idle,
            "not_checked": ["whether anyone would keep watching (python -m director watch)", "how the voice and music feel",
                            "faces, hands and objects that change inside generated footage", "motion of code scenes (V40's checks)"]}


def markdown(rep: dict, title: str) -> str:
    n = len(rep["faults"])
    out = [f"# Checks: {title}", "", *([f"Film SHA-256: {rep['film_sha256']}", ""] if rep.get("film_sha256") else []), f"{n} fault{'' if n == 1 else 's'}, {len(rep['intended'])} intended.", ""]
    out += [f"- **{f['t']:.2f} s, {f['shot']}, {f['check']}:** {f['message']}" for f in rep["faults"]]
    if rep["intended"]:
        out += ["", "## Intended", ""] + [f"- {f['t']:.2f} s, {f['shot']}, {f['check']}: {f['why']}" for f in rep["intended"]]
    if rep["marks_with_nothing_there"]:
        out += ["", "## Marks that cover nothing: take them out", ""] + [f"- {m['check']} {m['from']:g}–{m['to']:g} s" for m in rep["marks_with_nothing_there"]]
    out += ["", "## Not checked here", ""] + [f"- {x}" for x in rep["not_checked"]]
    return "\n".join(out) + "\n"
