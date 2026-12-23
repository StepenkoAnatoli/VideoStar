"""Looking at what was made: checks on the finished film, and a sheet that sets the comic's panels
beside the frames they became.

The flash check and the loudness meter are V45's and V40's. They find flashing light and a wrong
level; they do not say whether the film is any good. Someone has to watch it for that.
"""
from __future__ import annotations
import json
import os
import subprocess
import cv2
import numpy as np
from . import cast, film, lettering, soundfx
from .page import layout
from .spec import duration, lines as film_lines, timeline
from .voices import V45  # noqa: F401
from director import checks
from studio.cut import loudness


def probe(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames:format=duration,size", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _grid(img: np.ndarray) -> np.ndarray:
    """A frame as 18 x 32 grey cells: rain and grain average out, a thing that moves does not."""
    return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (18, 32), interpolation=cv2.INTER_AREA).astype(np.float32)


def stillness(path: str, spec: dict) -> dict:
    """The attention rulebook's rule 5 on a finished film: over each half second that holds no cut, the share of
    grid cells that change by more than 6 levels; and the runs of three such half seconds under 10%."""
    cap, fps = cv2.VideoCapture(path), spec["fps"]
    cuts = [round(s["start"] * fps) for s in timeline(spec)][1:]
    grids = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        grids.append(_grid(img))
    cap.release()
    half, out = fps // 2, []
    for a in range(0, len(grids) - half, half):
        if any(a < c <= a + half for c in cuts):
            out.append((a / fps, None))
            continue
        out.append((a / fps, float((np.abs(grids[a + half] - grids[a]) > 6).mean())))
    runs = [out[i][0] for i in range(len(out) - 2) if all(v is not None and v < 0.10 for _, v in out[i:i + 3])]
    seen = [v for _, v in out if v is not None]
    return {"lowest": round(min(seen), 3), "half_seconds_under_10pc": sum(v < 0.10 for v in seen), "still_runs_start": runs, "still_runs_in_first_6s": [t for t in runs if t < 6],
            "first_frame_luma_spread": round(float(grids[0].std()), 1)}


