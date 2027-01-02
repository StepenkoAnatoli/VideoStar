"""Sends one part of the work to the rented card, and brings back what came of it.

Everything is known by what it was made from, never by its name alone. A result's `mark` is made of the words, the numbers
and the very bytes of the pictures and clips behind it. In the cloud it lies under that mark, so that two films never meet
and nothing that was paid for is paid for again: not after a lost connection, not after a change that is taken back. In the
film's own folder, `made.json` keeps the mark and a print of every file brought here. A file whose print is another one was
put there by hand, and stays. What is replaced goes to `old/` and comes back when the plan wants it again."""
import contextlib, errno, hashlib, json, math, os, shutil, time
from . import look, plan

NOTE, AWAY, WAS = "made.json", "kaggle.json", "from-kaggle.txt"              # what was made here; the notebook that works for this folder; that something came from one
ENGINE = 1                                          # goes up when cloud.py makes other pictures from the same job
FIGURES = 2                                         # goes up when stage.py, human.py, moves.py or close.py draw other figures from the same plan


FILES = ("first", "last", "before", "clip", "plate")             # what a job names beside "refs" that is a file


def digest(b): return hashlib.sha256(b).hexdigest()


def read(path):
    with open(path, "rb") as f: return f.read()


def needs(job): return job["refs"] if "refs" in job else [job[k] for k in FILES if k in job]


def notes(folder):
    p = os.path.join(folder, NOTE)
    try: N = plan.load(p) if os.path.exists(p) else {}
    except ValueError as e: raise ValueError(f"{p} cannot be read: {e}") from None
    if not isinstance(N, dict) or not all(isinstance(v, dict) and {"mark", "print"} <= set(v) for v in N.values()): raise ValueError(f"{p} is not a list of what was made here")
    return N


def by_hand(name, folder, made):
    """The file is there, and it is not the one that was brought here."""
    p = os.path.join(folder, name); return os.path.exists(p) and (name not in made or made[name]["print"] != digest(read(p)))


def mark(job, folder, data=None):
    """What the result is made from, in one word; none while something it needs is missing. data: {name: bytes}, if read before."""
    P = {n: os.path.join(folder, n) for n in needs(job)}
    if data is None and not all(map(os.path.exists, P.values())): return None
    return digest(json.dumps([ENGINE] + [FIGURES] * (FIGURES > 1 and ("stage" in job or "guide" in job)) + [{k: v for k, v in job.items() if k not in ("out", "refs", *FILES)}, [digest(data[n] if data else read(P[n])) for n in needs(job)]], sort_keys=True).encode())[:24]


def there(job, folder, made):
    """The result is here: put here by hand, or made from exactly this."""
    n = job["out"]; return by_hand(n, folder, made) or (os.path.exists(os.path.join(folder, n)) and made[n]["mark"] == mark(job, folder))


def behind(film, folder):
    """Pictures and takes that lie here but were made for other words, or from something that was: {name}."""
    made = notes(folder); B = set()
    for j in plan.jobs(film, "start") + plan.jobs(film, "takes"):
        if os.path.exists(os.path.join(folder, j["out"])) and not by_hand(j["out"], folder, made) and (B & set(needs(j)) or not there(j, folder, made)): B.add(j["out"])
    return B


def broken(path, frames=0):
    """Why this file cannot be used, or none. frames: how many pictures the clip needs at least."""
    if path.endswith(".png"): return None if look.picture(path) is not None else "is not a picture"
    n = look.count(path); return None if n >= max(frames, 1) else f"has {n} pictures, {frames} are needed"


def stored(folder, name, m): a, b = os.path.splitext(name); return os.path.join(folder, "old", f"{a}-{m}{b}")


def away(folder):
    """The note of the notebook that works for this folder, or none."""
    p = os.path.join(folder, AWAY)
    if not os.path.exists(p): return None
    try: note = plan.load(p)
    except ValueError as e: raise ValueError(f"{p} cannot be read: {e}") from None
    if not (isinstance(note, dict) and {"notebook", "part", "sent", "sure"} <= set(note)): raise ValueError(f"{p} is not the note of a notebook. This tool needs that name: move the file elsewhere")
    return note


