"""From the comic file to pictures: one frame of a shot, a whole shot as a video file, the film."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import numpy as np
from . import art, cast, fx, lettering, scenery, stage  # noqa: F401  (cast and scenery register their painters)
from .anim import Clock, resolve
from .spec import duration, lines as film_lines, timeline


def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def file_hash(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _bgr(c: str) -> tuple:
    c = c.lstrip("#")
    return (int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16))


def mouths(work: str) -> dict:
    """Each character's mouth over the film, written by the voice step; empty before it has run."""
    path = os.path.join(work, "voice", "mouths.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _light(spec: dict, light):
    """A layer's light: a named light of the file, a light of its own, or a named one with changes ("use")."""
    if isinstance(light, str):
        return spec["lights"][light]
    if isinstance(light, dict) and "use" in light:
        base = spec["lights"][light["use"]]
        out = {**base, **{k: v for k, v in light.items() if k != "use"}}
        if "lamp" in base and "lamp" in light:
            out["lamp"] = {**base["lamp"], **light["lamp"]}
        return out
    return light


def _layers(spec: dict, shot: dict) -> list[dict]:
    return [L for name in shot.get("sets", []) for L in spec["sets"][name]] + shot.get("layers", [])


def camera(spec: dict, shot: dict, clock: Clock, size, change: dict | None = None) -> stage.Camera:
    c = resolve({**shot.get("camera", {}), **(change or {})}, clock)
    shake = c.pop("shake", 0.0)
    cam = stage.Camera(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in c.items()})
    if shake:
        g = np.random.default_rng(int(clock.film * spec["fps"]))
        dx, dy = g.normal(0, 1, 2) * shake / 1080
        cam.shift = (cam.shift[0] + dx, cam.shift[1] + dy)
        cam.roll += float(g.normal(0, 1)) * shake * 0.02
    return cam


def _stage(spec: dict, shot: dict, clock: Clock, size, change: dict | None = None):
    """The shot's camera and cards at one moment, and which layer each drawn card came from."""
    cam = camera(spec, shot, clock, size, change)
    cards, drawn = [], []
    for L in _layers(spec, shot):
        show = L.get("show")
        if show and not show[0] <= clock.t < show[1]:
            continue
        if "fx" in L:
            args = resolve(L.get("args", {}), clock)
            cards.append(stage.Card(None, depth=float(resolve(L.get("depth", 1.0), clock)),
                                    paint=lambda img, cam_, f=fx.LAYERS[L["fx"]], a=args: f(img, cam_, clock, **a)))
            continue
        args = dict(resolve(L.get("args", {}), clock))
        if "who" in L:
            args["look"] = spec["characters"][L["who"]]["look"]
        if "light" in L:
            args["light"] = resolve(_light(spec, L["light"]), clock)
        img = art.paint(L["art"], args)
        if L.get("mirror"):
            img = img[:, ::-1]
        kw = {"fog": L.get("fog", 1.0), "sharp": L.get("sharp", False), "add": L.get("add", False), "gain": float(resolve(L.get("gain", 1.0), clock)),
              "depth": L.get("depth"), "name": L.get("art", ""), "extra": {"nearer": L.get("nearer", 0.0)}}
        if kw["gain"] <= 0.003:
            continue
        kind = L.get("kind", "upright")
        if kind == "upright":
            x, y, z = resolve(L["at"], clock)
            cards.append(stage.upright(img, x, y, z, resolve(L["width"], clock), lean=resolve(L.get("lean", 0.0), clock), spin=resolve(L.get("spin", 0.0), clock), **kw))
        elif kind == "floor":
            cards.append(stage.floor(img, *resolve(L["x"], clock), resolve(L.get("y", 0.0), clock), *resolve(L["z"], clock), **kw))
        else:
            cards.append(stage.wall(img, resolve(L["x"], clock), *resolve(L["y"], clock), *resolve(L["z"], clock), **kw))
        drawn.append((L, cards[-1]))
    return cam, cards, drawn