def keyframe_gap(path: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey", "-show_entries", "frame=pts_time", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    t = [float(x.split(",")[0]) for x in r.stdout.split() if x.strip(",")]
    return round(max(b - a for a, b in zip(t, t[1:])), 2) if len(t) > 1 else float("inf")


def quiet_before_loud(path: str, at: float | None = None) -> dict:
    """Rule 18, near enough: the loudest 0.4 s of the film (or the loudest within half a second after `at`) against
    the 0.4 s a second before it, in dB of plain RMS (not K-weighted, so read it as about so many LU)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    win, hop = 19200, 4800
    level = np.array([10 * np.log10((x[i:i + win] ** 2).mean() + 1e-12) for i in range(0, len(x) - win, hop)])
    a = 0 if at is None else int(at * 10)
    p = a + int(level[a:a + 6].argmax()) if at is not None else int(level.argmax())
    return {"hit_at": round(p * hop / 48000, 2), "rise_db": round(float(level[p] - level[max(0, p - 10)]), 1)}


def rules(spec: dict, out: str, path: str) -> dict:
    """What can be measured of the owner's attention rulebook (/home/claude/x/attention/RULEBOOK.md) without a model
    or an ear: rules 2, 4, 5, 7, 8, 11, 14, 18 and 20. Thresholds there marked as guesses are guesses here too."""
    words = film.captions(spec, out)
    said = {}
    if os.path.exists(os.path.join(out, "voice", "lines.json")):
        with open(os.path.join(out, "voice", "lines.json"), encoding="utf-8") as f:
            said = json.load(f)["lines"]
    lines, total, h = film_lines(spec), duration(spec), spec["size"][1]
    cover = []
    for l in lines:
        n = said.get(l["id"], 0.075 * len(l["text"]))
        shown = sum(max(0.0, min(e["to"], l["at"] + n) - max(e["at"], l["at"])) for e in words if e["line"] == l["id"])
        cover.append(shown / n)
    safe = lettering.SAFE
    boxes = [lettering.box(lettering.caption(e["text"], e["loud"], e["color"]), e["y"]) for e in words]
    faces = lambda t: [b for b in film.keep_clear(spec, t, zones=cast.HEADS)]
    tall = lambda t: max([(b[3] - b[1]) / h for b in faces(t)] or [0.0])
    small = [l["id"] for l in lines if tall(l["at"] + 0.4) < 0.15]
    thoom = soundfx.thoom()
    db = lambda v: 10 * np.log10((v ** 2).mean() + 1e-12)
    last = max(l["at"] + said.get(l["id"], 0.075 * len(l["text"])) for l in lines)
    return {
        "R02_first_frame": {"face_height_share": round(tall(0.0), 2), "luma_spread": stillness(path, spec)["first_frame_luma_spread"]},
        "R04_muted": {"lines": len(lines), "lines_with_text": sum(c >= 0.8 for c in cover), "least_cover": round(min(cover), 2) if cover else 0.0},
        "R05_stillness": {k: v for k, v in stillness(path, spec).items() if k != "first_frame_luma_spread"},
        "R07_speaking_faces_under_15pc": small,
        "R08_text": {"captions": len(words), "most_chars_a_second": round(max((len(e["text"]) / (e["to"] - e["at"]) for e in words), default=0.0), 1),
                     "shortest_s": round(min((e["to"] - e["at"] for e in words), default=0.0), 2), "most_words": max((len(e["text"].split()) for e in words), default=0),
                     "outside_safe_area": sum(not (b[0] >= safe[0] and b[1] >= safe[1] and b[2] <= safe[2] and b[3] <= safe[3]) for b in boxes)},
        "R11_heartbeat_loss_through_300Hz_db": round(float(db(thoom) - db(soundfx.sound.band(thoom, 300, 20000))), 1),
        "R14_after_last_line_share": round((total - last) / total, 3),
        "R18_quiet_before_loud": {"loudest": quiet_before_loud(path), **({"marked": quiet_before_loud(path, spec["loud_at"])} if "loud_at" in spec else {})},
        "R20_longest_keyframe_gap_s": keyframe_gap(path)}


def check(spec: dict, out: str) -> dict:
    """Writes out/checks.json: size, rate and length against the comic file, flashes (V45's reading of WCAG's limit),
    loudness and true peak, and the lines the recogniser lost in the mix."""
    path = os.path.join(out, "film.mp4")
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = (int(v) for v in video["r_frame_rate"].split("/"))
    fps = num / den
    faults = []
    if [video["width"], video["height"]] != list(spec["size"]) or abs(fps - spec["fps"]) > 1e-6:
        faults.append(f"the film is {video['width']}x{video['height']} at {fps:g} fps; the comic file says {spec['size'][0]}x{spec['size'][1]} at {spec['fps']}")
    if abs(float(info["format"]["duration"]) - duration(spec)) > 0.1:
        faults.append(f"the film runs {float(info['format']['duration']):.2f} s; its shots add up to {duration(spec):.2f} s")
    flashes = checks.flashes(checks.small(path), fps)
    faults += [f"more than {checks.FLASHES} flashes in a second from {f['t']:g} s to {f['to']:g} s" for f in flashes]
    loud = loudness(path) if any(s["codec_type"] == "audio" for s in info["streams"]) else None
    if loud is None:
        faults.append("the film has no sound")
    else:
        if abs(loud["integrated_lufs"] - checks.LUFS) > checks.LUFS_OFF:
            faults.append(f"{loud['integrated_lufs']} LUFS; {checks.LUFS:g} is expected")
        if loud["true_peak_dbtp"] > -1.0 + 0.05:
            faults.append(f"true peak {loud['true_peak_dbtp']} dBTP; it should stay under -1")
    lost, sound = None, os.path.join(out, "sound", "sound.json")
    if os.path.exists(sound):
        with open(sound, encoding="utf-8") as f:
            lost = json.load(f)["lost"]
        faults += [f"{p['line']}: said {p['said']!r}, heard {p['heard']!r}" for p in lost]
    else:
        faults.append("nobody listened to the mix")
    rep = {"film": path, "seconds": float(info["format"]["duration"]), "megabytes": round(int(info["format"]["size"]) / 1e6, 1), "size": [video["width"], video["height"]],
           "fps": fps, "flashes": flashes, "loudness": loud, "lines_lost": lost, "faults": faults, "rules": rules(spec, out, path),
           "not_checked": ["whether anyone would keep watching", "how the voices and music feel", "lip movement against the words, by eye"]}
    with open(os.path.join(out, "checks.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1)
    return rep


def sheet(spec: dict, out: str, cell: int = 300) -> str:
    """out/sheet.jpg: for every shot, its panel as lettered on the page (if it has one), then three frames of the film."""
    page, cap = cv2.imread(os.path.join(out, "page.png")), cv2.VideoCapture(os.path.join(out, "film.mp4"))
    _, places, _ = layout(spec)
    fw = cell * spec["size"][0] // spec["size"][1]
    rows = []
    for s in timeline(spec):
        tiles = []
        for p, (x, y, w, h) in zip(spec["panels"], places):
            if p["shot"] == s["id"] and len(tiles) < 1:
                crop = page[max(0, y - 40):y + h + 40, max(0, x - 30):x + w + 30]
                k = min(cell / crop.shape[0], (fw * 1.25) / crop.shape[1])
                small = cv2.resize(crop, (int(crop.shape[1] * k), int(crop.shape[0] * k)), interpolation=cv2.INTER_AREA)
                tile = np.full((cell, int(fw * 1.25), 3), 16, np.uint8)
                oy, ox = (cell - small.shape[0]) // 2, (tile.shape[1] - small.shape[1]) // 2
                tile[oy:oy + small.shape[0], ox:ox + small.shape[1]] = small
                tiles.append(tile)
        if not tiles:                                   # a shot the page has no panel for
            tiles.append(np.full((cell, int(fw * 1.25), 3), 16, np.uint8))
        for u in (0.12, 0.5, 0.9):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(s["start"] * spec["fps"])) + int(s["frames"] * u))
            ok, img = cap.read()
            tiles.append(cv2.resize(img, (fw, cell), interpolation=cv2.INTER_AREA) if ok else np.zeros((cell, fw, 3), np.uint8))
        row = np.hstack([np.hstack([t, np.full((cell, 8, 3), 16, np.uint8)]) for t in tiles])
        cv2.putText(row, f"{s['id']}  {s['start']:.1f}s", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        rows.append(row)
    cap.release()
    half = (len(rows) + 1) // 2
    cols = [np.vstack([np.vstack([r, np.full((8, r.shape[1], 3), 16, np.uint8)]) for r in rows[a:a + half]]) for a in (0, half)]
    tall = max(c.shape[0] for c in cols)
    cols = [np.vstack([c, np.full((tall - c.shape[0], c.shape[1], 3), 16, np.uint8)]) for c in cols]
    path = os.path.join(out, "sheet.jpg")
    cv2.imwrite(path, np.hstack(cols), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return path
