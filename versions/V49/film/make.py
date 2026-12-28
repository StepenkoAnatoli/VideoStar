"""Sends one part of the work to the rented card, and brings back what came of it. Only with --spend, and never above it."""
import json, os, re
from . import plan


def run(film, part, folder, spend, cloud=None):
    name = re.sub("[^a-z0-9]+", "-", film["title"].lower()).strip("-") or "film"; J = plan.jobs(film, part, name); here = lambda p: os.path.join(folder, os.path.basename(p))
    if not J: print("nothing to do: the plan has no " + {"finish": "cut"}.get(part, part)); return 1
    note = os.path.join(folder, "made.json"); made = plan.load(note) if os.path.exists(note) else {}
    todo = [j for j in J if not os.path.exists(here(j["out"])) or made.get(j["out"], j) != j]          # new, or its words, seed or start picture changed
    c = plan.price(part, todo)
    if not todo: print(f"all {len(J)} are there already"); return 0
    if spend is None: print(f'"{part}": {len(todo)} to make, about {c:.2f} dollars. Say --spend {c * 1.3:.2f} to do it.'); return 1
    if c > spend: print(f'"{part}" would cost about {c:.2f} dollars, more than --spend {spend:.2f}. Nothing was started.'); return 1
    needs = lambda j: j["refs"] if part == "start" else [j["first"] if part == "takes" else j["clip"]]
    lost = sorted({p for j in todo for p in needs(j) if not os.path.exists(here(p))} - {j["out"] for j in todo})
    if lost: print("not in " + folder + ": " + ", ".join(os.path.basename(p) for p in lost)); return 1
    os.makedirs(folder, exist_ok=True); cloud = cloud or Modal()
    cloud.put(sorted({p for j in todo for p in needs(j)} - {j["out"] for j in todo}), folder)          # what was chosen here is what is used there
    for j in todo:                                                                                    # one at a time: what is paid for is kept
        cloud.do(part, j); cloud.get(j["out"], folder); made[j["out"]] = j
        with open(note + ".part", "w", encoding="utf-8") as f: json.dump(made, f, indent=1)
        os.replace(note + ".part", note); print(os.path.basename(j["out"]), flush=True)
    return 0


class Modal:
    """The three engines of cloud.py, deployed in the owner's own account."""
    def __init__(s):
        import modal
        s.m = modal; s.v = modal.Volume.from_name("videostar"); s.on = {}

    def put(s, paths, folder):
        if paths:
            with s.v.batch_upload(force=True) as b:
                for p in paths: b.put_file(os.path.join(folder, os.path.basename(p)), "/" + p)

    def get(s, path, folder):
        to = os.path.join(folder, os.path.basename(path))
        with open(to + ".part", "wb") as f:
            for x in s.v.read_file(path): f.write(x)
        os.replace(to + ".part", to)

    def do(s, part, job):
        if part not in s.on: s.on[part] = s.m.Cls.from_name("videostar-film", {"start": "Start", "takes": "Take", "finish": "Finish"}[part])()
        s.on[part].go.remote([job])
