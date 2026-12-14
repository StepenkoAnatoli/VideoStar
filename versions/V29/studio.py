"""Agent handoff, plan validation, proof and production in a per-job directory."""

from pathlib import Path
import argparse, sys, os, json, shutil, subprocess, hashlib, re, math
from copyplan import write

ROOT = Path(__file__).resolve().parent


def validate(p):
    def check(value, why):
        if not value:
            raise ValueError(why)

    def vector(v):
        return (
            isinstance(v, (list, tuple))
            and len(v) == 3
            and all(isinstance(x, (float, int)) and math.isfinite(x) for x in v)
        )

    check(p["set"] in ("field", "paper", "cost", "assembly"), "unknown set")
    check(len(p["shots"]) == 6, "six camera paths required")
    for a, b, c, d, f in p["shots"]:
        check(
            all(map(vector, [a, b, c, d])) and 12 <= f <= 180, "invalid lens or camera"
        )
        check(a != c and b != d, "camera meets target")
    if p["set"] == "cost":
        a, b, c = [p[k] for k in ("edit", "check", "limit")]
        check(
            all(type(x) == int for x in (a, b, c)) and 0 < a < c < a + b < 10,
            "require single-digit edit < limit < total",
        )
    if p["set"] == "paper":
        check(
            type(p["amount"]) == int
            and 0 < p["amount"] < 1000000
            and 0 < len(p["supplier"]) <= 21
            and 0 < len(p["serial"]) <= 12,
            "out of range invoice",
        )
    if p["set"] == "assembly":
        names = set()
        for ob in p["objects"]:
            check(ob["id"] not in names, "duplicate object")
            check(
                "parent" not in ob or ob["parent"] in names, "parent must precede child"
            )
            names.add(ob["id"])
            check(
                ob["kind"]
                in (
                    "joint",
                    "glb",
                    "light",
                    "line",
                    "box",
                    "sphere",
                    "ring",
                    "label",
                    "cylinder",
                ),
                "bad primitive",
            )
            if ob["kind"] == "glb":
                check(
                    re.fullmatch(r"[A-Za-z0-9_-]+[.]glb", ob["asset"]),
                    "use a local GLB filename",
                )
                check(vector(ob.get("size", [1, 1, 1])), "use xyz product scale")
            if ob["kind"] not in ("joint", "light", "glb"):
                check(ob.get("material") in p["materials"], "missing material")
            for key, track in ob.get("motion", {}).items():
                check(
                    key in ("rotate", "at", "scale") and len(track) >= 2,
                    "unsupported motion",
                )
                old = -1
                for t, v in track:
                    check(
                        0 <= t <= 24 and t > old and vector(v), "invalid animation knot"
                    )
                    old = t
    for j, a, b in p.get("inserts", []):
        check(0 <= j < 6 and 0 <= a <= b < 96, "bad insert")
    if "offsets" in p:
        check(
            len(p["offsets"]) == 6 and all(0 <= t < 2 for t in p["offsets"]),
            "bad speech times",
        )
    data = write(p)
    check(
        len(data["kickers"]) == 6 and all(len(s) <= 36 for s in data["kickers"]),
        "kickers must fit",
    )
    for (_, s, reading), title in zip(data["lines"], data["titles"]):
        check(
            0 < len(title) <= 32 and 0 < len(s) <= 65 and len(reading.split()) <= 13,
            "tighten voice or title",
        )
    return data


def brief(text):
    """Starter for recurring subjects. An agent authors a new assembly for other stories."""
    terms = set(re.findall("[a-z]+", text.lower()))
    choices = [
        key
        for key, words in [
            ("paper", {"invoice", "invoices", "duplicate"}),
            ("field", {"trail", "camp", "navigator"}),
            ("cost", {"budget", "holdshort", "verification"}),
        ]
        if terms & words
    ]
    if len(choices) != 1:
        raise ValueError(
            "Create an assembly plan for this brief. See DIRECTOR.md and example.py."
        )
    p = json.loads((ROOT / (choices[0] + ".json")).read_text())
    p["brief"] = text
    if p["set"] == "paper":
        match = re.search(r"\$([0-9,]+)", text)
        if match:
            p["amount"] = int(match[1].replace(",", ""))
    if p["set"] == "cost":
        for k in ("edit", "check", "limit"):
            money = re.search(k + r"\s+\$?(\d+)", text.lower())
            if money:
                p[k] = int(money[1])
    if "close" in terms or "macro" in terms:
        p["shots"][0][-1] = min(100, p["shots"][0][-1] * 1.12)
    if "reverse" in terms:
        for shot in p["shots"]:
            shot[:4] = [shot[1], shot[0], shot[3], shot[2]]
    validate(p)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["new", "check", "proof", "produce"])
    ap.add_argument("plan", type=Path)
    ap.add_argument("--brief")
    ap.add_argument("--master", action="store_true")
    opt = ap.parse_args()
    if opt.step == "new":
        new_plan = brief(opt.brief)
        with opt.plan.open("x") as f:
            json.dump(new_plan, f, indent=2)
        return
    p = json.loads(opt.plan.read_text())
    data = validate(p)
    if opt.step == "check":
        print(json.dumps(data, indent=2))
        return
    width, spp, count = (1080, 48, 96) if opt.master else (432, 3, 16)
    p["samples"] = count
    src = (
        list(ROOT.glob("*.py"))
        + list(ROOT.glob("*.sh"))
        + [ROOT / "clean.cpp", ROOT.parent / "V28/speak.py"]
    )
    for ob in p.get("objects", []):
        if ob["kind"] == "glb":
            src.append(opt.plan.resolve().parent / ob["asset"])
    h = hashlib.sha256(json.dumps([p, width, spp], sort_keys=True).encode())
    for f in sorted(src):
        h.update(f.name.encode())
        with f.open("rb") as stream:
            h.update(hashlib.file_digest(stream, "sha256").digest())
    work = ROOT / "jobs" / h.hexdigest()[:16]
    work.mkdir(exist_ok=True, parents=True)
    print(work, flush=True)
    for f in src:
        shutil.copy2(f, work / f.name)
    os.chdir(work)
    (work / "job.json").write_text(json.dumps(p, indent=2))
    (work / "scripts.json").write_text(json.dumps({"job": data}, indent=2))
    os.environ.setdefault("VOICE_DIR", str(ROOT / "models"))

    def run(*args):
        subprocess.run(list(map(str, args)), check=True)

    run("g++", "-O3", "-fopenmp", "-shared", "-fPIC", "clean.cpp", "-o", "clean.so")
    run(sys.executable, "display.py")
    run(sys.executable, "wear.py")
    command = ["bash", "shoot.sh", "job", "plates", width, spp, 0, count * 6 - 1]
    if opt.step == "proof":
        indices = [0, 1, 2, 3] + [count * j + count // 2 for j in range(1, 6)]
        run(*command, ",".join(map(str, indices)))
        run(sys.executable, "sheet.py", "plates", *indices)
        return
    run(sys.executable, "speak.py", "job")
    run(*command)
    run(sys.executable, "finish.py", "plates", 0, count * 6 - 1)
    if not opt.master and p.get("inserts"):
        run(sys.executable, "inserts.py", "job")
    run(sys.executable, "edit.py", "job", "plates", "cut")
    run(sys.executable, "qa.py", "cut")
    run(sys.executable, "timeline.py", "job=cut")


if __name__ == "__main__":
    main()
