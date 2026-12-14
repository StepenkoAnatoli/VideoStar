"""Render shots through the headless-browser renderer, with a content-addressed shot cache.

A shot's cache key hashes everything that can change its pixels: the scene file and every
local module it imports (followed recursively), the runtime, the renderer, the pinned
three.js version, the shot parameters, size, frame rate and frame count. Editing one
scene therefore re-renders only that shot; editing the shared library re-renders all.
"""
from __future__ import annotations
import hashlib, json, os, re, secrets, subprocess, time
from . import ROOT, film as filmlib
from .ledger import Ledger

ROUTES = {"/three/": "node_modules/three/build/", "/three-addons/": "node_modules/three/examples/jsm/",
          "/fonts/": "../V18/fonts/"}
RENDERER = os.path.join(ROOT, "studio", "renderer.mjs")
ALWAYS = ["library/vs.js", "library/base.css"]
FRAME_TIMEOUT_S = 60   # the slowest final frame so far took about 1 s
SPEC = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['"]([^'"]+)['"]""")


def _local(spec: str, importer: str, root: str) -> str | None:
    """Map an import specifier to a file under root, or None for bare and three.js imports."""
    if spec.startswith("/"):
        if any(spec.startswith(p) for p in ROUTES):
            return None  # pinned dependency, covered by the three.js version
        path = os.path.normpath(os.path.join(root, spec.lstrip("/")))
    elif spec.startswith("."):
        path = os.path.normpath(os.path.join(os.path.dirname(importer), spec))
    else:
        return None
    if not path.startswith(os.path.abspath(root) + os.sep):
        raise ValueError(f"{importer} imports {spec}, outside {root}")
    return path


def dependencies(root: str, scene: str) -> list[str]:
    """The scene and every local module it reaches, as paths relative to root."""
    root = os.path.abspath(root)
    todo, seen = [os.path.join(root, scene)], set()
    while todo:
        f = os.path.normpath(todo.pop())
        if f in seen:
            continue
        if not os.path.isfile(f):
            raise FileNotFoundError(f"{os.path.relpath(f, root)} is imported but missing")
        seen.add(f)
        with open(f, encoding="utf-8") as fh:
            src = fh.read()
        for spec in SPEC.findall(src):
            p = _local(spec, f, root)
            if p:
                todo.append(p)
    rel = {os.path.relpath(f, root) for f in seen} | set(ALWAYS)
    return sorted(rel)


def three_version(root: str = ROOT) -> str:
    with open(os.path.join(root, "node_modules", "three", "package.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def shot_key(root: str, film: dict, shot: dict, tier: str) -> str:
    w, h = filmlib.size(film, tier)
    h_ = hashlib.sha256()
    for rel in dependencies(root, shot["scene"]) + [os.path.relpath(RENDERER, root)]:
        h_.update(rel.encode() + b"\0")
        with open(os.path.join(root, rel), "rb") as f:
            h_.update(f.read() + b"\0")
    meta = {"three": three_version(root), "params": shot.get("params", {}), "w": w, "h": h,
            "fps": film["fps"], "frames": filmlib.frames_of(shot["duration"], film["fps"])}
    h_.update(json.dumps(meta, sort_keys=True).encode())
    return h_.hexdigest()


def render_shot(root: str, film: dict, shot: dict, tier: str, work: str, ledger: Ledger,
                crf: int = 12) -> dict:
    """Render one shot, or reuse the cached render with the same key."""
    key = shot_key(root, film, shot, tier)
    w, h = filmlib.size(film, tier)
    frames = filmlib.frames_of(shot["duration"], film["fps"])
    out_dir = os.path.join(work, tier, "shots")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, f"{shot['id']}-{key[:12]}")
    result = {"shot": shot["id"], "key": key, "video": stem + ".mp4", "telemetry": stem + ".telemetry.jsonl",
              "frames": frames, "size": [w, h]}
    if os.path.exists(stem + ".meta.json") and os.path.exists(result["video"]) and os.path.exists(result["telemetry"]):
        ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="hit", seconds=0)
        return {**result, "cached": True}
    ledger.allow(shot["id"], tier, key, frames)
    # Partial files are this render's own: another run may be rendering the same shot now.
    run = f"{stem}.{secrets.token_hex(4)}"
    job = {"root": os.path.abspath(root), "routes": ROUTES, "scene": shot["scene"], "params": shot.get("params", {}),
           "width": w, "height": h, "fps": film["fps"], "scale": filmlib.TIERS[tier], "start_frame": 0,
           "frames": frames, "crf": crf, "out": run + ".partial.mp4", "telemetry": run + ".partial.jsonl",
           "frame_timeout_s": film.get("frame_timeout_s", FRAME_TIMEOUT_S)}
    with open(run + ".job.json", "w", encoding="utf-8") as f:
        json.dump(job, f, indent=1)
    t0 = time.time()
    # The renderer limits each frame itself; this bounds whatever else could stall it.
    limit = 300 + frames * (job["frame_timeout_s"] + 5)
    try:
        subprocess.run(["node", RENDERER, run + ".job.json"], check=True, timeout=limit)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="failed",
                      seconds=round(time.time() - t0, 3))
        raise
    secs = round(time.time() - t0, 3)
    # the same key gives the same frames, so whichever run lands last leaves the same files
    os.replace(job["out"], result["video"])
    os.replace(job["telemetry"], result["telemetry"])
    os.remove(run + ".job.json")
    with open(run + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"key": key, "seconds": secs, "frames": frames, "size": [w, h]}, f)
    os.replace(run + ".meta.json", stem + ".meta.json")
    ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="miss", seconds=secs)
    return {**result, "cached": False, "seconds": secs}


def load_telemetry(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
