"""Render shots through the headless-browser renderer, with a content-addressed shot cache.

A shot's cache key hashes everything that can change its pixels: the scene file and every
local module it imports, the runtime and what it imports, the stylesheet and the fonts it
loads (all followed recursively), the renderer, the pinned three.js version, the
Playwright version and any VS_CHROMIUM browser, the shot parameters, size, frame rate and
frame count. Editing one scene therefore re-renders only that shot; editing the shared
library re-renders all. A file a scene loads some other way (fetch, a FontFace built in
code) is not followed: load assets through an import or the stylesheet.
"""
from __future__ import annotations
import functools, hashlib, json, os, re, secrets, subprocess, time
from . import ROOT, film as filmlib
from .ledger import Ledger

ROUTES = {"/three/": "node_modules/three/build/", "/three-addons/": "node_modules/three/examples/jsm/",
          "/fonts/": "../V18/fonts/"}
RENDERER = os.path.join(ROOT, "studio", "renderer.mjs")
ALWAYS = ["library/vs.js", "library/base.css"]
FRAME_TIMEOUT_S = 60   # the slowest final frame so far took about 1 s
SPEC = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['"]([^'"]+)['"]""")
CSS_SPEC = re.compile(r"""url\(\s*['"]?([^'")\s]+)['"]?\s*\)|@import\s+['"]([^'"]+)['"]""")
PINNED = ("/three/", "/three-addons/")   # covered by the three.js version


def _local(spec: str, importer: str, root: str) -> str | None:
    """Map an import or url() to a file: under root, or under a route's folder (the fonts).
    None for bare imports, three.js, data: and web URLs."""
    if spec.startswith(PINNED) or spec.startswith(("data:", "http:", "https:", "//")):
        return None
    if spec.startswith("/"):
        route = next((p for p in sorted(ROUTES, key=len, reverse=True) if spec.startswith(p)), None)
        base = os.path.normpath(os.path.join(root, ROUTES[route])) if route else os.path.abspath(root)
        path = os.path.normpath(os.path.join(base, spec[len(route):] if route else spec.lstrip("/")))
    elif spec.startswith(".") or importer.endswith(".css"):
        path, base = os.path.normpath(os.path.join(os.path.dirname(importer), spec)), os.path.abspath(root)
    else:
        return None
    if not path.startswith(base + os.sep):
        raise ValueError(f"{importer} imports {spec}, outside {base}")
    return path


def dependencies(root: str, scene: str) -> list[str]:
    """The scene, the runtime files and every local file they reach, as paths relative to root
    (a font served from V18 is ../V18/fonts/...)."""
    root = os.path.abspath(root)
    todo, seen = [os.path.join(root, f) for f in [scene] + ALWAYS], set()
    while todo:
        f = os.path.normpath(todo.pop())
        if f in seen:
            continue
        if not os.path.isfile(f):
            raise FileNotFoundError(f"{os.path.relpath(f, root)} is imported but missing")
        seen.add(f)
        if f.endswith(".css"):
            with open(f, encoding="utf-8") as fh:
                specs = [a or b for a, b in CSS_SPEC.findall(fh.read())]
        elif f.endswith((".js", ".mjs")):
            with open(f, encoding="utf-8") as fh:
                specs = SPEC.findall(fh.read())
        else:
            continue   # a font or an image: hashed, not parsed
        for spec in specs:
            p = _local(spec, f, root)
            if p:
                todo.append(p)
    return sorted(os.path.relpath(f, root) for f in seen)


def three_version(root: str = ROOT) -> str:
    with open(os.path.join(root, "node_modules", "three", "package.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


@functools.lru_cache(maxsize=None)
def browser_version() -> str:
    """The Playwright version pins the Chromium build that draws the frames, unless
    VS_CHROMIUM names another browser."""
    probe = ("import { createRequire } from 'node:module';"
             f"console.log(createRequire({RENDERER!r})('playwright/package.json').version);")
    try:
        r = subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, text=True, timeout=60)
        pw = r.stdout.strip() if r.returncode == 0 else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        pw = "unknown"
    return f"playwright {pw}; chromium {os.environ.get('VS_CHROMIUM') or 'bundled'}"


def shot_key(root: str, film: dict, shot: dict, tier: str) -> str:
    w, h = filmlib.size(film, tier)
    h_ = hashlib.sha256()
    for rel in dependencies(root, shot["scene"]) + [os.path.relpath(RENDERER, root)]:
        h_.update(rel.encode() + b"\0")
        with open(os.path.join(root, rel), "rb") as f:
            h_.update(f.read() + b"\0")
    meta = {"three": three_version(root), "browser": browser_version(), "params": shot.get("params", {}), "w": w, "h": h,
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
    def cached() -> bool:
        if os.path.exists(stem + ".meta.json") and os.path.exists(result["video"]) and os.path.exists(result["telemetry"]):
            ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="hit", seconds=0)
            return True
        return False

    if cached():
        return {**result, "cached": True}
    with ledger.reserve(shot["id"], tier, key, frames):
        if cached():   # another run rendered it while this one waited
            return {**result, "cached": True}
        return {**result, **_render(film, shot, tier, key, frames, w, h, stem, root, ledger, crf), "cached": False}


def _render(film, shot, tier, key, frames, w, h, stem, root, ledger, crf) -> dict:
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
    os.replace(job["out"], stem + ".mp4")
    os.replace(job["telemetry"], stem + ".telemetry.jsonl")
    os.remove(run + ".job.json")
    with open(run + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"key": key, "seconds": secs, "frames": frames, "size": [w, h]}, f)
    os.replace(run + ".meta.json", stem + ".meta.json")
    ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="miss", seconds=secs)
    return {"seconds": secs}


def load_telemetry(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
