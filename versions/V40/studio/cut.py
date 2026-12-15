"""Make a cut: render every shot (cached), join them, design and master the sound, mux.

The preview tier is a quarter of the final size at the final frame rate, so the whole
film, with sound, can be watched and checked before anything is rendered at full size.
"""
from __future__ import annotations
import hashlib, importlib.util, json, os, re, secrets, subprocess
import numpy as np
from videostar import audio, mix
from . import ROOT, film as filmlib, perception, render
from .ledger import Ledger, locked


def concat(clips: list[str], out: str) -> None:
    lst = out + ".txt"
    with open(lst, "w", encoding="utf-8") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    os.remove(lst)


def film_telemetry(film: dict, shots: list[dict]) -> list[dict]:
    """Every frame of the film with film time, shot id and shot time."""
    out = []
    for tl, res in zip(filmlib.timeline(film), shots):
        for r in render.load_telemetry(res["telemetry"]):
            out.append({**r, "shot": tl["id"], "t_shot": r["t"], "t": round(tl["start_t"] + r["t"], 6),
                        "frame": tl["start_frame"] + r["frame"]})
    return out


def design_sound(root: str, film: dict, tel: list[dict], duration: float) -> np.ndarray | None:
    if not film.get("sound"):
        return None
    path = os.path.join(root, film["sound"])
    spec = importlib.util.spec_from_file_location("production_sound", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    x = mod.design(film, tel, duration)
    n = int(round(duration * audio.SR))
    if x.shape != (n, 2):
        raise ValueError(f"{film['sound']} returned {x.shape}, expected ({n}, 2)")
    return x


def refuse_grade(grade) -> None:
    """Raise ValueError, worded as the film spec's errors are, if the spec would refuse the grade:
    one that is not text, or one film.grade_problem finds wrong (a filter not in
    film.GRADE_FILTERS, or one whose own text shows it can change from frame to frame)."""
    if not isinstance(grade, str):
        raise ValueError("film spec: finish.grade must be text")
    if not grade:
        return
    try:
        problem = filmlib.grade_problem(grade)
    except ValueError as e:
        raise ValueError(f"film spec: finish.grade {e}") from None
    if problem:
        raise ValueError(f"film spec: finish.grade: {problem}")


def mux(video: str, wav: str | None, out: str, crf: int = 16, grade: str = "", grain: int = 0,
        view: str | None = None) -> str | None:
    """_mux, for a grade and a grain the film spec allows: both are checked as film.validate
    checks them, before FFmpeg runs, and a ValueError names the one it would refuse. The cut has
    validated its spec already; this keeps a caller that hands mux a grade or a grain of its own
    from putting into the filter graph what the spec refuses."""
    refuse_grade(grade)
    problem = filmlib.grain_problem(grain)
    if problem:
        raise ValueError(f"film spec: finish.grain {problem}")
    return _mux(video, wav, out, crf, grade, grain, view)


def _mux(video: str, wav: str | None, out: str, crf: int = 16, grade: str = "", grain: int = 0,
         view: str | None = None) -> str | None:
    """The master: the picture through the grade, then the grain, with the sound. Nothing here
    checks the grade or the grain: use mux, unless the point is a master the film spec would
    refuse, as for tests of what the checks find in one made another way. With a grade
    and a view path, the graded frames are also written there before the grain, at the analysis
    width as Y, U and V (4:2:0, FFV1 in Matroska), from the same run: the checks time the grade
    on that view, in colour as well as brightness (perception.frames), so the grade, and any
    file it reads, such as lut3d's, is applied once, to the frames the master has. The view is
    stretched to full range as it is written, as the grey view it replaces was, and tagged so:
    Matroska keeps the tag, which NUT does not, and the checks read it unstretched.
    Both files then carry one new id in their comment (perception.mux_id), which is returned:
    the checks take a view only with the master it was written with."""
    after = [f for f in (f"noise=alls={grain}:allf=t" if grain else "", "format=yuv420p") if f]
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", video]
    if wav:
        cmd += ["-i", wav]
    tag = secrets.token_hex(8) if grade and view else None
    if grade and view:
        cmd += ["-filter_complex", f"[0:v]{grade},split=2[m][v];[m]{','.join(after)}[master];"
                                   f"[v]scale={perception.ANALYSIS_WIDTH}:-2:out_range=full,format=yuv420p[view]", "-map", "[master]"]
    else:
        cmd += ["-map", "0:v:0"]
    cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "256k", "-ar", "48000"] if wav else []
    if not (grade and view):
        cmd += ["-vf", ",".join(f for f in (grade, *after) if f)]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart",
            "-shortest"]
    if tag:
        cmd += ["-metadata", f"comment={perception.MUX_TAG}{tag}"]
    cmd += [out]
    if tag:
        cmd += ["-map", "[view]", "-c:v", "ffv1", "-metadata", f"comment={perception.MUX_TAG}{tag}", "-f", "matroska", view]
    subprocess.run(cmd, check=True)
    return tag


