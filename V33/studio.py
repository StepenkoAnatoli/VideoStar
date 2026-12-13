"""Run from V33. Jobs in one directory share scripts.json."""

from plan import make, name_ok, slate, commission
from pathlib import Path
import argparse, hashlib, json, subprocess, sys


def identity(plan, name):
    h = hashlib.sha256(json.dumps(plan, sort_keys=True).encode())
    for f in [
        "film.py",
        "cast.py",
        "shapes.py",
        "plan.py",
        "../V28/speak.py",
        "voice.py",
        "score.py",
        *[
            Path("work") / name / f
            for f in ["timing.json"]
            + [str(j) + ".wav" for j in range(len(plan["lines"]))]
        ],
        "world.py",
        "motion_check.py",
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
    a.add_argument(
        "stage", choices=["new", "slate", "proof", "render", "blend", "check"]
    )
    a.add_argument("names", nargs="+")
    a.add_argument("--project")
    a.add_argument("--prompt")
    args = a.parse_args()
    if args.stage == "new":
        if not args.prompt or len(args.names) != 1 or args.project:
            a.error("new needs a fresh project name and --prompt")
        folder, key = commission(args.names[0], args.prompt)
        print(
            "Follow DIRECTOR.md and write three plans under",
            folder / "plans",
            "with brief_sha256",
            key,
        )
        return
    if args.prompt:
        a.error("use new for a fresh brief")
    folder = Path(".")
    if args.project:
        name_ok(args.project)
        folder = Path("work", "briefs", args.project)
    plans = make(folder)
    if not set(args.names) <= plans.keys():
        a.error("unknown production in this project")
    if args.project:
        # Keep shared output paths distinct from the included films.
        for name in args.names:
            if not name.startswith(args.project + "_"):
                a.error(
                    "prefix each production name with the project name and underscore"
                )
    if args.stage == "slate":
        slate([plans[n] for n in args.names])
        for n in args.names:
            print(n, plans[n]["choice"], len(plans[n]["shots"]), "shots")
        return
    for name in args.names:
        name_ok(name)
        produce(args, name, plans[name], a)


def produce(args, name, plan, a):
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
