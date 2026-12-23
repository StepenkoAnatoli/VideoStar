"""Cut a long video into short vertical clips.

    python clips.py plan VIDEO [--transcript FILE.srt|.vtt] [-n 3] [--min 15] [--max 60]
                         [--keyword WORD ...] [-o plan.json]
    python clips.py check VIDEO plan.json
    python clips.py render VIDEO plan.json OUTDIR [--size 1080x1920] [--fill blur|crop] [--fps 30]
                           [--vcodec libx264|libopenh264|mpeg4]

The idea comes from AutoClip (github.com/zhouxiaoka/autoclip, MIT): find the strongest moments
of a long recording, write them down as a cut plan, then cut and reframe them with FFmpeg. No
AutoClip code is used. AutoClip asks a language model to pick the moments; this file picks
them offline with three measurable signals, and also accepts a plan that a person or an agent
wrote by hand (`check` validates it before `render` cuts it).

How a plan is chosen
- Cut points: the start and end of the video, the end of every transcript sentence, the middle
  of every pause (audio below the quiet level for at least --pause seconds) and every scene
  change FFmpeg detects. When a transcript is given, only points between sentences are kept, so
  a clip never starts or ends in the middle of a sentence; if no clip of the asked length fits
  between sentences, `plan` says so instead of cutting mid-sentence. Without a transcript, and
  when no cut points fit, it falls back to fixed windows.
- Score of a window: how loud it is compared with the whole video (median level in dB above the
  video's median), how much of it is speech (share of non-quiet audio), how fast people talk
  (words per second, transcript only), keyword hits, and a small bonus when the first three
  seconds are louder than the video's median (a hook). Every part is written to the plan under
  "why", so a person can see why a clip was picked.
- The best non-overlapping windows win. Ties go to the earlier window.

Each rendered clip gets an .srt beside it with the transcript lines shifted to the clip's own
time, ready for a caption burn-in step.

Uses FFmpeg, ffprobe and NumPy.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field

import numpy as np

SAMPLE_RATE = 16000
HOP = 0.1  # seconds per loudness value
QUIET_DB = -45.0  # below this the audio counts as quiet whatever the video's level
SILENT_DB = -120.0  # level used for time with no sound at all (log10 of 1e-6 RMS)
PLAN_VERSION = 1
SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")

# Video encoders `render` can use. libx264 is the default and is GPL; mpeg4 is FFmpeg's own
# (LGPL) encoder and libopenh264 is Cisco's BSD-licensed H.264 encoder, if your FFmpeg has it.
VCODECS = {
    "libx264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"],
    "libopenh264": ["-c:v", "libopenh264", "-b:v", "8M"],
    "mpeg4": ["-c:v", "mpeg4", "-q:v", "3"],
}


# ---------------------------------------------------------------- media helpers
def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, **kw)


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def _video_span(path: str, stream: dict, file_start: float) -> tuple[float, float]:
    """Where the first video stream's picture starts and ends, in seconds on the file's own
    timeline (the one `ffmpeg -ss` seeks on, which begins at the file's start time). The picture
    can start later or end earlier than the sound."""
    start, dur = _num(stream.get("start_time")), _num(stream.get("duration"))
    if math.isfinite(start) and math.isfinite(dur) and dur > 0:
        return start - file_start, start - file_start + dur
    # Matroska/WebM keep no stream duration: read the first and last video packets.
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "packet=pts_time,duration_time", "-of", "csv=p=0", path], text=True)
    first, last = math.inf, -math.inf
    for line in out.stdout.splitlines():
        parts = line.strip().strip(",").split(",")
        pts = _num(parts[0]) if parts else float("nan")
        if not math.isfinite(pts):
            continue
        step = _num(parts[1]) if len(parts) > 1 else 0.0
        first = min(first, pts)
        last = max(last, pts + (step if math.isfinite(step) else 0.0))
    if not (math.isfinite(first) and math.isfinite(last)):
        return float("nan"), float("nan")
    return first - file_start, last - file_start


def probe(path: str) -> dict:
    """Size, frame rate and where the picture is in a video.

    `start` and `end` are where the first video stream's picture begins and ends on the file's
    timeline, so a cut never reaches into an audio-only head or tail; `duration` is end - start
    and `file_duration` is the container's own figure."""
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "stream=codec_type,width,height,r_frame_rate,start_time,duration"
               ":format=start_time,duration", "-of", "json", path], text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe could not read {path}: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    if v is None:
        raise ValueError(f"{path} has no video stream")
    n, d = (v.get("r_frame_rate") or "0/1").split("/")
    fmt = data.get("format", {})
    file_start = _num(fmt.get("start_time"))
    file_start = file_start if math.isfinite(file_start) else 0.0
    file_dur = _num(fmt.get("duration"))
    file_dur = file_dur if math.isfinite(file_dur) and file_dur > 0 else 0.0
    start, end = _video_span(path, v, file_start)
    if file_dur:
        end = min(end, file_dur)
    if not (math.isfinite(start) and math.isfinite(end) and end > start >= -0.05):
        raise ValueError(f"cannot tell where the video stream of {path} starts and ends")
    start = max(start, 0.0)
    return {"width": int(v["width"]), "height": int(v["height"]),
            "fps": float(n) / float(d) if float(d) else 0.0,
            "start": round(start, 6), "end": round(end, 6), "duration": round(end - start, 6),
            "file_duration": file_dur,
            "audio": any(s.get("codec_type") == "audio" for s in streams)}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def loudness(path: str, hop: float = HOP) -> np.ndarray:
    """RMS level in dBFS for each `hop` seconds of mono audio. Empty if there is no audio."""
    # aresample with first_pts=0 pads a late-starting track with silence, so index i is always
    # i * hop seconds on the file's timeline, the same one cuts and scene changes use.
    out = run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
               "-af", "aresample=async=1:first_pts=0", "-f", "s16le", "-"])
    if out.returncode != 0 or not out.stdout:
        return np.zeros(0)
    pcm = np.frombuffer(out.stdout, dtype="<i2").astype(np.float64) / 32768.0
    step = int(SAMPLE_RATE * hop)
    n = len(pcm) // step
    if n == 0:
        return np.zeros(0)
    frames = pcm[: n * step].reshape(n, step)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    return 20 * np.log10(np.maximum(rms, 1e-6))


