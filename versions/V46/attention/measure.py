"""What can be measured on a finished film, with what it is given: the film alone, its sheet (what is where
and when), its stems (voice.wav, music.wav, ambience.wav, effects.wav). What a rule lacks is said."""
from __future__ import annotations
import json
import os
import re
import subprocess
import cv2
import numpy as np
from . import V45, levels, plan  # noqa: F401
from .rules import Report, box, filled, late, load, number
from director import checks

STEMS = ("voice", "music", "ambience", "effects")


# ---- the picture, read once

def grid(img: np.ndarray) -> np.ndarray:
    """A frame as 18 x 32 grey cells (32 x 18 if it is wide): rain and grain average out, a thing that moves does not."""
    size = (18, 32) if img.shape[0] >= img.shape[1] else (32, 18)
    return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), size, interpolation=cv2.INTER_AREA).astype(np.float32)


def contrast(crop: np.ndarray, color: str) -> float | None:
    """The letters' WCAG contrast with the pixels just round them; None if no letters of that colour are there."""
    want = np.array([int(color.lstrip("#")[i:i + 2], 16) for i in (4, 2, 0)])
    letters = (np.abs(crop.astype(int) - want).max(2) <= 40).astype(np.uint8)
    if letters.mean() < 0.005:
        return None
    w = max(1, round(crop.shape[1] / 300))
    ring = cv2.dilate(letters, np.ones((6 * w + 1,) * 2, np.uint8)) - cv2.dilate(letters, np.ones((2 * w + 1,) * 2, np.uint8))
    if not ring.any():
        return 1.0
    v = crop.astype(float) / 255
    light = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) @ np.array([0.0722, 0.7152, 0.2126])
    a, b = light[letters > 0].mean(), light[ring > 0].mean()
    return float((max(a, b) + 0.05) / (min(a, b) + 0.05))


def look(path: str, texts: list[dict]) -> dict:
    """One pass over the frames: coarse grids, V45's flash check, and each text's lowest contrast, four times a second."""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    grids, worst = [], {}
    due = [(i, e) for i, e in enumerate(texts) if box(e.get("box")) and filled(e.get("color"))]

    def frames():
        while True:
            ok, img = cap.read()
            if not ok:
                return
            k, (h, w) = len(grids), img.shape[:2]
            grids.append(grid(img))
            for i, e in due:
                first = int(np.ceil(e["from"] * fps)) + 1                       # its first frame may be half faded in
                if first <= k < e["to"] * fps - 1 and (k - first) % max(1, round(fps / 4)) == 0:
                    x, y, bw, bh = box(e["box"])
                    crop = img[max(0, int(y * h)):int((y + bh) * h), max(0, int(x * w)):int((x + bw) * w)]
                    c = contrast(crop, e["color"]) if crop.size else None
                    if c is not None:
                        worst[i] = min(worst.get(i, c), c)
            yield checks.shrink(img)
    try:
        flashes = checks.flashes(frames(), fps)
    finally:
        cap.release()
    if not grids:
        raise ValueError(f"{path}: no picture could be read")
    return {"fps": fps, "grids": np.array(grids), "flashes": flashes, "contrast": worst}


def find_cuts(g: np.ndarray, fps: float) -> list[float]:
    """Shot changes, from the coarse grids: a jump far above its neighbours after which the picture has another
    layout and does not come back (a flash of light does). A cut between two alike pictures can be missed."""
    flat = g.reshape(len(g), -1)
    jump = np.abs(np.diff(flat, axis=0)).mean(1)
    z = flat - flat.mean(1, keepdims=True)
    z /= z.std(1, keepdims=True) + 4                     # +4: noise in a black picture is not a layout
    size = (z ** 2).mean(1)
    alike = lambda a, b: float((z[a] * z[b]).mean() / max(1e-6, min(size[a], size[b])))
    out: list[int] = []
    for i, d in enumerate(jump):
        near = np.concatenate([jump[max(0, i - 6):i], jump[i + 1:i + 7]])
        ratio = d / (np.median(near) + 0.5) if len(near) else 0
        if d > 6 and ((ratio > 5 and alike(i, i + 1) < 0.6) or ratio > 25) and (not out or i + 1 - out[-1] > fps / 4):
            if all(alike(max(0, i - j), min(len(g) - 1, i + k)) < 0.85 for j in (0, 3, 6) for k in (4, 8)):
                out.append(i + 1)
    return [round(k / fps, 3) for k in out]