def loudness(path: str) -> dict:
    """Integrated loudness (LUFS), loudness range (LU) and true peak (dBTP) of a file's first
    sound track, by FFmpeg's ebur128 meter. This is the film's loudness. loudnorm, which masters
    the mix, has its own meter and can read the same file differently: the Holdshort master WAV
    reads -13.6 LUFS to loudnorm and -14.1 here."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    summary = r.stderr[r.stderr.rfind("Summary:"):]

    def num(label: str) -> float | None:
        m = re.search(rf"^\s*{label}:\s+(-?[\d.]+|-inf)", summary, re.M)
        return float(m.group(1)) if m else None
    return {"integrated_lufs": num("I"), "lra_lu": num("LRA"), "true_peak_dbtp": num("Peak")}


def load(film_path: str, root: str = ROOT) -> dict:
    """Read and validate a film spec."""
    return checked(filmlib.load(film_path), root)


def checked(film: dict, root: str = ROOT) -> dict:
    """The film spec, if film.validate finds nothing wrong with it; raises ValueError if it does."""
    errs = filmlib.validate(film, root)
    if errs:
        raise ValueError("film spec: " + "; ".join(errs))
    return film


def make(film: str | dict, tier: str, work: str, root: str = ROOT, lufs: float = -14.0, lock: bool = True) -> dict:
    """film: a spec as load() returns it, or the path of one, read once this cut has the tier, so
    an edit made while it waits for another cut is the one it cuts. A caller that holds the
    tier lock itself (lock=False) reads the spec once it has it, and passes it here and on to
    the telemetry and the checks, so all three use the same spec. A spec handed over as it is
    is validated as one read from a file is, before the ledger is opened: its grade and grain
    go into the master's filter graph, and its shots into the renders."""
    cut_dir = os.path.join(work, tier)
    if not lock:
        return _make(load(film, root) if isinstance(film, str) else checked(film, root), tier, work, cut_dir, root, lufs)
    with tier_lock(work, tier):
        return _make(load(film, root) if isinstance(film, str) else checked(film, root), tier, work, cut_dir, root, lufs)


def tier_lock(work: str, tier: str):
    """The tier's folder holds one cut's mix, master, cut.json and check report at a time: a
    second cut of the same tier waits for the first, then reuses the shots it rendered. The
    CLI holds this lock from the render until the check report is written."""
    return locked(os.path.join(work, tier, ".cut.lock"), f"another {tier} cut is running in {work}: waiting for it")


REPORTS = ("cut.json", "checks.json", "checks.md")   # the cut record (_make) and the check report (checks.save)


