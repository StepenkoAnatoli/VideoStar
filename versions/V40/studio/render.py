"""Render shots through the headless-browser renderer, with a content-addressed shot cache.

A shot's cache key hashes everything that can change its pixels: the scene's path, the scene
file and every local module it imports, the runtime and what it imports, the stylesheet and
the fonts it loads (all followed recursively), the renderer, the pinned three.js version, the
Playwright version, the browser's version as it reports it when launched (and, for a
VS_CHROMIUM browser, its binary), the encoder quality (crf), the shot parameters, size, frame
rate and frame count. Editing one scene therefore re-renders only that shot; editing the shared
library re-renders all. A file a scene loads some other way (fetch, a FontFace built in
code) is not followed: load assets through an import or the stylesheet.

The browser renders from a snapshot of exactly the bytes that were hashed, not from the live
files, and node runs a copy of the renderer bytes that were hashed, so a file edited during a
render (or edited and put back) cannot end up cached under the key of other text. A file the
snapshot lacks is not served at all.
"""
from __future__ import annotations
import contextlib, functools, hashlib, json, os, re, secrets, shutil, signal, subprocess, threading, time, urllib.parse
from . import ROOT, film as filmlib
from .ledger import Ledger

ROUTES = {"/three/": "node_modules/three/build/", "/three-addons/": "node_modules/three/examples/jsm/",
          "/fonts/": "../V18/fonts/"}
RENDERER = os.path.join(ROOT, "studio", "renderer.mjs")
ALWAYS = ["library/vs.js", "library/base.css"]
FRAME_TIMEOUT_S = 60   # the slowest final frame so far took about 1 s
# A module's import and a stylesheet's url() or @import, each string read as its language
# quotes it: an apostrophe inside double quotes, a quote or a backslash escaped, spaces inside
# a quoted url(). Read as text up to any quote, artist's-palette.js was "artist", and
# url("paper texture.png") was missed, so the page asked for a file the snapshot lacked (GPT's
# review R22-F3).
_JS_STR = r"""(?:"((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)')"""
SPEC = re.compile(r"(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)" + _JS_STR, re.S)
_CSS_STR = r"""(?:"((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)')"""
CSS_SPEC = re.compile(r"url\(\s*(?:" + _CSS_STR + r"|((?:[^'\"()\s\\]|\\[0-9A-Fa-f]{1,6}\s?|\\.)+))\s*\)|@import\s+" + _CSS_STR, re.S)


