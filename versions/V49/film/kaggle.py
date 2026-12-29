"""The work of a film in a free Kaggle notebook: two NVIDIA T4 cards, about 30 hours a week for an account whose phone
number is confirmed. No Modal and no payment card. It is slow: what an H100 does in two minutes may take a T4 an hour.

`python -m film takes FILM DIR --on kaggle` sends the work off and comes back at once, with exit code 3. The same command
again asks how it goes, and when the notebook is done it brings everything into DIR (exit code 0). A notebook stops by itself
before Kaggle's twelve hours are over; the same command then sends what is left.

Everything is private in the owner's own account. Kaggle's program signs in (`kaggle auth login`); nothing here sees a key."""
import base64, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, zipfile
from . import make, plan

NOTE, LATER = "kaggle.json", 3
HOURS = 11                                          # Kaggle stops a notebook after 12
PIP = {"takes": "diffusers>=0.38 transformers>=4.57,<6 accelerate gguf ftfy sentencepiece imageio imageio-ffmpeg", "finish": "ccvfi ccrestoration"}; PIP["start"] = PIP["takes"]

# Runs in the notebook. Every finished piece goes into made.tar at once, and what goes wrong into problem.txt: the notebook itself always ends well, so that Kaggle keeps both.
SCRIPT = '''import base64, io, json, os, shutil, subprocess, sys, tarfile, time, traceback, zipfile
T0 = time.time(); W = json.loads(base64.b64decode("%s")); OUT = "/kaggle/working"; D = "/kaggle/tmp/film"
try:
    os.makedirs(D + "/work", exist_ok=True); zipfile.ZipFile(io.BytesIO(base64.b64decode(W["tool"]))).extractall(D)
    for at, _, F in os.walk("/kaggle/input"):
        for f in F:
            if f in W["needs"]: shutil.copyfile(os.path.join(at, f), D + "/work/" + f)
    gone = [f for f in W["needs"] if not os.path.exists(D + "/work/" + f)]
    if gone: raise ValueError("did not arrive: " + ", ".join(gone))
    subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + W["pip"].split(), check=True); os.environ["VIDEOSTAR_MODELS"] = "/kaggle/tmp/models"; sys.path.insert(0, D)
    from film import here, make
    card = here.Here(D + "/store"); long = 0
    for k, j in enumerate(W["jobs"]):
        t = time.time()
        if t - T0 + 1.2 * long > W["hours"] * 3600: print(len(W["jobs"]) - k, "are left for another notebook"); break
        make.work([j], W["part"], D + "/work", None, card, time.monotonic); long = time.time() - t; print(j["out"], round(long), "s", flush=True)
        with tarfile.open(OUT + "/made.tar", "a") as a: a.add(D + "/work/" + j["out"], make.mark(j, D + "/work") + os.path.splitext(j["out"])[1])
except BaseException:
    with open(OUT + "/problem.txt", "w") as f: f.write(traceback.format_exc()[-3000:])
    traceback.print_exc()
'''


def ask(*a):
    """What Kaggle's own program answers."""
    r = subprocess.run([sys.executable, "-m", "kaggle", *a], capture_output=True, text=True, encoding="utf-8", errors="replace"); say = (r.stdout + "\n" + r.stderr).strip()
    if "No module named" in say: raise ValueError("this needs Kaggle's program: pip install kaggle (README, \"Without Modal\")")
    if "Authentication required" in say: raise ValueError("Kaggle does not know who you are: `kaggle auth login` opens its page to sign in")
    if r.returncode: raise ValueError("Kaggle: " + (say.splitlines()[-1] if say else "no answer"))
    return say


def owner(ask):
    m = re.search(r"username: (\S+)", ask("config", "view"))
    if not m or m[1] == "None": raise ValueError("Kaggle does not know who you are: `kaggle auth login` opens its page to sign in")
    return m[1]


def hours(part, jobs):
    """A rough guess from the times on Modal's cards. Nobody has measured it on Kaggle's."""
    t = {"start": lambda j: 90, "takes": lambda j: 26 * 24 * 6.4 * (j["frames"] / 57) ** 1.5 + 300, "finish": lambda j: 6 * plan.price("finish", [j], loaded=True) / plan.RATE["finish"]}[part]
    return (sum(map(t, jobs)) + 1200) / 3600


def bring(J, folder):
    """Puts every result that lies in the store under its name. What is still to be made: [job]."""
    made = make.notes(folder); left = []; here = lambda n: os.path.join(folder, n)
    for j in J:
        n = j["out"]
        if {q["out"] for q in left} & set(make.needs(j)): left.append(j); continue
        if make.there(j, folder, made): continue
        m = make.mark(j, folder); a, b = os.path.splitext(n)
        for p in (make.stored(folder, n, m), os.path.join(folder, "store", f"{m}{b}")) if m else ():
            if os.path.exists(p) and not make.broken(p, j.get("frames", 0)): shutil.copyfile(p, here(a + ".part" + b)); make.place(here(a + ".part" + b), n, m, folder, made); print(n); break
        else: left.append(j)
    return left


