"""Would anyone keep watching? Fresh viewers say, before the owner has to.

pack() makes a folder for viewers who know nothing about the film: numbered frames with their times,
the video, and the questions. The brief stays out of it. Each viewer (a person, or an agent started
with no history) answers in ballot-NAME.json. tally() puts the answers beside the brief and gives one
of three verdicts. "start over" exists because the first film that led to this version had a
reviewer call its last third static, and the reply was to polish it.
"""
from __future__ import annotations
import json, os, shutil, statistics
import cv2
import numpy as np
from . import takes
from .files import load, publish, seconds

QUESTIONS = """# Watch this film once, then answer

You have never seen it, and nobody has told you what it is for. Do not look outside this folder.
Look at frames-*.png in order (each frame's time in seconds is on it) and, if you can, play film.mp4.
Write ballot-YOURNAME.json here, with exactly these keys:

- "stopped_at": the second at which you would have scrolled away on a phone, or null if you would have watched to the end
- "felt": one or two words for what you felt, or "nothing"
- "thought": one sentence: what is the film saying, and to whom?
- "dull": a list of [from, to, "why"] for every stretch where nothing new happens (an empty list if none)
- "best": the second of the strongest moment
- "wrong": a list of [second, "what"] for anything broken, cheap or misleading (an empty list if none)
- "again": true if you would show it to a friend, else false

Be honest. A film that is correct and boring should fail here.
"""
KEYS = {"stopped_at", "felt", "thought", "dull", "best", "wrong", "again"}


def pack(video: str, out: str, every: float = 1.0, cols: int = 4, width: int = 480) -> dict:
    if os.path.isdir(out) and os.listdir(out):
        raise ValueError(f"{out} is not empty: viewers must see one film only")
    os.makedirs(out, exist_ok=True)
    p = takes.probe(video)
    shutil.copyfile(video, os.path.join(out, "film.mp4"))
    cap, cells, k, nxt = cv2.VideoCapture(video), [], 0, 0.0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        t = k / p["fps"]
        if t + 1e-6 >= nxt:
            img = cv2.resize(img, (width, round(img.shape[0] * width / img.shape[1])), interpolation=cv2.INTER_AREA)
            bar = np.zeros((26, width, 3), np.uint8)
            cv2.putText(bar, f"{t:.1f} s", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            cells.append(np.vstack([bar, img]))
            nxt += every
        k += 1
    cap.release()
    per = cols * 5
    for i in range(0, len(cells), per):
        page = cells[i:i + per] + [np.zeros_like(cells[0])] * (-len(cells[i:i + per]) % cols)
        cv2.imwrite(os.path.join(out, f"frames-{i // per + 1}.png"), np.vstack([np.hstack(page[r:r + cols]) for r in range(0, len(page), cols)]))
    publish(os.path.join(out, "QUESTIONS.md"), QUESTIONS)
    rec = {"video_sha256": takes.sha256(video), "seconds": p["seconds"]}
    publish(os.path.join(out, "pack.json"), json.dumps(rec, indent=1) + "\n")
    return rec


def _ballot(b, end: float) -> list[str]:
    if not isinstance(b, dict) or set(b) != KEYS:
        return [f"needs exactly the keys {', '.join(sorted(KEYS))}"]
    inside = lambda v: seconds(v) and v <= end + 0.5
    errs = []
    if b["stopped_at"] is not None and not inside(b["stopped_at"]):
        errs.append("stopped_at must be a second of the film, or null")
    if not inside(b["best"]):
        errs.append("best must be a second of the film")
    if not all(isinstance(b[k], str) and b[k].strip() for k in ("felt", "thought")):
        errs.append("felt and thought must be text")
    if not isinstance(b["again"], bool):
        errs.append("again must be true or false")
    if not isinstance(b["dull"], list) or not all(isinstance(d, list) and len(d) == 3 and inside(d[0]) and inside(d[1]) and d[0] <= d[1] and isinstance(d[2], str) for d in b["dull"]):
        errs.append("dull must be a list of [from, to, why]")
    if not isinstance(b["wrong"], list) or not all(isinstance(d, list) and len(d) == 2 and inside(d[0]) and isinstance(d[1], str) for d in b["wrong"]):
        errs.append("wrong must be a list of [second, what]")
    return errs


def tally(out: str, brief: dict, least: int = 3) -> dict:
    rec = load(os.path.join(out, "pack.json"))
    if takes.sha256(os.path.join(out, "film.mp4")) != rec["video_sha256"]:
        raise ValueError("film.mp4 is not the film that was packed")
    names = sorted(f for f in os.listdir(out) if f.startswith("ballot-") and f.endswith(".json"))
    ballots, end = {}, rec["seconds"]
    for f in names:
        b = load(os.path.join(out, f))
        errs = _ballot(b, end)
        if errs:
            raise ValueError(f"{f}: " + "; ".join(errs))
        ballots[f[7:-5]] = b
    if len(ballots) < least:
        raise ValueError(f"{len(ballots)} ballots; at least {least} viewers are needed")
    n = len(ballots)
    stay = [end if b["stopped_at"] is None else min(b["stopped_at"], end) for b in ballots.values()]
    # seconds that more than half the viewers called dull
    count = np.zeros(int(np.ceil(end)))
    for b in ballots.values():
        hit = np.zeros(len(count), bool)
        for a, z, _ in b["dull"]:
            hit[int(a):max(int(a) + 1, int(np.ceil(z)))] = True
        count += hit
    dull = [int(s) for s in np.flatnonzero(count * 2 > n)]
    left, again = sum(b["stopped_at"] is not None for b in ballots.values()), sum(b["again"] for b in ballots.values())
    if left * 2 > n or len(dull) > 0.25 * end:
        verdict, why = "start over", f"{left} of {n} would have left, half of them by {statistics.median(stay):g} s; {len(dull)} of {end:g} s are dull to most. Change the idea, not the polish"
    elif dull or again * 2 <= n or left:
        verdict, why = "fix", f"{left} of {n} would have left, {again} would show it to a friend, {len(dull)} s are dull to most"
    else:
        verdict, why = "show the owner", f"all {n} watched to the end and {again} would show it to a friend"
    return {"verdict": verdict, "why": why, "median_watched_s": statistics.median(stay), "seconds": end, "dull_to_most": dull,
            "wanted": {"feeling": brief["feeling"], "takeaway": brief["takeaway"]},
            "got": {k: {"felt": b["felt"], "thought": b["thought"]} for k, b in ballots.items()},
            "wrong": sorted([w[0], w[1], k] for k, b in ballots.items() for w in b["wrong"]),
            "ask": "Do the thoughts match the takeaway? That is for a reader to judge; this only counts."}