def scene_changes(path: str, threshold: float = 0.35) -> list[float]:
    out = run(["ffmpeg", "-hide_banner", "-i", path, "-an", "-vf",
               f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"], text=True)
    return sorted({round(float(m), 3) for m in re.findall(r"pts_time:([0-9.]+)", out.stderr)})


# ---------------------------------------------------------------- transcripts
@dataclass
class Cue:
    start: float
    end: float
    text: str


_TIME = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def _secs(s: str) -> float:
    m = _TIME.fullmatch(s.strip())
    if not m:
        raise ValueError(f"bad timestamp {s!r}")
    h, mi, se, ms = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(se) + int(ms.ljust(3, "0")) / 1000


def read_transcript(path: str) -> list[Cue]:
    """Read an SRT or WebVTT file into cues, sorted by start time."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read().replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = [ln for ln in block.strip().split("\n") if ln.strip()]
        for i, ln in enumerate(lines):
            if "-->" in ln:
                a, b = ln.split("-->")
                b = b.strip().split()[0]
                body = " ".join(re.sub(r"<[^>]+>", "", x).strip() for x in lines[i + 1:])
                if body:
                    cues.append(Cue(_secs(a), _secs(b), body))
                break
    cues.sort(key=lambda c: (c.start, c.end))
    return cues


def _fmt(t: float) -> str:
    t = max(0.0, t)
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def clip_srt(cues: list[Cue], start: float, end: float) -> str:
    """Transcript lines inside [start, end), shifted so the clip starts at 0."""
    out, n = [], 0
    for c in cues:
        if c.end <= start or c.start >= end:
            continue
        n += 1
        out.append(f"{n}\n{_fmt(max(c.start, start) - start)} --> {_fmt(min(c.end, end) - start)}\n"
                   f"{c.text}\n")
    return "\n".join(out)


# ---------------------------------------------------------------- planning
# Western, full-width (Chinese, Japanese) and Arabic sentence ends, then closing quotes/brackets.
SENTENCE_END = re.compile(r"[.!?…。！？｡؟۔]['\"”’)」』）]*$")


def clean_text(text: str) -> str:
    """Text without invisible format characters (such as the right-to-left marks Arabic and
    Hebrew subtitles carry) and outer spaces, so its last visible character can be checked."""
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf").strip()


def pauses(levels: np.ndarray, quiet: float, min_len: float, hop: float = HOP) -> list[float]:
    """Middle of every run of quiet audio at least `min_len` seconds long."""
    marks, run_start = [], None
    q = np.append(levels < quiet, False)
    for i, is_quiet in enumerate(q):
        if is_quiet and run_start is None:
            run_start = i
        elif not is_quiet and run_start is not None:
            if (i - run_start) * hop >= min_len:
                marks.append(round((run_start + i) / 2 * hop, 3))
            run_start = None
    return marks


@dataclass
class Signals:
    duration: float  # where the picture ends, in seconds on the file's timeline
    levels: np.ndarray = field(default_factory=lambda: np.zeros(0))
    cues: list[Cue] = field(default_factory=list)
    scenes: list[float] = field(default_factory=list)
    hop: float = HOP
    _words: tuple | None = field(default=None, repr=False, compare=False)
    _median: float | None = field(default=None, repr=False, compare=False)
    start: float = 0.0  # where the picture starts


def cut_points(sig: Signals, pause_len: float = 0.4) -> list[float]:
    # Rounded inward, so rounding can never push the picture's own start or end out of range.
    pts = {math.ceil(sig.start * 1000) / 1000, math.floor(sig.duration * 1000) / 1000}
    if sig.cues:
        pts.update(round(c.end, 3) for c in sig.cues if SENTENCE_END.search(clean_text(c.text)))
        pts.update(round(c.start, 3) for c in sig.cues)
    if len(sig.levels):
        quiet = max(QUIET_DB, float(np.median(sig.levels)) - 15)
        pts.update(pauses(sig.levels, quiet, pause_len, sig.hop))
    pts.update(sig.scenes)
    return sorted(p for p in pts if sig.start <= p <= sig.duration)


def sentence_spans(cues: list[Cue]) -> list[tuple[float, float]]:
    """(start, end) of every sentence; a sentence runs over cues until one ends with . ! ? or …"""
    spans, first = [], None
    for c in cues:
        if first is None:
            first = c.start
        if SENTENCE_END.search(clean_text(c.text)):
            spans.append((first, c.end))
            first = None
    if first is not None:
        spans.append((first, cues[-1].end))
    return spans


def between_sentences(sig: Signals, t: float) -> bool:
    """True when `t` is not inside a sentence of the transcript (always True without one)."""
    return not any(s + 1e-3 < t < e - 1e-3 for s, e in sentence_spans(sig.cues))


def score_window(sig: Signals, start: float, end: float, keywords: list[str]) -> dict:
    why: dict[str, float] = {}
    if len(sig.levels):
        a, b = int(start / sig.hop), max(int(start / sig.hop) + 1, int(end / sig.hop))
        # Where the sound ends before the window does (audio shorter than video), count the
        # rest of the window as silence, so a mostly silent clip can't score as fully audible.
        seg = sig.levels[a:b]
        if len(seg) < b - a:
            seg = np.concatenate([seg, np.full(b - a - len(seg), SILENT_DB)])
        if sig._median is None:
            sig._median = float(np.median(sig.levels))
        med = sig._median
        quiet = max(QUIET_DB, med - 15)
        why["loudness"] = round(float(np.clip((np.median(seg) - med) / 6.0, -1, 1)), 3)
        why["speech"] = round(float(np.mean(seg >= quiet)), 3)
        hook = seg[:int(3 / sig.hop)]
        why["hook"] = 0.25 if float(np.median(hook)) > med else 0.0
    if sig.cues:
        if sig._words is None:  # cues are sorted by start in read_transcript
            sig._words = ([c.start for c in sig.cues],
                          [(c.end, re.findall(r"\w+", c.text.lower())) for c in sig.cues])
        starts, rest = sig._words
        lo, hi = bisect.bisect_left(starts, start - 1e-6), bisect.bisect_right(starts, end + 1e-6)
        words = [w for ce, ws in rest[lo:hi] if ce <= end + 1e-6 for w in ws]
        why["pace"] = round(min(len(words) / max(end - start, 1e-6) / 3.0, 1.0), 3)
        if keywords:
            kw = {k.lower() for k in keywords}
            why["keywords"] = round(min(sum(w in kw for w in words) * 0.25, 1.0), 3)
    total = (why.get("loudness", 0) + why.get("speech", 0) + why.get("hook", 0)
             + why.get("pace", 0) + why.get("keywords", 0))
    return {"score": round(total, 3), "why": why}


def choose(sig: Signals, n: int = 3, min_len: float = 15, max_len: float = 60,
           keywords: list[str] | None = None) -> list[dict]:
    if min_len <= 0 or max_len < min_len:
        raise ValueError("need 0 < --min <= --max")
    keywords = keywords or []
    pts = cut_points(sig)
    if sig.cues:
        spans = sentence_spans(sig.cues)
        pts = [p for p in pts if not any(s + 1e-3 < p < e - 1e-3 for s, e in spans)]
    cands = []
    for i, s in enumerate(pts):
        for e in pts[i + 1:]:
            length = e - s
            if length < min_len:
                continue
            if length > max_len:
                break
            r = score_window(sig, s, e, keywords)
            cands.append((r["score"], -s, -length, s, e, r["why"]))
    if not cands and sig.cues:
        raise ValueError(f"no clip of {min_len:g}-{max_len:g} s starts and ends between sentences; "
                         "try other --min/--max values")
    if not cands and sig.duration - sig.start < min_len:
        raise ValueError(f"the picture is {sig.duration - sig.start:.1f} s, shorter than --min "
                         f"{min_len:g} s")
    if not cands:
        # No transcript and no cut points fit: fall back to fixed windows of at least --min.
        length = min(max_len, sig.duration - sig.start)
        s = sig.start
        while s + min_len <= sig.duration + 1e-9 and len(cands) < 1000:
            e = min(s + length, sig.duration)
            r = score_window(sig, s, e, keywords)
            cands.append((r["score"], -s, -(e - s), s, e, r["why"]))
            s += length
    cands.sort(reverse=True)
    picked: list[dict] = []
    for score, _, _, s, e, why in cands:
        if len(picked) >= n:
            break
        if any(s < p["end"] and p["start"] < e for p in picked):
            continue
        picked.append({"start": round(s, 3), "end": round(e, 3), "score": score, "why": why})
    picked.sort(key=lambda c: c["start"])
    for i, c in enumerate(picked, 1):
        c["id"] = f"clip{i:02d}"
        if sig.cues:
            first = next((x.text for x in sig.cues if x.start >= c["start"] - 1e-6), "")
            c["title"] = first[:80]
    return picked


def plan(video: str, transcript: str | None = None, n: int = 3, min_len: float = 15,
         max_len: float = 60, keywords: list[str] | None = None, scenes: bool = True) -> dict:
    info = probe(video)
    sig = Signals(duration=info["end"], start=info["start"],
                  levels=loudness(video) if info["audio"] else np.zeros(0),
                  cues=read_transcript(transcript) if transcript else [],
                  scenes=scene_changes(video) if scenes else [])
    return {"version": PLAN_VERSION, "source": os.path.basename(video), "sha256": sha256(video),
            "duration": round(info["duration"], 3),
            "video_start": round(info["start"], 3), "video_end": round(info["end"], 3),
            "picked_by": "clips.py offline scoring",
            "settings": {"n": n, "min": min_len, "max": max_len, "keywords": keywords or []},
            "clips": choose(sig, n, min_len, max_len, keywords)}


def clip_id(clip: dict, number: int) -> str:
    """The id a clip renders under: its own, or clipNN from its place in the plan (1-based)."""
    return clip.get("id") or f"clip{number:02d}"


def check(plan_data: dict, duration: float, sha: str | None = None,
          video_start: float = 0.0) -> list[str]:
    """Problems with a plan (written here or by hand). Empty list means it can be rendered.

    Clips must lie where the picture is: from `video_start` to `duration` (the picture's end),
    both in seconds on the file's timeline, as `probe` reports them."""
    if not isinstance(plan_data, dict):
        return ["plan must be a JSON object"]
    problems = []
    if sha and plan_data.get("sha256") and plan_data["sha256"] != sha:
        problems.append("plan was made for a different file (sha256 differs)")
    clips = plan_data.get("clips")
    if not isinstance(clips, list) or not clips:
        return problems + ["plan has no clips"]
    ids = set()
    spans = []
    for i, c in enumerate(clips, 1):
        if not isinstance(c, dict):
            problems.append(f"clip #{i}: must be an object with start and end")
            continue
        if c.get("id") is not None and not isinstance(c["id"], str):
            problems.append(f"clip #{i}: id must be text")
            continue
        name = clip_id(c, i)
        try:
            raw = (c["start"], c["end"])
            if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in raw):
                raise TypeError
            s, e = float(raw[0]), float(raw[1])
        except (KeyError, TypeError, ValueError, OverflowError):
            problems.append(f"{name}: start and end must be numbers")
            continue
        if not (math.isfinite(s) and math.isfinite(e)):
            problems.append(f"{name}: start and end must be finite")
            continue
        if s < video_start - 0.05 or e > duration + 0.05:
            problems.append(f"{name}: {s}-{e} s is outside the picture, which runs "
                            f"{video_start:.3f}-{duration:.3f} s")
        if e - s < 1.0:
            problems.append(f"{name}: shorter than 1 s")
        # File names come from ids, and some file systems ignore case, so compare without it.
        if name.lower() in ids:
            problems.append(f"{name}: id used twice (ids must differ, also ignoring case)")
        if not SAFE_ID.fullmatch(name):
            problems.append(f"clip #{i}: id may only use letters, digits, - and _ (1-40 of them)")
        ids.add(name.lower())
        spans.append((s, e, name))
    spans.sort()
    for (s1, e1, n1), (s2, e2, n2) in zip(spans, spans[1:]):
        if s2 < e1:
            problems.append(f"{n1} and {n2} overlap")
    return problems


# ---------------------------------------------------------------- rendering
def parse_size(s: str) -> tuple[int, int]:
    w, h = (int(x) for x in s.lower().split("x"))
    if w <= 0 or h <= 0 or w % 2 or h % 2:
        raise ValueError("size must be two positive even numbers, like 1080x1920")
    return w, h


# Anamorphic footage (non-square pixels, e.g. 1440x1080 shown as 16:9) is first turned into
# square pixels at its display shape, so cropping and fitting see the picture as it is shown.
SQUARE_PIXELS = "scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1"


def reframe_filter(size: tuple[int, int], fill: str, fps: int) -> str:
    W, H = size
    if fill == "crop":
        return (f"[0:v]{SQUARE_PIXELS},scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},fps={fps},format=yuv420p,setsar=1[v]")
    if fill != "blur":
        raise ValueError("fill must be blur or crop")
    return (f"[0:v]{SQUARE_PIXELS},split=2[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"gblur=sigma=40,eq=brightness=-0.15[bg];"
            f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},format=yuv420p,setsar=1[v]")


def render(video: str, plan_data: dict, outdir: str, size=(1080, 1920), fill: str = "blur",
           fps: int = 30, transcript: str | None = None, vcodec: str = "libx264") -> list[dict]:
    if vcodec not in VCODECS:
        raise ValueError(f"vcodec must be one of {sorted(VCODECS)}")
    info = probe(video)
    problems = check(plan_data, info["end"], sha256(video), info["start"])
    if problems:
        raise ValueError("plan cannot be rendered: " + "; ".join(problems))
    os.makedirs(outdir, exist_ok=True)
    cues = read_transcript(transcript) if transcript else []
    results = []
    for i, c in enumerate(plan_data["clips"], 1):
        cid = clip_id(c, i)
        s, e = float(c["start"]), float(c["end"])
        out = os.path.join(outdir, f"{cid}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.3f}", "-i", video, "-t", f"{e - s:.3f}",
               "-filter_complex", reframe_filter(size, fill, fps), "-map", "[v]"]
        if info["audio"]:
            cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
        cmd += VCODECS[vcodec] + ["-movflags", "+faststart", out]
        r = run(cmd, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"FFmpeg failed on {cid}: {r.stderr.strip()[-400:]}")
        item = {"id": cid, "file": os.path.basename(out), "start": s, "end": e,
                "duration": round(probe(out)["duration"], 3)}
        # A clip cut where the source has no sound (none at all, or after its audio ends) comes
        # out with no audio track; say so rather than list it like the others.
        item["audio"] = bool(info["audio"]) and probe(out)["audio"]
        if cues:
            srt = os.path.join(outdir, f"{cid}.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write(clip_srt(cues, s, e))
            item["captions"] = os.path.basename(srt)
        if c.get("title"):
            item["title"] = c["title"]
        results.append(item)
    with open(os.path.join(outdir, "clips.json"), "w", encoding="utf-8") as f:
        json.dump({"source": os.path.basename(video), "size": f"{size[0]}x{size[1]}",
                   "fill": fill, "fps": fps, "vcodec": vcodec, "clips": results}, f, indent=2,
                  allow_nan=False)
    return results


# ---------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="pick clips and write a cut plan")
    p.add_argument("video")
    p.add_argument("--transcript")
    p.add_argument("-n", type=int, default=3)
    p.add_argument("--min", type=float, default=15)
    p.add_argument("--max", type=float, default=60)
    p.add_argument("--keyword", action="append", default=[])
    p.add_argument("--no-scenes", action="store_true")
    p.add_argument("-o", "--out", default="-")
    c = sub.add_parser("check", help="validate a cut plan against its video")
    c.add_argument("video")
    c.add_argument("plan")
    r = sub.add_parser("render", help="cut and reframe the clips of a plan")
    r.add_argument("video")
    r.add_argument("plan")
    r.add_argument("outdir")
    r.add_argument("--size", default="1080x1920")
    r.add_argument("--fill", default="blur", choices=["blur", "crop"])
    r.add_argument("--fps", type=int, default=30)
    r.add_argument("--transcript")
    r.add_argument("--vcodec", default="libx264", choices=sorted(VCODECS))
    a = ap.parse_args(argv)

    if a.cmd == "plan":
        try:
            data = plan(a.video, a.transcript, a.n, a.min, a.max, a.keyword, not a.no_scenes)
        except ValueError as e:
            print("problem:", e, file=sys.stderr)
            return 1
        text = json.dumps(data, indent=2, allow_nan=False)
        if a.out == "-":
            print(text)
        else:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            print(f"{len(data['clips'])} clips -> {a.out}")
        return 0
    with open(a.plan, encoding="utf-8") as f:
        data = json.load(f)
    if a.cmd == "check":
        info = probe(a.video)
        problems = check(data, info["end"], sha256(a.video), info["start"])
        for line in problems:
            print("problem:", line)
        print("ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    out = render(a.video, data, a.outdir, parse_size(a.size), a.fill, a.fps, a.transcript, a.vcodec)
    for item in out:
        print(f"{item['id']}: {item['start']:.2f}-{item['end']:.2f} s -> {item['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
