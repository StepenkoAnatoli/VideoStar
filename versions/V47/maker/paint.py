"""Paintings: made by the picture model on this machine, or given; and a first look at each one by code."""
from __future__ import annotations
import json
import os
import subprocess
import sys
import cv2
import numpy as np
from . import VERSIONS, board, shoot

W, H = 768, 1344
FACE = {"close": (.20, .75), "medium": (.07, .30), "full": (0, .20), "wide": (0, .12)}       # a face's height as a share of the picture


class Klein:
    """FLUX.2 klein 4B on the processor (V46/painted/klein.py), in a process of its own: it needs nearly all the memory."""
    def __init__(self, model: str, int8: str, python: str = sys.executable):
        self.python = python
        self.env = {**os.environ, "KLEIN": model, "KLEIN_INT8": int8}

    def __call__(self, jobs: list[dict], tell=lambda text: None) -> None:
        path = jobs[0]["out"] + ".jobs.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(jobs, f, ensure_ascii=False)
        with open(path[:-10] + ".log", "w", encoding="utf-8") as log:
            p = subprocess.Popen([self.python, "-u", os.path.join(VERSIONS, "V46", "painted", "klein.py"), path], stdout=subprocess.PIPE, stderr=log, env=self.env, text=True)
            for row in p.stdout:
                log.write(row)
                log.flush()
                if row.startswith("painted "):
                    tell(row)
        os.unlink(path)
        if p.wait() or not all(os.path.isfile(j["out"]) for j in jobs):
            raise RuntimeError(f"the painter stopped (code {p.returncode}); its last words are in {path[:-10]}.log")


RUINED = ("there is no picture", "the picture is empty", "the picture is noise")


def bad(faults: list[str]) -> int:
    """0: nothing seen, 1: it can be shown, 2: it is no picture."""
    return 2 if any(f in RUINED for f in faults) else 1 if faults else 0


def keep(path: str, img: np.ndarray) -> None:
    """Write a picture, and make sure that it is there: a full disk does not raise an error in OpenCV."""
    part = path[:-4] + ".part" + path[-4:]
    ok = cv2.imwrite(part, img)
    back = cv2.imread(part, cv2.IMREAD_UNCHANGED) if ok else None
    if back is None or back.shape != img.shape:
        if os.path.exists(part):
            os.unlink(part)
        raise OSError(f"{os.path.basename(path)} could not be written: is the disk full?")
    os.replace(part, path)


def look(img: np.ndarray | None, shot: dict | None) -> list[str]:
    """What code can see: whether it is a picture at all, and whether the face is as near as the shot asks.
    Hands, eyes and the story in the picture need somebody's eyes."""
    if img is None:
        return ["there is no picture"]
    g = cv2.cvtColor(cv2.resize(img, (192, 336), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    if g.std() < 8:
        return ["the picture is empty"]
    rough = float(np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.5)).mean() / g.std())
    if rough > .45:
        return ["the picture is noise"]
    if shot and shot["who"] and shot["size"] in FACE and shot["angle"] in ("front", "three-quarter"):
        f, (lo, hi) = shoot.faces(img), FACE[shot["size"]]
        if f and not lo <= f[0][3] <= hi:
            return [f"the face is {f[0][3]:.0%} of the height, and a {shot['size']} shot needs {lo:.0%} to {hi:.0%}"]
    return []


PART = {"close": (.52, .80), "medium": (.70, 1)}    # how much of a figure a shot shows: of a whole one, and of one that the picture cuts off


def near(figure: np.ndarray, size: str, angle: str, face: list[float] | None) -> tuple[int, int, int, int] | None:
    """The part of a person's first picture that a shot is painted from, as left, top, right, bottom. None: all of it.
    The painter copies how near its reference is: from a whole man it paints a whole man, whatever the words say.
    figure: the cut-out, 0 to 1. face: the biggest face in it, in shares of the picture."""
    h, w = figure.shape
    if size not in PART or angle == "behind":
        return None
    ys, xs = np.nonzero(figure > .5)
    if len(ys) < .02 * h * w:
        return None
    top, end = float(np.percentile(ys, .2)), float(np.percentile(ys, 99.8))
    if face and face[3] > .02:
        high, up, mid = {"close": 2.3, "medium": 4.6}[size] * face[3] * h, (face[1] - .65 * face[3]) * h, (face[0] + face[2] / 2) * w
    else:
        share = PART[size][end > .97 * h]
        if share == 1:
            return None
        high = share * (end - top)
        up = top - .03 * high
        mid = float(xs[ys < top + .3 * (end - top)].mean())
    high = max(high, .2 * h)
    if high > .85 * h:
        return None
    wide = high * w / h
    x0, y0 = round(min(max(mid - wide / 2, 0), w - wide)), round(min(max(up, 0), h - high))
    return x0, y0, min(w, x0 + round(wide)), min(h, y0 + round(high))


def side_by_side(pictures: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray:
    """Two people in one reference, because the painter takes only one: each cut to the column they stand in."""
    out = []
    for img, figure in pictures:
        xs = np.nonzero(figure > .5)[1]
        mid = float(np.median(xs)) if len(xs) else img.shape[1] / 2
        wide = round(.66 * img.shape[1])
        x0 = round(min(max(mid - wide / 2, 0), img.shape[1] - wide))
        out.append(cv2.resize(img[:, x0:x0 + wide], (round(H * wide / img.shape[0]), H), interpolation=cv2.INTER_AREA))
    return np.hstack(out)


def jobs(b: dict, out, refs) -> list[dict]:
    """Every painting that is needed, as jobs for the painter. out: a shot's file. refs(shot): what it is painted from."""
    return [{"id": s["id"], "out": out(s["id"]), "prompt": board.prompt(b, s), "w": W, "h": H, "seed": int(s.get("seed", 1)), "steps": 4, "refs": refs(s)}
            for s in b["shots"] if s.get("same_as") is None]


def sheet(items: list[tuple[str, np.ndarray, list[str]]], out: str) -> None:
    """The pictures for his phone: numbered, two in a row, each with its words under it."""
    from PIL import Image, ImageDraw
    from . import words
    w, h, gap, foot = 500, 875, 24, 170
    n = (len(items) + 1) // 2
    page = Image.new("RGB", (2 * w + 3 * gap, n * (h + foot) + gap), (20, 19, 17))
    d = ImageDraw.Draw(page)
    for i, (title, img, text) in enumerate(items):
        x, y = gap + (i % 2) * (w + gap), gap + (i // 2) * (h + foot)
        k = max(w / img.shape[1], h / img.shape[0])
        r = cv2.resize(img, (round(img.shape[1] * k), round(img.shape[0] * k)), interpolation=cv2.INTER_AREA)
        a, c = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2
        page.paste(Image.fromarray(r[a:a + h, c:c + w, ::-1]), (x, y))
        d.text((x, y + h + 10), title, font=words.font(34), fill=(255, 176, 112))
        rows, f = [], words.font(23, False)
        for part in text:
            row = ""
            for word in part.split():
                if f.getlength(row + " " + word) > w - 60 and row:
                    rows.append(row)
                    row = word
                else:
                    row = (row + " " + word).strip()
            rows.append(row)
        for k, row in enumerate(rows[:5]):
            d.text((x + 58, y + h + 14 + 28 * k), row, font=f, fill=(238, 233, 224))
    page.save(out, quality=90)