def kept(job, m, folder):
    """Where in this folder an earlier result with this mark lies whole, or none: replaced, brought by kaggle.py, or made by here.py."""
    b = os.path.splitext(job["out"])[1]
    for p in (stored(folder, job["out"], m), os.path.join(folder, "store", "film", m + b)):
        if os.path.exists(p) and not broken(p, job.get("frames", 0)): return p


def write(folder, made):
    p = os.path.join(folder, NOTE)
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(made, f, indent=1)
    os.replace(p + ".part", p)


def place(new, name, m, folder, made):
    """Puts a file under its name. The one that was there is kept; the note is written first, so that it never lies."""
    p = os.path.join(folder, name); os.makedirs(os.path.join(folder, "old"), exist_ok=True)
    if by_hand(name, folder, made): os.replace(new, stored(folder, name, m)); print(f"{name}: yours stays, the made one is in old"); return
    if os.path.exists(p): os.replace(p, stored(folder, name, made[name]["mark"]))
    made[name] = {"mark": m, "print": digest(read(new))}; write(folder, made); os.replace(new, p)


@contextlib.contextmanager
def alone(folder):
    """One run at a time in a folder. The system lets go of the lock when the run ends, however it ends. Some drives have no locks."""
    with open(os.path.join(folder, "busy"), "a+") as f:
        try:
            if os.name == "nt": import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            if e.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES, errno.EDEADLK): raise ValueError(f"another run is at work in {folder}") from None
            print(f"{folder}: this drive has no locks. Take care that one run is at work at a time")
        yield


def run(film, part, folder, spend, cloud=None, clock=time.monotonic):
    if spend is not None and not (plan.num(spend) and spend > 0): raise ValueError("--spend needs a sum above 0")
    J = plan.jobs(film, part)
    if not J: raise ValueError("nothing to do: the plan has no " + {"finish": "cut"}.get(part, part))
    os.makedirs(folder, exist_ok=True)
    if part != "start": warn(film, part, J, folder)
    note = spend is not None and away(folder)
    if note: raise ValueError(f"a notebook on Kaggle works for {folder}, or its results are still to be fetched: run `{note['part']}` with --on kaggle first. To pay for the work instead, delete {os.path.join(folder, AWAY)}")
    with alone(folder): return work(J, part, folder, spend, cloud, clock)


def warn(film, part, J, folder):
    for n in sorted(behind(film, folder) & {n for j in J for n in needs(j)}): print(f"{n} was made for an earlier plan, or from a picture that is gone. It is used as it is; `{'start' if part == 'takes' else 'takes'}` makes it anew")


def unfit(todo, folder):
    """What these jobs need and cannot use: a file that is not there, or is not what it should be."""
    new = {j["out"] for j in todo}; W = []
    for j in todo:
        for n in set(needs(j)) - new:
            p = os.path.join(folder, n); why = "is not there" if not os.path.exists(p) else broken(p, j.get("b", j.get("to", -1) if n == j.get("before") else -1) + 1); W += [f"{n} {why}"] if why else []
    return sorted(set(W))