def frame(spec: dict, shot: dict, t: float, size=None, talk: dict | None = None, change: dict | None = None, words: list | None = None) -> np.ndarray:
    """The shot at t seconds, as a BGR picture. size: another frame than the film's (a comic panel); change: camera
    settings that replace the shot's (a panel's own framing); words: the film's captions (see captions()), laid on last."""
    size = tuple(size or spec["size"])
    seeds = {name: i * 7 + 3 for i, name in enumerate(spec["characters"])}
    clock = Clock(t, shot.get("start", 0.0), talk, seeds)
    cam, cards, _ = _stage(spec, shot, clock, size, change)
    fog = resolve({**spec.get("fog", {}), **shot.get("fog", {})}, clock)
    if fog:                             # lightning lights the weather: "flash" moves its colour towards "flash_color"
        k, a, b = fog.get("flash", 0.0), _bgr(fog["color"]), _bgr(fog.get("flash_color", "#a9c6ea"))
        fog = {**fog, "color": tuple(int(x + (y - x) * k) for x, y in zip(a, b))}
    out = stage.render(cards, cam, size, back=_bgr(shot.get("back", "#04060a")), fog=fog)
    for P in shot.get("post", []) + spec.get("post", []):
        out = fx.POST[P["fx"]](out, clock, **resolve({k: v for k, v in P.items() if k != "fx"}, clock))
    for e in words or []:
        if e["at"] <= clock.film + 1e-6 < e["to"]:
            lettering.draw(out, lettering.caption(e["text"], e["loud"], e["color"], size[0]), e["y"], 0.55 if clock.film - e["at"] < 0.04 else 1.0)
    return out


