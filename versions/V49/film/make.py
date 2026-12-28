"""Sends one part of the work to the rented card, and brings back what came of it. Only with --spend, and never above it."""
import hashlib, json, os, re
from . import plan

NOTE = "made.json"                                  # {result: {"job": what was asked, "of": {file it was made from: its fingerprint}}}


def name(film): return re.sub("[^a-z0-9]+", "-", film["title"].lower()).strip("-") or "film"


def needs(job): return job["refs"] if "refs" in job else [job.get("first") or job["clip"]]


def here(folder, path): return os.path.join(folder, os.path.basename(path))


def notes(folder):
    p = os.path.join(folder, NOTE); return plan.load(p) if os.path.exists(p) else {}


def prints(job, folder):
    """The fingerprints of the files a job is made from."""
    R = {}
    for p in needs(job):
        if os.path.exists(here(folder, p)):
            with open(here(folder, p), "rb") as f: R[os.path.basename(p)] = hashlib.sha256(f.read()).hexdigest()[:16]
    return R


def fresh(job, folder, made):
    """The result is there, and was made by these very words and numbers from these very files."""
    return os.path.exists(here(folder, job["out"])) and made.get(job["out"]) == {"job": job, "of": prints(job, folder)}


def run(film, part, folder, spend, cloud=None):
    J = plan.jobs(film, part, name(film))
    if not J: print("nothing to do: the plan has no " + {"finish": "cut"}.get(part, part)); return 1
    made = notes(folder); todo = []
    for j in J:                                                                                       # a file with no note was put there by hand: it stays
        by_hand = part != "finish" and j["out"] not in made and os.path.exists(here(folder, j["out"]))
        if not by_hand and (any(p in {q["out"] for q in todo} for p in needs(j)) or not fresh(j, folder, made)): todo.append(j)
    c = plan.price(part, todo); new = {j["out"] for j in todo}
    if not todo: print(f"all {len(J)} are there already"); return 0
    if spend is None: print(f'"{part}": {len(todo)} to make, about {c:.2f} dollars. Say --spend {c * 1.3:.2f} to do it.'); return 1
    if c > spend: print(f'"{part}" would cost about {c:.2f} dollars, more than --spend {spend:.2f}. Nothing was started.'); return 1
    first = sorted({p for j in todo for p in needs(j)} - new); lost = [os.path.basename(p) for p in first if not os.path.exists(here(folder, p))]
    if lost: print("not in " + folder + ": " + ", ".join(lost)); return 1
    os.makedirs(folder, exist_ok=True); cloud = cloud or Modal(); cloud.put(first, folder)              # what was chosen here is what is used there
    for j in todo:                                                                                    # one at a time: what is paid for is kept
        cloud.do(part, j); cloud.get(j["out"], folder); made[j["out"]] = {"job": j, "of": prints(j, folder)}; note = os.path.join(folder, NOTE)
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
