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
FINE, COARSE = 480, 48                # the longer side of the frames looked at, and of the grid areas are counted on
RED_STEP, RED_SHARE = 20 / 320, 0.80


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


def flashes(frames, fps: float) -> list[dict]:
    """Stretches with more than three flashes inside one second, after WCAG's flash limits. frames
    are small pictures from 0 to 1, BGR or grey. A general flash is a pair of opposing changes of at
    least 10% in relative luminance, the darker side below 0.80; a red flash is a pair to and from a
    saturated red (WCAG 2.1's measure: R at least 80% of R+G+B, and R-G-B changing by over 1/16).
    Either counts over at least a quarter of an area a third of the screen wide and high, each such
    area on its own. Each picture is looked at as it is, so that stripes that swap light and dark are
    seen, and again made smaller, so that thin bright lines add up. What brightens or darkens
    together counts; points that flicker each in their own time, as in fast moving light, do not.
    This is a careful reading of those rules on small frames, not a certified test (Harding FPA)."""
    kinds = {}
    for i, g in enumerate(frames):
        v = np.asarray(g, np.float32)
        light = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)  # sRGB to linear light
        for n, v in enumerate([light, _fit(light, COARSE)] if max(light.shape[:2]) > COARSE else [light]):
            general, red = kinds.setdefault(n, (_Turns(fps, FLASH_STEP, FLASH_DARK), _Turns(fps, RED_STEP, np.inf)))
            if v.ndim == 3:
                b, g_, r = v[..., 0], v[..., 1], v[..., 2]
                red.add(i, np.clip(r - g_ - b, 0, 1), (r >= RED_SHARE * (r + g_ + b)) & (r > 0))
                v = 0.0722 * b + 0.7152 * g_ + 0.2126 * r                        # relative luminance
            general.add(i, v)
    out: list[list[int]] = []
    for a, b in sorted(x for pair in kinds.values() for t in pair for x in t.found):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [{"t": round(a / fps, 3), "to": round(b / fps, 3)} for a, b in out]


def _fit(v: np.ndarray, longest: int) -> np.ndarray:
    """Averaged down until its longer side is that long. A smaller picture stays as it is."""
    k = longest / max(v.shape[:2])
    return v if k >= 1 else cv2.resize(v, (max(3, round(v.shape[1] * k)), max(3, round(v.shape[0] * k))), interpolation=cv2.INTER_AREA)


class _Turns:
    """Counts one signal's flashes, frame by frame; found holds the stretches with too many."""

    def __init__(self, fps: float, step: float, dark: float):
        self.fps, self.step, self.dark, self.lo, self.found = fps, step, dark, None, []

    def add(self, i: int, v: np.ndarray, counts: np.ndarray | bool = True) -> None:
        """counts: where this frame is of the kind looked for. A turn needs it on one of its two sides."""
        counts = np.broadcast_to(np.asarray(counts), v.shape)
        if self.lo is None:
            self.lo, self.hi, self.way = v.copy(), v.copy(), np.zeros(v.shape, np.int8)
            grid = _fit(v, COARSE).shape                                    # cells are followed one by one, areas on this grid
            self.last, self.since = np.zeros(grid, np.int8), np.full(grid, -1)      # each area's latest turn, and its frame
            self.turns = np.full((2 * FLASHES + 2, *grid), -np.inf)         # each area's latest turns, newest first: one flash more than is allowed
            self.sign, self.age = np.zeros(v.shape, np.int8), np.zeros(v.shape, np.int32)      # each cell's latest turn, and how long ago
            self.at_lo, self.at_hi = counts.copy(), counts.copy()
            self.box = (max(1, grid[1] // 3), max(1, grid[0] // 3))
            return
        lo, hi = np.minimum(self.lo, v), np.maximum(self.hi, v)
        at_lo, at_hi = np.where(v < self.lo, counts, self.at_lo), np.where(v > self.hi, counts, self.at_hi)
        up = (v - lo >= self.step) & (lo < self.dark) & (self.way <= 0) & (counts | at_lo)
        down = (hi - v >= self.step) & (v < self.dark) & (self.way >= 0) & (counts | at_hi)
        self.way = np.where(up, 1, np.where(down, -1, self.way)).astype(np.int8)
        turned = up | down
        self.lo, self.hi = np.where(turned, v, lo), np.where(turned, v, hi)
        self.at_lo, self.at_hi = np.where(turned, counts, at_lo), np.where(turned, counts, at_hi)
        # Cells that turn within two frames of each other turn together. Only a cell's latest turn
        # counts: adding up its turns made a light that flashes every third frame cancel itself out.
        self.age = np.where(turned, 0, self.age + 1)
        self.sign = np.where(turned, self.way, np.where(self.age <= 2, self.sign, 0)).astype(np.int8)
        # A turn is used once: where stripes swap, as much goes up as down, and the half that was not
        # counted must not count as the way back one frame later.
        part = {k: 0 for k in (1, -1)}
        for k in part:
            for age in range(3):
                cells = _fit(((self.sign == k) & (self.age == age)).astype(np.float32), COARSE)
                part[k] = part[k] + np.where(i - age > self.since, cv2.boxFilter(cells, -1, self.box, borderType=cv2.BORDER_CONSTANT), 0)
        new = np.where((part[1] >= FLASH_AREA) & (self.last != 1) & (part[1] >= part[-1]), 1,
                       np.where((part[-1] >= FLASH_AREA) & (self.last != -1), -1, 0)).astype(np.int8)
        hit = new != 0
        self.last, self.since = np.where(hit, new, self.last), np.where(hit, i, self.since)
        self.turns = np.where(hit, np.concatenate([np.full((1, *new.shape), float(i)), self.turns[:-1]]), self.turns)
        bad = hit & (i - self.turns[-1] < self.fps)
        if bad.any():
            self.found.append((int(self.turns[-1][bad].min()), i))


_LIGHT = np.where(np.arange(256) <= 0.04045 * 255, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4).astype(np.float32)


def shrink(img: np.ndarray) -> np.ndarray:
    """A frame, small, in color. It is made small in linear light, as an eye far away would: averaged
    as stored, fine bright stripes would come out too dark."""
    v = _fit(cv2.LUT(img, _LIGHT), FINE)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0.0031308) ** (1 / 2.4) - 0.055)


