"""Draw exact exposure times around high-speed events, using the same 24 fps clock as the edit."""

import json, sys, subprocess
from pathlib import Path
from finish import finish


def insert_frames(name):
    out = Path("native") / name
    out.mkdir(parents=True, exist_ok=True)
    p = json.load(open(name + ".json"))
    p["samples"] = 96
    take = name + "_insert"
    Path(take + ".json").write_text(json.dumps(p))
    for j, a, b in p["inserts"]:
        subprocess.run(
            [
                "bash",
                "shoot.sh",
                take,
                str(out),
                "432",
                "3",
                str(96 * j + a),
                str(96 * j + b),
            ],
            check=True,
        )
        for i in range(96 * j + a, 96 * j + b + 1):
            finish(out, i)


if __name__ == "__main__":
    insert_frames(sys.argv[1])