def _publish(path: str, text: str) -> None:
    """Write a file whole or not at all: a reader never sees half of it."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_grade(film: dict, tier: str) -> None:
    """Refuse a grade that is not one the film spec allows (film.grade_problem: a filter that is
    not in film.GRADE_FILTERS, or one that the grade's own text shows can change from frame to
    frame), then one that changes a still picture of the tier's size when run
    (film.grade_changes_a_still), which also catches what that reading does not know. Run
    before anything is rendered, and before the ledger is opened, so a refused cut spends
    nothing and starts no deadline. make() has validated the spec, which reads the grade the
    same way; it is read again here so the cut does not rest on that."""
    grade = film.get("finish", {}).get("grade", "")
    if not grade:
        return
    refuse_grade(grade)
    try:
        k = filmlib.grade_changes_a_still(grade, film["fps"], filmlib.total_frames(film),
                                         filmlib.size(film, tier))
    except subprocess.CalledProcessError as e:
        raise ValueError(f"film spec: FFmpeg cannot run finish.grade: {(e.stderr or '').strip()[-400:]}") from None
    if k is not None:
        raise ValueError(f"film spec: finish.grade changes a still picture over time (frame {k} differs from frame 0), "
                         "so a picture that froze could read as moving; a grade must do the same to every frame")


def _make(film: dict, tier: str, work: str, cut_dir: str, root: str, lufs: float) -> dict:
    check_grade(film, tier)
    # The cut record and the check report describe one master and the shot files it was cut
    # from, by their SHA-256. Take them away before anything they describe can be replaced: a
    # shot rendered again under its key is a new file (its encode can differ), and a cut stopped
    # after that, or part way through the master, then leaves no report that reads as the check
    # of files it does not describe. They are written again once the new files are all in place.
    for name in REPORTS:
        try:
            os.remove(os.path.join(cut_dir, name))
        except FileNotFoundError:
            pass
    ledger = Ledger(os.path.join(work, "ledger.json"), film.get("budget", {}))
    shots = [render.render_shot(root, film, s, tier, work, ledger) for s in film["shots"]]
    # Named by every shot's full key and the SHA-256 of its file as it is now, in order: the same
    # name is the same footage. A key fixes the frames, not the bytes of their H.264 encode, so a
    # shot rendered again under its key can be a slightly different file (EVALUATION.md, Honest
    # limits); the joined picture is then joined again from it.
    for s in shots:
        s["sha256"] = _sha256(s["video"])
    keys = hashlib.sha256("\n".join(f"{s['key']} {s['sha256']}" for s in shots).encode()).hexdigest()
    picture = os.path.join(cut_dir, f"picture-{keys}.mp4")
    if not os.path.exists(picture):
        concat([s["video"] for s in shots], picture + ".partial.mp4")
        os.replace(picture + ".partial.mp4", picture)
    tel = film_telemetry(film, shots)
    duration = filmlib.total_frames(film) / film["fps"]
    x = design_sound(root, film, tel, duration)
    wav = None
    loud = None
    if x is not None:
        raw = os.path.join(cut_dir, "mix.wav")
        audio.write_wav(raw, x, peak_db=-1.0)
        wav = os.path.join(cut_dir, "mix-master.wav")
        loud = mix.master(raw, wav, lufs=lufs)
    master = os.path.join(cut_dir, f"{film.get('slug', 'film')}-{tier}.mp4")
    grade = film.get("finish", {}).get("grade", "")
    # with a grade, the frames the grade made, for the checks to time (see mux)
    view = os.path.join(cut_dir, f"{film.get('slug', 'film')}-{tier}.graded.mkv") if grade else None
    tag = mux(picture, wav, master + ".partial.mp4", grade=grade, grain=filmlib.grain(film, tier),
              view=view and view + ".partial.mkv")
    os.replace(master + ".partial.mp4", master)
    if view:
        os.replace(view + ".partial.mkv", view)
    result = {"tier": tier, "master": master, "picture": picture, "shots": shots, **({"graded_view": view, "mux": tag} if view else {}),
              "rendered": [s["shot"] for s in shots if not s["cached"]],
              "reused": [s["shot"] for s in shots if s["cached"]],
              "loudness": loud and {**loudness(master), "loudnorm_reads_master_wav": float(loud["input_i"])}}
    ledger.record("cut", tier=tier, master=os.path.basename(master), rendered=result["rendered"], reused=result["reused"])
    _publish(os.path.join(cut_dir, "cut.json"), json.dumps(result, indent=1))
    return result