def small(path: str):
    """A video's frames, small enough to look at one after another."""
    cap = cv2.VideoCapture(path)
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                return
            yield shrink(img)
    finally:
        cap.release()


def run(film: dict, master: str, sound: dict | None, left_out: list[str] = ()) -> dict:
    """left_out: the shots whose own sound is not in the film, because it has no sound file."""
    fps, tl = film["fps"], films.timeline(film)
    seen = perception.watch(master, cut_frames={s["start_frame"] for s in tl[1:]})
    faults = [{"check": "pop", "severity": 2, "t": p["t"], "message": "the picture jumps inside a shot"} for p in seen["pops"]]
    faults += [{"check": "flash", "severity": 3, "t": f["t"], "message": f"more than {FLASHES} flashes in a second, until {f['to']:g} s: "
                "it can cause a seizure; slow the light down or show less of it"} for f in flashes(small(master), fps)]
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
        sh = next((s for s in reversed(tl) if f["t"] * fps + 1e-6 >= s["start_frame"]), tl[0])
        f["shot"] = sh["id"]
        if f["check"] == "pop":
            s0, s1 = sh["start_t"], sh["start_t"] + sh["frames"] / fps
            from_start, to_end = f["t"] - s0, s1 - f["t"]
            if to_end <= 0.75:
                trim_s = round(to_end + 1.0 / fps, 3)
                f["suggestion"] = f"tail jump near end of {sh['id']}: trim duration by -{trim_s:g} s (or re-take)"
            elif from_start <= 0.75:
                adv_s = round(from_start + 1.0 / fps, 3)
                f["suggestion"] = f"head jump near start of {sh['id']}: advance 'in' by +{adv_s:g} s"
            else:
                f["suggestion"] = f"mid-shot jump inside {sh['id']} at +{from_start:.2f} s: split around jump or re-take"
    wrong, meant, idle = sort_out(faults, film.get("intended") or [])
    return {"faults": sorted(wrong, key=lambda f: (-f["severity"], f["t"])), "intended": meant, "marks_with_nothing_there": idle,
            "not_checked": ["whether anyone would keep watching (python -m director watch)", "how the voice and music feel",
                            "faces, hands and objects that change inside generated footage", "motion of code scenes (V40's checks)"]}


def markdown(rep: dict, title: str) -> str:
    n = len(rep["faults"])
    out = [f"# Checks: {title}", "", *([f"Film SHA-256: {rep['film_sha256']}", ""] if rep.get("film_sha256") else []), f"{n} fault{'' if n == 1 else 's'}, {len(rep['intended'])} intended.", ""]
    out += [f"- **{f['t']:.2f} s, {f['shot']}, {f['check']}:** {f['message']}" + (f" ({f['suggestion']})" if f.get("suggestion") else "") for f in rep["faults"]]
    if rep["intended"]:
        out += ["", "## Intended", ""] + [f"- {f['t']:.2f} s, {f['shot']}, {f['check']}: {f['why']}" for f in rep["intended"]]
    if rep["marks_with_nothing_there"]:
        out += ["", "## Marks that cover nothing: take them out", ""] + [f"- {m['check']} {m['from']:g}–{m['to']:g} s" for m in rep["marks_with_nothing_there"]]
    out += ["", "## Not checked here", ""] + [f"- {x}" for x in rep["not_checked"]]
    return "\n".join(out) + "\n"