def first_frame(v: dict, sheet: dict, rep: Report) -> None:
    L, g = rep.limits("R02"), v["grids"][0]
    rep.test(round(float(g.std()), 1) >= L["spread_min"], "R02", f"the first frame's light spreads by {g.std():.1f} of 255", 0.0)
    b = next((box(s.get("look_at")) or box(s.get("face")) for s in sheet.get("shots", []) if s["from"] < 0.02), None)
    if not b:
        return rep.skip("R02", "the size of its subject: the sheet gives no look_at box for the first shot")
    h, w = g.shape
    y0, y1, x0, x1 = (int(np.clip(c, 0, n)) for c, n in ((b[1] * h, h), ((b[1] + b[3]) * h + 1, h), (b[0] * w, w), ((b[0] + b[2]) * w + 1, w)))
    light = f"; its light is {g[y0:y1, x0:x1].mean():.0f} of 255, the frame's {g.mean():.0f}" if y1 > y0 and x1 > x0 else ""
    rep.test(round(b[3], 3) >= L["box_min"], "R02", f"the subject is {b[3]:.0%} of the frame's height{light}", 0.0)


def stillness(v: dict, cuts: list[float], rep: Report) -> None:
    L, g, fps = rep.limits("R05"), v["grids"], v["fps"]
    half = max(1, round(fps / 2))
    share = []
    for a in range(0, len(g) - half, half):
        cut = any(a < c * fps - 1e-3 <= a + half for c in cuts)
        share.append(None if cut else float((np.abs(g[a + half] - g[a]) > L["levels"]).mean()))
    runs, start = [], None
    for i, s in enumerate(share + [None]):
        if s is not None and s < L["share_min"]:
            start = i if start is None else start
        elif start is not None:
            if i - start >= L["half_seconds"]:
                runs.append((start, i))
            start = None
    for a, b in runs:
        t = a * half / fps
        rep.test(False, "R05", f"{min(share[a:b]):.0%} to {max(share[a:b]):.0%} of the picture changes in each half second", t, b * half / fps,
                 "fault" if t < L["strict_s"] else "warning")
    seen = [s for s in share if s is not None]
    if not seen:
        rep.skip("R05", "no half second without a cut")
    elif not runs:
        rep.test(True, "R05", f"the stillest half second changes {min(seen):.0%} of the picture")


def where_it_moves(v: dict, sheet: dict, rep: Report) -> None:
    g, fps, done = v["grids"], v["fps"], 0
    h, w = g.shape[1:]
    for s in sheet.get("shots", []):
        b = box(s.get("look_at"))
        part = g[int(round(s["from"] * fps)):int(round(s["to"] * fps))]
        if not b or len(part) < 3:
            continue
        d = np.abs(np.diff(part, axis=0))
        d[d < 1] = 0                                      # under one level is grain
        total = d.sum((1, 2))
        if not (total > 0).any():
            continue
        done += 1
        d, total = d[total > 0], total[total > 0]
        x, y = (d.sum(1) @ (np.arange(w) + 0.5)) / total / w, (d.sum(2) @ (np.arange(h) + 0.5)) / total / h
        share = float(((x >= b[0]) & (x <= b[0] + b[2]) & (y >= b[1]) & (y <= b[1] + b[3])).mean())
        rep.test(share >= rep.limits("R06")["inside_min"], "R06", f"{s.get('id', 'shot')}: the centre of movement is in the place to look for {share:.0%} of the shot", s["from"], s["to"])
    if done < max(1, len(sheet.get("shots", []))):
        rep.skip("R06", f"{len(sheet.get('shots', [])) - done} shots have no look_at box, or nothing moves in them" if sheet.get("shots") else "needs shots with a look_at box in the sheet")


def faces(sheet: dict, rep: Report) -> None:
    """face: a box on a line (the speaker's) or a shot; null says that no face is meant to be seen."""
    todo = [(f"line {l.get('id', i)}", l) for i, l in enumerate(sheet.get("lines", []), 1)]
    todo += [(f"shot {s.get('id', i)}", s) for i, s in enumerate(sheet.get("shots", []), 1) if "face" in s or s.get("job") == "emotion"]
    unknown = [n for n, x in todo if "face" not in x]
    for name, x in todo:
        if x.get("face") is not None:
            rep.test(round(box(x["face"])[3], 3) >= rep.limits("R07")["face_min"], "R07", f"{name}: the face is {box(x['face'])[3]:.0%} of the frame's height", x["from"], x["to"])
    if unknown or not todo:
        rep.skip("R07", f"no face box for {', '.join(unknown)}" if todo else "needs lines or shots with a face box in the sheet")