def work(J, part, folder, spend, cloud, clock):
    made = notes(folder); todo = []; here = lambda n: os.path.join(folder, n); hand = 0
    for j in J:
        if by_hand(j["out"], folder, made): hand += 1; continue
        if {q["out"] for q in todo} & set(needs(j)): todo.append(j); continue                          # what it is made from will be another
        m = mark(j, folder)
        if m and os.path.exists(here(j["out"])) and made[j["out"]]["mark"] == m: continue
        p = kept(j, m, folder) if m else None
        if p: a, b = os.path.splitext(j["out"]); shutil.copyfile(p, here(a + ".part" + b)); place(here(a + ".part" + b), j["out"], m, folder, made); print(f'{j["out"]}: the earlier one is back'); continue
        todo.append(j)
    todo = plan.ordered(todo)
    if not todo: print(f"all {len(J)} are there" + (f", {hand} of them put there by hand" if hand else "")); return 0
    new = {j["out"] for j in todo}; W = unfit(todo, folder); free = getattr(cloud, "free", False)         # nothing that cannot work is sent to a card
    if W: raise ValueError(f"{folder}: " + "; ".join(W))
    if free: pay = []
    elif spend is not None:                                                                              # what lies in the store is only fetched
        cloud = cloud or Modal(); far = lambda j: f"film/{mark(j, folder)}{os.path.splitext(j['out'])[1]}"; pay = [j for j in todo if set(needs(j)) & new or not cloud.has(far(j))]
    else: pay = todo
    c = plan.price(part, pay)
    if spend is None and not free: print(f'"{part}": {len(todo)} to make, about {c:.2f} dollars on Modal; what the store has already is free. Say --spend {math.ceil(c * 150) / 100:.2f} to do it. Without Modal and without paying: --on kaggle (not for a business), or --on here'); return 1
    if not free and c > spend: print(f'"{part}" would cost about {c:.2f} dollars, more than --spend {spend:.2f}. Nothing was started.'); return 1
    t0 = None; up = set()                                                                             # the models that are loaded
    for k, j in enumerate(todo):                                                                      # one at a time: what is paid for is kept
        if by_hand(j["out"], folder, made): continue                                                  # it came while the others were made
        B = {n: read(here(n)) for n in needs(j)}; m = mark(j, folder, B); a, b = os.path.splitext(j["out"]); far = f"film/{m}{b}"; at = {n: f"film/in/{digest(x)[:24]}{os.path.splitext(n)[1]}" for n, x in B.items()}
        if not cloud.has(far):
            used = 0 if t0 is None else (clock() - t0) * plan.RATE[part]                              # as if the card had run all this time
            tail = plan.WAIT * len(up) * plan.RATE[part]                                                  # every card that was used is paid until it is given back
            if used and not free and used + tail + plan.price(part, [j], loaded=j.get("model") in up) > spend: print(f"stopped: about {used:.2f} dollars are used, and one more would pass --spend {spend:.2f}. {len(todo) - k} are left; run again to go on."); return 1
            t0 = clock() if t0 is None else t0; cloud.put({at[n]: x for n, x in B.items()})
            q = dict(j, out=far); q.update({"refs": [at[n] for n in j["refs"]]} if "refs" in j else {k: at[j[k]] for k in FILES if k in j}); cloud.do(part, q); up.add(j.get("model"))
        p = here(a + ".part" + b)
        for _ in range(2):                                                                            # the cloud gives a name only to what is whole, so the way here is at fault
            cloud.get(far, p); why = broken(p, j.get("frames", 0))
            if not why: break
        else: os.remove(p); raise ValueError(f'{j["out"]} was made, but the copy that came here {why}. It is safe in the store as {far}, and running again fetches it unpaid')
        place(p, j["out"], m, folder, made); print(j["out"], flush=True)
    return 0


class Modal:
    """The three engines of cloud.py, deployed in the owner's own account."""
    def __init__(s):
        try: import modal
        except ImportError: raise ValueError("this step needs Modal: pip install modal, then modal setup (README, \"Setting Modal up\"). Without it, and free, but not for a business: --on kaggle") from None
        s.m = modal; s.v = modal.Volume.from_name("videostar"); s.on = {}; s.names = None

    def has(s, path):
        """The names are asked for once: Modal refuses who asks for every file by itself. What came since is not made twice, cloud.py looks again."""
        if s.names is None:
            try: s.names = {e.path.strip("/") for e in s.v.listdir("film")}
            except (FileNotFoundError, s.m.exception.NotFoundError): s.names = set()
        return path in s.names

    def put(s, files):
        import io
        with s.v.batch_upload(force=True) as b:
            for path, x in files.items(): b.put_file(io.BytesIO(x), "/" + path)

    def get(s, path, to):
        with open(to, "wb") as f:
            for x in s.v.read_file(path): f.write(x)

    def do(s, part, job):
        k = part, job.get("model"), "hands" in job or part == "finish" and "guide" in job; led = k[1] == "bodies"
        try:
            if led and k not in s.on: s.m.Volume.from_name("videostar-models").listdir("depth/model.safetensors")               # what `fetch` stores last: without it the card would start for nothing
            if k not in s.on: s.on[k] = s.m.Cls.from_name("videostar-film", "Lead" if led else "Hands" if "hands" in job else "FinishHands" if "guide" in job else {"start": "Start", "takes": "Take", "finish": "Finish"}[part])(**({"model": k[1]} if k[1] and not led else {}))
            s.on[k].go.spawn([job]).get()
        except s.m.exception.NotFoundError as e: raise ValueError(f'Modal: {e}\nThe engines or the models in the Modal account are not there, or older than this tool: README, "Setting Modal up, once"') from None
        s.names = (s.names or set()) | {job["out"]}      # sent off by itself: it goes on when this end is lost, and is not done twice
