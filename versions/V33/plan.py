"""Validate director-authored treatments before spending render time."""

from pathlib import Path
import json, hashlib, re, math
from itertools import combinations


def digest(brief):
    return hashlib.sha256(brief.strip().encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def name_ok(name):
    require(
        re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,45}", name), "invalid production name"
    )


def numbers(row, length):
    require(
        len(row) == length
        and all(type(x) in (int, float) and math.isfinite(x) for x in row),
        "bad numeric vector",
    )


def ordered(keys, cols):
    require(keys and keys[0][0] == 0, "track must start at zero")
    last = -1
    for k in keys:
        numbers(k, cols)
        require(last < k[0] <= 12, "unordered track")
        last = k[0]


def compile_plan(p, brief):
    require(
        brief and p["brief_sha256"] == digest(brief),
        "brief changed, re-direct the treatment",
    )
    require(p["place"] in ["reef", "rooftop", "marsh"], "unknown location")
    actors = {a["id"]: dict(a) for a in p["actors"]}
    p = dict(p, actors=[actors[a["id"]] for a in p["actors"]])
    ids = set()
    for a in p["actors"]:
        name_ok(a["id"])
        require(a["id"] not in ids, "duplicate actor")
        ids.add(a["id"])
        ordered(a["path"], 6)
        require(a.get("size", 1) > 0, "invalid size")
        if a["shape"] == "span":
            ordered(a["length"], 2)
            require(all(k[1] > 0 for k in a["length"]), "zero scale")
        if "attach" in a:
            at, target, *offset = a["attach"]
            numbers([at, *offset], 4)
            require(
                0 <= at < 12 and target in ids - {a["id"]}, "attach to earlier actor"
            )
            a["_parent"] = actors[target]
    for a in p["actors"]:
        if "grasp" in a:
            target, start, catch, release, end = a["grasp"]
            require(
                target in ids
                and target != a["id"]
                and 0 <= start < catch < release < end <= 12,
                "bad grasp",
            )
            a["_prop"] = {k: v for k, v in actors[target].items() if k != "_prop"}
    last = -1
    require(p["shots"] and p["shots"][0][0] == 0, "missing opening")
    for t, who, a, b in p["shots"]:
        require(
            last < math.ceil(24 * t) < 288 and (who is None or who in ids), "bad shot"
        )
        last = math.ceil(24 * t)
        for k in (a, b):
            numbers(k, 7)
            require(12 <= k[6] <= 105 and k[5] > 0.1, "invalid camera")
    last = -0.5
    require(p["narration"] and p["music"][2] >= 0.1, "missing sound")
    for at, line in p["narration"]:
        require(last + 0.5 <= at <= 11.5 and line.strip(), "bad narration")
        last = at
    for at, fx, pan in p["effects"]:
        require(0 <= at < 12 and -1 <= pan <= 1, "bad cue")
    return dict(
        p,
        brief=brief,
        seed=int(digest(brief + p["place"])[:8], 16),
        voices=[p["voice"]],
        lines=[[t, 0, s] for t, s in p["narration"]],
    )


def slate(items):
    require(len(items) == 3, "three treatments required")
    for a, b in combinations(items, 2):
        require(a["brief"] == b["brief"], "mixed briefs")
        for key in ("place", "choice", "tone", "music", "narration"):
            require(a[key] != b[key], "repeated " + key)

        def signature(p):
            return (
                sorted(x["shape"] for x in p["actors"]),
                [math.ceil(x[0] * 24) for x in p["shots"]],
                sorted(str(x["path"]) for x in p["actors"]),
            )

        require(
            all(x != y for x, y in zip(signature(a), signature(b))),
            "repeated cast, cuts or blocking",
        )


def commission(name, brief):
    name_ok(name)
    require(brief.strip(), "empty brief")
    folder = Path("work", "briefs", name)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "plans").mkdir()
    (folder / "brief.txt").write_text(brief.strip() + "\n")
    return folder, digest(brief)


def make(folder=Path(".")):
    brief = (folder / "brief.txt").read_text().strip()
    plans = {}
    for f in sorted((folder / "plans").glob("*.json")):
        name_ok(f.stem)
        plans[f.stem] = compile_plan(json.loads(f.read_text()), brief)
    Path("scripts.json").write_text(json.dumps(plans, indent=2))
    return plans


if __name__ == "__main__":
    make()
