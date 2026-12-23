"""From the comic file to pictures: one frame of a shot, a whole shot as a video file, the film."""
from __future__ import annotations
import json
import os
import subprocess
import numpy as np
from . import art, cast, fx, scenery, stage  # noqa: F401  (cast and scenery register their painters)
from .anim import Clock, resolve
from .spec import timeline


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


def frame(spec: dict, shot: dict, t: float, size=None, talk: dict | None = None, change: dict | None = None) -> np.ndarray:
    """The shot at t seconds, as a BGR picture. size: another frame than the film's (a comic panel); change: camera
    settings that replace the shot's (a panel's own framing)."""
    size = tuple(size or spec["size"])
    seeds = {name: i * 7 + 3 for i, name in enumerate(spec["characters"])}
    clock = Clock(t, shot.get("start", 0.0), talk, seeds)
    cam = camera(spec, shot, clock, size, change)
    cards = []
    for L in _layers(spec, shot):
        show = L.get("show")
        if show and not show[0] <= t < show[1]:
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
    fog = resolve({**spec.get("fog", {}), **shot.get("fog", {})}, clock)
    if fog:                             # lightning lights the weather: "flash" moves its colour towards "flash_color"
        k, a, b = fog.get("flash", 0.0), _bgr(fog["color"]), _bgr(fog.get("flash_color", "#a9c6ea"))
        fog = {**fog, "color": tuple(int(x + (y - x) * k) for x, y in zip(a, b))}
    out = stage.render(cards, cam, size, back=_bgr(shot.get("back", "#04060a")), fog=fog)
    for P in shot.get("post", []) + spec.get("post", []):
        out = fx.POST[P["fx"]](out, clock, **resolve({k: v for k, v in P.items() if k != "fx"}, clock))
    return out


def encoder(path: str, size, fps: int, crf: int = 16) -> subprocess.Popen:
    """FFmpeg waiting for raw BGR frames on its input."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
                             "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", path],
                            stdin=subprocess.PIPE)


def render_shot(spec: dict, shot_id: str, work: str) -> str:
    """One shot, encoded to work/shots/ID.mp4."""
    shot = next(s for s in timeline(spec) if s["id"] == shot_id)
    path, tmp = os.path.join(work, "shots", shot_id + ".mp4"), os.path.join(work, "shots", shot_id + ".part.mp4")
    talk, fps = mouths(work), spec["fps"]
    enc = encoder(tmp, spec["size"], fps)
    try:
        for i in range(shot["frames"]):
            enc.stdin.write(frame(spec, shot, i / fps, talk=talk).tobytes())
    finally:
        enc.stdin.close()
        code = enc.wait()
    if code:
        raise RuntimeError(f"{shot_id}: ffmpeg stopped with {code}")
    os.replace(tmp, path)
    return path


def assemble(spec: dict, work: str, sound: str | None, out: str, crf: int = 20) -> str:
    """The shots end to end, with the soundtrack if there is one. The shot files are kept nearly lossless, so the
    film is encoded here, once, at a size that can be sent."""
    listing = os.path.join(work, "shots", "list.txt")
    with open(listing, "w", encoding="utf-8") as f:
        for s in spec["shots"]:
            p = os.path.abspath(os.path.join(work, "shots", s["id"] + ".mp4"))
            if not os.path.exists(p):
                raise FileNotFoundError(f"shot {s['id']} is not rendered")
            f.write(f"file '{p}'\n")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing]
    if sound:
        cmd += ["-i", sound, "-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    return out
