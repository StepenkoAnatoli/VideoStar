"""Watch the rendered film, not single frames.

Every frame can look right while the motion still feels wrong. These checks read the
encoded video:

- cadence: in each tile of the picture, how often the content actually changes. Motion
  that updates on only 24 of 60 frames (the stutter Kundel's agent caught in a piano
  shot) shows a regular pattern of held frames inside moving material.
- stalls: the whole picture holds while the telemetry says something moved, which means
  a frame was captured before the scene finished drawing.
- pops: a single-frame jump in picture change that is not at a cut.
- flicker: global brightness pumping (V38's measure).

The video is decoded as Y, U and V (frames()). Cadence and stalls watch all three, since a
coloured shape can move over a picture of one brightness: stalls by the most any plane
changes, cadence in each plane on its own, since colour moving on every frame must not hide
a brightness that steps; cadence measures what changes in a tile apart from the change most of
its pixels share, and apart from a gain and an offset of them where they explain it better than
motion does (an exposure or a contrast changing over a still texture), since a fade, a dip to a colour or a light ramping changes a tile's pixels together a level at
a time, and the encoder holds such a slow change for a frame and catches it up, which is not
motion. Pops and flicker watch the brightness (Y) alone. Frames are an (n, h, w) array of one plane, or a tuple of such arrays,
one for each plane, whose sizes may differ (frames() gives Y whole and U and V at half size). Thresholds are relative to each tile's own motion, so slow and fast
material are judged on the same terms. Times are in seconds from the start of the video.
"""
from __future__ import annotations
import subprocess
import numpy as np
from videostar import qc


def tile_edges(size: int, parts: int, full: int | None = None) -> list[int]:
    """Where tiles start along one side of a plane of `size` pixels split into `parts`, and where
    the last ends: every pixel is in a tile, the tiles as near the same size as can be. A plane at
    half size (size == ceil(full / 2), as U and V are to Y) has exactly half the edges of the
    full one, so the planes' tiles cover the same parts of the picture; the full plane's edges
    are on even pixels for it. Dropping the rows left after whole tiles left the bottom four of
    a short preview's 284 unwatched (GPT's review R10-F5)."""
    half = (full + 1) // 2 if full and size != full else (size + 1) // 2
    edges = [int(k * half / parts + 0.5) for k in range(parts + 1)]
    if not full or size == full:
        edges = [min(size, 2 * e) for e in edges]
    edges[-1] = size
    return edges


