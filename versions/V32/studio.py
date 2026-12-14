"""Run from V32. Jobs in one directory share scripts.json."""

from director import make, direct
from pathlib import Path
import argparse, hashlib, json, subprocess, sys, re


def identity(plan, name):
    h = hashlib.sha256(json.dumps(plan, sort_keys=True).encode())
    for f in [
        "film.py",
        "acting.py",
        "voice.py",
        "score.py",
        *[
            Path("work") / name / f
            for f in ["timing.json", "0.wav", "1.wav", "2.wav", "3.wav"]
        ],
        "world.py",
        "puppet.py",
        "geometry.py",
        "engine.py",
        "surf.vert",
        "surf.frag",
        "assets/wood.jpg",
        "assets/studio.hdr",
    ]:
        h.update(Path(f).read_bytes())
    return h.hexdigest()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("stage", choices=["proof", "render", "blend", "check"])
    a.add_argument("name")
    a.add_argument("--prompt")
    args = a.parse_args()
    name = args.name
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,40}", name):
        a.error("invalid name")
    if args.prompt:
        if args.stage != "proof" or name in make():
            a.error("use proof with a fresh name")
        direct(args.prompt)
        Path("plans").mkdir(exist_ok=True)
        Path("plans", name + ".json").write_text(
            json.dumps(dict(prompt=args.prompt), indent=2)
        )
    plans = make()
    if name not in plans:
        a.error("unknown production")
    plan = plans[name]

    def run(*cmd):
        subprocess.run(cmd, check=True)

    py = sys.executable
    if args.stage == "check":
        run(py, "qa.py", name)
        run(py, "listen.py", name)
        return
    stamp = Path(name + ".proof")
    if args.stage == "proof":
        run(py, "voice.py", name)
        run(py, "motion_check.py", name)
        run(py, "film.py", name, "--proof")
        stamp.write_text(identity(plan, name))
        print("Review", name + ".jpg", "and scripts.json before rendering.")
        return
    if not stamp.exists() or stamp.read_text() != identity(plan, name):
        a.error("proof the current production first")
    if args.stage == "blend":
        run("bash", "armature.sh", name)
    else:
        run("bash", "finish.sh", name)
        run(py, "timeline.py", name)


if __name__ == "__main__":
    main()