def _js_unescape(s: str) -> str:
    """A JavaScript string literal's text: its escapes read as JavaScript reads them."""
    def one(m):
        e = m.group(1)
        if e[0] == "u":
            return chr(int(e[2:-1] if e[1] == "{" else e[1:], 16))
        if e[0] == "x":
            return chr(int(e[1:], 16))
        return {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0", "\n": ""}.get(e, e)
    return re.sub(r"\\(u\{[0-9A-Fa-f]+\}|u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|[\s\S])", one, s)


def _css_unescape(s: str) -> str:
    """A CSS string's or url()'s text: a backslash and up to six hex digits (and one space after
    them) is that character; a backslash and a newline is nothing; a backslash and any other
    character is that character."""
    def one(m):
        e = m.group(1)
        if e == "\n":
            return ""
        if re.fullmatch(r"[0-9A-Fa-f]{1,6}\s?", e):
            return chr(int(e.strip(), 16) or 0xFFFD)
        return e
    return re.sub(r"\\([0-9A-Fa-f]{1,6}\s?|[\s\S])", one, s)
PINNED = ("/three/", "/three-addons/")   # covered by the three.js version
MAX_MODULES = 10000                      # module addresses one scene may reach


# A URL's path as a browser keeps it: "." and ".." segments, also written %2e, are taken out,
# "\\" is "/" in an http address, a query or fragment is not part of it, and characters that a
# path cannot hold as they are are percent-encoded; "%" itself stays, as the page's server
# decodes it. Read as text instead, an import of /three/../scenes/helper.js began with /three/
# and was left out of the key, while the browser fetched /scenes/helper.js, which the snapshot
# then lacked (GPT's review R21-F1).
_DOT, _DOTDOT = {".", "%2e"}, {"..", ".%2e", "%2e.", "%2e%2e"}
_PATH_SAFE = "!$%&'()*+,;=:@~[]^|/"


def _url_path(spec: str, base: str) -> str:
    """The path of spec's address, as the browser resolves it against base (an importer's
    address's path)."""
    spec = spec.replace("\\", "/")
    for c in "?#":
        spec = spec.split(c, 1)[0]
    path = spec if spec.startswith("/") else base.rsplit("/", 1)[0] + "/" + spec
    out: list[str] = []
    segs = path.split("/")[1:]
    for i, seg in enumerate(segs):
        low = seg.lower()
        if low in _DOTDOT:
            if not out:                     # the browser would stop at the root; the spec meant above it
                raise ValueError(f"{spec} climbs above the page's root")
            out.pop()
        elif low not in _DOT:
            out.append(seg)
            continue
        if i == len(segs) - 1:
            out.append("")              # a path ending in "." or ".." ends with "/"
    return "/" + "/".join(urllib.parse.quote(seg, safe=_PATH_SAFE) for seg in out)


def _served(pathname: str, root: str) -> str | None:
    """The file the page's server sends for an address's path, as renderer.mjs resolveUrl finds
    it: the longest route the path starts with, as it is, then the rest decoded. None for three.js,
    which its version keys."""
    if pathname.startswith(PINNED):
        return None
    route = next((p for p in sorted(ROUTES, key=len, reverse=True) if pathname.startswith(p)), None)
    base = os.path.normpath(os.path.join(root, ROUTES[route])) if route else os.path.abspath(root)
    rest = pathname[len(route):] if route else pathname[1:]
    if re.search(r"%(?![0-9A-Fa-f]{2})", rest):
        raise ValueError(f"{pathname} is not a valid address: a % without two hex digits")
    path = os.path.normpath(os.path.join(base, urllib.parse.unquote(rest, errors="strict")))
    if path != base and not path.startswith(base + os.sep):
        raise ValueError(f"{pathname} is outside {base}")
    return path


def address(rel: str) -> str:
    """A file's address on the page's server, from its path under root written with / (the
    scene, as renderer.mjs sceneUrl writes it: each part URL-encoded)."""
    return "/" + "/".join(urllib.parse.quote(part, safe="!'()*") for part in rel.split("/"))


def _local(spec: str, importer: str, importer_url: str, root: str) -> tuple[str, str] | None:
    """Map an import or url() to the file the page's server sends for it, with its address:
    under root, or under a route's folder (the fonts). None for bare imports, three.js, data:
    and web URLs."""
    if spec.startswith(("data:", "http:", "https:", "//", "\\\\", "/\\", "\\/")):
        return None
    if not (spec.startswith(("/", ".", "\\")) or importer.endswith(".css")):
        return None                       # a bare import: the import map's, three.js
    url = _url_path(spec, importer_url)
    try:
        path = _served(url, root)
    except ValueError as e:
        raise ValueError(f"{importer} imports {spec}, outside the page's server: {e}") from None
    return None if path is None else (path, url)


def sources(root: str, scene: str) -> dict[str, bytes]:
    """The scene, the runtime files and every local file they reach, keyed by their path
    relative to root (a font served from V18 is ../V18/fonts/...). Each file is read once,
    and its imports are found in the bytes returned, so they are what the key describes. Each
    import is followed as the browser resolves it and the page's server answers it (GPT's review
    R21-F1)."""
    root = os.path.abspath(root)
    if filmlib.scene_problem(scene):
        raise ValueError(f"scene {scene!r} {filmlib.scene_problem(scene)}")
    if filmlib.routed(filmlib.scene_path(scene)):
        raise ValueError(f"scene {scene} is under a folder the renderer serves from elsewhere (GPT's review R20-F4)")
    entry = [filmlib.scene_path(scene)] + ALWAYS
    todo = [(os.path.join(root, *f.split("/")), address(f)) for f in entry]
    # a file is read and parsed once, but its imports are followed from each address it is
    # fetched at: a module the page reaches by two addresses is two modules to the browser, and
    # its relative imports resolve from each, so one of them reached a file the key and the
    # snapshot lacked (GPT's review R22-F1)
    seen: dict[str, bytes] = {}
    specs_of: dict[str, list[str]] = {}
    visited: set[tuple[str, str]] = set()
    while todo:
        f, url = todo.pop()
        f = os.path.normpath(f)
        if (f, url) in visited:
            continue
        visited.add((f, url))
        if len(visited) > MAX_MODULES:
            raise ValueError(f"the scene reaches more than {MAX_MODULES} module addresses (a folder that links to itself?)")
        if f not in seen:
            if not os.path.isfile(f):
                raise FileNotFoundError(f"{os.path.relpath(f, root)} is imported but missing")
            with open(f, "rb") as fh:
                seen[f] = fh.read()
            specs_of[f] = _specs(f, seen[f])
        for spec in specs_of[f]:
            got = _local(spec, os.path.relpath(f, root), url, root)
            if got:
                todo.append(got)
    return {os.path.relpath(f, root): data for f, data in seen.items()}


def _specs(f: str, data: bytes) -> list[str]:
    """The addresses a stylesheet or a module names, in the bytes the key hashes; none for a
    font or an image."""
    if f.endswith(".css"):
        return [_css_unescape(next(g for g in m if g)) for m in CSS_SPEC.findall(data.decode("utf-8")) if any(m)]
    if f.endswith((".js", ".mjs")):
        return [_js_unescape(a or b) for a, b in SPEC.findall(data.decode("utf-8")) if a or b]
    return []


def dependencies(root: str, scene: str) -> list[str]:
    return sorted(sources(root, scene))


def three_version(root: str = ROOT) -> str:
    with open(os.path.join(root, "node_modules", "three", "package.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def browser_version() -> str:
    """The browser that draws the frames: the version it reports when launched as the renderer
    launches it, and the Playwright that drives it. A VS_CHROMIUM browser is also named by its
    binary (resolved path, size, modification time): Chrome and Playwright's headless shell can
    report the same version and draw differently."""
    custom = os.environ.get("VS_CHROMIUM") or ""
    binary = "bundled"
    if custom:
        try:
            real = os.path.realpath(custom)
            st = os.stat(real)
            binary = f"{real} {st.st_size} bytes, modified {st.st_mtime_ns}"
        except OSError:
            binary = f"{custom} (missing)"
    return f"{_launched(custom)}; {binary}"


@functools.lru_cache(maxsize=None)
def _launched(custom: str) -> str:
    probe = ("import { createRequire } from 'node:module';"
             f"const require = createRequire({RENDERER!r});"
             "const pw = require('playwright/package.json').version;"
             "const b = await require('playwright').chromium.launch(process.env.VS_CHROMIUM ? "
             "{ executablePath: process.env.VS_CHROMIUM } : {});"
             "console.log(`playwright ${pw}; chromium ${b.version()}`); await b.close();")
    try:
        r = subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True, text=True, timeout=120,
                           env={**os.environ, "VS_CHROMIUM": custom})
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else "playwright unknown; chromium unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "playwright unknown; chromium unknown"


def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def canonical_params(params):
    """A shot's params as its key hashes them: every object's keys sorted. The renderer is handed
    exactly this, since a scene can see the order of its params' keys (Object.values, for ... in),
    and the key cannot: {red, blue} and {blue, red} share a key, and a scene drawing the first
    colour drew red for one and blue for the other, so the second was served the first's render
    (GPT's review R12-F1). One key now draws one picture whatever order the params came in.

    A zero's sign is dropped too: the renderer writes the params into the page with
    JSON.stringify, which writes -0 as 0, so a scene given -0.0 saw 0 (Object.is(x, -0) was
    false) while the key kept the sign apart (GPT's review R17-F4). Both now see 0, and -0.0 and
    0.0 share a key, as they draw one picture.

    Params with a surrogate code point in a key or string are refused, not written: JSON would
    join a pair into one character, and of two keys that became one, a value was lost unseen
    (GPT's review R19-F5). film.validate refuses them first."""
    bad = _surrogates(params, "params")
    if bad:
        raise ValueError(f"{bad} holds a surrogate code point (U+D800 to U+DFFF), which is not text")
    return _unsigned_zero(json.loads(json.dumps(params, sort_keys=True)))


def _surrogates(v, where: str) -> str | None:
    """Where in v a key or string first holds a surrogate code point, or None."""
    if isinstance(v, str):
        return where if filmlib.has_surrogate(v) else None
    if isinstance(v, dict):
        for k, x in v.items():
            if isinstance(k, str) and filmlib.has_surrogate(k):
                return f"{where} key {k!r}"
            found = _surrogates(x, f"{where}.{k}")
            if found:
                return found
    if isinstance(v, (list, tuple)):
        for i, x in enumerate(v):
            found = _surrogates(x, f"{where}[{i}]")
            if found:
                return found
    return None


def _unsigned_zero(v):
    if isinstance(v, dict):
        return {k: _unsigned_zero(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_unsigned_zero(x) for x in v]
    if isinstance(v, float) and v == 0.0:
        return 0.0
    return v


# Written into each cache marker since the scene got its params in canonical order (R12-F1). A
# render whose marker lacks it was handed the params in the order the spec gave them.
PARAMS_ORDER = "sorted"


def _order_free(params) -> bool:
    """Whether no object in the params has two keys or more, so no order of them can differ. The
    params are judged as JSON gives them, as the key and the renderer see them: a film spec handed
    over as a dict may hold a tuple, which JSON writes as an array, and an object with two keys in
    a tuple was taken as having no order (GPT's review R14-F3)."""
    def free(v) -> bool:
        if isinstance(v, dict):
            return len(v) < 2 and all(free(x) for x in v.values())
        if isinstance(v, list):
            return all(free(x) for x in v)
        return True
    return free(json.loads(json.dumps(params)))


def shot_key(root: str, film: dict, shot: dict, tier: str, files: dict[str, bytes] | None = None,
             renderer: bytes | None = None, crf: int = 12) -> str:
    """files and renderer, when given, are the bytes to hash (as sources() and _read() return
    them); otherwise they are read now."""
    w, h = filmlib.size(film, tier)
    files = dict(sources(root, shot["scene"]) if files is None else files)
    files[os.path.relpath(RENDERER, root)] = _read(RENDERER) if renderer is None else renderer
    h_ = hashlib.sha256()
    for rel in sorted(files):
        h_.update(rel.encode() + b"\0")
        h_.update(files[rel] + b"\0")
    # the entry point too: two scenes that import each other reach the same files
    meta = {"scene": filmlib.scene_path(shot["scene"]), "three": three_version(root), "browser": browser_version(),
            "crf": crf, "params": canonical_params(shot.get("params", {})), "w": w, "h": h,
            "fps": film["fps"], "frames": filmlib.frames_of(shot["duration"], film["fps"])}
    h_.update(json.dumps(meta, sort_keys=True).encode())
    return h_.hexdigest()


def render_shot(root: str, film: dict, shot: dict, tier: str, work: str, ledger: Ledger,
                crf: int = 12) -> dict:
    """Render one shot, or reuse the cached render with the same key."""
    files, renderer = sources(root, shot["scene"]), _read(RENDERER)
    key = shot_key(root, film, shot, tier, files, renderer, crf)
    w, h = filmlib.size(film, tier)
    frames = filmlib.frames_of(shot["duration"], film["fps"])
    out_dir = os.path.join(work, tier, "shots")
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, f"{shot['id']}-{key}")   # the whole key: no two keys share files
    result = {"shot": shot["id"], "key": key, "video": stem + ".mp4", "telemetry": stem + ".telemetry.jsonl",
              "frames": frames, "size": [w, h]}
    def cached() -> bool:
        # the metadata file is the marker, written last, and it must hold this key. A render made
        # before the scene got its params in canonical order drew them in the spec's order, which
        # the key does not fix: {red, blue} rendered then is no render of {blue, red} now. It is
        # reused only where the params have no order to differ (GPT's review R13-F8)
        try:
            with open(stem + ".meta.json", encoding="utf-8") as f:
                marker = json.load(f)
            same = marker.get("key") == key and (marker.get("params_order") == PARAMS_ORDER
                                                 or _order_free(shot.get("params", {})))
        except (OSError, ValueError, AttributeError):
            same = False
        if same and os.path.exists(result["video"]) and os.path.exists(result["telemetry"]):
            ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="hit", seconds=0)
            return True
        return False

    if cached():
        return {**result, "cached": True}
    with ledger.turn():
        if cached():   # another run rendered it while this one waited: reuse it, whatever is left
            return {**result, "cached": True}
        ledger.allow(shot["id"], tier, key, frames)
        return {**result, **_render(film, shot, tier, key, frames, w, h, stem, root, ledger, crf, files, renderer),
                "cached": False}


def _snapshot(root: str, files: dict[str, bytes], dest: str) -> tuple[str, dict]:
    """Write files under dest with their layout around root kept (so ../V18/fonts stays beside
    it), and return the snapshot's root and routes. three.js stays live: its version is keyed."""
    root = os.path.abspath(root)
    paths = {rel: os.path.normpath(os.path.join(root, rel)) for rel in files}
    base = os.path.commonpath([root] + list(paths.values()))
    for rel, path in paths.items():
        out = os.path.join(dest, os.path.relpath(path, base))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as f:
            f.write(files[rel])
    routes = {p: (os.path.join(root, d) if p in PINNED else d) for p, d in ROUTES.items()}
    return os.path.join(dest, os.path.relpath(root, base)), routes


def _outer_limit(frames: int, frame_timeout_s: float) -> float:
    """The renderer limits each frame itself; this bounds whatever else could stall it."""
    return 300 + frames * (frame_timeout_s + 5)


def _signal(pgid: int, sig: int) -> None:
    try:
        os.killpg(pgid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def _stop(proc: subprocess.Popen, grace: float = 10) -> None:
    """Stop a renderer and everything it started. Node and FFmpeg share the renderer's process
    group; Playwright starts Chromium in a group of its own and closes it when node gets
    SIGTERM or exits, but not when node is killed. So: note Chromium's group, ask the
    renderer's group to stop, then kill both. A second Ctrl+C or SIGTERM during the wait is
    held until the kill is done, so it cannot leave a renderer that ignored SIGTERM running."""
    with _uninterrupted():
        _stop_now(proc, grace)


def _stop_now(proc: subprocess.Popen, grace: float) -> None:
    groups = {proc.pid}
    try:
        kids = subprocess.run(["pgrep", "-P", str(proc.pid)], capture_output=True, text=True).stdout.split()
    except OSError:
        kids = []
    for k in kids:
        try:
            groups.add(os.getpgid(int(k)))
        except (ProcessLookupError, ValueError):
            pass
    _signal(proc.pid, signal.SIGTERM)
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass
    for g in groups:
        _signal(g, signal.SIGKILL)
    proc.wait()


def _node(job_path: str, limit: float, script: str) -> None:
    # The renderer runs in a session of its own, which the terminal's Ctrl+C does not reach, so
    # this process must stop it. A stop that arrives while it is being started is held until it
    # is, and then delivered inside the block that stops it.
    proc = None
    try:
        with _uninterrupted():
            proc = subprocess.Popen(["node", script, job_path], start_new_session=True)
        code = proc.wait(timeout=limit)
    except BaseException:   # the time limit, or the user interrupting the cut
        if proc is not None:
            _stop(proc)
        raise
    if code:
        raise subprocess.CalledProcessError(code, proc.args)


def _render(film, shot, tier, key, frames, w, h, stem, root, ledger, crf, files, renderer) -> dict:
    # Partial files are this render's own: another run may be rendering the same shot now.
    run = f"{stem}.{secrets.token_hex(4)}"
    # absolute: the renderer checks every file it serves against this root
    snap_root, routes = _snapshot(root, files, os.path.abspath(run + ".src"))
    script = os.path.abspath(run + ".renderer.mjs")   # outside the snapshot's root: never served
    with open(script, "wb") as f:
        f.write(renderer)
    try:
        return _run(film, shot, tier, key, frames, w, h, stem, run, snap_root, routes, ledger, crf, script)
    finally:
        with _uninterrupted():
            shutil.rmtree(run + ".src", ignore_errors=True)
            if os.path.exists(script):
                os.remove(script)


def _run(film, shot, tier, key, frames, w, h, stem, run, snap_root, routes, ledger, crf, script) -> dict:
    # the scene's address as the page's server reads it, with / between its parts (GPT's review R20-F5)
    job = {"root": snap_root, "routes": routes, "resolve_from": RENDERER, "scene": filmlib.scene_path(shot["scene"]),
           "params": canonical_params(shot.get("params", {})),
           "width": w, "height": h, "fps": film["fps"], "scale": filmlib.TIERS[tier], "start_frame": 0,
           "frames": frames, "crf": crf, "out": run + ".partial.mp4", "telemetry": run + ".partial.jsonl",
           "frame_timeout_s": film.get("frame_timeout_s", FRAME_TIMEOUT_S)}
    with open(run + ".job.json", "w", encoding="utf-8") as f:
        json.dump(job, f, indent=1)
    t0 = time.time()
    recorded = published = False
    try:
        _node(run + ".job.json", _outer_limit(frames, job["frame_timeout_s"]), script)
        # Spend first, then the cache marker last, with Ctrl+C and SIGTERM held until both are
        # done: a stop here can neither leave a cache entry with no spend recorded nor half an entry.
        with _uninterrupted():
            secs = round(time.time() - t0, 3)
            ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="miss", seconds=secs,
                          run=os.path.basename(run))
            recorded = True
            # The marker goes first, so files half replaced are never taken for a cache entry. The
            # same key draws the same frames, so whichever run lands last leaves a shot of those
            # frames (their H.264 encode can differ slightly: EVALUATION.md, Honest limits).
            try:
                os.remove(stem + ".meta.json")
            except FileNotFoundError:
                pass
            os.replace(job["out"], stem + ".mp4")
            os.replace(job["telemetry"], stem + ".telemetry.jsonl")
            with open(run + ".meta.json", "w", encoding="utf-8") as f:
                json.dump({"key": key, "seconds": secs, "frames": frames, "size": [w, h],
                           "params_order": PARAMS_ORDER}, f)
            os.replace(run + ".meta.json", stem + ".meta.json")
            published = True
    except BaseException as e:
        # Every render that started is counted, a stopped one too (Ctrl+C, or SIGTERM, which
        # the command line turns into an exit): its time was spent and it used an attempt. A
        # second stop while that is written waits for it. A render whose files could not be
        # put in place (a permission refused, say) left no cache entry, so it failed too: its
        # time is already recorded, and the ledger counts it as one failed attempt, not as a
        # finished render as well. That needs the ledger itself to be writable: on a full disk
        # neither is, and the failure is not counted (EVALUATION.md, Honest limits).
        with _uninterrupted():
            if not recorded:
                why = {} if isinstance(e, Exception) else {"reason": "interrupted"}
                ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="failed",
                              seconds=round(time.time() - t0, 3), **why)
            elif not published:
                ledger.record("render", shot=shot["id"], tier=tier, key=key, frames=frames, cache="failed",
                              seconds=0, reason="not published", run=os.path.basename(run))
        raise
    finally:
        with _uninterrupted():
            for f in (job["out"], job["telemetry"], run + ".job.json", run + ".meta.json"):
                if os.path.exists(f):
                    os.remove(f)
    return {"seconds": secs}


_holding = 0


@contextlib.contextmanager
def _uninterrupted():
    """Hold SIGINT and SIGTERM for the block, then deliver them as they would have been.
    Only the main thread receives signals, so elsewhere there is nothing to hold; inside a
    block that already holds them, the outer block delivers them."""
    global _holding
    if threading.current_thread() is not threading.main_thread() or _holding:
        yield
        return
    held, old = [], {}
    _holding += 1
    try:
        for s in (signal.SIGINT, signal.SIGTERM):
            old[s] = signal.signal(s, lambda signum, frame: held.append(signum))
        yield
    finally:
        _holding -= 1
        for s, h in old.items():
            signal.signal(s, signal.SIG_DFL if h is None else h)
        for s in dict.fromkeys(held):
            signal.raise_signal(s)


def load_telemetry(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
