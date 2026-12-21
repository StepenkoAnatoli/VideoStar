"""Checks on scene telemetry: the ground truth a code-first render gives for free.

A generated clip only has pixels. A scene written as code can report where every wheel,
foot, body and camera is on every frame, so physical rules can be checked exactly:

- contact: a wheel rolls without slipping (distance = angle x radius); a planted foot
  stays where it landed; wheels touch the ground
- dynamics: heavy bodies start and stop slowly (acceleration limit); no teleports
- intersections: bodies do not pass through each other (bounding spheres)
- barriers: a point stays behind a line until a given time (the story's rule)
- camera: never below the ground, no pops, one move at a time and then a hold
- cuts: screen direction kept across a cut; a declared connecting shape continues
- type: visible text inside the safe area; the brief's NEVER list where it is detectable

Each defect is {"check", "t", "severity" (3 breaks the shot, 2 noticeable, 1 minor),
"message", "fix"}; "t" is seconds from the start of the shot.
"""
from __future__ import annotations
import math
import numpy as np

UP = np.array([0.0, 1.0, 0.0])


def _defect(check, t, severity, message, fix, **extra):
    return {"check": check, "t": round(float(t), 3), "severity": severity, "message": message, "fix": fix, **extra}


def _frames(r: dict, end: dict | None = None) -> dict:
    """The film frame of the row a defect is at, and of its last row, where the rows give them:
    a time rounded to the millisecond in the shot, added to the shot's start and rounded again,
    could read a millisecond late (GPT's review R15-F4)."""
    out = {"frame": r["frame"]} if "frame" in r else {}
    if end is not None and "frame" in end:
        out["frame_end"] = end["frame"]
    return out


def _spans(tel: list[dict], has) -> list[list[dict]]:
    """The rows of tel where has(row), in runs of consecutive rows. A row without it ends a run:
    nothing says what happened over it, and a rate worked out across it as if the rows were one
    frame apart read a body moving steadily, missing from one row, as accelerating at 30 m/s²
    (GPT's review R12-F6)."""
    out, run = [], []
    for r in tel:
        if has(r):
            run.append(r)
        elif run:
            out.append(run)
            run = []
    return out + [run] if run else out


