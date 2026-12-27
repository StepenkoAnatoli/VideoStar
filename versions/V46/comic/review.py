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
from attention import measure
from . import cues, film, mixdown
from .page import layout
from .spec import duration, timeline
from .voices import V45  # noqa: F401
from director import checks
from studio.cut import loudness


def probe(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames:format=duration,size", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def rules(spec: dict, out: str, path: str, parts: bool = True, words: bool = True) -> dict:
    """The film against the attention rules (../attention): writes out/cues.json, what is on screen and heard when,
    and out/attention.md, the report. parts: whether the mix's parts in out/sound/stems/ are the ones in this film.
    words: whether the captions the story asks for are the ones in its pictures."""
    sheet, stems, report = cues.sheet(spec, out), os.path.join(out, "sound", "stems"), os.path.join(out, "attention.md")
    if not words:
        sheet = {k: v for k, v in sheet.items() if k not in ("lines", "texts")}
    with open(os.path.join(out, "cues.json"), "w", encoding="utf-8") as f:
        json.dump(sheet, f, indent=1, ensure_ascii=False)
    rep = measure.film(path, sheet, stems if parts and os.path.isdir(stems) else None)
    with open(report, "w", encoding="utf-8") as f:
        f.write(rep.markdown(spec["title"]))
    return {"report": report, "faults": [f"{f['rule']}: {f['text']}" for f in rep.faults], "warnings": len(rep.of("warning"))}


def lost(spec: dict, out: str) -> tuple[list | None, str | None]:
    """The lines the recogniser lost in the mix of this very story, or why nobody can say."""
    path = os.path.join(out, "sound", "sound.json")
    if not os.path.exists(path):
        return None, "nobody listened to the mix"
    with open(path, encoding="utf-8") as f:
        rep = json.load(f)
    if rep.get("made_for") != mixdown.made_for(spec):
        return None, "the sound was made for another version of the story: run sound again"
    return rep["lost"], None


def joined(out: str) -> str | None:
    """None when the sound that was listened to is the one in out/film.mp4, or what to do about it."""
    with open(os.path.join(out, "sound", "sound.json"), encoding="utf-8") as f:
        heard = json.load(f).get("heard")
    if heard and film.made(os.path.join(out, "film.mp4")).get("sound") == heard:
        return None
    return "the sound that was listened to is not the one in the film: run film again"


def pictures(spec: dict, out: str) -> list[str]:
    """The shots in out/film.mp4 that were drawn for another version of the story, or that nothing is known about."""
    there, talk, words = film.made(os.path.join(out, "film.mp4")).get("drawn") or {}, film.mouths(out), film.captions(spec, out)
    return [s["id"] for s in timeline(spec) if there.get(s["id"]) != film.drawn_from(spec, s, talk, words)]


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
    missed, why = lost(spec, out)
    why = why or joined(out)
    missed = None if why else missed
    old = pictures(spec, out)
    faults += [f"shot {i} in the film was drawn for another version of the story, or nobody wrote down for which: run shot {i}, then film" for i in old]
    faults += [why] if why else [f"{p['line']}: said {p['said']!r}, heard {p['heard']!r}" for p in missed]
    rep = {"film": path, "seconds": float(info["format"]["duration"]), "megabytes": round(int(info["format"]["size"]) / 1e6, 1), "size": [video["width"], video["height"]],
           "fps": fps, "flashes": flashes, "loudness": loud, "lines_lost": missed, "faults": faults, "rules": rules(spec, out, path, not why, not old),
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
    cols = [np.vstack([np.vstack([r, np.full((8, r.shape[1], 3), 16, np.uint8)]) for r in rows[a:a + half]]) for a in range(0, len(rows), half)]
    tall = max(c.shape[0] for c in cols)
    cols = [np.vstack([c, np.full((tall - c.shape[0], c.shape[1], 3), 16, np.uint8)]) for c in cols]
    path = os.path.join(out, "sheet.jpg")
    cv2.imwrite(path, np.hstack(cols), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return path
