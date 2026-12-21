"""Watch a cut and list its problems with timestamps, worst first.

Combines the picture checks (perception), the telemetry checks (physics, camera, type,
cut continuity, the NEVER list) and sound-to-picture sync, and maps every defect to its
shot and film time. `worst(report, 3)` gives the three problems to fix first.
"""
from __future__ import annotations
import json, os, subprocess
import numpy as np
from videostar import qc
from . import film as filmlib, perception, physics

SAFE = {"short": (0.06, 0.08, 0.94, 0.78), "portrait": (0.06, 0.06, 0.94, 0.86),
        "cinematic": (0.05, 0.05, 0.95, 0.9), "square": (0.06, 0.06, 0.94, 0.9)}


def purple_glow(path: str, width: int = 96, hue=(255, 300), sat: float = 0.45, val: float = 0.35,
                limit: float = 0.015) -> dict | None:
    """Largest share of strongly purple pixels in any frame; None when under the limit."""
    info = qc.probe(path)
    h = int(round(info["height"] * width / info["width"] / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    rgb = np.frombuffer(raw, np.uint8).reshape(-1, h, width, 3).astype(np.float32) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    c = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    with np.errstate(invalid="ignore", divide="ignore"):
        hp = np.where(mx == r, ((g - b) / c) % 6, np.where(mx == g, (b - r) / c + 2, (r - g) / c + 4)) * 60
        s = np.where(mx > 0, c / mx, 0)
    purple = (hp >= hue[0]) & (hp <= hue[1]) & (s > sat) & (mx > val) & (c > 0)
    frac = purple.reshape(len(rgb), -1).mean(1)
    i = int(frac.argmax())
    return {"t": round(i / info["fps"], 3), "frame": i, "fraction": round(float(frac[i]), 4)} if frac[i] > limit else None


def _probe(path: str, stream: str, entry: str) -> str | None:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", f"stream={entry}",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.split()
    return r[0].strip(",") if r else None


def _video_start(path: str) -> float:
    try:
        return float(_probe(path, "v:0", "start_time"))
    except (TypeError, ValueError):   # no video stream, or no start time
        return 0.0


def audio_onsets(path: str, sr: int = 48000, hop: float = 0.005) -> tuple[np.ndarray, float]:
    """Onset strength per 5 ms hop, on the film's timeline: hop 0 is the first video frame's
    time. Decoded samples alone lose the audio stream's timestamps, so a sound track that starts
    a second after the picture would be heard as starting with it; aresample places the samples
    by their timestamps instead, filling a late start or a gap with silence and dropping what
    comes before the picture (an encoder's priming samples). -copyts keeps the timestamps as the
    file has them: without it FFmpeg would first move the file's earliest start to zero, and
    first_pts, read from the file, would then point past the picture's start.
    first_pts counts samples at the rate of the audio going in, so the samples are placed at
    the stream's own rate and only then converted: counted at 48 kHz, the start of 44.1 kHz
    audio would be 9% off, 90 ms for a picture that starts a second in.
    aresample fills a gap, or trims an overlap, only where the timestamps and the samples
    disagree by more than min_hard_comp, 100 ms by default: an 80 ms gap vanished and every
    sound after it was heard 80 ms early. Half a hop is the most a sound can now be misplaced."""
    rate = _probe(path, "a:0", "sample_rate")
    if rate is None:
        raise ValueError(f"{path} has no sound track")
    rate = int(rate)
    af = f"aresample=async=1:min_hard_comp={hop / 2}:first_pts={round(_video_start(path) * rate)},aresample={sr}"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-copyts", "-i", path, "-map", "0:a:0", "-af", af, "-ac", "1",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    x = np.diff(x, prepend=0.0)  # emphasise transients over beds and pads
    n = int(sr * hop)
    e = (x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1)
    le = np.log10(e + 1e-10)
    # The first hop has no hop before it, so it is compared with the track's usual level: a sound
    # that starts at t=0 rises from that level, and a bed playing from the start does not, unless
    # it starts part way through its wave. The film starts from silence, so such a bed's first
    # sample is a step, and the lower a tone, the less it changes from one sample to the next to
    # hide it: a steady tone whose first sample is at least about f/230 of its peak (f in hertz)
    # rises 10 dB at 0 and can be heard as a sound there, so a 30 Hz tone from about 0.15 of its
    # peak, a 100 Hz one from half and none above about 230 Hz (GPT's second review of the fifth
    # head, R4-F4). Nothing in the samples tells that step from a sound starting at 0, and AAC
    # rings at it in the master too: taking the track as at its first sample before it, not
    # silent, still heard 10 of 88 steady tones through AAC, and heard a 100 Hz beep at 0 as its
    # end 200 ms later.
    before = float(np.median(le)) if len(le) else 0.0
    return np.maximum(0, np.diff(le, prepend=before)), hop


def has_audio(path: str) -> bool:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return bool(r.stdout.strip())


def _event_name(ev: dict) -> str:
    return ev.get("label") or ev.get("id") or ev.get("type") or f"event at {ev['t']:.2f}s"


# The smallest rise in log10 energy between 5 ms hops that counts as a sound starting: 1.0 is a
# 10 dB jump. The Holdshort draft's events rise 2.0 to 3.3 and its steady bed at most 0.65.
MIN_RISE = 1.0


def _onsets(flux: np.ndarray, floor: float) -> list[int]:
    """Hops where a sound starts. A sound's attack can rise over several 5 ms hops, so a run of
    hops above the floor is one sound, placed at its steepest rise."""
    out, i = [], 0
    above = flux >= floor
    while i < len(flux):
        if above[i]:
            j = i
            while j < len(flux) and above[j]:
                j += 1
            out.append(i + int(flux[i:j].argmax()))
            i = j
        else:
            i += 1
    return out


# An offset within a nanosecond of a limit is on it: hop and event times are binary floats, and
# 1 x 0.005 - 0.05 comes out as -0.045000000000000005, a hair outside a 45 ms lead.
EDGE = 1e-9


def _pair(want: list[tuple[int, float]], onsets: list[int], hop: float, lo: float, hi: float) -> dict[int, int]:
    """Pair wanted times with onsets whose offset (sound minus picture) is in [lo, hi], each
    onset to one time: as many pairs as possible, and of those the smallest total offset.
    Every window is the same length, so a best pairing that keeps both lists in time order
    exists (swapping two crossed pairs keeps both in their windows and costs no more), and a
    dynamic programme over the two sorted lists finds it, in O(N*M) time and memory for N
    times and M onsets (the Holdshort final: 6 events, 15 onsets)."""
    want, ons = sorted(want, key=lambda w: w[1]), sorted(onsets)
    n, m = len(want), len(ons)
    best = [[(0, 0.0)] * (m + 1) for _ in range(n + 1)]   # (pairs, minus total offset)
    step = [[0] * (m + 1) for _ in range(n + 1)]          # 1: skip the time, 2: skip the onset, 3: pair them
    for i in range(1, n + 1):
        t = want[i - 1][1]
        for k in range(1, m + 1):
            choice, s = 1, best[i - 1][k]
            if best[i][k - 1] > s:
                choice, s = 2, best[i][k - 1]
            off = ons[k - 1] * hop - t
            if lo - EDGE <= off <= hi + EDGE:
                p = best[i - 1][k - 1]
                p = (p[0] + 1, p[1] - abs(off))
                if p > s:
                    choice, s = 3, p
            best[i][k], step[i][k] = s, choice
    got, i, k = {}, n, m
    while i and k:
        if step[i][k] == 3:
            got[want[i - 1][0]] = ons[k - 1]
            i, k = i - 1, k - 1
        elif step[i][k] == 2:
            k -= 1
        else:
            i -= 1
    return got


def av_sync(path: str, events: list[dict], lead: float = 0.045, lag: float = 0.125, search: float = 0.2,
            min_rise: float = MIN_RISE) -> list[dict]:
    """Each event that should sound ({"t", "label"}) needs a sound of its own near it.

    Offsets are audio minus picture. Sound may trail by up to `lag` and lead by up to
    `lead` (the detectability limits in ITU-R BT.1359). A sound starts where log10 energy
    between 5 ms hops rises by at least `min_rise` (1.0 is a 10 dB jump). The floor matters:
    in a mix with a steady bed half the hops do not rise, so the median and spread of the
    rises are near zero, and without it any ripple of the bed would pass for the event's sound.

    Each sound answers one event. Sounds inside the limits are matched first, as many events as
    can be in sync and then the closest in time, so a louder sound elsewhere in the window
    cannot displace the one on time and a near pair cannot leave another event without its
    sound; the events left over are then matched to free sounds within `search` the same way
    and reported early or late, or reported as having no sound. Events less than two hops (10 ms) apart sound as one
    and share a sound.
    """
    if not events:
        return []
    if not has_audio(path):   # a film with no sound module is muxed picture-only
        return [{"check": "av_sync", "t": ev["t"], **_at_frame(ev), "severity": 2,
                 "message": f"no sound for '{_event_name(ev)}': the film has no sound track",
                 "fix": "give the film a sound module, or mark the event sound: false"} for ev in events]
    flux, hop = audio_onsets(path)
    med = float(np.median(flux))
    mad = float(np.median(np.abs(flux - med))) + 1e-6
    onsets = _onsets(flux, max(min_rise, med + 8 * mad))
    groups: list[list[dict]] = []
    for ev in sorted(events, key=lambda e: e["t"]):
        if groups and ev["t"] - groups[-1][0]["t"] < 2 * hop:
            groups[-1].append(ev)
        else:
            groups.append([ev])
    want = [(g, grp[0]["t"]) for g, grp in enumerate(groups)]
    on_time = _pair(want, onsets, hop, -lead, lag)
    used = set(on_time.values())
    off_time = _pair([w for w in want if w[0] not in on_time], [o for o in onsets if o not in used], hop, -search, search)
    end = len(flux) * hop
    out = []
    for g, grp in enumerate(groups):
        for ev in grp:
            if g in on_time:
                continue
            if g in off_time:
                off = off_time[g] * hop - grp[0]["t"]
                out.append({"check": "av_sync", "t": ev["t"], **_at_frame(ev), "severity": 2,
                            "message": f"sound for '{_event_name(ev)}' is {abs(off) * 1000:.0f} ms {'early' if off < 0 else 'late'}",
                            "fix": "place the sound from the event's frame time", "offset": round(off, 3)})
            else:
                after = f": the sound track ends at {end:.2f} s" if ev["t"] - lead > end else ""
                out.append({"check": "av_sync", "t": ev["t"], **_at_frame(ev), "severity": 2,
                            "message": f"no sound for '{_event_name(ev)}'{after}", "fix": "add the sound on the frame of the event"})
    return out


def _at_frame(ev: dict) -> dict:
    # where an event sounds in film frames, a fraction where its dt is, if the event gives it
    return {"at_frame": ev["at_frame"]} if "at_frame" in ev else {}


def _row_frame(r: dict, fps: int) -> float:
    """The film frame a telemetry row is on: its "frame", or, for a row that does not give it,
    the frame its time names, since the time is that frame's rounded to the microsecond; a time
    further from every frame is taken as it is, in frames. A sound on a row without a frame was
    placed by its time with a microsecond's slack, so one due 0.75 us before a cut was put in the
    shot after it (GPT's review R16-F6)."""
    if "frame" in r:
        return r["frame"]
    k = round(r["t"] * fps)
    return k if abs(r["t"] - k / fps) <= 5e-7 + 1e-12 else r["t"] * fps


def _locate(defect: dict, tl: list[dict], fps: int, shot: str | None = None, film_time: bool = False,
            slack: float = 5e-4) -> dict:
    """Put a defect in its shot: by its film frame ("frame") where it has one; by where it sounds
    in film frames ("at_frame", an event's frame plus its dt in frames) for a sound; else by its
    film time. The times are rounded to the millisecond, so the first frame after a cut that does
    not fall on a whole millisecond (frame 20 of 60 fps, at 0.3333 s, given as 0.333) read as
    the shot before it (GPT's review R13-F4); a time without a frame is taken as up to `slack`
    late, half a millisecond for such a time, less than any frame lasts. A sound is placed by its
    frames with no slack: with half a millisecond, a sound due 0.27 ms before a cut was put at
    the start of the shot after it (GPT's review R14-F4), and with a microsecond, one due 0.75 us
    before it (GPT's review R15-F3). Only a place within a billionth of a frame of a cut (the
    error of the sum) is taken as on it. A place before the film is in its first shot.

    A defect of a shot's own telemetry (`shot` given, not `film_time`) has the shot's time, and
    the film frame of its row where the row gives it: it is timed from that frame, since its time
    in the shot, rounded to the millisecond and added to the shot's start, could read a
    millisecond late (GPT's review R15-F4), and its end ("t_end", "frame_end") is given in the
    film's time too, not left in the shot's."""
    if shot is not None:
        x = next(x for x in tl if x["id"] == shot)
        if "frame" in defect:
            t_shot = (defect["frame"] - x["start_frame"]) / fps
        elif not film_time:
            t_shot = defect["t"]
        elif "at_frame" in defect:
            t_shot = max(0.0, defect["at_frame"] - x["start_frame"]) / fps
        else:
            t_shot = max(0.0, defect["t"] - x["start_t"])
        out = {k: v for k, v in defect.items() if k not in ("at_frame", "frame_end")}
        if not film_time and "t_end" in defect:
            end = (defect["frame_end"] - x["start_frame"]) / fps if "frame_end" in defect else defect["t_end"]
            out["t_end"] = round(x["start_t"] + end, 3)
        return {**out, "shot": shot, "t_shot": round(t_shot, 3), "t": round(x["start_t"] + t_shot, 3)}
    if "frame" in defect or "at_frame" in defect:
        f = defect.get("frame", defect.get("at_frame"))
        if abs(f - round(f)) < 1e-9:
            f = round(f)
        if "at_frame" in defect:
            defect = {**defect, "at_frame": f}
        sid = next((x["id"] for x in tl if f < x["start_frame"] + x["frames"]), tl[-1]["id"])
    else:
        t = defect["t"]
        sid = next((x["id"] for x in tl if t + slack < x["start_t"] + x["frames"] / fps), tl[-1]["id"])
    return _locate(defect, tl, fps, sid, film_time=True)


def run(film: dict, cut: dict, tel: list[dict]) -> dict:
    """film: the spec; cut: cut.make's result; tel: cut.film_telemetry's result."""
    fps = film["fps"]
    tl = filmlib.timeline(film)
    cuts = {x["start_frame"] for x in tl[1:]}
    w, h = filmlib.size(film, cut["tier"])
    defects = []
    _, manual = physics.never_list([], film.get("never", []))

    moving = physics.moving_flags(tel, aspect=w / h, width_px=perception.ANALYSIS_WIDTH)
    unsure = physics.unsure_flags(tel, aspect=w / h, width_px=perception.ANALYSIS_WIDTH)
    flashes = physics.flash_frames(tel)
    # The viewer gets the master, so what a grade can change (jumps, brightness, colour) is judged
    # there. Timing is judged on the joined renders; when the film has a grade, also on the view
    # the cut wrote from the master's own graded frames before the grain (cut.mux), since grain
    # changes every pixel on every frame and would hide a hold; and stalls also on the master
    # itself when it has no grain (not stutter: a grade that pumps the brightness changes every
    # frame by more than the motion does, which the cadence reads as a low frame rate, though
    # nothing is held; the flicker check reports it). All of them, because a grade can hide a
    # hold as grain does (vignette dithers every frame; the film spec and the cut refuse a grade
    # that does not do the same to every frame, film.grade_problem and cut.check_grade) and could
    # make one (validate() allows only grades that keep every frame where it is); a film spec and
    # a cut record handed straight to the checks have been through neither. The view must
    # be the master's own: grading the renders again here could read another LUT file than the
    # master did. The master's frame count, rate and frame times must line up with the film's frames.
    grade = (film.get("finish") or {}).get("grade", "")
    views = {"picture": perception.watch(cut["picture"], cut_frames=cuts, moving=moving, flashes=flashes, unsure=unsure)}
    if grade:
        if not cut.get("graded_view"):
            raise ValueError("a graded cut is checked on the graded view its mux wrote (cut['graded_view'])")
        # and only with the master it was written with (cut.mux tags both with one id), named by
        # this record, which must name it: a cut stopped between replacing the two leaves a master
        # and a view of two runs
        tag = perception.mux_id(cut["graded_view"])
        if tag is None or tag != perception.mux_id(cut["master"]) or cut.get("mux") != tag:
            raise ValueError(f"{cut['graded_view']} was not written with {cut['master']} as this cut record says: cut again")
        views["graded picture"] = perception.watch(cut["graded_view"], cut_frames=cuts, moving=moving, flashes=flashes,
                                                   unsure=unsure)
    seen = perception.watch(cut["master"], cut_frames=cuts, moving=moving, flashes=flashes, unsure=unsure)
    held = {**views, **({} if filmlib.grain(film, cut["tier"]) else {"master": seen})}
    want = filmlib.total_frames(film)
    lost = "cut again; a frame was lost or added between the renders and the master"
    for name, got in (*views.items(), ("master", seen)):
        n, rate = got["frames"], got["info"]["fps"]
        if n != want or abs(rate - fps) > 1e-3:
            defects.append({"check": "frames", "t": 0.0, "shot": tl[0]["id"], "t_shot": 0.0, "severity": 3,
                            "message": f"the {name} has {n} frames at {rate:g} fps; the film has {want} at {fps:g} fps",
                            "fix": lost})
    miss = perception.misaligned(perception.frame_times(cut["master"]), fps, want)
    if miss and "count" in miss:
        if seen["frames"] == want:   # a wrong decoded count is reported above already
            defects.append({"check": "frames", "t": 0.0, "shot": tl[0]["id"], "t_shot": 0.0, "severity": 3,
                            "message": f"the master has {miss['count']} frame timestamps; the film has {want} frames",
                            "fix": lost})
    elif miss:
        k, off = miss["frame"], miss["off"]
        defects.append(_locate({"check": "frames", "t": k / fps, "frame": k, "severity": 3,
                                "message": f"the master shows frame {k} at {miss['t']:.3f} s, {abs(off):g} "
                                           f"{'frame' if abs(off) == 1 else 'frames'} {'late' if off > 0 else 'early'} "
                                           f"(the film puts it at {k / fps:.3f} s)",
                                "fix": "mux at a constant frame rate from time 0; a grade must not move frames in time"}, tl, fps))
    # At preview size thin lines and far lights alias, stepping a whole pixel on some frames and
    # none on others; that can read as stutter which the same scene at draft size does not have.
    preview_note = " (preview tier: thin lines alias at this size, so confirm at draft before fixing)"
    # Each fault once. Faults that overlap in time, in one view or several, are one fault: it is
    # reported as the worst of them (for stutter, the most tiles that step for certain, then the
    # most tiles, then the lowest rate; for stalls, the longest hold), over all the time they
    # cover, and said to be in the grade or the master only when that view's is worse than the
    # renders'. Keeping the first found let one stuttering tile in the renders hide eight once
    # graded.
    notes = {"picture": "", "graded picture": " once graded", "master": " in the master"}
    # A grade the film spec allows keeps every frame and does the same to each, so the stepping it
    # shows is not frames it holds. It makes bigger the 8-bit steps, a level on some frames and
    # none on others, in which the renders show a slow change (a saturation of 2 makes each step
    # of the colour two levels); or, by raising the contrast, it shows frames the renders hold too
    # faintly to find there. A weaker grade lessens both, so it does not tell which: the renders
    # are to be checked first
    try:
        allowed = bool(grade) and filmlib.grade_problem(grade) is None
    except ValueError:
        allowed = False
    # A grade the spec refuses (a master made another way) is named for what it is known to do
    # (film.grade_timing): one with a filter that changes frames in time holds them; one whose
    # filters all keep every frame, but that may not do the same to each, holds none, though it
    # can step or take the change away for a time; and of one with a filter the cut does not know
    # (hflip), or that it cannot read, the cut cannot tell whether it holds frames, and says so
    kind, why = (filmlib.grade_timing(grade) if grade and not allowed else None) or ("holds", "")
    later = {" once graded": {
        "holds": "the grade holds frames: use only filters that keep every frame",
        "varies": f"the grade holds no frames, but may not do the same to every frame ({why}), which can read as "
                  "stepping or as held: grade the same way on every frame",
        "unknown": f"the cut cannot tell what the grade does to the frames ({why}): it may hold them, step a slow "
                   "change or take away the change the motion makes; grade only with the filters a grade may use",
    }[kind]}
    allowed_alone = ("the grade holds no frames: it makes bigger (more saturation or contrast) the 8-bit steps of a slow "
                     "change of colour or brightness, or shows frames the renders hold too faintly to find without it, and a "
                     "weaker grade lessens both: check that the renders animate from the frame clock here, then grade less "
                     "strongly" + (" (or confirm at draft)" if cut["tier"] == "preview" else ""))
    allowed_too = (": fix them first. The grade holds no frames: it shows their stepping in more of the picture, or makes "
                   "8-bit steps of its own; if stepping stays once the renders are fixed, grade less strongly")
    order = list(notes.values())
    def first(f):
        return f.get("f0", round(f["t0"] * fps))
    def merged(found, rank):
        out = []
        # holds overlap by their frames; a start rounded to the millisecond against an end that was
        # not merged a hold of frames 4 to 7 into one of 1 to 3 (GPT's review R28-F3)
        def overlaps(f, span):
            if "frames" in f and "frames" in span:
                return first(f) < span["_f0"] + span["frames"]
            return f["t0"] < span["t1"]
        for f, note in sorted(found, key=lambda x: (x[0]["t0"], x[0].get("f0", 0))):
            if out and overlaps(f, out[-1][0]):
                span, (w, wnote) = out[-1][0], out[-1][1]
                span["t1"] = max(span["t1"], f["t1"])
                if "frames" in span and "frames" in f:
                    span["frames"] = max(span["frames"], first(f) + f["frames"] - span["_f0"])
                if (rank(f), -order.index(note)) > (rank(w), -order.index(wnote)):
                    out[-1][1] = (f, note)
            else:
                # the span starts where its earliest fault does, and is placed by that frame; a
                # hold's frames are those of all it merges, from the first to the last: the
                # longest one's count, taken from the earliest frame, lost frames 8 to 10 of an
                # unsure hold of 4 to 10 merged with one of 5 to 7 (GPT's review R26-F6)
                out.append([{"t0": f["t0"], "t1": f["t1"], "_f0": first(f), **({"f0": f["f0"]} if "f0" in f else {}),
                             **({"frames": f["frames"]} if "frames" in f else {})}, (f, note)])
        return [({**w, **{k: v for k, v in span.items() if k != "_f0"}}, note) for span, (w, note) in out]
    # the worst is the one with the most tiles stepping for certain: the severity is read from
    # them, and uncertain ones in another view must not stand in for a certain fault (GPT's review
    # R11-F1: 64 uncertain tiles once graded hid 8 certain ones in the renders, and the major
    # stutter was reported as minor, as maybe nothing to fix)
    stutters = merged([(c, notes[name]) for name, got in views.items() for c in got["cadence"]],
                      lambda c: (c["tiles"] - c.get("uncertain", 0), c["tiles"], -c["effective_fps"]))
    # a hold ends where its last frame does, from the frame numbers: added to its start, already
    # rounded to the millisecond, frames 1 to 4 ended at 0.166 s, not 0.167 (GPT's review R27-F5)
    def end(h):
        return (first(h) + h["frames"]) / fps
    holds = merged([({**h, "t1": end(h)}, notes[name]) for name, got in held.items()
                    for h in got["stalls"]], lambda h: h["frames"])
    in_renders = ("animate from the frame clock; do not quantize time or reuse stale poses"
                  + (preview_note if cut["tier"] == "preview" else ""))
    for c, note in stutters:
        # reported as the graded view shows it, the worse; where the renders step here too, their
        # fault is the one to fix first, and the grade's part follows. How much of the picture the
        # renders step in is said, since the graded view's count does not say it
        too = [r for r in views["picture"]["cadence"] if r["t0"] < c["t1"] and c["t0"] < r["t1"]] \
            if note == " once graded" else []
        here = f"; the renders step here too, in {count(max(r['tiles'] for r in too), 'tile')}" if too else ""
        if not note:
            fix = in_renders
        elif note == " once graded" and allowed:
            fix = in_renders + here + allowed_too if too else allowed_alone
        elif too:
            fix = in_renders + here + ", and " + later[note]
        else:
            fix = later[note]
        # a few tiles (distant point lights stepping a pixel at a time) are minor; a moving
        # subject updating at a low rate covers more of the picture. Tiles whose moving frames
        # keep the order of their pixels may be a change of tone the encode steps, a curve or a
        # gamma over a still picture, and not motion (perception.tile_diffs): they are said to be
        # uncertain, and do not make the fault major
        unsure = c.get("uncertain", 0)
        maybe = ""
        if unsure:
            maybe = (" (it may be a change of tone over a still picture, a curve, a gamma or a light ramping, which "
                     "the encode steps, and not motion: a smooth texture moving keeps its order too)"
                     if unsure == c["tiles"] else
                     f" ({unsure} of them may be a change of tone over a still picture, which the encode steps, and not motion)")
            fix = "if nothing moves here, the encode steps a change of tone and nothing needs fixing; otherwise " + fix
        defects.append(_locate({"check": "stutter", "t": c["t0"], **({"frame": c["f0"]} if "f0" in c else {}),
                                "severity": 2 if c["tiles"] - unsure >= 4 else 1,
                                "message": f"{count(c['tiles'], 'picture tile')} {'updates' if c['tiles'] == 1 else 'update'} at about {c['effective_fps']:.0f} fps in a {fps} fps film{note}{maybe}",
                                "fix": fix, "t_end": c["t1"]}, tl, fps))
    # Stalls the same way. A grade the spec allows holds no frames, but it can take away the change
    # the motion makes, and the picture reads as held where the renders move: a lut or a curve
    # mapping the picture to one level, or a grade that takes the colour away where only the
    # colour moves (format=gray, hue=s=0). Where the renders' motion is faint, close to what
    # reads as held, any grade that lessens the change a little (colortemperature) does it too,
    # and so the renders' faint motion is named beside the grade. Regrading comes first: it is
    # the cheap step (a new mux from the cached renders) and the only one that helps where the
    # grade takes the change away, while more motion helps only where the grade leaves it alone
    in_renders_stall = "render each frame after the scene update; check frame capture"
    keep_change = ("grade so that what moves still changes, or, where the grade leaves the motion near as it is, "
                   "make what moves change more")
    # A hold only in the master (watched for holds when it has no grain) is not one the renders
    # or the grade make. The master is encoded again (crf 16) from the graded frames, and the
    # encode drops motion too faint to keep: a grade near flat leaves the graded view moving and
    # the master held, and so can the renders' own faint motion (they are crf 12), under a grade
    # that does not touch it (eq=saturation=1.2 on a grey texture) or with no grade. With a
    # grade, the view and the master come from one mux run (their tags are checked above), so
    # cutting again gives the same master; without one, the master may also have been made wrong.
    # Where the renders hold inside it, theirs is fixed first, and the master's part follows
    if grade:
        encode = ("the master's encode drops the motion here, too faint to keep as the renders make it or as the grade "
                  "leaves it: " + keep_change)
        in_master = ("the grade holds no frames, but " if allowed else "") + encode
    else:
        encode = ("cut again, and if it still does, the motion here is too faint for the master's encode to keep: "
                  "make what moves change more")
        in_master = "the master holds frames its renders do not: " + encode
    for hold, note in holds:
        last = first(hold) + hold["frames"]
        too = [r for r in held["picture"]["stalls"] if first(r) < last and first(hold) < first(r) + r["frames"]] \
            if note else []
        here = f"; the renders hold here too, for {count(max(r['frames'] for r in too), 'frame')}" if too else ""
        # A grade the spec refuses can hold frames itself (a master made another way; the cut
        # refuses such a grade). Where the master holds longer around them, the hold is the
        # master's, and the grade's own is named before the master's encode
        own = [g for g in held["graded picture"]["stalls"] if first(g) < last and first(hold) < first(g) + g["frames"]] \
            if note == " in the master" and grade and not allowed else []
        many = count(max(g['frames'] for g in own), 'frame') if own else ""
        grade_own = {"holds": f"the grade holds {many} here: use only filters that keep every frame",
                     "varies": f"the graded view holds {many} here; {later[' once graded']}",
                     "unknown": f"the graded view holds {many} here, and {later[' once graded']}"}[kind] if own else ""
        once = {"holds": "once it keeps every frame", "varies": "once it does the same to every frame",
                "unknown": "once it uses only the filters a grade may use"}[kind]
        if not note:
            fix = in_renders_stall
        elif note == " once graded" and allowed:
            fix = (in_renders_stall + here + ": fix them first. The grade holds no frames, but it takes away or lessens "
                   "the change around their hold; if a hold stays once the renders are fixed, " + keep_change) if too else \
                  ("the grade holds no frames, but takes away the change the motion makes (a lut or a curve that maps the "
                   "picture to one level, or taking the colour away where only the colour moves), or lessens motion that "
                   "is faint in the renders until it reads as held: " + keep_change)
        elif too and note == " in the master":
            fix = (in_renders_stall + here + ": fix them first; " +
                   (grade_own + "; if the master still holds once both are fixed, " if own else
                    "if the master still holds once they are fixed, ") + encode)
        elif too:
            fix = in_renders_stall + here + ", and " + later[note]
        elif note == " in the master":
            fix = grade_own + f"; if the master still holds {once}, " + encode if own else in_master
        else:
            fix = later[note]
        defects.append(_locate({"check": "stall", "t": hold["t0"], **({"frame": hold["f0"]} if "f0" in hold else {}),
                                "t_end": round(hold["t1"], 3), "severity": 3,
                                "message": f"picture holds {hold['frames']} frames while the scene moves{note}",
                                "fix": fix}, tl, fps))
    # A hold where only a near still scene would have moved (physics.unsure_flags): the renders
    # are frozen there, or the scene is far enough that the camera's travel shows less than half
    # a pixel. Telemetry cannot tell which, so it is minor and says so; a scene that reports its
    # still points ("still") is told apart (GPT's review R23-F4)
    # Every view watched for holds is watched for these too: a grade the spec allows can take the
    # change away (a lut to one grey), and only the renders were looked at, so a hold once graded
    # went unreported (GPT's review R24-F6). They are read frame by frame: each frame an unsure
    # hold of any view holds, with the views that hold it; the frames any sure hold holds are taken
    # away (GPT's review R25-F5); and what is left, in runs of two frames or more as a hold needs,
    # is reported with every view that holds in it. Merged as spans, the longest one's count and
    # view stood for all, and frames and the renders' part were lost (R26-F6)
    sure = {k for name, got in held.items() for h in got["stalls"] for k in range(first(h), first(h) + h["frames"])}
    # each view's own runs first, then runs of different views joined only where they share a
    # frame, as sure holds are (R28-F3): pooled frame by frame, the renders' hold of frames 1 to 3
    # and the master's of 4 to 7 became one of seven frames (the break test of 0e91881)
    spans: list[list] = []
    for name, got in held.items():
        frames = sorted({k for u in got.get("unsure_stalls", []) for k in range(first(u), first(u) + u["frames"])} - sure)
        run: list[int] = []
        for k in frames + [None]:
            if run and (k is None or k != run[-1] + 1):
                spans.append([run[0], run[-1], {name}])
                run = []
            if k is not None:
                run.append(k)
    joined: list[list] = []
    for a0, a1, names in sorted(spans, key=lambda x: (x[0], x[1])):
        if joined and a0 <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], a1)
            joined[-1][2] |= names
        else:
            joined.append([a0, a1, set(names)])
    where = {"picture": "in the renders", "graded picture": "once graded", "master": "in the master"}
    for a0, a1, viewed in (j for j in joined if j[1] > j[0]):
        run = list(range(a0, a1 + 1))
        names = [v for v in notes if v in viewed]
        unote = "" if names == ["picture"] else " " + " and ".join(where[v] for v in names)
        t0, t1 = round(run[0] / fps, 3), round((run[-1] + 1) / fps, 3)
        defects.append(_locate({"check": "stall", "t": t0, "frame": run[0],
                                "t_end": t1, "severity": 1,
                                "message": f"picture holds {len(run)} frames{unote} while the camera travels; it would move "
                                           "if the still scene is near the camera, which telemetry does not say",
                                "fix": "if the scene is near here, render each frame after the scene update; to tell for sure, "
                                       "return the still scene's points as \"still\" in the scene's telemetry"}, tl, fps))
    for p in seen["pops"]:
        defects.append(_locate({"check": "pop", "t": p["t"], **({"frame": p["frame"]} if "frame" in p else {}), "severity": 2,
                                "message": f"picture jumps (change {p['change']} against {p['local']} around it)",
                                "fix": "find the value that snaps on this frame and ease it"}, tl, fps))
    if seen["flicker"] > 0.01:
        defects.append(_locate({"check": "flicker", "t": 0.0, "severity": 2, "message": f"brightness pumping {seen['flicker']}",
                                "fix": "smooth exposure and light intensities"}, tl, fps))

    by_shot = {x["id"]: [r for r in tel if r["shot"] == x["id"]] for x in tl}
    for sid, rows in by_shot.items():
        local = [{**r, "t": r["t_shot"]} for r in rows]
        for d in (physics.wheel_slip(local) + physics.planted_contacts(local) + physics.grounding(local)
                  + physics.dynamics(local, fps) + physics.intersections(local) + physics.camera(local, fps)
                  + physics.typography(local, SAFE[film["format"]], frame_h=h)):
            defects.append(_locate(d, tl, fps, sid))
        defects += [_locate(d, tl, fps, sid) for d in physics.never_list(local, film.get("never", []))[0]]
    for d in physics.barriers(tel, film.get("rules", []), fps):
        defects.append(_locate(d, tl, fps))
    for a, b in zip(tl, tl[1:]):
        for d in physics.cut_continuity(by_shot[a["id"]], by_shot[b["id"]], film.get("subject"), w / h,
                                        connect=film.get("connect_cuts", False)):
            defects.append(_locate({**d, "message": f"cut {a['id']}→{b['id']}: {d['message']}"}, tl, fps, b["id"]))
    if any(n.lower().strip() == "purple glow" for n in film.get("never", [])):
        pg = purple_glow(cut["master"])
        if pg:
            defects.append(_locate({"check": "never", "t": pg["t"], "frame": pg["frame"], "severity": 2,
                                    "message": f"purple glow covers {pg['fraction'] * 100:.1f}% of the frame",
                                    "fix": "take the purple out of the palette"}, tl, fps))
    # An event sounds at its frame's time, plus an optional sub-frame offset "dt": the frame's
    # number over the frame rate, since the rows' times are rounded to the microsecond
    events = [{**e, "t": _row_frame(r, fps) / fps + e.get("dt", 0.0), "at_frame": _row_frame(r, fps) + e.get("dt", 0.0) * fps}
              for r in tel for e in r.get("events", []) if e.get("sound")]
    for d in av_sync(cut["master"], events):
        defects.append(_locate(d, tl, fps))

    defects.sort(key=lambda d: (-d["severity"], d["t"]))
    return {"tier": cut["tier"], "master": os.path.basename(cut["master"]), "fps": fps, "frames": seen["frames"],
            "flicker": seen["flicker"], "defects": defects, "worst": worst({"defects": defects}),
            "not_checked_automatically": manual, "sound_events": len(events)}