def fetch(note, folder, ask):
    """Brings the notebook's results into the store. What went wrong there, or none."""
    os.makedirs(os.path.join(folder, "store"), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as d:
        ask("kernels", "output", note["notebook"], "-p", d, "-o")
        if os.path.exists(d + "/made.tar"):
            with tarfile.open(d + "/made.tar") as t:
                for m in t:
                    if not (m.isfile() and re.fullmatch(r"[0-9a-f]{24}\.(png|mp4)", m.name)): continue
                    with open(os.path.join(d, m.name), "wb") as f: shutil.copyfileobj(t.extractfile(m), f)
                    os.replace(os.path.join(d, m.name), os.path.join(folder, "store", m.name))
        if not os.path.exists(d + "/problem.txt"): return None
        with open(d + "/problem.txt", encoding="utf-8", errors="replace") as f: return f.read().strip()


def tool():
    """This tool itself, packed."""
    at = os.path.dirname(os.path.abspath(__file__)); b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(at)):
            if n.endswith(".py"): z.write(os.path.join(at, n), "film/" + n)
        z.write(os.path.join(os.path.dirname(at), "synth.py"), "synth.py")
    return base64.b64encode(b.getvalue()).decode()


def send(left, part, folder, ask, wait):
    """Starts a private notebook with this work. Its name."""
    who = owner(ask); needs = sorted({n for j in left for n in make.needs(j)} - {j["out"] for j in left}); W = make.unfit(left, folder)
    if W: raise ValueError(f"{folder}: " + "; ".join(W))
    word = hashlib.sha256(json.dumps([left, [make.digest(make.read(os.path.join(folder, n))) for n in needs], time.time()]).encode()).hexdigest()[:10]; data = []
    with tempfile.TemporaryDirectory() as d:
        if needs:
            i = os.path.join(d, "in"); os.mkdir(i); data = [f"{who}/videostar-in-{word}"]
            for n in needs: shutil.copyfile(os.path.join(folder, n), os.path.join(i, n))
            with open(os.path.join(i, "dataset-metadata.json"), "w") as f: json.dump({"title": f"videostar in {word}", "id": data[0], "licenses": [{"name": "other"}]}, f)
            ask("datasets", "create", "-p", i)
            for _ in range(60):                                        # a notebook does not see pictures that Kaggle is still taking in
                try: state = ask("datasets", "status", data[0])
                except ValueError: state = ""                          # it does not know them yet
                if "ready" in state.lower(): break
                wait(10)
            else: raise ValueError(f"Kaggle did not take in the pictures within ten minutes ({data[0]}). Nothing was started; try again")
        k = os.path.join(d, "notebook"); os.mkdir(k); name = f"{who}/videostar-{part}-{word}"
        with open(os.path.join(k, "run.py"), "w") as f: f.write(SCRIPT % base64.b64encode(json.dumps({"jobs": left, "part": part, "needs": needs, "pip": PIP[part], "hours": HOURS, "tool": tool()}).encode()).decode())
        with open(os.path.join(k, "kernel-metadata.json"), "w") as f: json.dump({"id": name, "title": f"videostar {part} {word}", "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "dataset_sources": data, "competition_sources": [], "kernel_sources": [], "model_sources": []}, f)
        say = ask("kernels", "push", "-p", k)
        if "successfully pushed" not in say: raise ValueError("Kaggle did not start the notebook: " + say.splitlines()[-1])
    return name


def run(film, part, folder, ask=ask, wait=time.sleep, clock=time.time):
    J = plan.jobs(film, part)
    if not J: raise ValueError("nothing to do: the plan has no " + {"finish": "cut"}.get(part, part))
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, NOTE)
    if part != "start": make.warn(film, part, J, folder)
    with make.alone(folder):
        problem = None
        if os.path.exists(p):
            note = plan.load(p); state = ask("kernels", "status", note["notebook"]).lower()
            if not re.search("complete|error|cancel", state): print(f'the notebook {note["notebook"]} is at work or waits its turn, for {(clock() - note["sent"]) / 3600:.1f} hours now. Run the same command again later'); return LATER
            problem = fetch(note, folder, ask); os.remove(p)
            if note["part"] != part: bring(plan.jobs(film, note["part"]), folder)
            if not problem and not re.search("complete", state): problem = state
        left = bring(J, folder)
        if not left: print(f"all {len(J)} are there"); return 0
        if problem: print(f"{len(left)} are left. In the notebook this went wrong:\n{problem}\nRun the same command again to send them once more."); return 1
        name = send(left, part, folder, ask, wait)
        with open(p + ".part", "w") as f: json.dump({"notebook": name, "part": part, "sent": clock()}, f)
        os.replace(p + ".part", p)
        print(f"sent: {len(left)} to make, in {name}. A rough guess: {hours(part, left):.1f} of the 30 free hours of a week. Run the same command again later: it brings what is done"); return LATER
