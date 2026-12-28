"""When everything happens. The voices are recorded first; the shots are then made as long as their words need."""
from __future__ import annotations
import math
import re
from . import board, words

LEAD, GAP, OTHER, TAIL = .30, .28, .42, .38         # quiet before a shot's first words, between lines, between speakers, after
LEAST = 1.8


def same(a: str, b: str) -> bool:
    """Whether two lines say the same: the same words, however they are written, and the same numbers with their signs."""
    def read(text):
        out = []
        for w in re.sub("[−–—]", "-", text.lower().replace("’", "'")).split():
            out += [w.lstrip("([“\"'").rstrip(".,!?;:…)]”\"'*")] if re.search(r"\d|[$€£%+#&=<>½¼¾]", w) else board.tokens(w)
        return out
    return read(a) == read(b)


def make(b: dict, lines: list[dict], said: dict[str, float], fps: int) -> dict:
    """Shots with their start and length in frames, the spoken lines with their moments, and what is written when.
    said: how long each spoken line lasts, by its id."""
    by_id, start, shots, spoken = {x["id"]: x for x in lines}, 0, [], []
    for i, s in enumerate(b["shots"]):
        t, last, talk, titles = LEAD if i else .45, None, [], []
        items = [by_id[x] for x in s["lines"] if "see" not in by_id[x]]
        for k, x in enumerate(items):
            if "say" in x:
                if last is not None:
                    t += GAP if last == x["by"] else OTHER
                talk.append({"id": x["id"], "text": x["say"], "by": x["by"], "at": t, "seconds": said[x["id"]]})
                t, last = t + said[x["id"]], x["by"]
            else:
                before, after = items[k - 1] if k else {}, items[k + 1] if k + 1 < len(items) else {}
                if "say" in before and same(before["say"], x["show"]):
                    at = talk[-1]["at"]                     # said and written: one moment
                elif "say" in after and same(after["say"], x["show"]):
                    at = t + (0 if last is None else GAP if last == after["by"] else OTHER)
                else:
                    at = t + (.15 if last is not None or titles else 0) + (1.3 if "black" in s.get("effects", []) and not titles else 0)      # first the light goes out, in silence
                    t = at + .75
                titles.append({"id": x["id"], "text": x["show"], "at": at})
        end = max([t + TAIL, LEAST] + [x["at"] + max(1.6, len(board.tokens(x["text"])) / 3) + .3 for x in titles])
        if i == len(b["shots"]) - 1:
            end += .7                                       # the last picture is held
        n = math.ceil((end + float(s.get("hold", 0))) * fps)
        seconds, closer = n / fps, None
        if seconds > board.LONG_S:
            turn = [x["at"] - .06 for x in talk[1:] if .28 * seconds < x["at"] < .8 * seconds]
            closer = round((min(turn, key=lambda v: abs(v - seconds * .5)) if turn else seconds * .5) * fps) / fps
        shots.append({"id": s["id"], "frame": start, "frames": n, "start": start / fps, "seconds": seconds, "fps": fps, "move": s["move"], "light": s["light"], "music": s["music"],
                      "size": s["size"], "painted_size": board.painting(b, s)["size"], "picture": board.painting(b, s)["id"], "closer_at": closer, "talk": talk, "titles": titles, "who": s["who"], **{k: s[k] for k in ("effects", "sounds") if s.get(k)}})
        spoken += [{**x, "at": round(start / fps + x["at"], 4)} for x in talk]
        start += n
    return {"fps": fps, "frames": start, "seconds": start / fps, "shots": shots, "spoken": spoken}


ROOM = words.SAFE[1] - words.SAFE[0] - .03          # for titles, between the rows an app covers


def stack(texts: list[str], w: int, h: int) -> tuple[list[float], list[float], float, float]:
    """Titles one under another: the size of each, its height, the gap between two, and the height of all. A short one is
    big, unless there are too many for that."""
    gap = .020
    for big in (words.HERO, words.CAPTION):
        sizes = [big if len(x) <= 14 else words.LINE if i else words.CAPTION for i, x in enumerate(texts)]
        high = [words.box(x, .5, w, h, z, z != words.LINE)[3] for x, z in zip(texts, sizes)]
        total = sum(high) + gap * (len(high) - 1)
        if total <= ROOM:
            break
    return sizes, high, gap, total


def crowded(b: dict, lines: list[dict], w: int, h: int) -> list[str]:
    """The shots whose written lines do not fit between the rows an app covers."""
    show, out = {x["id"]: x["show"] for x in lines if "show" in x}, []
    for s in b["shots"]:
        texts = [show[i] for i in s["lines"] if i in show]
        if texts and stack(texts, w, h)[3] > ROOM:
            out.append(f"{s['id']}: {len(texts)} written lines do not fit on one picture: give some of them another shot")
    return out


def lettering(shot: dict, w: int, h: int, faces) -> list[dict]:
    """The words on the screen of one shot, each with its place and its time. faces(t): where the faces are."""
    out, titles, end = [], shot["titles"], shot["seconds"]
    if titles:
        sizes, high, gap, total = stack([x["text"] for x in titles], w, h)
        f = faces(titles[0]["at"])

        def cost(top):
            return sum(words.overlap([.1, top, .8, total], x) for x in f) + 10 * (max(0, words.SAFE[0] - top) + max(0, top + total - words.SAFE[1]))
        tops = [words.SAFE[1] - total - .01, words.SAFE[0] + .02, .5 - total / 2]
        top = min(tops, key=lambda v: (round(cost(v), 2), tops.index(v)))
        for x, z, k in zip(titles, sizes, high):
            y0 = words.box(x["text"], .5, w, h, z, z != words.LINE)[1]
            out.append({"id": x["id"], "text": x["text"], "at": x["at"], "to": end + 1, "size": z, "bold": z != words.LINE, "y": top + .5 - y0, "kind": "title"})
            top += k + gap
    taken = [words.box(x["text"], x["y"], w, h, x["size"], x["bold"]) for x in out]
    for i, x in enumerate(shot["talk"]):
        if any(same(x["text"], t["text"]) and t["at"] <= x["at"] + .1 for t in titles):       # it stands there while the line is said
            continue
        ps, at = words.phrases(x["text"]), x["at"] - .06
        stop = min(end, shot["talk"][i + 1]["at"] - .06) if i + 1 < len(shot["talk"]) else min(end, x["at"] + x["seconds"] + .32)
        total = sum(len(p) + 4 for p in ps)
        y = max((words.place(p, words.CAPTION, w, h, faces(at) + (faces(stop) if shot["closer_at"] else []), taken=taken) for p in ps), key=words.ROWS.index)
        for k, p in enumerate(ps):
            last = k == len(ps) - 1
            to = stop if last else at + (x["seconds"] + .06) * (len(p) + 4) / total
            out.append({"id": x["id"], "text": p, "at": at, "to": to, "size": words.CAPTION, "bold": True, "y": y, "kind": "caption"})
            at = to
    return out


def music(shots: list[dict]) -> list[dict]:
    """Shots next to each other with the same mood are one piece of music."""
    out = []
    for s in shots:
        if out and out[-1]["mood"] == s["music"]:
            out[-1]["to"] = s["start"] + s["seconds"]
        else:
            out.append({"mood": s["music"], "at": s["start"], "to": s["start"] + s["seconds"]})
    return out