def black_end(v: dict, rep: Report) -> None:
    L = rep.limits("R14")
    lit = np.flatnonzero(np.percentile(v["grids"], 75, axis=(1, 2)) > L["black_level"])       # a title on black is still black
    s = (len(v["grids"]) - 1 - (lit[-1] if len(lit) else -1)) / v["fps"]
    rep.test(s <= L["black_max_s"], "R14", f"the film ends with {s:.1f} s without picture", len(v["grids"]) / v["fps"] - s, len(v["grids"]) / v["fps"])


# ---- words

def _union(spans: list[tuple[float, float]]) -> float:
    total, end = 0.0, -1.0
    for a, b in sorted(spans):
        total, end = total + max(0.0, b - max(a, end)), max(end, b)
    return total


def _words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)?", (text or "").lower().replace("’", "'"))


def _kind(e: dict) -> str:
    return e.get("kind") or ("caption" if e.get("line") is not None else "title")


def _of(e: dict, l: dict) -> bool:
    """Whether a text on screen gives this line's words: it names the line, or it is a caption with no other words than the line's."""
    if e.get("line") is not None:
        return e["line"] == l.get("id")
    return _kind(e) == "caption" and (not l.get("text") or set(_words(e.get("text"))) <= set(_words(l["text"])))


def muted(v: dict, sheet: dict, rep: Report) -> None:
    lines, texts = sheet.get("lines"), sheet.get("texts", [])
    if lines is None:
        rep.skip("R04", "needs the spoken lines in the sheet")
    for i, l in enumerate(lines or [], 1):
        spans = [(max(e["from"], l["from"]), min(e["to"], l["to"])) for e in texts
                 if _of(e, l) and min(e["to"], l["to"]) > max(e["from"], l["from"])]
        share = _union(spans) / (l["to"] - l["from"])
        rep.test(round(share, 2) >= rep.limits("R04")["cover_min"], "R04", f"line {l.get('id', i)} has text for {share:.0%} of its time", l["from"], l["to"])
    if lines:
        good = sum(f["rule"] == "R04" and f["status"] == "pass" for f in rep.found)
        rep.facts.append(f"{good} of {len(lines)} lines are captioned")
    plan.twins(sheet, rep, v["fps"])
    g, fps = v["grids"], v["fps"]
    for x in sheet.get("sounds", []):
        if number(x.get("picture_at")):
            k = int(round(x["picture_at"] * fps))
            a, b = max(0, k - 2), min(len(g) - 1, k + 3)
            if not (np.abs(g[b] - g[a]) > rep.limits("R05")["levels"]).any():
                rep.test(False, "R04", f"the sheet says {x.get('id', 'a sound')} is seen here, and nothing in the picture changes", x["picture_at"])


def reading(v: dict, sheet: dict, size: tuple, rep: Report) -> None:
    L, texts = rep.limits("R08"), sheet.get("texts")
    if not texts:
        return rep.skip("R08", "the sheet lists no text; words burnt into the picture are not read")
    safe, vertical, lacks = L["safe_1080x1920"], size[0] * 16 == size[1] * 9, set()
    for i, e in enumerate(texts):
        n, words, name = e["to"] - e["from"], len(_words(e.get("text"))), f"\"{e.get('text', '')}\""
        cps, before = round(len(e.get("text", "")) / n, 1), len(rep.of("fault") + rep.of("warning"))
        no = lambda bad, text, level=None: bad and rep.test(False, "R08", f"{name} {text}", e["from"], e["to"], level)
        no(cps > L["cps_warn"], f"runs at {cps:g} characters a second", None if cps > L["cps_fault"] else "warning")
        no(round(n, 2) < L["seconds_min"], f"is up for {n:.2f} s")
        no(words > L["words_max"], f"has {words} words")
        if number(e.get("lines")):
            no(e["lines"] > L["lines_max"], f"has {e['lines']} lines")
        else:
            lacks.add("the number of lines")
        b = box(e.get("box"))
        if not b or not vertical:
            lacks.add("the safe area" + ("" if vertical else " (known for 9:16 only)"))
        else:
            x0, y0, x1, y1 = b[0] * 1080, b[1] * 1920, (b[0] + b[2]) * 1080, (b[1] + b[3]) * 1920
            no(x0 < safe[0] - 1 or y0 < safe[1] - 1 or x1 > safe[2] + 1 or y1 > safe[3] + 1, f"leaves the safe area: x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f}")
        if i in v["contrast"]:
            no(round(v["contrast"][i], 1) < L["contrast_large" if e.get("large") else "contrast_min"], f"has contrast {v['contrast'][i]:.1f}:1 at its worst")
        else:
            lacks.add("contrast (needs box and color, and the letters found in the picture)")
        if len(rep.of("fault") + rep.of("warning")) == before:
            rep.test(True, "R08", f"{name}: {cps:g} characters a second, {n:.2f} s" + (f", contrast {v['contrast'][i]:.1f}:1" if i in v["contrast"] else ""), e["from"], e["to"])
    for x in sorted(lacks):
        rep.skip("R08", f"some texts: {x}")