def _runs(flags: list[bool]) -> list[tuple[int, int]]:
    out, i = [], 0
    while i < len(flags):
        if flags[i]:
            j = i
            while j < len(flags) and flags[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


SLIP_WINDOW = 0.5   # seconds over which a wheel's travel and roll are compared


def _grounded(body: dict) -> bool:
    """A body with wheels is on the ground unless its telemetry says otherwise (as grounding() reads it)."""
    return bool(body.get("grounded", bool(body.get("wheels"))))


def wheel_slip(tel: list[dict], tol: float = 0.02, rel: float = 0.1, window: float = SLIP_WINDOW) -> list[dict]:
    """Rolling without slipping: horizontal travel of the contact point equals angle x radius.

    Travel and roll are summed over the last `window` seconds, not compared frame by frame:
    a per-frame tolerance lets a slow skid through, and lets more through the higher the
    frame rate. A frame slips when the sums differ by more than `tol` metres and `rel` of the
    larger. Each wheel is followed by its id, whatever order the telemetry lists them in, and
    only from one grounded frame to the next: a wheel in the air may spin or stand still."""
    out = []
    bodies = sorted({b for r in tel for b in r.get("bodies", {})})
    for b in bodies:
        wheels = {}
        for k in range(1, len(tel)):
            p, q = tel[k - 1].get("bodies", {}).get(b), tel[k].get("bodies", {}).get(b)
            if not p or not q or not (_grounded(p) and _grounded(q)):
                continue
            before = {w["id"]: w for w in p.get("wheels", [])}
            for wq in q.get("wheels", []):
                wp = before.get(wq["id"])
                if wp is None:
                    continue
                ds = math.hypot(wq["contact"][0] - wp["contact"][0], wq["contact"][2] - wp["contact"][2])
                roll = abs(wq["angle"] - wp["angle"]) * wq["radius"]
                wheels.setdefault(wq["id"], []).append((k, tel[k]["t"], ds, roll))
        for wid, rows in wheels.items():
            travel = np.concatenate([[0.0], np.cumsum([r[2] for r in rows])])
            rolled = np.concatenate([[0.0], np.cumsum([r[3] for r in rows])])
            flags, starts, lo = [], [], 0
            for i, r in enumerate(rows):
                while r[1] - rows[lo][1] >= window - 1e-9:
                    lo += 1
                ds, roll = travel[i + 1] - travel[lo], rolled[i + 1] - rolled[lo]
                flags.append(abs(ds - roll) > max(tol, rel * max(ds, roll)))
                starts.append(lo)
            for i, j in _runs(flags):
                a = starts[i]
                ds, roll = travel[j] - travel[a], rolled[j] - rolled[a]
                kind = "skids" if roll < ds else "spins"
                out.append(_defect("wheel_slip", tel[rows[i][0]]["t"], 2 if abs(ds - roll) >= 5 * tol else 1,
                                   f"{b} wheel {wid} {kind}: travels {ds:.2f} m but rolls {roll:.2f} m",
                                   "drive the wheel angle from distance travelled (angle = s / r), not from time",
                                   body=b, t_end=round(tel[rows[j - 1][0]]["t"], 3),
                                   **_frames(tel[rows[i][0]], tel[rows[j - 1][0]])))
    return out


def planted_contacts(tel: list[dict], tol: float = 0.005) -> list[dict]:
    """A contact marked planted must stay where it landed until it lifts (sliding feet).

    Each frame is measured from the landing position, not from the frame before, so a slow
    slide cannot hide under the tolerance at any frame rate. One problem per planted spell."""
    out, spells = [], {}

    def close(key, sp):
        if sp["t"] is not None:
            out.append(_defect("contact_slide", sp["t"], 2,
                               f"{key[0]} {key[1]} slides {sp['d'] * 100:.1f} cm from where it landed while planted",
                               "keep a planted foot at the position where it landed until it lifts",
                               body=key[0], t_end=round(sp["t_end"], 3), **_frames(sp["r0"], sp["r1"])))

    for r in tel:
        live = set()
        for b, q in r.get("bodies", {}).items():
            for c in q.get("contacts", []):
                if not c.get("planted"):
                    continue
                key = (b, c["id"])
                live.add(key)
                sp = spells.setdefault(key, {"at": c["pos"], "t": None, "d": 0.0, "t_end": None, "r0": None, "r1": None})
                d = float(np.linalg.norm(np.subtract(c["pos"], sp["at"])))
                if d > tol:
                    if sp["t"] is None:
                        sp["t"], sp["r0"] = r["t"], r
                    sp["d"], sp["t_end"], sp["r1"] = max(sp["d"], d), r["t"], r
        for key in [k for k in spells if k not in live]:
            close(key, spells.pop(key))
    for key, sp in spells.items():
        close(key, sp)
    return out


def grounding(tel: list[dict], ground: float = 0.0, tol: float = 0.03) -> list[dict]:
    """Wheels of a grounded body touch the ground plane (first frame per wheel is reported)."""
    out, seen = [], set()
    for r in tel:
        for b, q in r.get("bodies", {}).items():
            if not _grounded(q):
                continue
            for w in q.get("wheels", []):
                dy = w["contact"][1] - ground
                if abs(dy) > tol and (b, w["id"]) not in seen:
                    seen.add((b, w["id"]))
                    out.append(_defect("grounding", r["t"], 2, f"{b} wheel {w['id']} {'floats' if dy > 0 else 'sinks'} {abs(dy) * 100:.0f} cm",
                                       "put the gear on the ground plane", body=b, **_frames(r)))
    return out


def dynamics(tel: list[dict], fps: float, default_accel: dict | None = None) -> list[dict]:
    """Acceleration within each body's limit; heavy bodies start and stop slowly. Rows are a
    frame apart, so a body is judged over each run of rows that report it (_spans)."""
    default_accel = default_accel or {"heavy": 3.0, "medium": 8.0, "light": 30.0}
    out = []
    bodies = sorted({b for r in tel for b in r.get("bodies", {})})
    for b in bodies:
        spans = _spans(tel, lambda r: b in r.get("bodies", {}))
        first = spans[0][0]["bodies"][b]
        lim = first.get("limits", {}).get("accel") or default_accel.get(first.get("mass", "medium"), 8.0)
        for rows in spans:
            if len(rows) < 3:
                continue
            pos = np.array([r["bodies"][b]["pos"] for r in rows], dtype=float)
            v = np.diff(pos, axis=0) * fps
            a = np.linalg.norm(np.diff(v, axis=0), axis=1) * fps
            for i, j in _runs(list(a > lim)):
                peak = float(a[i:j].max())
                kind = "jumps" if peak > 20 * lim else "accelerates too hard"
                out.append(_defect("dynamics", rows[i + 1]["t"], 3 if peak > 4 * lim else 2,
                                   f"{b} {kind}: {peak:.1f} m/s² against a limit of {lim:.1f}",
                                   "ease the speed in and out (minimum-jerk ramps); a heavy body needs seconds to stop",
                                   body=b, **_frames(rows[i + 1])))
    return out


def intersections(tel: list[dict]) -> list[dict]:
    """Bodies report bounding spheres [[x, y, z, r], ...] in world space; none may overlap."""
    out, seen = [], set()
    for r in tel:
        items = [(b, np.array(q["spheres"], dtype=float)) for b, q in r.get("bodies", {}).items() if q.get("spheres")]
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                (b1, s1), (b2, s2) = items[i], items[j]
                d = np.linalg.norm(s1[:, None, :3] - s2[None, :, :3], axis=2) - s1[:, None, 3] - s2[None, :, 3]
                if d.min() < 0 and (b1, b2) not in seen:
                    seen.add((b1, b2))
                    out.append(_defect("intersection", r["t"], 3, f"{b1} passes through {b2} by {-d.min():.2f} m",
                                       "separate the paths or delay one body", body=b1, **_frames(r)))
    return out


def barriers(tel: list[dict], rules: list[dict], fps: float | None = None) -> list[dict]:
    """{"body", "point", "axis": "x"|"y"|"z", "limit", "side": +1|-1, "until": t}: the point
    must stay on `side` of the limit until `until` (e.g. a nose behind the hold line).

    With fps, a row that gives its frame is at frame / fps: the rows' times are rounded to the
    microsecond, so frame 20 of a 60 fps film read as 0.333333 s, before a clearance at 20/60,
    and a crossing on the frame the clearance came broke the rule (GPT's review R14-F2)."""
    out = []
    ax = {"x": 0, "y": 1, "z": 2}
    for rule in rules:
        for r in tel:
            t = r["frame"] / fps if fps and "frame" in r else r["t"]
            if t >= rule.get("until", math.inf):
                break
            q = r.get("bodies", {}).get(rule["body"])
            if not q:
                continue
            p = q.get("points", {}).get(rule["point"], q["pos"])
            if (p[ax[rule["axis"]]] - rule["limit"]) * rule["side"] < 0:
                out.append(_defect("barrier", r["t"], 3, f"{rule['body']} {rule['point']} crosses {rule.get('name', 'the line')} "
                                   f"{abs(p[ax[rule['axis']]] - rule['limit']):.2f} m before {rule['until']:.2f}s",
                                   "stop earlier or move the clearance earlier", body=rule["body"],
                                   **({"frame": r["frame"]} if "frame" in r else {})))
                break
    return out


def _view(cam: dict) -> np.ndarray:
    d = np.subtract(cam["target"], cam["pos"]).astype(float)
    return d / (np.linalg.norm(d) + 1e-12)


def _one_way(name: str, pos: np.ndarray, view: np.ndarray, fov: np.ndarray) -> bool:
    """Whether the steps between these rows turn the same way each time, as one steady move does
    (GPT's review R18-F3): a travel along its line or bending by the same angle about one axis,
    a view turning round one circle in one sense, a zoom with one sign."""
    def unit(v):
        n = np.linalg.norm(v)
        return v / n if n > 1e-12 else None
    if name == "zoom":
        d = np.diff(fov)
        return bool((d > 0).all() or (d < 0).all())
    # the camera's place, or where it looks as a point on the unit sphere: a steady turn about
    # any axis moves that point round one circle, as an orbit moves the camera
    steps = [unit(d) for d in np.diff(view if name == "direction" else pos, axis=0)]
    if any(d is None for d in steps):
        return False
    bends = [float(np.degrees(np.arccos(np.clip(a @ b, -1, 1)))) for a, b in zip(steps, steps[1:])]
    if max(bends) < 5:
        return True                                             # along its line
    if max(bends) > 170 or max(bends) - min(bends) > 10:
        return False                                            # back, or bending unevenly
    axes = [unit(np.cross(a, b)) for a, b in zip(steps, steps[1:])]
    return all(a is not None for a in axes) and all(float(a @ b) > 0.9 for a, b in zip(axes, axes[1:]))


def camera(tel: list[dict], fps: float, min_height: float = 0.1, hold: float = 0.3,
           move_speed: float = 0.15, turn_rate: float = 1.0, zoom_rate: float = 0.5) -> list[dict]:
    """Camera above ground, no pops, one move at a time and then a hold.

    A frame's move components are translation (m/s), turning of the view direction (deg/s)
    and zoom (fov deg/s). Two large components together are a compound move (minor);
    a shot whose camera never holds still for `hold` seconds is noted (minor). Rows are a frame
    apart, so the moves are worked out over each run of rows that report the camera (_spans).
    """
    spans = _spans(tel, lambda r: "camera" in r)
    out = []
    # one row shows a camera below the ground: judged before the moves, which need rows on
    # either side, so a shot of one or two rows is judged too (GPT's review R14-F5)
    low = [r for rows in spans for r in rows if r["camera"]["pos"][1] < min_height]
    if low:
        out.append(_defect("camera_ground", low[0]["t"], 3, f"camera {low[0]['camera']['pos'][1]:.2f} m high, below the ground",
                           "raise the camera above the ground plane", **_frames(low[0])))
    if sum(len(rows) for rows in spans) < 3:
        return out
    popped, longest, moving = set(), 0, 0
    for rows in spans:
        if len(rows) < 2:
            continue
        pos = np.array([r["camera"]["pos"] for r in rows], dtype=float)
        view = np.array([_view(r["camera"]) for r in rows])
        fov = np.array([r["camera"].get("fov", 0.0) for r in rows], dtype=float)
        sp = np.linalg.norm(np.diff(pos, axis=0), axis=1) * fps
        turn = np.degrees(np.arccos(np.clip((view[1:] * view[:-1]).sum(1), -1, 1))) * fps
        zoom = np.abs(np.diff(fov)) * fps
        # a zoom is known only between two rows that both give the field of view: a row without
        # it is not a jump to 0
        known = np.array(["fov" in r["camera"] for r in rows])
        zoom_seen = np.where(known[1:] & known[:-1], zoom, np.nan)
        # pops: a speed spike against its neighbours (the first of each kind in the shot). The
        # first and last speeds of a run are judged against the neighbours on one side: a jump
        # on the frame before a row missing, or on the frame after it, is a jump between two rows
        # that report the camera, and skipping a run's ends missed it (GPT's review R13-F6). The
        # field of view is judged too: a cut in the focal length is a pop (GPT's review R15-F1)
        limit = {"position": move_speed, "direction": turn_rate, "zoom": zoom_rate}
        # over n frames: how far the camera ends from where it was n frames before, so a glitch on
        # one frame, or on two frames side by side, that comes back is seen as one
        def net(n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
            every = np.ones(len(rows) - n, dtype=bool)
            for j in range(n + 1):
                every &= known[j:len(rows) - n + j]
            return (np.linalg.norm(pos[n:] - pos[:-n], axis=1) * fps,
                    np.degrees(np.arccos(np.clip((view[n:] * view[:-n]).sum(1), -1, 1))) * fps,
                    np.where(every, np.abs(fov[n:] - fov[:-n]), np.nan) * fps)
        nets = {n: net(n) for n in (2, 3) if len(rows) > n}
        for kind, (series, name, unit) in enumerate(((sp, "position", "m/s"), (turn, "direction", "deg/s"),
                                                     (zoom_seen, "zoom", "deg/s of field of view"))):
            # rows k + 1 to k + n - 1 out and back: the speeds out and back, the first and the
            # last of the n from row k, each more than the camera moved over the n frames (a
            # steady move covers them all; a glitch of g on a move of v a frame gives g + v,
            # g - v and 2v)
            def back(k: int, n: int) -> bool:
                if n not in nets or k + n > len(series):
                    return False
                burst, far = series[k:k + n], nets[n][kind][k]
                return bool(np.isfinite(burst).all() and np.isfinite(far) and far < min(burst[0], burst[-1]))
            for i in range(len(series)):
                if name in popped:
                    break
                if not np.isfinite(series[i]):
                    continue
                nb = np.concatenate([series[max(0, i - 4):i], series[i + 1:i + 5]])
                nb = nb[np.isfinite(nb)]
                # a run of three rows has two speeds, each judged against the other, as the ends
                # of a longer run are judged against what they have (GPT's review R15-F2); a run
                # of two rows has one speed and nothing to judge it against
                jump = len(nb) >= 1 and series[i] > max(4 * np.median(nb), 3 * limit[name])
                # a glitch on one frame that comes back makes two jumps side by side, and in a
                # short run each was half of the other's neighbours, so neither stood out (GPT's
                # review R16-F1: 35, 90, 35, 35). Out and back, it is a pop where both of its
                # speeds are more than four times every other speed within four frames of it
                # Two glitches side by side ([0, 0, 1, -1, 0, 0] at 30 fps: 0, 30, 60, 30 and 0
                # m/s) make three jumps, each beside a larger one, and the frame out and back of
                # each pair goes on to the other glitch, not back (GPT's review R17-F1). So two
                # frames out and back are a pop too, where the speeds out and back are each more
                # than four times every other speed within four frames of them (a glitch held for
                # two frames, 0, 1, 1, 0, has no speed between them)
                # A camera turning or circling at one speed, faster than a quarter turn a frame,
                # also ends three frames nearer than each of them, and in a run of four rows no
                # other speed was there to judge it against: a steady spin was a pop (GPT's review
                # R18-F3). Three speeds out and back that are all within a tenth of each other are
                # one steady move, not a glitch, which goes out and back at unequal speeds (g, 2g,
                # g side by side; g, 0, g held)
                # one steady move: speeds within a tenth of each other, turning the same way at
                # each step (GPT's review R18-F3). The view turns about one axis, in one sense; a
                # travel keeps its line or bends by the same angle about one axis (an orbit); a
                # zoom keeps its sign. A flicker out and back at one speed (0, 1, 0, 1) reverses,
                # and a turn one way and then the other flips the axis: neither is steady
                burst = 0
                for n in (2, 3):
                    steady = n == 3 and i + n <= len(series) and np.isfinite(series[i:i + n]).all() \
                        and series[i:i + n].max() <= 1.1 * series[i:i + n].min() \
                        and _one_way(name, pos[i:i + n + 1], view[i:i + n + 1], fov[i:i + n + 1])
                    if not jump and not steady and back(i, n):
                        others = np.concatenate([series[max(0, i - 4):i], series[i + n:i + n + 4]])
                        others = others[np.isfinite(others)]
                        jump = min(series[i], series[i + n - 1]) > max(4 * others.max() if len(others) else 0.0, 3 * limit[name])
                        burst = n if jump else 0
                if jump:
                    popped.add(name)
                    size = f"{series[i:i + burst].max():.1f} {unit} for two frames" if burst == 3 else f"{series[i]:.1f} {unit} for one frame"
                    out.append(_defect("camera_pop", rows[i + 1]["t"], 3, f"camera {name} jumps ({size})",
                                       "interpolate the camera continuously across this frame", **_frames(rows[i + 1])))
        # the moves judge the zoom where it is known too: a row without the field of view read as
        # 0 made a zoom of the full field of view each side of it, so a camera travelling with fov
        # on every other row combined travel and zoom, and a still one never held (GPT's review
        # R16-F2). Between two rows that give it, the change is spread evenly over the frames
        # between them: taken as no zoom, a camera zooming 10 deg/s with fov on every other row
        # held still throughout (GPT's review R17-F5). Before the first row that gives it and
        # after the last, and in a run with none, nothing shows the lens move, and the camera is
        # judged on its travel and turn
        zoom = _spread_zoom(fov, known, fps)
        active = np.stack([sp > move_speed, turn > turn_rate, zoom > zoom_rate], 1)
        compound = active.sum(1) >= 2
        big = np.stack([sp > 4 * move_speed, turn > 4 * turn_rate, zoom > 4 * zoom_rate], 1).sum(1) >= 2
        for i, j in _runs(list(compound & big)):
            if (j - i) / fps >= 0.25:
                out.append(_defect("camera_compound", rows[i + 1]["t"], 1,
                                   f"camera combines {', '.join(n for n, a in zip(['travel', 'turn', 'zoom'], active[i]) if a)} for {(j - i) / fps:.1f}s",
                                   "one camera move at a time, then hold still", t_end=round(rows[j]["t"], 3),
                                   **_frames(rows[i + 1], rows[j])))
        still = [not a.any() for a in active]
        longest = max([longest] + [j - i for i, j in _runs(still)])
        moving += len(rows) - 1
    longest /= fps
    if longest < hold and moving / fps >= 2 * hold:
        out.append(_defect("camera_no_hold", spans[0][0]["t"], 1, f"camera never holds still for {hold}s (longest {longest:.2f}s)",
                           "end the move and hold, so the viewer can read the frame", **_frames(spans[0][0])))
    return out


def _spread_zoom(fov: np.ndarray, known: np.ndarray, fps: float) -> np.ndarray:
    """The zoom (deg/s of field of view) over each frame of a run: between two rows that give the
    field of view, their change over the frames between them; elsewhere 0."""
    out = np.zeros(len(fov) - 1)
    have = np.flatnonzero(known)
    for a, b in zip(have[:-1], have[1:]):
        out[a:b] = abs(fov[b] - fov[a]) / (b - a) * fps
    return out


def project(cam: dict, p, aspect: float) -> tuple[float, float, float]:
    """World point -> normalized screen (x right, y down, 0..1) and depth in front of the camera."""
    f = _view(cam)
    right = np.cross(f, UP)
    right /= np.linalg.norm(right) + 1e-12
    up = np.cross(right, f)
    d = np.subtract(p, cam["pos"]).astype(float)
    z = float(d @ f)
    if z <= 1e-6:
        return math.nan, math.nan, z
    th = math.tan(math.radians(cam["fov"]) / 2)
    x = float(d @ right) / (z * th * aspect)
    y = float(d @ up) / (z * th)
    return 0.5 + 0.5 * x, 0.5 - 0.5 * y, z


def screen_motion(tel: list[dict], body: str, aspect: float, end: bool, n: int = 4) -> float | None:
    """Horizontal screen velocity (frame widths per frame) of a body at a shot's start or end."""
    rows = tel[-n:] if end else tel[:n]
    xs = []
    for r in rows:
        q = r.get("bodies", {}).get(body)
        # a row without the field of view cannot be projected (GPT's review R17-F2)
        if not q or "camera" not in r or "fov" not in r["camera"]:
            return None
        x, _, z = project(r["camera"], q["pos"], aspect)
        if z <= 0:
            return None
        xs.append(x)
    return (xs[-1] - xs[0]) / (len(xs) - 1) if len(xs) >= 2 else None


def cut_continuity(a: list[dict], b: list[dict], subject: str | None, aspect: float, connect: bool = False,
                   min_speed: float = 0.002, tol: float = 0.08) -> list[dict]:
    """Checks at one cut from shot a to shot b. t is seconds from the start of shot b."""
    out = []
    if subject:
        va, vb = screen_motion(a, subject, aspect, True), screen_motion(b, subject, aspect, False)
        if va is not None and vb is not None and abs(va) > min_speed and abs(vb) > min_speed and va * vb < 0:
            out.append(_defect("screen_direction", 0.0, 2, f"{subject} moves {'right' if va > 0 else 'left'} before the cut "
                               f"and {'right' if vb > 0 else 'left'} after it",
                               "keep the camera on one side of the line of action, or show the turn"))
    ha, hb = a[-1].get("handoff"), b[0].get("handoff")
    if ha and hb:
        d = math.dist(ha["xy"], hb["xy"])
        if d > tol:
            out.append(_defect("connection", 0.0, 2, f"connecting shape '{hb.get('id', '')}' jumps {d:.2f} of the frame across the cut",
                               "end the outgoing shot where the incoming shot's shape begins"))
    elif connect:
        out.append(_defect("connection", 0.0, 1, "no connecting shape or movement declared across this cut",
                           "let a shape or movement at the end of one shot start the next"))
    return out


def typography(tel: list[dict], safe: tuple[float, float, float, float] = (0.06, 0.08, 0.94, 0.78),
               min_font: float = 0.018, frame_h: int | None = None) -> list[dict]:
    """Visible text inside the safe area (x0, y0, x1, y1) and large enough to read on a phone."""
    out, seen = [], set()
    for r in tel:
        for o in r.get("overlay", []):
            if o["opacity"] < 0.05 or not o["text"]:
                continue
            x0, y0, x1, y1 = safe
            if (o["x"] < x0 - 1e-3 or o["y"] < y0 - 1e-3 or o["x"] + o["w"] > x1 + 1e-3 or o["y"] + o["h"] > y1 + 1e-3) \
                    and ("safe", o["id"]) not in seen:
                seen.add(("safe", o["id"]))
                out.append(_defect("safe_area", r["t"], 2, f"text '{o['text'][:40]}' leaves the safe area",
                                   "keep type inside the area the player's buttons and captions do not cover", **_frames(r)))
            if frame_h and o["font_px"] < min_font * frame_h and ("size", o["id"]) not in seen:
                seen.add(("size", o["id"]))
                out.append(_defect("type_size", r["t"], 1, f"text '{o['text'][:40]}' is {o['font_px']:.0f}px, small on a phone",
                                   f"use at least {min_font * frame_h:.0f}px", **_frames(r)))
    return out


NEVER_DETECTORS = ("text that types itself", "fat outlined captions", "everything bouncing at once")


def never_list(tel: list[dict], never: list[str]) -> tuple[list[dict], list[str]]:
    """Detect the brief's NEVER items that telemetry can see. Returns (defects, items left to a person)."""
    out, manual = [], []
    wanted = {n.lower().strip() for n in never}
    if "text that types itself" in wanted:
        # Each caption's current run of growing text; a run is reported when it ends, so a
        # caption that types one line and then shows another is still caught. A run ends when
        # its caption is gone or hidden: a line set whole each time it appears is not typing.
        grow, typed = {}, []
        for r in tel:
            shown = {o["id"] for o in r.get("overlay", []) if o["opacity"] >= 0.05}
            for gone in [i for i in grow if i not in shown]:
                typed.append(grow.pop(gone))
            for o in r.get("overlay", []):
                if o["opacity"] < 0.05:
                    continue
                prev = grow.get(o["id"])
                if prev is not None and o["text"] != prev[0] and o["text"].startswith(prev[0]) and len(o["text"]) - len(prev[0]) <= 3:
                    grow[o["id"]] = (o["text"], prev[1] + 1, prev[2])
                elif prev is None or o["text"] != prev[0]:
                    if prev is not None:
                        typed.append(prev)
                    grow[o["id"]] = (o["text"], 0, r)
        for text, steps, r0 in sorted(typed + list(grow.values()), key=lambda g: g[2]["t"]):
            if steps >= 3:
                out.append(_defect("never", r0["t"], 2, f"text '{text[:40]}' types itself", "set the line whole; reveal it with a cut or a fade",
                                   **_frames(r0)))
    if "fat outlined captions" in wanted:
        for r in tel:
            hit = [o for o in r.get("overlay", []) if o["opacity"] > 0.05 and o["stroke_px"] >= max(2.0, 0.05 * o["font_px"])]
            if hit:
                out.append(_defect("never", r["t"], 2, f"outlined caption '{hit[0]['text'][:40]}'", "drop the outline; place type on a calm area",
                                   **_frames(r)))
                break
    if "everything bouncing at once" in wanted:
        for k in range(1, len(tel)):
            prev = {o["id"]: o for o in tel[k - 1].get("overlay", [])}
            pairs = [(prev[o["id"]], o) for o in tel[k].get("overlay", []) if o["id"] in prev and o["opacity"] > 0.05]
            moving = [o for p, o in pairs if not o.get("world") and _shift(p, o) > 1e-3]
            moving += _moving_world_text([(p, o) for p, o in pairs if o.get("world")], tel[k - 1], tel[k])
            if len(moving) >= 4:
                out.append(_defect("never", tel[k]["t"], 2, f"{len(moving)} text elements move at once", "move one thing at a time",
                                   **_frames(tel[k])))
                break
    for n in never:
        if n.lower().strip() not in NEVER_DETECTORS and n.lower().strip() != "purple glow":
            manual.append(n)
    return out, manual


def _shift(p: dict, o: dict) -> float:
    return math.dist((p["x"], p["y"]), (o["x"], o["y"]))


def _moving_world_text(pairs: list[tuple[dict, dict]], a: dict, b: dict, eps: float = 1e-3) -> list[dict]:
    """3D labels that move on screen by themselves. While the camera moves, labels in the
    world all move together; the part of their motion one scale and shift explain is the
    camera's, and only what is left counts. With the camera still, all motion counts."""
    ca, cb = a.get("camera"), b.get("camera")
    still = bool(ca and cb) and math.dist(ca["pos"], cb["pos"]) <= 1e-9 and \
        math.dist(ca["target"], cb["target"]) <= 1e-9 and ca.get("fov") == cb.get("fov")
    if still or len(pairs) < 2:
        # one label alone cannot be told from the camera, so it counts only when the camera is still
        return [o for p, o in pairs if still and _shift(p, o) > eps]
    P = np.array([(p["x"], p["y"]) for p, _ in pairs])
    Q = np.array([(o["x"], o["y"]) for _, o in pairs])
    dp, dq = P - P.mean(0), Q - Q.mean(0)
    var = float((dp ** 2).sum())
    s = float((dp * dq).sum()) / var if var > 1e-12 else 1.0
    left = np.linalg.norm(dq - s * dp, axis=1)
    return [o for (_, o), r in zip(pairs, left) if r > eps]


def _world_probes(cam: dict, aspect: float, n: int = 5, far: float = 1000.0, near_guess: bool = False) -> list[np.ndarray]:
    """Where a grid of rays from the camera meets the ground, or 1 km out, each kept between the
    camera's near and far planes: placed past a far plane of 0.6 m, every probe of a close-up was
    out of view, so a turning camera moved nothing and a frozen close-up was no stall (GPT's
    review R22-F2). With near_guess, each is placed as near as the scene could be, twice the near
    plane's depth: where the scene does not say where its still parts are, a close-up's moves
    show only there (GPT's review R23-F4, unsure_flags)."""
    f = _view(cam)
    near_plane, far_plane = _planes(cam)
    right = np.cross(f, UP)
    right /= np.linalg.norm(right) + 1e-12
    up = np.cross(right, f)
    th = math.tan(math.radians(cam["fov"]) / 2)
    o = np.asarray(cam["pos"], dtype=float)
    out = []
    for i in range(n):
        for j in range(n):
            sx, sy = (i + 0.5) / n * 2 - 1, (j + 0.5) / n * 2 - 1
            d = f + right * sx * th * aspect - up * sy * th
            d /= np.linalg.norm(d)
            t = -o[1] / d[1] if d[1] < -1e-6 else math.inf
            ahead = float(d @ f)                # depth along the view per metre along the ray
            lo, hi = 1.01 * near_plane / ahead, 0.99 * far_plane / ahead
            t = 2 * near_plane / ahead if near_guess else min(t, far)
            out.append(o + d * (min(max(t, lo), hi) if lo <= hi else (lo + hi) / 2))
    return out


def unsure_flags(tel: list[dict], aspect: float, width_px: int, min_px: float = 0.5) -> list[bool]:
    """Per frame: might the picture have moved, where moving_flags says it did not? The probes for
    the still world stand at the ground or 1 km out, within the clipping planes, and a scene's
    still parts may be much nearer: a camera moving 1 mm a frame past a square 0.2 m away moved
    the picture by 0.06 a frame, while the probes, 0.59 m out, moved less than half a pixel, so
    a frozen copy was no stall (GPT's review R23-F4). With the probes as near as the scene could
    be (twice the near plane), such a frame might have moved; where a row says where the still
    scene is (its "still" points), nothing is guessed. A turn moves near and far alike, so only
    a camera that travels is unsure."""
    sure = moving_flags(tel, aspect=aspect, width_px=width_px, min_px=min_px)
    near = moving_flags(tel, aspect=aspect, width_px=width_px, min_px=min_px, near_guess=True)
    told = [bool(r.get("still")) for r in tel]
    return [bool(n and not m and not (told[k] or (k and told[k - 1]))) for k, (m, n) in enumerate(zip(sure, near))]


def flash_frames(tel: list[dict], level: float = 0.3) -> set[int]:
    """Frames where a body reports a flashing light (beacon, strobe) at or above `level`.
    The picture checks expect a brightness jump into and out of such a frame."""
    out = set()
    for k, r in enumerate(tel):
        if any(q.get("flash", 0) >= level for q in r.get("bodies", {}).values()):
            out |= {k, k + 1}
    return out


def _fill_fov(tel: list[dict]) -> list[dict]:
    """The rows, with each camera that lacks a field of view given one from the rows of its shot
    that give it (see moving_flags). Rows are copied where they change, never changed in place."""
    shots: dict = {}
    for k, r in enumerate(tel):
        if "camera" in r:
            shots.setdefault(r.get("shot"), []).append(k)
    out = list(tel)
    for rows in shots.values():
        have = [k for k in rows if "fov" in tel[k]["camera"]]
        if not have or len(have) == len(rows):
            continue
        at = lambda k: float(tel[k].get("t", k))
        # one walk through the rows and the rows that give it, in order: searching the rows that
        # give it for each row that lacks it took 5.6 s for 16,000 rows (GPT's review R19-F6)
        j = 0                                   # have[j] is the first row at or after k that gives it
        for k in rows:
            while j < len(have) and have[j] < k:
                j += 1
            if j < len(have) and have[j] == k:
                continue
            a = have[j - 1] if j > 0 else None
            b = have[j] if j < len(have) else None
            if a is not None and b is not None:
                fa, fb = float(tel[a]["camera"]["fov"]), float(tel[b]["camera"]["fov"])
                ta, tb = at(a), at(b)
                w = (at(k) - ta) / (tb - ta) if tb != ta else 0.0
                fov = fa + (fb - fa) * w
            else:
                fov = float(tel[a if a is not None else b]["camera"]["fov"])
            out[k] = {**tel[k], "camera": {**tel[k]["camera"], "fov": fov}}
    return out


# library/stage.js's camera draws only what is 0.1 to 4000 m in front of it; telemetry gives its
# near and far planes, and a row without them is taken to have these (GPT's review R21-F2)
NEAR, FAR = 0.1, 4000.0


def _planes(cam: dict) -> tuple[float, float]:
    near, far = cam.get("near", NEAR), cam.get("far", FAR)
    ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    return (float(near) if ok(near) and near >= 0 else NEAR), (float(far) if ok(far) and far > 0 else FAR)


def _in_depth(z: float, near: float = 0.0, far: float = math.inf) -> bool:
    return math.isfinite(z) and z > 0 and near <= z <= far


def _in_frame(x: float, y: float, z: float, near: float = 0.0, far: float = math.inf) -> bool:
    """Whether a projected point shows in the picture: in front of the camera, between its near
    and far planes, and in its 0..1 frame, edge included."""
    return _in_depth(z, near, far) and math.isfinite(x) and math.isfinite(y) and 0 <= x <= 1 and 0 <= y <= 1


def moving_flags(tel: list[dict], eps: float = 1e-4, aspect: float | None = None, width_px: int | None = None,
                 min_px: float = 0.5, near_guess: bool = False) -> list[bool]:
    """Per frame: did anything move since the previous frame?

    With aspect and width_px (the width the picture checks decode at), "moved" means a
    visible move: some probe shifts at least min_px pixels on screen. Probes are each
    body's position and named points, and fixed world points where a grid of rays from the
    previous camera meets the ground or the far distance (dollies and turns). A jet creeping toward a distant lens moves in the world but not
    in the picture, so a held picture there is expected, not a stall. Without them, any
    move above eps metres counts. Rows of two shots (the film's telemetry names each row's
    shot) are not compared: what jumps at a cut is the cut, not motion (GPT's review R14-F1).
    A camera that does not give its field of view cannot be projected as it is: with it read as
    always there, the checks stopped with a KeyError (GPT's review R17-F2). Judged in the world
    instead, a zoom was no motion, so a picture frozen through a zoom whose rows gave the field
    of view only now and then held unreported (GPT's review R18-F1). So a row without it takes
    the field of view of its shot's rows that give it: between two of them, the change spread
    evenly over the time between, as physics.camera's moves take it; before the first and after
    the last, the nearest. Only a shot none of whose rows give it is judged in the world, where
    a body's named points count as its position does: judged by its origin alone, an arm whose
    tip moved held still (GPT's review R18-F1). On the screen, a probe shown in neither frame is
    no motion, even where it crosses the frame between them (GPT's reviews R19-F1 and R20-F2),
    and one that goes behind the camera or past a clipping plane from the picture, or comes into
    it from there, is motion (GPT's reviews R20-F1 and R21-F2).
    """
    tel = _fill_fov(tel)
    flags = [False]
    for k in range(1, len(tel)):
        a, b = tel[k - 1], tel[k]
        if a.get("shot") != b.get("shot"):
            flags.append(False)
            continue
        if aspect is None or width_px is None or "camera" not in a or "camera" not in b \
                or "fov" not in a["camera"] or "fov" not in b["camera"]:
            moved = False
            if "camera" in a and "camera" in b:
                moved |= math.dist(a["camera"]["pos"], b["camera"]["pos"]) > eps or math.dist(a["camera"]["target"], b["camera"]["target"]) > eps
            # a body's named points too, as the picture's probes take them: an arm whose
            # origin stays put moves its tip (GPT's review R18-F1)
            for bid, q in b.get("bodies", {}).items():
                p = a.get("bodies", {}).get(bid)
                if not p:
                    continue
                if math.dist(p["pos"], q["pos"]) > eps:
                    moved = True
                for name, xyz in q.get("points", {}).items():
                    if name in p.get("points", {}) and math.dist(p["points"][name], xyz) > eps:
                        moved = True
            flags.append(bool(moved))
            continue
        ca, cb = a["camera"], b["camera"]
        # the static world: where a 5x5 grid of rays from the previous camera meets the
        # ground (or 1 km out, for sky), kept between the camera's clipping planes; a dolly moves
        # these even when it moves no body. They stand for the still world, not for something
        # drawn, so they are judged by their move alone: a far plane changed from 4000 to 100 m
        # put the 1 km probes out of view and back, and three same pictures were a stall (GPT's
        # review R22-F2)
        # points of the still scene the scene reports (a row's "still"), drawn like a body's: with
        # them the checks know where the still world is, and need not guess (GPT's review R23-F4).
        # They take the place of the guessed probes: kept beside them, the guess on a near ground
        # moved where the scene's far plane, as reported, moved a hundredth of a pixel, and a scene
        # that drew every frame was given a major stall (GPT's review R24-F5)
        # both rows' still points, as each row gives those it shows: with the later row's alone, a
        # near point that left the frame after the first row was lost, and a frozen picture passed
        # (GPT's review R25-F8)
        still = list({tuple(map(float, w)): w for w in (a.get("still") or []) + (b.get("still") or [])}.values())
        pairs = [(w, w, False) for w in still] if still else \
            [(w, w, True) for w in _world_probes(ca, aspect, near_guess=near_guess)]
        for bid, q in b.get("bodies", {}).items():
            p = a.get("bodies", {}).get(bid)
            if not p:
                continue
            pairs.append((p["pos"], q["pos"], False))
            for name, xyz in q.get("points", {}).items():
                if name in p.get("points", {}):
                    pairs.append((p["points"][name], xyz, False))
        height_px = width_px / aspect
        shift = 0.0
        (na, fa), (nb, fb) = _planes(ca), _planes(cb)
        for pa, pb, still in pairs:
            xa, ya, za = project(ca, pa, aspect)
            xb, yb, zb = project(cb, pb, aspect)
            if still:
                if za <= 0 or zb <= 0 or math.isnan(xa) or math.isnan(xb) or not (_in_frame(xa, ya, za) or _in_frame(xb, yb, zb)):
                    continue
                shift = max(shift, math.hypot((xb - xa) * width_px, (yb - ya) * height_px))
                continue
            if not (_in_depth(za, na, fa) and _in_depth(zb, nb, fb)) or math.isnan(xa) or math.isnan(xb):
                # one end behind the camera or past a clipping plane, the other in the picture:
                # the point came into view or left it, which changes the picture. Skipped, a
                # subject that stepped behind the camera and back hid three same pictures (GPT's
                # review R20-F1), and so did one that came nearer than the near plane (R21-F2)
                if _in_frame(xa, ya, za, na, fa) != _in_frame(xb, yb, zb, nb, fb):
                    shift = math.inf
                continue
            # a point shown in neither frame moves nothing in either picture: a named point 90 m
            # out of the frame moving 1 m a frame made three same pictures a stall (GPT's review
            # R19-F1). A frame is a moment, with no blur from the move between, so a point that
            # crosses the frame between two frames, shown in neither, is no motion either (GPT's
            # review R20-F2). A move that starts or ends in the frame still counts.
            if not (_in_frame(xa, ya, za, na, fa) or _in_frame(xb, yb, zb, nb, fb)):
                continue
            shift = max(shift, math.hypot((xb - xa) * width_px, (yb - ya) * height_px))
        flags.append(shift >= min_px)
    return flags