def keep_clear(spec: dict, at: float, size=None, zones: dict | None = None) -> list[tuple]:
    """The eyes and mouths on screen at a moment of the film, as boxes in frame pixels (cast.FACES says where they
    are on each drawing; the camera says where that is on screen). zones: other marks than those, such as cast.HEADS."""
    size = tuple(size or spec["size"])
    shot = next((s for s in reversed(timeline(spec)) if at >= s["start"] - 1e-9), None)
    if shot is None:
        return []
    cam, _, drawn = _stage(spec, shot, Clock(at - shot["start"], shot["start"]), size)
    out = []
    for L, card in drawn:
        for x0, y0, x1, y1 in (cast.FACES if zones is None else zones).get(L.get("art"), []):
            tl, tr, br, bl = card.corners
            pts = [tl + (tr - tl) * u + (bl - tl) * v for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            cp = cam.view(np.array(pts))
            if (cp[:, 2] > stage.NEAR).all():
                sp = cam.screen(cp, size)
                b = (float(sp[:, 0].min()), float(sp[:, 1].min()), float(sp[:, 0].max()), float(sp[:, 1].max()))
                if b[2] > 0 and b[3] > 0 and b[0] < size[0] and b[1] < size[1]:
                    out.append(b)
    return out


def captions(spec: dict, work: str | None = None) -> list[dict]:
    """Every line of the film as captions: [{"text", "at", "to", "loud", "color", "y", "line", "who"}]. Lengths come
    from the voice step when it has run. A shout is a line marked "shout"; a small voice, a character marked "small"."""
    lengths, path = {}, os.path.join(work or "", "voice", "lines.json")
    if work and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            lengths = json.load(f)["lines"]
    cast_ = spec["characters"]
    lines = [{**l, "loud": "shout" if l.get("shout") else "small" if cast_[l["who"]].get("small") else "say"} for l in film_lines(spec)]
    by = {l["id"]: l for l in lines}
    out = lettering.schedule(lines, lengths, duration(spec))
    for e in out:
        e["color"] = cast_[e["who"]].get("caption", "#ffffff")
        pic = lettering.caption(e["text"], e["loud"], e["color"], spec["size"][0])
        clear = [b for t in (e["at"], (e["at"] + e["to"]) / 2, e["to"] - 0.05) for b in keep_clear(spec, t)]
        e["y"] = by[e["line"]].get("caption_y") or lettering.place(pic, clear, spec["size"][0], height=spec["size"][1])
    return out


def encoder(path: str, size, fps: int, crf: int = 16) -> subprocess.Popen:
    """FFmpeg waiting for raw BGR frames on its input."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
                             "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                             "-g", str(2 * fps), "-keyint_min", str(2 * fps), "-sc_threshold", "0",
                             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", path],
                            stdin=subprocess.PIPE)


def _files(x) -> dict:
    """The picture files that the layers in x are painted from, each with the digest of what is in it now."""
    if isinstance(x, dict) and x.get("art") == "image":
        path = x.get("args", {}).get("path", "")
        return {path: file_hash(path) if os.path.isfile(path) else None} if isinstance(path, str) else {}
    return {k: v for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) for k, v in _files(y).items()}


def drawn_from(spec: dict, shot: dict, talk: dict, words: list[dict]) -> str:
    """The digest of everything a shot is drawn from: the story as frame() reads it, and the captions and the mouths of its time."""
    a, last = shot["start"], shot["start"] + (shot["frames"] - 1) / spec["fps"]
    within = lambda at, to, back=0.0: at <= last + 1e-6 and to > a - back           # as frame() and Clock.lip() look at them; a mouth is held for a twelfth of a second
    sets = {k: spec["sets"][k] for k in shot.get("sets", [])}
    return digest([{k: spec.get(k) for k in ("size", "fps", "fog", "post", "lights")}, sets, _files([sets, shot]), [[k, c.get("look")] for k, c in spec["characters"].items()],
                   {k: v for k, v in shot.items() if k not in ("sounds", "rain", "lines", "new")}, [e for e in words if within(e["at"], e["to"])],
                   {who: said for who, lines in talk.items() if (said := [x for x in lines if within(x["at"], x["at"] + len(x["open"]) / x["rate"], 1 / 12)])}])


def render_shot(spec: dict, shot_id: str, work: str) -> str:
    """One shot, encoded to work/shots/ID.mp4. Beside it, ID.mp4.json says what it was drawn from."""
    shot = next(s for s in timeline(spec) if s["id"] == shot_id)
    path, tmp = os.path.join(work, "shots", shot_id + ".mp4"), os.path.join(work, "shots", shot_id + ".part.mp4")
    talk, fps, words = mouths(work), spec["fps"], captions(spec, work)
    drawn = drawn_from(spec, shot, talk, words)             # before the first frame: a picture may be saved while the shot is drawn
    enc = encoder(tmp, spec["size"], fps)
    try:
        for i in range(shot["frames"]):
            enc.stdin.write(frame(spec, shot, i / fps, talk=talk, words=words).tobytes())
    finally:
        enc.stdin.close()
        code = enc.wait()
    if code:
        raise RuntimeError(f"{shot_id}: ffmpeg stopped with {code}")
    os.replace(tmp, path)
    _note(path, {"film": file_hash(path), "drawn": drawn})
    return path


def _note(path: str, note: dict) -> None:
    """Written whole or not at all."""
    with open(path + ".json.part", "w", encoding="utf-8") as f:
        json.dump(note, f)
    os.replace(path + ".json.part", path + ".json")


def made(path: str) -> dict:
    """What is written down about a film file, if it is still that file."""
    if not os.path.exists(path) or not os.path.exists(path + ".json"):
        return {}
    with open(path + ".json", encoding="utf-8") as f:
        note = json.load(f)
    return note if note["film"] == file_hash(path) else {}


def assemble(spec: dict, work: str, sound: str | None, out: str, crf: int = 20) -> str:
    """The shots end to end, with the soundtrack if there is one. The shot files are kept nearly lossless, so the
    film is encoded here, once, at a size that can be sent."""
    listing = os.path.join(work, "shots", "list.txt")
    with open(listing, "w", encoding="utf-8") as f:
        for s in spec["shots"]:
            p = os.path.abspath(os.path.join(work, "shots", s["id"] + ".mp4"))
            if not os.path.exists(p):
                raise FileNotFoundError(f"shot {s['id']} is not rendered")
            f.write("file '" + p.replace("'", "'\\''") + "'\n")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing]
    if sound:
        cmd += ["-i", sound, "-c:a", "aac", "-b:a", "256k", "-shortest"]
    fps = spec["fps"]                 # a keyframe every two seconds at most: a player can start anywhere near
    cmd += ["-c:v", "libx264", "-profile:v", "high", "-preset", "veryfast", "-crf", str(crf), "-g", str(2 * fps), "-keyint_min", str(fps), "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", out]
    note = out + ".json"                    # which sound and which pictures are in it: what is said of others says nothing about this film
    if os.path.exists(note):
        os.unlink(note)
    subprocess.run(cmd, check=True)
    _note(out, {"film": file_hash(out), "sound": file_hash(sound) if sound else None,
                "drawn": {s["id"]: made(os.path.join(work, "shots", s["id"] + ".mp4")).get("drawn") for s in spec["shots"]}})
    return out