def titles(sheet: dict, total: float, rep: Report) -> None:
    if "texts" not in sheet:
        return rep.skip("R24", "needs the texts in the sheet")
    L, ts, lines = rep.limits("R24"), [e for e in sheet["texts"] if _kind(e) == "title"], sheet.get("lines") or []
    share = _union([(e["from"], e["to"]) for e in ts]) / total
    rep.test(round(share, 2) <= L["coverage_max"], "R24", f"{len(ts)} titles are on screen for {share:.0%} of the film")
    if not lines:
        return rep.skip("R24", "whether titles repeat the voice: the sheet lists no lines")
    same = [l for l in lines if any(e["from"] < l["to"] and l["from"] < e["to"] and _words(e.get("text")) == _words(l.get("text")) for e in ts)]
    rep.test(len(same) / len(lines) <= L["repeat_max"], "R24", f"a title repeats {len(same)} of {len(lines)} lines word for word")


def settle(sheet: dict, rep: Report) -> None:
    """Rule 13's second half: a text that appears straight after a cut, away from the middle."""
    late, bad = rep.limits("R13")["settle_s"], False
    for s in sheet.get("shots", [])[1:]:
        for e in sheet.get("texts", []):
            b = box(e.get("box"))
            if b and s["from"] - 1e-3 <= e["from"] < s["from"] + late and not all(1 / 3 <= c <= 2 / 3 for c in (b[0] + b[2] / 2, b[1] + b[3] / 2)):
                bad = True
                rep.test(False, "R13", f"\"{e.get('text')}\" appears {e['from'] - s['from']:.2f} s after a cut, outside the central third", e["from"])
    if not bad and len(sheet.get("shots", [])) > 1 and any(box(e.get("box")) for e in sheet.get("texts", [])):
        rep.test(True, "R13", f"no text appears away from the middle within {late} s of a cut")


# ---- sound

def hits(x: np.ndarray, sheet: dict, rep: Report) -> None:
    L, todo = rep.limits("R16"), [s for s in sheet.get("sounds", []) if s.get("hit")]
    unseen, unheard = [], []
    for s in todo:
        name, seen, start = s.get("id", f"a hit at {s['at']:.2f} s"), s.get("picture_at"), levels.onset(x, s["at"])
        if not number(seen):
            unseen.append(name)
        elif start is None:
            unheard.append(name)
        else:
            off = round((start - seen) * 1000)
            rep.test(-L["early_ms"] <= off <= L["late_ms"], "R16", f"{name} sounds {abs(off)} ms {'before' if off < 0 else 'after'} its picture", s["at"])
    for names, why in ((unseen, "the sheet does not say when these are seen (picture_at)"), (unheard, "no clear start is heard for these")):
        if names:
            rep.skip("R16", f"{why}: {', '.join(names)}")
    if not todo:
        rep.skip("R16", "no sound in the sheet is marked as a hit")


