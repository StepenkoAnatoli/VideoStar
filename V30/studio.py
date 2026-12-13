"""Run a single production at a time from V30."""

from pathlib import Path
import argparse, hashlib, json, subprocess, sys, re
from plan import compile_all


def fingerprint(plan):
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode())
    for file in [
        "shot.py",
        "sets.py",
        "geometry.py",
        "assembly.py",
        "engine.py",
        "surf.frag",
        "surf.vert",
        "assets/wood.jpg",
        "assets/studio.hdr",
    ]:
        digest.update(Path(file).read_bytes())
    if plan.get("asset"):
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.glb", plan["asset"]):
            raise ValueError("local GLB only")
        digest.update((Path("assets") / plan["asset"]).read_bytes())
    return digest.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["proof", "render", "check"])
    ap.add_argument("project")
    args = ap.parse_args()
    path = Path(args.project)
    extra = path if path.suffix == ".json" else None
    name = extra.stem if extra else args.project
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,40}", name):
        ap.error("invalid project name")

    def run(*args):
        subprocess.run([sys.executable, *args], check=True)

    if args.stage == "check":
        run("qa.py", name)
        run("listen.py", name)
        return
    plans = compile_all(extra)
    if name not in plans:
        ap.error("unknown project")
    stamp = Path(name + "-proof.sha256")
    key = fingerprint(plans[name])
    if args.stage == "proof":
        run("shot.py", name, "--proof")
        stamp.write_text(key)
        print("Review", name + "-proof.jpg", "before rendering.")
    else:
        if not stamp.exists() or stamp.read_text() != key:
            ap.error("generate a current proof first")
        run("../V28/speak.py", name)
        subprocess.run(["bash", "finish.sh", name], check=True)


if __name__ == "__main__":
    main()