def _flow(dc: np.ndarray, g: tuple[np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """What motion leaves of a tile's change, and the motion: dc is the change with its mean taken
    away, (..., pixels), and g the gradients across and down the picture at the pixels, the
    mean of the two frames'. The motion is the one shift (vx, vy), in pixels, that best gives the
    change as the picture moving, d = a - vx gx - vy gy (least squares over the tile, with an
    offset; to first order a shift of the picture, and to second order with the mean gradient).
    A tile whose edges run one way gives no motion along them, and fits only across them."""
    gx = g[0] - g[0].mean(axis=-1, keepdims=True)
    gy = g[1] - g[1].mean(axis=-1, keepdims=True)
    sxx, syy, sxy = (gx * gx).mean(-1), (gy * gy).mean(-1), (gx * gy).mean(-1)
    sxd, syd = (gx * dc).mean(-1), (gy * dc).mean(-1)
    lam = 1e-3 * (sxx + syy) + 1e-12
    det = (sxx + lam) * (syy + lam) - sxy * sxy
    vx = -((syy + lam) * sxd - sxy * syd) / det
    vy = -((sxx + lam) * syd - sxy * sxd) / det
    left = np.abs(dc + vx[..., None] * gx + vy[..., None] * gy).mean(axis=-1)
    return left, np.stack([vx, vy], axis=-1)


def _measure(t: np.ndarray, g: tuple[np.ndarray, np.ndarray], photometric: float,
             share: bool) -> tuple[np.ndarray, np.ndarray | None, np.ndarray, np.ndarray]:
    """tile_diffs for tiles of one size: t is (frames, ..., pixels of a tile), and g the gradients
    of each pair of frames (_flow), (frames - 1, ..., pixels) each."""
    p, d = t[:-1], np.diff(t, axis=0)
    med = np.abs(d - np.median(d, axis=-1, keepdims=True)).mean(axis=-1)
    pc = p - p.mean(axis=-1, keepdims=True)
    dc = d - d.mean(axis=-1, keepdims=True)
    var = (pc * pc).mean(axis=-1, keepdims=True)
    # d = a + b p: the later frame (1 + b) p + a, which no exposure or contrast turns to its
    # negative, so 1 + b >= 0; a 2-level pattern jumping most of its period would fit as one
    slope = np.maximum((pc * dc).mean(axis=-1, keepdims=True) / np.where(var > 1e-10, var, np.inf), -1.0)
    gain = np.abs(dc - slope * pc).mean(axis=-1)
    moved, vel = _flow(dc, g)
    out = np.where((gain <= photometric * med) & (gain <= moved), gain, med)
    shifts = (med > 0) & (moved <= photometric * med)
    if not share:
        return out, None, vel, shifts
    # pixels of one level put in the worst order, falling: a hard edge that moves changes some
    # of them and not others, and must not read as in order
    later = t[1:]
    order = np.lexsort((-later, p), axis=-1)
    tone = np.abs(np.take_along_axis(later, order, axis=-1) - np.sort(later, axis=-1)).mean(axis=-1)
    left = np.where(med > 0, tone / np.where(med > 0, med, 1.0), np.nan)
    # a shift that gives at least half the change, and more of it than a gain does, is motion
    return out, np.where(shifts & (moved < gain), np.maximum(left, 1.0), left), vel, shifts


def tile_diffs(fr: np.ndarray, grid: tuple[int, int], chunk: int = 120, photometric: float = 0.5,
               share: bool = False, full: tuple[int, int] | None = None):
    """How much each tile changes between consecutive frames, in one plane, (n-1, gy, gx): the
    mean absolute difference after taking away the difference most of the tile's pixels share
    (its median), or, where a gain and an offset leave at most `photometric` (half) of that and
    less than motion does (_flow), what they leave. With share, also how much of each change is not a change of tone (below):
    what is left over the first measure, in each tile and frame (NaN where nothing changes), the
    tile's shift ((n-1, gy, gx, 2), _flow) and whether it gives at least `photometric` of the
    change.
    The tiles cover the whole plane (tile_edges); full is the (height, width) of the full-size
    plane a half-size one belongs to, so their tiles cover the same parts of the picture.
    Worked out a chunk of frames at a time; the frames themselves are held whole (frames()).

    A change slower than one 8-bit level a frame (a fade, a dip to a colour, a light ramping)
    shows in 8-bit video as one level on some frames and none on the others, and the encoder,
    to save bits, leaves a block changing slowly, plain or textured, as it was for a frame and
    then catches it up by two or three levels. Every pixel of the tile takes that step
    together, so it reads, measured whole, as motion that holds on the frames between:
    stepping where nothing is held. Taking away the shared step leaves a light moving over the
    tile, or a texture's motion, which change some pixels and not others. The stall measure
    (held_change) likewise takes away the whole frame's median.

    A change of exposure or contrast over a still texture (a fade that multiplies the picture)
    changes light pixels more than dark ones, so no shared step takes it away, and the encoder
    steps it as it steps a fade: a checkerboard fading by multiplying read as stepping in 22
    tiles (GPT's review R10-F2). So a gain and an offset of the earlier frame's pixels are
    fitted to the change (least squares, the gain never turning the picture to its negative)
    and taken away where they explain at least half of it and explain it better than motion
    does (_flow, the one shift of the tile that best gives the change). A hard edge or a fine
    texture moving is no gain of the picture before it, but a soft edge, a ramp or a smooth
    texture moving within a tile nearly is: its change follows its level, as a gain's does, and
    taken away it read as no motion, so a soft horizon held every other frame was not found
    (the breaker's review of 981f6d7). A shift gives such a change more closely than a gain
    does, and leaves a still picture fading nearly whole. A moving picture under a fade is
    measured apart from the fade on the frames where the motion holds. Where what the tile's
    shared step leaves is about a level, as it is of an edge 12 px soft moving 2 px a frame,
    both fits leave the 8-bit rounding, and nothing tells the edge from a fade.

    A change of tone that is not a gain and an offset (a curve, a gamma, highlights that clip)
    is not taken away. Like any change of tone of a still picture it keeps the order of the
    tile's pixels, the later frame a rising function of the earlier one, and the share says
    how far it is from that: how far the later frame's pixels, put in the order of the earlier
    frame's, are from being in order (their mean difference from the later pixels sorted; pixels
    of one level put in the worst order), over the first measure. Motion carries values to other
    pixels and leaves about 1; a change of tone leaves only the encoder's noise. A soft light,
    a ramp, or a texture whose features are larger than the tile, moving, keeps much of its
    order too. Where a shift of the tile (_flow) gives at least `photometric` (half) of the
    change, and more of it than a gain and an offset do, the change is motion, and its share is
    at least 1: a sine grating drifting a quarter of a pixel a frame, updated 15 times a second
    in 60 fps, read as stepping in 64 tiles, all of them uncertain (the breaker's review of
    981f6d7). Where no shift gives it, nothing tells it from a change of tone, so the share is
    not taken away: the cadence calls stepping whose moving frames keep their order uncertain.
    Over a soft edge, a glow or a sky falling away, a curve moves each level to where a shift of
    the picture would move it, so a shift gives the change, and it is taken for motion: nothing
    in one tile tells the two apart (the breaker's review of 5eb11d4).

    A change that is the same over most of a tile is not judged here, and nothing in the
    decoded video tells it apart from the encoder's holds: a soft light, a glow or a shadow
    that moves most of a tile together, or a pan over a smooth gradient, is not found held.
    Judging the whole change where a tile is not plain found them, and read a textured
    picture fading slowly as stepping in nearly every tile (EVALUATION.md section 15)."""
    n, h, w = fr.shape
    gy, gx = grid
    ys = tile_edges(h, gy, full[0] if full else None)
    xs = tile_edges(w, gx, full[1] if full else None)
    widths = {xs[j + 1] - xs[j] for j in range(gx)}
    out = np.empty((max(0, n - 1), gy, gx), np.float32)
    left = np.empty((max(0, n - 1), gy, gx), np.float32)
    vel = np.zeros((max(0, n - 1), gy, gx, 2), np.float32)
    shifts = np.zeros((max(0, n - 1), gy, gx), bool)
    for a in range(0, n - 1, chunk):
        b = min(n - 1, a + chunk)
        part = fr[a:b + 1]
        # gradients over the whole plane, so a tile's edge pixels see their neighbours
        dy, dx = np.gradient(part, axis=(1, 2)) if h > 1 and w > 1 else (np.zeros_like(part),) * 2
        pairs = ((dx[:-1] + dx[1:]) / 2, (dy[:-1] + dy[1:]) / 2)
        for y in range(gy):
            band = part[:, ys[y]:ys[y + 1]]
            grads = [q[:, ys[y]:ys[y + 1]] for q in pairs]
            if len(widths) == 1:      # a band's tiles all one size: measured together
                cw = next(iter(widths))
                tiles = lambda q: q.reshape(len(q), q.shape[1], gx, cw).transpose(0, 2, 1, 3).reshape(len(q), gx, -1)
                o, l, vel[a:b, y], shifts[a:b, y] = _measure(tiles(band), [tiles(q) for q in grads], photometric, share)
                out[a:b, y] = o
                if share:
                    left[a:b, y] = l
                continue
            for x in range(gx):
                tile = lambda q: q[:, :, xs[x]:xs[x + 1]].reshape(len(q), -1)
                o, l, vel[a:b, y, x], shifts[a:b, y, x] = _measure(tile(band), [tile(q) for q in grads], photometric,
                                                                  share)
                out[a:b, y, x] = o
                if share:
                    left[a:b, y, x] = l
    return (out, left, vel, shifts) if share else out


def _turns(pos: np.ndarray | None, vel: np.ndarray, shifts: np.ndarray, a: int, b: int, pa: int, nb: int) -> bool:
    """Whether the held run [a, b) of one tile's changes in a window is the turn of a swing: a
    shift of the tile gives the change just before it and the one just after (vel and shifts,
    from tile_diffs), the two shifts point more than 120 degrees apart, and on each side the
    motion runs on more than one frame (the changing frames before the run start at pa, those
    after it end at nb) or meets the window's edge or a cut (pos), past which nothing is known.

    A picture updated at half the video's rate or less moves on one frame and holds the next,
    and that is stepping wherever its motion turns: a soft texture shaking 5 times a second, its
    position updated 15 times a second in 30 fps video and encoded as the renderer encodes,
    stepped in 3 tiles of 64 when only the direction was asked (the breaker's review of
    5eb11d4). Smooth motion of more than about four and a half frames a cycle moves on two
    frames or more between its turns, however its frames fall on them; faster, it can hold at
    the turns either side of a single moving frame, as a stepped picture does, and that is
    counted. Asking instead that the change slow into the run took a smooth shake of six
    frames a cycle for stepping, in up to 64 tiles, where the frame before its turn changes as
    much as the one before it, or more (the breaker's review of bf0e98e). A picture stepped
    above half the rate moves on runs of frames too, so its holds where the motion turns back
    are taken for turns, and it is found from its holds mid-motion. A shift too far for the fit
    to give gives no turn."""
    if not (shifts[a - 1] and shifts[b]):
        return False
    gap = lambda i, j: pos is not None and pos[j] - pos[i] != 1
    before = a - 1 == 0 or gap(a - 2, a - 1) or pa <= a - 2
    after = b + 1 == len(shifts) or gap(b, b + 1) or b + 1 < nb
    if not (before and after):
        return False
    u, w = vel[a - 1], vel[b]
    return float(u @ w) < -0.5 * float(np.linalg.norm(u) * np.linalg.norm(w))


def _slows(vel: np.ndarray, shifts: np.ndarray, a: int, b: int, keep: float = 0.1, fall: float = 0.75,
           change: np.ndarray | None = None) -> bool:
    """Whether the held run [a, b) of one tile's changes in a window is motion slowing down and
    speeding up again, and not a hold. A shift of the tile gives the change just before the run
    and the one just after it (vel and shifts, from tile_diffs), and either each held frame's
    shift points within 60 degrees of both and is at least keep (a tenth) of the smaller, or the
    motion eases into the run and out of it: the two point within 60 degrees of each other, the
    shift before the run is at most `fall` (three quarters) of the one before that, the shift
    after it at most `fall` of the one after that, all four the same way (where no shift gives
    the frame further out, motion too fast for the fit, its change, `change`, against the near
    frame's, as fast motion changes a tile more; a side past a cut or the window's edge is not held
    against it); from the frame before the run to the frame after it the speed falls to a single
    least and rises again, give or take keep of the motion either side; no held frame's shift
    points back against them; and the run stands still (moves along them by less than keep of
    the slower) on at most half its frames, or on one.

    Smooth motion that eases, a camera or an object slowing and speeding up again without
    turning back, can change by less than hold_ratio of its typical change on its slowest
    frames, which then read as held: a texture moving 90 px a second, slowing five times a
    second to 0.14 px a frame in 60 fps video, stepped in 64 tiles at 50 fps (GPT's review
    R11-F2). The shift still gives those frames, in the direction the motion keeps, and a held
    frame's shift is taken as the fit gives it, even where it leaves more than half the change:
    at a tenth of a pixel the 8-bit rounding is much of what changes. But how small the slowest
    frame is depends on where the frames fall on the ease: sampled half a frame later, the same
    motion moves 0.28, 0.09 and 0.28 px on its three held frames between frames of 0.8, the
    middle one at a ninth, and x264 holds it outright (a shift of 0), so the same easing
    stepped in 5 to 64 tiles at 45 to 51 fps (GPT's review R12-F3). What tells it from a
    picture held is the motion around the run: smooth motion slows over frames into it (1.5,
    then 0.8 px a frame) and speeds up over frames out of it, where a picture updated at half
    the frame rate or less holds on the frame before each update, and one updated faster moves
    by about as much on each frame it moves. A picture updated above half the frame rate whose
    updates themselves shrink by a quarter from one to the next, around a hold, is taken for
    slowing there. A held frame whose change is a shift far smaller than the motion either
    side, in motion that does not ease into it, or that points elsewhere, is still a hold.

    Easing into a run does not make a picture repeated in it motion: a grating moved 3, 1, 0, 0,
    0, 0, 1 and 3 px a frame, which shows each picture it reaches four times, eased into every
    run and was not found raw, and through x264 in one tile or none, and with three or two
    repeats it was found in 8 of the 32 tiles it steps in, in one second of two (GPT's review
    R13-F1). A run that stands still on more than half its frames is held. Smooth easing
    measured raw moved on at least half of every run's frames; x264 holds more of some runs
    outright, and of 480 smooth easings through it, one more now steps, in one tile at 46 fps: a
    grating at 60 fps easing 3.5 times a second by 0.999, nearly to a stop. One frame standing
    still between frames that ease into it is still taken for slowing, since x264 holds the
    slowest frame of smooth easing outright (R12-F3), so a picture repeated once in motion that
    eases into it is not found."""
    if not (shifts[a - 1] and shifts[b]):
        return False
    u, w = vel[a - 1], vel[b]
    nu, nw = float(np.linalg.norm(u)), float(np.linalg.norm(w))
    if all(float(np.linalg.norm(vel[i])) >= keep * min(nu, nw)
           and float(vel[i] @ u) >= 0.5 * float(np.linalg.norm(vel[i])) * nu
           and float(vel[i] @ w) >= 0.5 * float(np.linalg.norm(vel[i])) * nw for i in range(a, b)):
        return True
    if float(u @ w) < 0.5 * nu * nw:
        return False

    def eases(out: int, near: int) -> bool:
        # the motion a frame further out is faster, the same way; past the window's edge (or a
        # cut, where _held's shot ends) nothing is known, and it is not held against the run
        if out < 0 or out >= len(vel):
            return True
        if not shifts[out]:
            return change is not None and change[near] <= fall * change[out]
        m, n = float(np.linalg.norm(vel[out])), float(np.linalg.norm(vel[near]))
        return n <= fall * m and float(vel[out] @ vel[near]) >= 0.5 * m * n

    if not (eases(a - 2, a - 1) and eases(b + 1, b)):
        return False
    # one dip: from the frame before the run to the frame after it the speed falls to its least
    # and then rises, give or take keep of the motion either side; a picture updated faster than
    # half the rate holds, moves a little and holds again where its motion is slowest
    sp = np.linalg.norm(vel[a - 1:b + 1], axis=1)
    k, tol = int(np.argmin(sp)), keep * min(nu, nw)
    if np.any(np.diff(sp[:k + 1]) > tol) or np.any(np.diff(sp[k:]) < -tol):
        return False
    way = u / nu + w / nw
    way /= float(np.linalg.norm(way))
    # smooth motion easing into the run still moves on at least half its frames, by more than
    # keep of the motion either side; a picture repeated in the run stands still on more of them
    # (GPT's review R13-F1: a grating moved 3, 1, 0, 0, 0, 0, 1 and 3 px a frame eased into four
    # repeats, and was not found raw, and through x264 in one tile or none)
    along = [float(vel[i] @ way) for i in range(a, b)]
    if sum(s < keep * min(nu, nw) for s in along) > max(1, (b - a) // 2):
        return False
    return all(s >= -keep * min(nu, nw) for s in along)


def _held(v: np.ndarray, hold_ratio: float, min_motion: float, max_run: int, min_cycles: int = 3,
          vel: np.ndarray | None = None, shifts: np.ndarray | None = None) -> tuple[float, np.ndarray | None]:
    """For one tile's changes in one shot of a window, all of consecutive frames: the held
    fraction, or 0 if the tile does not step there, and which frames move (None where too few
    change to judge). The shot's ends are a cut or the window's edge, past which nothing is
    known (_turns).

    A frame moves when its change exceeds half the tile's typical moving change in the shot, and
    is held when its change is below hold_ratio x that. Each shot of a window is judged on its own
    (_stepping): a shot moving fast beside one stepped at a lower rate set the typical change of
    the whole window, and the stepped shot's updates fell under the moving line, some under the
    hold line, so its holds had no moving frame beside them: a grating stepped at 30 fps in 60 fps
    video after a cut was found in 64 tiles after a still shot and in none after a fast pan (GPT's
    review R12-F2). The tile steps where runs of held frames, each at most max_run frames, lie
    between changing frames, at least min_cycles times, with a moving frame among the changing
    frames on each side: a picture updated at a lower rate moves, holds, moves and holds again,
    however few frames it moves on (12 of 60, 24 of 120). One pause, an object that stops, or a
    light that switches once, is not stepping. A run never joins the frames either side of a cut,
    and each shot's runs are counted on their own: three shots cut together, each with one pause,
    are not stepping (GPT's review R11-F3). The held fraction is h / (h + m), with h the frames in
    the runs counted and m the frames where the tile changes: before each run counted, back to the
    run before it (a hold taken for the turn of a swing, below, or for motion slowing, _slows, is
    change), n cycles of an update and a held run; and any other stretch of change in the shot
    (after its last run counted, or before a hold not counted) that is longer than its cycles'
    changes (their median) by more than a frame. A picture updated at a lower rate holds
    throughout the time it moves, and changes for about the same few frames before each hold, so
    steady stepping reads as it did; motion that goes on changing for longer, after holds bunched
    in part of the window, moved there without holding. x264 in FFmpeg 7.1.6 held a faint texture
    panning on every frame of 60 fps video on three frames bunched early in a second (7, 12 and
    17) and on none after, in some tiles: counted with only the changes just before them, those
    three read as a hold in six frames, stepping in 26 tiles at 49 fps (GPT's review R11-F4). So
    stepping for only part of a shot's time in the window, where the tile moves on every frame for
    the rest, reads at the rate over the whole time it moves: a picture updated 30 times a second
    for a third of a second in 60 fps video, then on every frame, reads about 50 fps, and held on
    every fifth frame for half a second it is not found, as the encoder's bunched holds are not.

    A run that is the turn of a swing is not counted (_turns): smooth motion that swings back and
    forth slows to nothing at each turn, and a frame or two there change by less than hold_ratio
    of the rest. A texture swinging 2.5 times a second read as stepping in 64 tiles at 50 fps in
    60 fps video, and at 2 to 4 swings a second in 24, 25, 30 and 48 fps alike (the breaker's
    review of 981f6d7)."""
    if int((v > min_motion).sum()) < min_cycles + 1:
        return 0.0, None
    typical = float(np.median(v[v > min_motion]))
    mov = v > max(min_motion, 0.5 * typical)
    hold = v < hold_ratio * typical
    cut = np.flatnonzero(np.diff(hold.astype(np.int8))) + 1
    segs = list(zip(np.r_[0, cut], np.r_[cut, len(v)]))     # alternately held and changing
    kind = np.where(hold, 0, 1)       # 1 changes, 2 a held run counted, 0 any other hold
    for j in range(1, len(segs) - 1):
        (pa, pb), (a, b), (na, nb) = segs[j - 1], segs[j], segs[j + 1]
        if not (hold[a] and b - a <= max_run and mov[pa:a].any() and mov[b:nb].any()):
            continue
        if vel is not None and (_turns(None, vel, shifts, a, b, pa, nb) or _slows(vel, shifts, a, b, change=v)):
            kind[a:b] = 1             # the turn of a swing, or motion slowing: it changes
            continue
        kind[a:b] = 2
    held, parts, tails, run = 0, [], [], 0
    for c in kind:
        if c == 1:
            run += 1
        elif c == 2:
            held += 1
            if run:                   # the first frame of a counted run
                parts.append(run)
            run = 0
        elif run:
            tails.append(run)
            run = 0
    tails.append(run)
    if len(parts) < min_cycles:
        return 0.0, mov
    return held / (held + sum(parts) + sum(t for t in tails if t > np.median(parts) + 1)), mov


def _stepping(dif: np.ndarray, left: np.ndarray, vel: np.ndarray, shifts: np.ndarray, fps: float,
              hold_ratio: float, min_motion: float, window: float, min_hold_fraction: float, cut_frames: set[int],
              max_hold: float, photometric: float) -> dict[tuple[int, int], tuple[list[int], dict]]:
    """For one plane's tile differences, the share a change of tone leaves of them and the tiles'
    shifts (tile_diffs): each shot of each window, its changes and, for each tile that steps
    there, its held fraction and whether its moving frames are mostly a change of tone (the median
    share below photometric), {(window start, the shot's first change): (changes, {(y, x): (held
    fraction, uncertain)})}.

    A window's shots are the runs of its changes that no cut breaks (the change into a cut frame
    is no change of the picture), and each is judged on its own (_held), with its own held
    fraction and line (min_hold_fraction), and its own certainty: what one shot shows is not
    pooled with another's. A shot stepping at 30 fps for 10 frames, beside 50 frames moving on
    every frame but three, was found alone and not beside them, since the window's fraction took
    in both (GPT's review R13-F2); and a shot stepping for certain read as uncertain where the
    next shot's change of tone stepped in the same tiles (R13-F3)."""
    n = len(dif)
    win = max(4, int(round(window * fps)))
    max_run = max(1, int(round(max_hold * fps)))
    out = {}
    # every window of win changes, and the part of one left at the end, however short: a window
    # that started only with more than half of one left skipped the last 23 changes of 84 frames
    # at 60 fps, and a shot stepping in them (GPT's review R13-F7)
    for s in range(0, n, win):
        idx = [i for i in range(s, min(n, s + win)) if (i + 1) not in cut_frames]
        bounds = [0, *(np.flatnonzero(np.diff(idx) != 1) + 1), len(idx)]
        for a, b in zip(bounds[:-1], bounds[1:]):
            part = idx[a:b]
            if len(part) < 4:
                continue
            hits = {}
            for y in range(dif.shape[1]):
                for x in range(dif.shape[2]):
                    frac, mov = _held(dif[part, y, x], hold_ratio, min_motion, max_run,
                                      vel=vel[part, y, x], shifts=shifts[part, y, x])
                    if frac >= min_hold_fraction:
                        hits[(y, x)] = (frac, bool(np.nanmedian(left[part, y, x][mov]) < photometric))
            out[(s, part[0])] = (part, hits)
    return out


def cadence(fr: np.ndarray | tuple, fps: float, grid: tuple[int, int] | None = None, hold_ratio: float = 0.2,
            min_motion: float = 0.004, window: float = 1.0, min_hold_fraction: float = 0.15,
            cut_frames: set[int] | None = None, max_hold: float = 1 / 6,
            photometric: float = 0.5) -> list[dict]:
    """Find moving regions whose picture updates at a lower rate than the video.

    The video is judged a window at a time, the last window whatever is left at the end, and
    each shot in a window (the frames between its cuts) on its own (_stepping). In each tile and shot of a window, a frame "moves" when its
    change exceeds half the tile's typical moving change, and is "held" when its change is below
    hold_ratio x that typical change.
    A tile steps where runs of held frames, each at most max_hold seconds (1/6 s: updates
    down to about 5 a second), lie between moving frames at least three times in one shot in
    the window (_held), so an object that stops, one pause, or a light that switches once, is
    not stepping, nor are pauses in shots cut together. With h held frames in those runs and m
    the frames around them where the picture changes (_held), the effective update rate is
    fps x m / (m + h): motion updated on 24 of 60 frames reads 24 fps,
    on 12 of 60 reads 12 fps, on 24 of 120 reads 24 fps; 24 of 30 frames reads 24 fps (held
    fraction 0.2). The held fraction must also be at least min_hold_fraction (0.15) in the shot,
    so a picture updated on more than about 85% of the frames is not found. A hold at the start
    or end of a shot's part of the window is not counted, nor are the changes after the last counted hold unless they run
    longer than a cycle's, so near the line it depends on where the holds fall in the window:
    over every phase of the updates, a soft texture
    updated on 24 or 25 of 30 frames, 42 of 50 or 45 or 48 of 60 was found in every second; 51
    of 60 in 108 of 120 seconds and 102 of 120 in 228 of 240; 26 of 30 in 20 of 60, 43 of 50 in
    30 of 100 and 103 of 120 in 25 of 240; 24 of 25 (24 fps animation in 25 fps video) and 52 of
    60 in none (GPT's reviews R11-F6 and R12-F7). A frame repeated now and then, a second or so
    apart, is no lower update rate this can tell from the encoder's holds, and is not a stall
    (stalls: a whole picture held two frames or more); finding it would need a check of its
    own. A light that blinks, or anything that moves and pauses in turn, three times
    or more in a second with pauses no longer than max_hold, reads as stepping too; a hold where
    the motion turns back between runs of changing frames, as smooth motion swinging back and
    forth does at each turn, does not (_turns), nor does one where smooth motion only slows and
    speeds up again: a shift still gives each of its frames in the direction the motion keeps, or
    the motion eases into it over frames and out of it again (_slows). A picture updated at half
    the rate or less, which moves on one frame and holds the next, steps wherever it turns, as a
    stepped shake does.

    With several planes, each is judged on its own, on the same tiles of the picture, and a
    tile steps in a shot of a window when it steps there in any plane: at the largest held
    fraction of the planes where it steps for certain, or, where it is uncertain in every plane,
    at the largest of them, uncertain. An uncertain plane does not lend its rate to a certain one,
    nor an uncertain tile to the shot: where any tile steps for certain, the shot's held fraction
    (the median of its tiles'), its rate and "where" (the six tiles that hold most) are those of
    the tiles that step for certain, and of all its tiles only where none does.
    Taking the largest change of the planes first would let colour that moves on every frame
    fill in the frames where the brightness holds, and the stepping would not be seen.

    Each tile's change is measured apart from the change most of its pixels share (tile_diffs):
    a fade, a dip to a colour or a light ramping moves a tile's pixels together a level at a
    time, and the encoder holds such a change for a frame and catches it up, which is not
    motion. Where a gain and an offset (an exposure or a contrast changing over a still texture)
    explain at least `photometric` (half) of it, and explain it better than the tile moving
    does, it is measured apart from them too. A light
    or a texture held over a fade is found; a soft light, a glow or a shadow that moves most of
    a tile together is not.

    Each shot of a window where tiles step is one finding, and gives t0 and t1, the time of its
    first change in the window and the end of its last: in a window a cut divides, a stutter
    after the cut is reported from the cut, in its own shot (GPT's review R12-F4), and stepping on
    both sides of it is two findings, each with its own tiles, rate and place, so one plane
    stepping before the cut and another after it are both reported (R13-F5). Nothing one shot
    shows is pooled with another's: a shot that holds now and then does not water down the held
    fraction of one that steps (R13-F2), nor make its tiles uncertain (R13-F3). And each finding
    gives "uncertain": how many of its tiles step where their moving frames
    mostly keep the order of their pixels, as a change of tone does (tile_diffs: their median
    share below photometric). Those may be a change of tone of a still picture that is not a
    gain (a curve, a gamma) which the encode steps, and not motion. A smooth texture or a soft
    light moving within a tile keeps its order too, but where a shift of the tile gives most of
    its change, more closely than a gain does, it is motion and not uncertain; where nothing
    does, nothing in one tile's frames tells them apart. A curve over a soft picture (an edge,
    a glow, a sky) moves its levels as a shift would, and is taken for motion.
    """
    planes = fr if isinstance(fr, tuple) else (fr,)
    if grid is None:
        grid = (max(1, int(round(8 * planes[0].shape[1] / planes[0].shape[2]))), 8)
    found: dict[tuple[int, int], tuple[list[int], dict]] = {}
    for p in planes:
        steps = _stepping(*tile_diffs(p, grid, photometric=photometric, share=True, full=planes[0].shape[1:]), fps,
                          hold_ratio, min_motion, window, min_hold_fraction, cut_frames or set(), max_hold, photometric)
        for key, (part, hits) in steps.items():
            # the planes are merged shot by shot: one plane stepping in one shot and another in the
            # next are two findings, and neither takes the other's place (GPT's review R13-F5)
            tiles = found.setdefault(key, (part, {}))[1]
            for k, (frac, unsure) in hits.items():
                # a plane where the tile steps for certain gives its rate; one where it may be a
                # change of tone does not lend it a lower one (GPT's review R11-F5)
                was = tiles.get(k)
                if was is None or (was[1] and not unsure) or (was[1] == unsure and frac > was[0]):
                    tiles[k] = (frac, unsure)
    out = []
    for key in sorted(found):
        part, tiles = found[key]
        if tiles:
            # the tiles that step for certain give the shot's rate and place; uncertain ones only
            # where no tile is certain, so a change of tone over most of the picture does not lend
            # its rate to motion stepping in a part of it (GPT's review R12-F5)
            sure = {k: t for k, t in tiles.items() if not t[1]} or tiles
            hits = sorted(((frac, y, x) for (y, x), (frac, _) in sure.items()), reverse=True)
            held = float(np.median([h[0] for h in hits]))
            # from the shot's first change in the window to its last, so a stutter after a cut is
            # put in its own shot (GPT's review R12-F4); f0 is that first frame, by which the checks
            # place it, since t0 is rounded and may fall before the cut (GPT's review R13-F4)
            out.append({"t0": round(part[0] / fps, 3), "t1": round((part[-1] + 1) / fps, 3), "f0": int(part[0]),
                        "tiles": len(tiles),
                        "held_fraction": round(held, 3), "effective_fps": round(fps * (1 - held), 1),
                        "uncertain": sum(unsure for _, unsure in tiles.values()),
                        "where": [[int(h[2]), int(h[1])] for h in hits[:6]]})
    return out


def _local_mean(d: np.ndarray, k: int) -> np.ndarray:
    """The mean of each frame over the k x k window around every pixel, the window clipped to
    the frame."""
    n, h, w = d.shape
    c = np.zeros((n, h + 1, w + 1))
    c[:, 1:, 1:] = d.cumsum(1).cumsum(2)
    y0, y1 = np.clip(np.arange(h) - k // 2, 0, h), np.clip(np.arange(h) + k // 2 + 1, 0, h)
    x0, x1 = np.clip(np.arange(w) - k // 2, 0, w), np.clip(np.arange(w) + k // 2 + 1, 0, w)
    s = c[:, y1][:, :, x1] - c[:, y0][:, :, x1] - c[:, y1][:, :, x0] + c[:, y0][:, :, x0]
    return s / ((y1 - y0)[:, None] * (x1 - x0)[None, :])


def held_change(fr: np.ndarray | tuple, smooth: int = 31, chunk: int = 64) -> np.ndarray:
    """How much the picture changes from each frame to the next as a picture changes: in
    shapes, not in noise or in a light over the whole frame.

    From each frame-to-frame difference, take away its median (a lift of the whole frame, as eq
    or hue can make on every frame) and its mean over each 31-pixel window (a smooth change across
    the frame, as an animated vignette makes). What is left is measured by how far each pixel's
    change agrees with its neighbours', one and two pixels away: the mean product of horizontally
    and of vertically adjacent changes, each taken whatever its sign, summed for each distance,
    and the square root of the larger sum. Noise that is new on every frame in every pixel, as
    vignette's dither is, agrees with nothing and averages out; a moving edge changes a run of
    pixels together, and fine detail that flips or moves (a checkerboard, stripes, a grating)
    changes its neighbours the opposite way, which is as much a change. A grating that moves a
    pixel a frame with a period of four pixels agrees with neither neighbour, but with the pixels
    two away. Without this, a picture frozen under vignette changed every frame by about one
    level in a pixel, and no frame read as held. Frames of several planes change by the most
    any plane does: a coloured shape moving over a picture of one brightness changes no grey
    level, and read as held."""
    if isinstance(fr, tuple):
        return np.max([held_change(p, smooth, chunk) for p in fr], axis=0)
    out = []
    for i in range(0, max(len(fr) - 1, 0), chunk):
        d = np.diff(fr[i:i + chunk + 1].astype(np.float64), axis=0)
        d -= np.median(d, axis=(1, 2), keepdims=True)
        d -= _local_mean(d, smooth)
        c = np.zeros(len(d))
        for lag in (1, 2):
            c = np.maximum(c, np.abs((d[:, :, lag:] * d[:, :, :-lag]).mean(axis=(1, 2)))
                           + np.abs((d[:, lag:, :] * d[:, :-lag, :]).mean(axis=(1, 2))))
        out.append(np.sqrt(c))
    return np.concatenate(out) if out else np.zeros(0)


def stalls(fr: np.ndarray | tuple, fps: float, moving: list[bool] | None = None, eps: float = 1e-3,
           min_frames: int = 2, cut_frames: set[int] | None = None) -> list[dict]:
    """Runs of whole-picture holds (held_change below eps). With telemetry, report only runs
    where something moved. A run ends at a cut, and the change into a cut's first frame is not
    a hold: two shots may show the same still picture, and whether anything moved across a cut
    is not known (GPT's review R14-F1, where two still shots of one picture read as a stall of
    39 frames from the first, because the telemetry's positions jumped at the cut)."""
    held = held_change(fr) < eps
    for c in cut_frames or ():
        if 0 < c <= len(held):
            held[c - 1] = False
    out, i = [], 0
    while i < len(held):
        if held[i]:
            j = i
            while j < len(held) and held[j]:
                j += 1
            if j - i >= min_frames and (moving is None or any(moving[k + 1] for k in range(i, j) if k + 1 < len(moving))):
                out.append({"t0": round((i + 1) / fps, 3), "f0": i + 1, "frames": j - i})
            i = j
        else:
            i += 1
    return out


def pops(fr: np.ndarray, fps: float, cut_frames: set[int] | None = None, z: float = 8.0,
         min_jump: float = 0.02) -> list[dict]:
    """Single-frame spikes in picture change that are not at an intended cut."""
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    if len(d) < 5:
        return []
    cut_frames = cut_frames or set()
    out = []
    for i in range(len(d)):
        f = i + 1
        if f in cut_frames or (f - 1) in cut_frames or (f + 1) in cut_frames:
            continue
        lo, hi = max(0, i - 6), min(len(d), i + 7)
        nb = np.concatenate([d[lo:i], d[i + 1:hi]])
        med = float(np.median(nb))
        mad = float(np.median(np.abs(nb - med))) + 1e-4
        if d[i] > max(min_jump, med + z * mad) and d[i] > 3 * med:
            out.append({"t": round(f / fps, 3), "frame": f, "change": round(float(d[i]), 4), "local": round(med, 4)})
    return out


ANALYSIS_WIDTH = 160   # the width watch() decodes at; telemetry move flags use the same scale


def frames(path: str, width: int = ANALYSIS_WIDTH) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Decode a video's frames at a small size as Y, U and V in full range, float32 in 0..1: Y
    (n, h, w), and U and V at half its width and height (4:2:0), the size a picture's colour
    has. The timing checks watch colour as well as brightness: a coloured shape moving over a
    picture of one brightness, or under a grade that sets the brightness (lut=y=128), changes
    no grey level, and read as frozen (GPT's eighth review). Y is the grey picture V38's
    qc.frames decodes (format=gray, which is full range), at the same size, so the brightness
    measures read as they did. U and V are not brought up to Y's size: a preview's colour is
    smaller than that, and noise spread over the pixels between agrees with its neighbours, so
    a picture frozen under vignette's dither read as moving. A file tagged as full range, as
    the cut's graded view is (cut.mux), is not stretched again."""
    info = qc.probe(path)
    h = int(round(info["height"] * width / info["width"] / 2) * 2)
    ch, cw = (h + 1) // 2, (width + 1) // 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{h}:out_range=full,format=yuv420p",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h * width + 2 * ch * cw)
    y = a[:, :h * width].reshape(-1, h, width)
    u = a[:, h * width:h * width + ch * cw].reshape(-1, ch, cw)
    v = a[:, h * width + ch * cw:].reshape(-1, ch, cw)
    return tuple(p.astype(np.float32) / 255.0 for p in (y, u, v))


def watch(path: str, cut_frames: set[int] | None = None, moving: list[bool] | None = None,
          width: int = ANALYSIS_WIDTH, flashes: set[int] | None = None, unsure: list[bool] | None = None) -> dict:
    """flashes: frames where telemetry reports a flashing light; jumps there are expected."""
    info = qc.probe(path)
    return {"info": info, **watch_frames(frames(path, width=width), info["fps"], cut_frames, moving, flashes, unsure)}


MUX_TAG = "vs-mux "   # cut.mux writes this, then one id, into the comment of the master and of its graded view


def mux_id(path: str) -> str | None:
    """The id of the mux run that wrote a file (cut.mux), or None."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    c = r.stdout.strip()
    return c[len(MUX_TAG):] if c.startswith(MUX_TAG) else None


def frame_times(path: str) -> list[float]:
    """The presentation times of the first video stream's frames, in order."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return sorted(float(x) for x in r.stdout.split() if x.strip(",") not in ("", "N/A"))


def misaligned(times: list[float], fps: float, frames: int, tol: float = 0.25) -> dict | None:
    """How a video's frame times fail to line up with the film's frames, or None. Telemetry
    row k describes frame k at k/fps, so there must be one timestamp for each frame and frame k
    must be shown within tol of a frame of k/fps: a video that starts late, or holds one frame
    and hurries the next, shows something else at those times whatever its count and rate say."""
    if len(times) != frames:
        return {"count": len(times)}
    for k, t in enumerate(times):
        off = (t - k / fps) * fps
        if abs(off) > tol:
            return {"frame": k, "t": round(t, 3), "off": round(off, 3)}
    return None


def flicker(fr: np.ndarray, cut_frames: set[int] | None = None) -> float:
    """Brightness pumping: the spread of the second difference of mean brightness, taken
    inside each shot only. Across a cut the brightness may change at once, and that is a
    cut, not flicker (V38's qc.flicker measures the whole video as one shot)."""
    m = fr.reshape(len(fr), -1).mean(1)
    edges = [0] + sorted(c for c in (cut_frames or set()) if 0 < c < len(m)) + [len(m)]
    d2 = [np.diff(m[a:b], 2) for a, b in zip(edges, edges[1:]) if b - a > 3]
    d2 = np.concatenate(d2) if d2 else np.zeros(0)
    return float(np.std(d2)) if len(d2) else 0.0


def watch_frames(fr: np.ndarray | tuple, fps: float, cut_frames: set[int] | None = None,
                 moving: list[bool] | None = None, flashes: set[int] | None = None,
                 unsure: list[bool] | None = None) -> dict:
    """fr: (n, h, w) grey, or planes with Y first (frames()). Cadence and stalls watch every
    plane (cadence each plane on its own); pops and flicker the brightness alone. With unsure
    (physics.unsure_flags), the holds where the picture might have moved, and telemetry cannot
    tell, are given too (GPT's review R23-F4)."""
    luma = fr[0] if isinstance(fr, tuple) else fr
    return {"frames": int(len(luma)),
            "cadence": cadence(fr, fps, cut_frames=cut_frames),
            "stalls": stalls(fr, fps, moving, cut_frames=cut_frames),
            **({"unsure_stalls": stalls(fr, fps, unsure, cut_frames=cut_frames)} if unsure is not None else {}),
            "pops": pops(luma, fps, (cut_frames or set()) | (flashes or set())),
            "flicker": round(flicker(luma, cut_frames), 5)}
