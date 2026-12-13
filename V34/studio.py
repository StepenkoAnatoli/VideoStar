"""Validate a director-authored commission and run a local production."""

import argparse, hashlib, json, subprocess, sys, re, os
from pathlib import Path


def verify(brief, slate, plans):
    if hashlib.sha256(brief.encode()).hexdigest() != slate["brief_sha256"]:
        raise ValueError("Prompt changed. Direct a new slate before rendering.")
    src = slate["source"]
    if not re.fullmatch(r"[0-9a-f]{40}", src["commit"]) or not all(
        src[k].strip() for k in ("repository", "path", "claim", "limit")
    ):
        raise ValueError("Pin the source and state the limits of the analogy")
    films = slate["films"]
    if len(films) != 3 or any(len(f) != 4 for f in films.values()):
        raise ValueError(
            "Three treatments with tone, belief, evidence and consequence required"
        )
    for field in zip(*films.values()):
        if len({x.strip().casefold() for x in field if x.strip()}) != 3:
            raise ValueError("Repeated story beat")
    rev = slate["revision"]
    if (
        rev["parent"] not in films
        or rev["cut"] in films
        or set(plans) != set(films) | {rev["cut"]}
    ):
        raise ValueError("Revision needs a distinct cut and a known parent")
    if len({plans[n]["prop"] for n in films}) != 3:
        raise ValueError("Repeated staging")
    for name, p in plans.items():
        if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,48}", name):
            raise ValueError("Use a simple film name")
        if bool(p.get("revision")) != (name == rev["cut"]) or (
            p.get("revision")
            and (p["prop"] != "egg" or plans[rev["parent"]]["prop"] != "egg")
        ):
            raise ValueError("This revision stages the egg story")
        expected = {
            "egg": ("garden", "chick"),
            "mouse": ("dome", "mouse"),
            "ice": ("forest", "bear"),
        }
        if (p["setting"], p["animals"][1]) != expected[p["prop"]] or p["animals"][
            0
        ] not in ("bear", "rabbit", "fox"):
            raise ValueError("Unsupported scene or cast")
        last = -1
        for at, i, line in p["lines"]:
            if not last + 0.25 < at < 11.75 or i not in (0, 1) or not line.strip():
                raise ValueError("Invalid dialogue cue")
            last = at
        if last < 0 or len(p["voices"]) != 2:
            raise ValueError("Missing voices or lines")
    return list(plans)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("prompt")
    cli.add_argument("--mode", choices=["check", "proof", "render"], default="check")
    args = cli.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    plans = json.loads(Path("scripts.json").read_text())
    names = verify(
        args.prompt.strip() + "\n", json.loads(Path("slate.json").read_text()), plans
    )
    print("Approved slate", names)
    if args.mode == "check":
        return

    def run(*cmd):
        subprocess.run([sys.executable, *cmd], check=True)

    for checksum in ["assets.sha256", "../V28/models.sha256"]:
        subprocess.run(["sha256sum", "-c", checksum], check=True)
    run("voice.py", *names)
    run("score.py", *names)
    for name in names:
        if args.mode == "proof":
            run("film.py", name, "--proof")
        else:
            run("film.py", name)
            run("captions.py", name)
            run("qa.py", name)
            run("timeline.py", name)
            run("listen.py", name)


if __name__ == "__main__":
    main()
