"""Replay the V36 commission against offline repository evidence."""

import hashlib, sys, json, subprocess, os, argparse
from pathlib import Path
from proof import collect


def validate(brief, plans, evidence):
    if (
        hashlib.sha256((brief.strip() + "\n").encode()).hexdigest()
        != "7480f3d12170ee856bd25ac1bd7b3a5542266783bb933c9e21b06564bdfebfc6"
    ):
        raise ValueError("A different brief requires new treatments")
    if evidence != json.loads(Path("evidence.json").read_text()):
        raise ValueError("Fixture drift")
    expected = {
        "Indent": ("S16", 0),
        "Encore": ("S12b", 1),
        "Reprice": ("S15b", 2),
        "Premiere": ("S12b", 1),
    }
    if set(plans) != set(expected):
        raise ValueError("Incomplete slate")
    for name, p in plans.items():
        if expected[name] != (p["case"], p["style"]) or bool(p.get("revision")) != (
            name == "Premiere"
        ):
            raise ValueError("Wrong stage")
        if p["cuts"][0] != 0 or any(
            b - a < 0.5 for a, b in zip(p["cuts"], p["cuts"][1:] + [16])
        ):
            raise ValueError("Bad shot")
        prev = -1
        for t, i, line in p["lines"]:
            if (
                not prev + 0.25 < t < 15.8
                or i not in range(len(p["voices"]))
                or not line.strip()
            ):
                raise ValueError("Bad dialogue cue")
            prev = t
        if prev < 0:
            raise ValueError("Missing dialogue")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("prompt")
    cli.add_argument("checkout", type=Path)
    cli.add_argument("--mode", choices=["check", "proof", "render"], default="check")
    a = cli.parse_args()
    repo = a.checkout.resolve()
    os.chdir(Path(__file__).resolve().parent)
    plans = json.loads(Path("scripts.json").read_text())
    validate(a.prompt, plans, collect(repo))
    if a.mode == "check":
        return
    for f in ["human.sha256", "assets.sha256", "../V28/models.sha256"]:
        subprocess.run(["sha256sum", "-c", f], check=True)

    def run(*args):
        subprocess.run([sys.executable, *args], check=True)

    run("voice.py", *plans)
    run("score.py", *plans)
    for name in plans:
        if a.mode == "proof":
            run("film.py", name, "--proof")
        else:
            subprocess.run(["bash", "finish.sh", name], check=True)
    if a.mode == "render":
        run("timeline.py", *plans)


if __name__ == "__main__":
    main()