def phone(path: str, mix: np.ndarray, effects: np.ndarray | None, sheet: dict, rep: Report) -> None:
    L = rep.limits("R11")
    lost = round(levels.mono_loss(path), 1)
    rep.test(lost <= L["mono_lu"], "R11", f"folded to mono, the mix loses {lost:g} LU")
    todo = [s for s in sheet.get("sounds", []) if s.get("job") == "information"]
    if not todo:
        rep.skip("R11", "no sound in the sheet is marked as carrying the plot (job: information)")
    x = mix if effects is None else effects
    for s in todo:
        part, name = x[int(s["at"] * levels.SR):int((s["at"] + L["window_s"]) * levels.SR)], s.get("id", f"a sound at {s['at']:.2f} s")
        if levels.db(part) < -60:
            rep.skip("R11", f"{name}: nothing is heard there")
            continue
        loss = round(levels.db(part) - levels.db(levels.through_phone(part, L["highpass_hz"])), 1)
        if effects is None and loss <= L["loss_db"]:
            rep.skip("R11", f"{name}: other sounds cover it in the mix; give the effects stem")
        else:
            rep.test(loss <= L["loss_db"], "R11", f"{name} loses {loss:g} dB above {L['highpass_hz']} Hz", s["at"])


def speech(stems: dict, sheet: dict, rep: Report) -> None:
    """Rules 12 and 17 on stems. Speech is where the sheet's lines are, or where the voice stem sounds."""
    L, K = rep.limits("R12"), rep.limits("R17")
    voice, music = stems.get("voice"), stems.get("music")
    lines = [(l.get("id", f"line {i}"), l["from"], l["to"]) for i, l in enumerate(sheet.get("lines", []), 1)]
    if voice is None:
        rep.skip("R12", "needs the stems (voice.wav, music.wav, ambience.wav)")
    else:
        lines = lines or [("speech", a, b) for a, b in levels.spoken(voice)]
        if not lines:
            rep.skip("R12", "nobody speaks on the voice stem")
        for bed, least in (("music", L["over_music_lu"]), ("ambience", L["over_ambience_lu"])):
            if stems.get(bed) is None:
                rep.skip("R12", f"no {bed} stem")
                continue
            for name, a, b in lines:
                gap = round(levels.lufs(stems["k_voice"], a, b) - levels.lufs(stems[f"k_{bed}"], a, b), 1)
                rep.test(gap >= least, "R12", f"{name} is {f'{gap:g} LU' if gap < 60 else 'far'} over the {bed} (needs {least})", a, b)
    keys = [l for l in sheet.get("lines", []) if l.get("key")]
    if not keys or music is None:
        return rep.skip("R17", "no line in the sheet is marked key" if not keys else "needs the music stem")
    for l in keys:
        a = l["from"] - K["lead_s"]
        before = levels.lufs(stems["k_music"], max(0.0, a - 3), a) if a > 0.1 else levels.QUIET
        down = round(before - levels.lufs(stems["k_music"], max(0.0, a), l["to"]), 1)
        rep.test(before < -50 or down >= K["down_db"], "R17", f"key line {l.get('id', '')}: " + ("there is no music before it" if before < -50 else f"the music goes down by {down:g} dB"), l["from"], l["to"])


def quiet_first(k: np.ndarray, sheet: dict, rep: Report) -> None:
    m, hop = levels.track(k), 0.05
    near = sheet.get("loud_at")
    a = 0 if near is None else min(len(m) - 1, max(0, int((near - 0.1) / hop)))
    p = a + int(m[a:None if near is None else a + 12].argmax())
    t = p * hop
    if t < 1.1 or m[p] < -60:
        return rep.skip("R18", "the loudest moment has no full second before it" if m[p] >= -60 else "the film is silent")
    rise = round(float(m[p]) - levels.lufs(k, t - 1.1, t - 0.1), 1)
    rep.test(rise >= rep.limits("R18")["rise_lu"], "R18", f"the {'loudest moment' if near is None else 'marked hit'} is {rise:g} LU above the second before it", t)


