"""Offline captions for VideoStar cuts.

    python caption.py transcribe IN [--engine pocketsphinx|vosk|moonshine|whisper]
                                    [--script cues.json | --text "..."] [-o OUT.srt]
    python caption.py burn IN.mp4 SUBS.srt OUT.mp4 [--size 64 --margin 300]
    python caption.py check SUBS.srt
    python caption.py verify cues.json VOICE.wav [--engine pocketsphinx]

transcribe  writes OUT.srt, OUT.vtt and OUT.words.json (the timed words). With --script, a
            V42 cue sheet, the captions use the script's own words and punctuation and are
            timed by aligning the script to the audio, which is far more exact than open
            recognition. Without it, the engine's own words are used.
burn        draws the captions onto the picture with libass, in V18's Space Grotesk Bold (OFL),
            white with a black outline, in the lower third. Audio is copied unchanged.
check       lists cues that are too fast to read, too long, overlapping or over the line limit.
verify      the check V42 could not run: was every cue-sheet line actually spoken, and spoken
            on time? Exits 1 if any line fails.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import captions as C
import engines

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.normpath(os.path.join(HERE, "..", "V18", "fonts"))


def load_sheet(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        sheet = json.load(f)
    lines = sheet.get("lines")
    if not isinstance(lines, list) or not lines or not all(isinstance(x.get("text"), str) for x in lines):
        raise ValueError(f"{path}: a cue sheet needs a 'lines' list of {{start, text}}")
    return sheet


PACKAGES = {"pocketsphinx": "pocketsphinx", "vosk": "vosk", "moonshine": "moonshine-voice",
            "whisper": "faster-whisper"}


def run_engine(path: str, engine: str, script: str | None, **kw):
    """engines.transcribe with plain errors: a missing package or a model that cannot be
    downloaded or loaded becomes one line, not a traceback."""
    try:
        return engines.transcribe(path, engine, script=script, **kw)
    except ImportError:
        raise RuntimeError(f"{engine} is not installed: pip install {PACKAGES[engine]}") from None
    except (RuntimeError, ValueError):
        raise
    except Exception as e:  # model download or load failures come in many types
        raise RuntimeError(f"{engine} could not load or run its model ({type(e).__name__}: {str(e)[:200]})") from None


def cmd_transcribe(a) -> int:
    sheet = load_sheet(a.script) if a.script else None
    script = " ".join(x["text"] for x in sheet["lines"]) if sheet else a.text
    kw = {}
    if a.model:
        kw["model"] = a.model
    if a.language and a.engine == "whisper":
        kw["language"] = a.language
    words = run_engine(a.input, a.engine, script, **kw)
    rules = C.CueRules(max_chars=a.max_chars)
    cues = C.cues_from_script(sheet["lines"], words, rules) if sheet else C.build_cues(words, rules)
    base = os.path.splitext(a.output)[0]
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    with open(base + ".srt", "w", encoding="utf-8") as f:
        f.write(C.to_srt(cues))
    with open(base + ".vtt", "w", encoding="utf-8") as f:
        f.write(C.to_vtt(cues))
    with open(base + ".words.json", "w", encoding="utf-8") as f:
        f.write(C.words_to_json(words))
    problems = C.check_cues(cues, rules)
    print(f"{len(words)} words, {len(cues)} cues -> {base}.srt")
    for p in problems:
        print("  " + p)
    return 0


def probe_size(path: str) -> tuple[int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def burn(video: str, subs: str, out: str, *, size: int = 64, margin: int = 300) -> None:
    with open(subs, encoding="utf-8") as f:
        text = f.read()
    cues = C.parse_srt(text)
    w, h = probe_size(video)
    with tempfile.TemporaryDirectory() as tmp:
        # FFmpeg filter arguments treat ':' ',' '[' and quotes specially, so the subtitles and
        # fonts are given by plain relative names from inside a temporary folder; the input and
        # output paths, which are ordinary arguments, are made absolute.
        with open(os.path.join(tmp, "subs.ass"), "w", encoding="utf-8") as f:
            f.write(C.to_ass(cues, width=w, height=h, size=size, margin_v=margin))
        try:
            os.symlink(FONTS, os.path.join(tmp, "fonts"))
        except OSError:                      # e.g. Windows without symlink rights
            shutil.copytree(FONTS, os.path.join(tmp, "fonts"))
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", os.path.abspath(video),
               "-vf", "ass=filename=subs.ass:fontsdir=fonts", "-map", "0:v:0",
               "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", os.path.abspath(out)]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())


def cmd_burn(a) -> int:
    burn(a.input, a.subs, a.output, size=a.size, margin=a.margin)
    print(f"burned {a.subs} -> {a.output}")
    return 0


def cmd_check(a) -> int:
    with open(a.subs, encoding="utf-8") as f:
        cues = C.parse_srt(f.read())
    problems = C.check_cues(cues, C.CueRules(max_chars=a.max_chars))
    for p in problems:
        print(p)
    print(f"{len(cues)} cues, {len(problems)} problems")
    return 1 if problems else 0


def cmd_verify(a) -> int:
    sheet = load_sheet(a.cues)
    script = " ".join(x["text"] for x in sheet["lines"]) if a.engine == "pocketsphinx" and a.align else None
    words = run_engine(a.audio, a.engine, script)
    rep = C.compare_script(sheet, words, max_wer=a.max_wer, max_late=a.max_late)
    for r in rep["lines"]:
        mark = "ok " if r["ok"] else "BAD"
        late = "not heard" if r["late"] is None else f"{r['late']:+.2f} s"
        print(f"{mark} line {r['line']}: {r['text']!r} heard {r['heard']!r} (wer {r['wer']:.2f}, {late})")
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=1, ensure_ascii=False)
    return 0 if rep["ok"] else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("transcribe")
    t.add_argument("input")
    t.add_argument("--engine", default="pocketsphinx", choices=sorted(engines.ENGINES))
    g = t.add_mutually_exclusive_group()
    g.add_argument("--script", help="V42 cue sheet (JSON) whose text was spoken")
    g.add_argument("--text", help="plain text that was spoken (helps alignment or Whisper)")
    t.add_argument("--model", help="model folder or name for vosk, moonshine or whisper")
    t.add_argument("--language", help="whisper only, e.g. en or he")
    t.add_argument("--max-chars", type=int, default=32)
    t.add_argument("-o", "--output", default="work/captions.srt")
    t.set_defaults(func=cmd_transcribe)

    b = sub.add_parser("burn")
    b.add_argument("input")
    b.add_argument("subs")
    b.add_argument("output")
    b.add_argument("--size", type=int, default=64)
    b.add_argument("--margin", type=int, default=300)
    b.set_defaults(func=cmd_burn)

    c = sub.add_parser("check")
    c.add_argument("subs")
    c.add_argument("--max-chars", type=int, default=32)
    c.set_defaults(func=cmd_check)

    v = sub.add_parser("verify")
    v.add_argument("cues")
    v.add_argument("audio")
    v.add_argument("--engine", default="pocketsphinx", choices=sorted(engines.ENGINES))
    v.add_argument("--align", action="store_true",
                   help="pocketsphinx: align to the script instead of open recognition (proves timing, "
                        "not that the words are right)")
    v.add_argument("--max-wer", type=float, default=0.25, help="word error rate a line may have (default 0.25)")
    v.add_argument("--max-late", type=float, default=0.35, help="seconds a line may start early or late")
    v.add_argument("--report", help="write the per-line report as JSON")
    v.set_defaults(func=cmd_verify)

    a = p.parse_args(argv)
    try:
        return a.func(a)
    except (RuntimeError, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
