"""Command line: plan -> compile -> (render on a backend) -> qc -> sound -> finish -> score."""
from __future__ import annotations
import argparse, json, os, sys
from .interpret import draft_production
from .spec import Production
from .compile import compile_jobs
from . import memory, qc, audio, finish
from .styles import get_style

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSONS = os.path.join(HERE, "lessons.jsonl")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="videostar")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("prompt"); p.add_argument("--style"); p.add_argument("--title", default="Untitled"); p.add_argument("-o")
    c = sub.add_parser("compile"); c.add_argument("production"); c.add_argument("-o")
    q = sub.add_parser("qc"); q.add_argument("video"); q.add_argument("--duration", type=float)
    s = sub.add_parser("sound"); s.add_argument("production"); s.add_argument("out")
    f = sub.add_parser("finish"); f.add_argument("production"); f.add_argument("video"); f.add_argument("audio"); f.add_argument("out")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        prod = draft_production(a.prompt, a.style, a.title)
        txt = prod.to_json()
        open(a.o, "w").write(txt) if a.o else print(txt)
    elif a.cmd == "compile":
        prod = Production.load(a.production)
        text = json.dumps([b.action for s in prod.shots for b in s.beats]) + " " + " ".join(prod.props)
        jobs = compile_jobs(prod, memory.applicable(memory.load(LESSONS), text))
        txt = json.dumps(jobs, indent=2, ensure_ascii=False)
        open(a.o, "w").write(txt) if a.o else print(txt)
    elif a.cmd == "qc":
        r = qc.check(a.video, duration=a.duration)
        print(json.dumps(r, indent=2))
        return 1 if r["fails"] else 0
    elif a.cmd == "sound":
        prod = Production.load(a.production)
        raw = json.load(open(a.production))
        cues = [{"t": b.start + 0.1, "type": c} for sh in prod.shots for b in sh.beats for c in b.sound if c in ("breath", "wing_flutter", "click")]
        cues = raw.get("sound_cues", cues)
        mix = audio.design(cues, sum(s.duration for s in prod.shots), raw.get("ambience", "garden"), raw.get("music"))
        audio.write_wav(a.out, mix)
    elif a.cmd == "finish":
        prod = Production.load(a.production)
        st = get_style(prod.style)
        w, h = prod.size
        finish.run(finish.finish_cmd(a.video, a.audio, a.out, w, h, prod.fps, sum(s.duration for s in prod.shots), st.get("grade", ""), 3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