def count(n: int, noun: str) -> str:
    return f"{n} {noun}" + ("" if n == 1 else "s")


def worst(report: dict, k: int = 3) -> list[dict]:
    """The k most severe problems, one per (check, shot), earliest first within a severity."""
    out, seen = [], set()
    for d in sorted(report["defects"], key=lambda d: (-d["severity"], d["t"])):
        key = (d["check"], d.get("shot"))
        if key not in seen:
            seen.add(key)
            out.append(d)
        if len(out) == k:
            break
    return out


def markdown(report: dict, title: str) -> str:
    lines = [f"# Checks: {title} ({report['tier']})", "",
             f"{count(len(report['defects']), 'problem')}. Worst first. Times are film seconds (shot seconds in brackets).", ""]
    if report.get("worst"):
        lines += ["## Fix first", ""]
        lines += [f"{i}. {d['check']}: {d['message']}, at {d['t']:.2f} s in {d['shot']}. Fix: {d['fix']}"
                  for i, d in enumerate(report["worst"], 1)]
        lines += ["", "## All problems", ""]
    lines += ["| Severity | Time | Shot | Check | Problem | Fix |", "|---|---|---|---|---|---|"]
    for d in report["defects"]:
        lines.append(f"| {d['severity']} | {d['t']:.2f} ({d['t_shot']:.2f}) | {d['shot']} | {d['check']} | {d['message']} | {d['fix']} |")
    if report.get("not_checked_automatically"):
        lines += ["", "Not checked automatically (needs a person or a judge): " + ", ".join(report["not_checked_automatically"])]
    return "\n".join(lines) + "\n"


def save(report: dict, out_dir: str, title: str) -> tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    j, m = os.path.join(out_dir, "checks.json"), os.path.join(out_dir, "checks.md")
    for path, text in ((j, json.dumps(report, indent=1)), (m, markdown(report, title))):
        tmp = f"{path}.{os.getpid()}.tmp"   # whole or not at all: a reader never sees half a report
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    return j, m