def silences(x: np.ndarray, v: dict, sheet: dict, rep: Report) -> None:
    K, L = rep.limits("R17"), rep.limits("R15")
    long = levels.holes(x, K["silence_dbfs"], K["silence_max_s"] + 0.011)
    for a, b in long:
        rep.test(False, "R17", f"{b - a:.1f} s of total silence", a, b)
    if not long:
        rep.test(True, "R17", f"no total silence over {K['silence_max_s']} s")
    joined = [s for s in sheet.get("shots", [])[1:] if s.get("cut") == "continue"]
    gaps, g, fps = levels.holes(x, L["silence_dbfs"], L["hole_ms"] / 1000 + 0.011), v["grids"], v["fps"]
    for s in joined:
        t, name = s["from"], s.get("id", "a shot")
        k = int(round(t * fps))
        after = g[k:k + 1 + int(round(L["moves_within_s"] * fps))]
        moves = len(after) > 1 and bool((np.abs(after[1:] - after[0]) > rep.limits("R05")["levels"]).any())
        hole = [h for h in gaps if h[0] < t + 0.5 and h[1] > t - 0.5]
        rep.test(not hole, "R15", f"into {name}: " + (f"the sound stops for {hole[0][1] - hole[0][0]:.2f} s" if hole else "the sound runs across the cut"), t)
        rep.test(moves, "R15", f"into {name}: {'the picture moves' if moves else 'nothing moves'} within {L['moves_within_s']} s of the cut", t)
    if not joined:
        rep.skip("R15", "no cut in the sheet is tagged `continue`")
    if any(s.get("cut") == "new" for s in sheet.get("shots", [])[1:]):
        rep.skip("R15", "`new` cuts: there is no measure yet of whether the ambience changes at them")


# ---- the file

def probe(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,profile,width,height,bit_rate,sample_rate,color_space,color_transfer,color_primaries:format=duration,size,bit_rate",
                        "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def keyframe_gap(path: str, total: float) -> float:
    """The longest stretch without a keyframe, to the end of the film."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    t = sorted(float(a) for a, b in (x.split(",")[:2] for x in r.stdout.split()) if "K" in b and a != "N/A")
    return max((b - a for a, b in zip(t, [*t[1:], total])), default=total)


def delivery(path: str, info: dict, video: dict, total: float, sheet: dict, rep: Report) -> None:
    L = rep.limits("R20")
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    want = tuple(sheet.get("size") or (L["width"], L["height"]))
    t = lambda good, text: rep.test(good, "R20", text)
    t((video["width"], video["height"]) == want, f"{video['width']}x{video['height']}")
    t(video["codec_name"] == "h264" and video.get("profile") == "High", f"{video['codec_name']}, profile {video.get('profile')}")
    tags = {video.get(k, "not set") for k in ("color_space", "color_transfer", "color_primaries")}
    t(tags == {"bt709"}, f"colour tags: {', '.join(sorted(tags))}")
    rate = video.get("bit_rate") or info["format"].get("bit_rate")
    mbps = round(int(rate) / 1e6, 1) if rate else 0
    t(mbps >= L["mbps_min"], f"{mbps:g} Mbps of picture")
    gap = round(keyframe_gap(path, total), 2)
    t(gap <= L["keyframe_s"] + 0.05, f"up to {gap:g} s between keyframes")
    if audio is None:
        t(False, "the film has no sound")
        return
    t(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == L["sample_rate"], f"{audio['codec_name']} at {audio['sample_rate']} Hz")
    loud = levels.loudness(path)
    i, p = loud["integrated_lufs"], loud["true_peak_dbtp"]
    t(i is not None and abs(i - L["lufs"]) <= L["lufs_off"], f"{i} LUFS")
    t(p is not None and p <= L["peak_dbtp"] + 0.05, f"true peak {p} dBTP")


def posting(sheet: dict, rep: Report) -> None:
    """posting: {"ai_label": {platform: true or false}, "recordings": [{"url", "author", "licence", "date"}]}"""
    p = sheet.get("posting")
    if not isinstance(p, dict):
        return rep.skip("R22", "the sheet has no posting record")
    label = p.get("ai_label")
    good = isinstance(label, dict) and bool(label) and all(isinstance(x, bool) for x in label.values())
    rep.test(good, "R22", f"AI label set for {', '.join(label)}" if good else "the AI label is not set for every platform")
    recs = p.get("recordings")
    if not isinstance(recs, list):
        rep.test(False, "R22", "no list of recordings: write [] if there are none")
        return
    bad = [str(r.get("url") or "a recording") for r in recs if not all(filled(r.get(k)) for k in ("url", "author", "licence", "date")) or
           re.search(r"\bnc\b|non-?commercial|unknown|bbc", r["licence"].lower())]
    rep.test(not bad, "R22", f"no usable licence on file for {', '.join(bad)}" if bad else f"{len(recs)} recordings, all with a licence on file")


def film(path: str, sheet: str | dict | None = None, stems: str | None = None, rules: dict | None = None) -> Report:
    """Check a finished film. sheet: its cue sheet; stems: a folder with voice, music, ambience and effects .wav."""
    sheet, rep, info = load(sheet or {}), Report(rules), probe(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError(f"{path}: there is no picture")
    v = look(path, sheet.get("texts", []))
    total = len(v["grids"]) / v["fps"]
    if sheet.get("shots") and abs(plan.end(sheet) - total) > 0.25:
        raise ValueError(f"the sheet's shots end at {plan.end(sheet):.2f} s and the film at {total:.2f} s: it is not this film's sheet")
    after = late(sheet, total, 1 / v["fps"])                # the sheet may run a little longer than the film; its moments may not
    if after:
        raise ValueError("sheet: " + "; ".join(after))
    for kind in ("texts", "lines"):                         # nobody reads or hears anything after the end
        if kind in sheet:
            sheet[kind] = [{**e, "to": min(e["to"], max(total, e["from"] + 1 / v["fps"]))} for e in sheet[kind]]
    found = find_cuts(v["grids"], v["fps"])
    cuts = [s["from"] for s in sheet["shots"][1:]] if sheet.get("shots") else found
    rep.facts.append(f"{total:.1f} s, {len(cuts)} cuts {'in the sheet' if sheet.get('shots') else 'found in the picture'}" + (f": {', '.join(f'{c:.1f}' for c in cuts)} s" if cuts else "") +
                     ". No rule limits how fast to cut: no study found supports one")

    first_frame(v, sheet, rep)
    stillness(v, cuts, rep)
    where_it_moves(v, sheet, rep)
    faces(sheet, rep)
    black_end(v, rep)
    muted(v, sheet, rep)
    reading(v, sheet, (video["width"], video["height"]), rep)
    titles(sheet, total, rep)
    settle(sheet, rep)
    for f in v["flashes"]:
        rep.test(False, "R21", f"more than {checks.FLASHES} flashes in a second", f["t"], f["to"])
    if not v["flashes"]:
        rep.test(True, "R21", f"never more than {checks.FLASHES} flashes in a second (V45's check, not a certified test)")
    delivery(path, info, video, total, sheet, rep)
    posting(sheet, rep)

    mix, stem = levels.read(path), {}
    for name in STEMS if stems else ():
        p = os.path.join(stems, name + ".wav")
        if os.path.exists(p):
            stem[name] = levels.read(p)
            stem["k_" + name] = levels.weighted(stem[name])
            if abs(len(stem[name]) / levels.SR - total) > 0.5:
                raise ValueError(f"{p} is {len(stem[name]) / levels.SR:.2f} s long and the film {total:.2f} s: it is not this film's stem")
    if stems and not stem:
        raise ValueError(f"{stems}: none of {', '.join(n + '.wav' for n in STEMS)} is there")
    if mix is None:
        for r in ("R11", "R12", "R15", "R16", "R17", "R18"):
            rep.skip(r, "the film has no sound")
    else:
        hits(stem.get("effects", mix), sheet, rep)
        phone(path, mix, stem.get("effects"), sheet, rep)
        speech(stem, sheet, rep)
        quiet_first(levels.weighted(mix), sheet, rep)
        silences(mix, v, sheet, rep)

    story(sheet, rep)
    return rep.finish(sheet)


def story(sheet: dict, rep: Report) -> None:
    """The plan's checks, where the sheet carries the plan's fields; the finished film cannot show them."""
    shots = sheet.get("shots") or []
    has = lambda k: any(k in s for s in shots)
    for rule, ready, check, lacks in (
            ("R01", shots and isinstance(sheet.get("premise"), dict), plan.premise, "a stranger must see its first 3 s, muted and untitled, and say who is there and what is wrong"),
            ("R03", shots and sheet.get("questions"), plan.questions, "the sheet lists no questions"),
            ("R09", has("new"), plan.something_new, "the shots do not say what is new in them"),
            ("R13", has("cut"), plan.eye, "the sheet tags no cuts"),
            ("R14", shots, plan.shape, "where the peak and the payoff are: the sheet does not say"),
            ("R19", has("job"), plan.jobs, "the shots do not name their jobs")):
        if ready:
            check(sheet, rep)
        else:
            rep.skip(rule, lacks)
    rep.skip("R10", "a viewer who does not know the story must guess the ending")
    rep.skip("R23", "needs the posted film's views and retention curve")
