"""The work of a film in a free Kaggle notebook: two NVIDIA T4 cards, about 30 hours a week for an account whose phone
number is confirmed. No Modal and no payment card. It is slow: what an H100 does in two minutes may take a T4 an hour.

`python -m film takes FILM DIR --on kaggle` sends the work off and comes back at once, with exit code 3. The same command
again asks how it goes, and when the notebook is done it brings everything into DIR (exit code 0). A notebook stops by itself
before Kaggle's twelve hours are over; the same command then sends what is left.

Kaggle's terms allow only personal, non-commercial use: a plan with "business": true is refused (__main__.py), also later in a folder into which something came from there.
Everything is private in the owner's own account. Kaggle's program signs in (`kaggle auth login`); nothing here sees a key."""
import base64, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, zipfile
from . import make, plan

LATER = 3
TOOL = "videostar.tool"                             # a zip, under a name that Kaggle does not unpack
HOURS = 11                                          # Kaggle stops a notebook after 12
PIP = {"takes": "diffusers>=0.38 transformers>=4.57,<6 accelerate gguf ftfy sentencepiece imageio imageio-ffmpeg", "finish": "ccvfi ccrestoration"}; PIP["start"] = PIP["takes"]

# Runs in the notebook. Every finished piece goes into made.tar at once, and what goes wrong into problem.txt: the notebook itself always ends well, so that Kaggle keeps both.
SCRIPT = '''import base64, io, json, os, re, shutil, subprocess, sys, tarfile, time, traceback, zipfile
T0 = time.time(); W = json.loads(base64.b64decode("%s")); OUT = "/kaggle/working"; D = "/kaggle/tmp/film"
try:
    os.makedirs(D + "/work", exist_ok=True)
    for at, _, F in os.walk("/kaggle/input"):
        for f in F:
            if f == "%s": zipfile.ZipFile(os.path.join(at, f)).extractall(D)
            if f in W["needs"]: shutil.copyfile(os.path.join(at, f), D + "/work/" + f)
    gone = [f for f in W["needs"] if not os.path.exists(D + "/work/" + f)] + ([] if os.path.exists(D + "/film") else ["the tool"])
    if gone: raise ValueError("did not arrive: " + ", ".join(gone))
    pip = subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + W["pip"].split(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if pip.returncode: raise RuntimeError("the libraries did not come. Kaggle gives internet and cards only to an account whose phone number is confirmed. pip said: " + pip.stdout[-900:])
    os.environ["VIDEOSTAR_MODELS"] = "/kaggle/tmp/models"; sys.path.insert(0, D)
    from film import here, make
    card = here.Here(D + "/store"); slow = 1; bad = {}; failed = []; row = ""
    for k, j in enumerate(W["jobs"]):
        t = time.time()
        if set(make.needs(j)) & set(bad): bad[j["out"]] = "it is made from one that failed"; continue
        like = re.sub("(_(end)?|[.])[0-9]+(?=([.]photo)?[.](png|mp4)$)", "", j["out"])                     # the same but for the seed: another picture or take of the same shot
        if failed.count(like) > 1: bad[j["out"]] = "two others of this shot failed, so it was not tried"; continue
        if t - T0 + 1.2 * slow * W["guess"][k] > W["hours"] * 3600: print(len(W["jobs"]) - k, "are left for another notebook"); break
        try: make.work([j], W["part"], D + "/work", None, card, time.monotonic); row = ""
        except Exception:
            bad[j["out"]] = traceback.format_exc()[-900:]; failed.append(like); traceback.print_exc()
            if row not in ("", like): bad["the rest"] = "not tried, since two different ones failed one after the other"; break
            row = like; continue
        t = time.time() - t; slow = max(slow if k > 1 else 0, t / W["guess"][k]); print(j["out"], round(t), "s", flush=True)
        with tarfile.open(OUT + "/made.tar", "a") as a: a.add(D + "/work/" + j["out"], make.mark(j, D + "/work") + os.path.splitext(j["out"])[1])
    if bad:
        with open(OUT + "/problem.txt", "w") as f: f.write("\\n".join(n + ": " + why for n, why in bad.items())[-6000:])
except BaseException:
    with open(OUT + "/problem.txt", "w") as f: f.write(traceback.format_exc()[-3000:])
    traceback.print_exc()
'''


class Shut(ValueError):
    """Without a person nothing can be asked: the program or the sign-in is missing."""


def ask(*a):
    """What Kaggle's own program answers."""
    try: r = subprocess.run([sys.executable, "-m", "kaggle", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    except subprocess.TimeoutExpired: raise ValueError("Kaggle: no answer within an hour") from None
    say = (r.stdout + "\n" + r.stderr).strip()
    if "No module named" in say: raise Shut("this needs Kaggle's program: pip install kaggle (README, \"Without Modal\")")
    if "Authentication required" in say: raise Shut("Kaggle does not know who you are: `kaggle auth login` opens its page to sign in")
    if r.returncode: raise ValueError("Kaggle: " + (say if len(say) < 900 else say[:400] + " ... " + say[-400:] if say else "no answer"))
    return say


def owner(ask):
    m = re.search(r"username: (\S+)", ask("config", "view"))
    if not m or m[1] == "None": raise ValueError("Kaggle does not know who you are: `kaggle auth login` opens its page to sign in")
    return m[1]


def seconds(part, j):
    """A rough guess. "start" and "takes" (one of 25 pictures: 1924 seconds, with led bodies 1673; one of 33 with led bodies: 2798) were measured on Kaggle's cards on 29 December 2026; "finish" is guessed from the times on Modal's."""
    return {"start": lambda: 15 + 18 * len(j["refs"]), "takes": lambda: (7450 * (j["frames"] / 57) ** 2 if "guide" in j else 5600 * (j["frames"] / 57) ** 1.5) + 300, "finish": lambda: 6 * plan.price("finish", [j], loaded=True) / plan.RATE["finish"]}[part]()


def bring(J, folder):
    """Puts every result that lies in the store under its name. What is still to be made: [job]."""
    made = make.notes(folder); left = []; here = lambda n: os.path.join(folder, n)
    for j in J:
        n = j["out"]
        if {q["out"] for q in left} & set(make.needs(j)): left.append(j); continue
        if make.there(j, folder, made): continue
        m = make.mark(j, folder); a, b = os.path.splitext(n)
        p = make.kept(j, m, folder) if m else None
        if p: shutil.copyfile(p, here(a + ".part" + b)); make.place(here(a + ".part" + b), n, m, folder, made); print(n)
        else: left.append(j)
    return left


def fetch(note, folder, ask, ended):
    """Brings the notebook's results into the store, where --on here keeps its own. What went wrong there, or none. ended: Kaggle's own words, if it did not end well."""
    store = os.path.join(folder, "store", "film"); os.makedirs(store, exist_ok=True); P = [ended] if ended else []
    with tempfile.TemporaryDirectory(dir=folder) as d:
        ask("kernels", "output", note["notebook"], "-p", d, "-o")
        if os.path.exists(d + "/made.tar"):
            try:
                with tarfile.open(d + "/made.tar") as t:
                    for m in t:
                        if not (m.isfile() and re.fullmatch(r"[0-9a-f]{24}\.(png|mp4)", m.name)): continue
                        with open(os.path.join(d, m.name), "wb") as f: shutil.copyfileobj(t.extractfile(m), f)
                        if not os.path.exists(os.path.join(folder, make.WAS)):           # before the first of them: a film for a business may not use it
                            with open(os.path.join(folder, make.WAS), "w") as f: f.write("Something in this folder was made on Kaggle, for personal, non-commercial use only. So a plan with \"business\": true is refused here.\n")
                        os.replace(os.path.join(d, m.name), os.path.join(store, m.name))
            except (tarfile.TarError, EOFError): P.append("what it sent back is cut off; what was whole is kept")
        elif not os.path.exists(d + "/problem.txt"): P.append("nothing came back from it")
        for n in sorted(os.listdir(d)):
            if n == "problem.txt" or P and n.endswith(".log"):                 # Kaggle's log only where something is wrong
                with open(os.path.join(d, n), encoding="utf-8", errors="replace") as f: P.append(f.read().strip()[-6000 if n == "problem.txt" else -900:])
    return "\n".join(P) or None


def tool():
    """This tool itself, packed. It goes along with the pictures: Kaggle refuses a script of more than a megabyte, and the human body alone has one."""
    at = os.path.dirname(os.path.abspath(__file__)); b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(at)):
            if n.endswith((".py", ".npz")): z.write(os.path.join(at, n), "film/" + n)
        z.write(os.path.join(os.path.dirname(at), "synth.py"), "synth.py")
    return b.getvalue()


FAILED, AT_WORK = re.compile("fail|error|delet"), re.compile(r'status "[^"]*(queued|running|new_script|cancel_requested)', re.I)
GONE = re.compile(r"cannot access|not found|\b40[34]\b", re.I)


def asked(ask, *a):
    """The state of something that Kaggle may not know: then none. Who has asked too often is told so at once, since every further question keeps the door closed."""
    try: return ask(*a).lower()
    except Shut: raise
    except ValueError as e:
        if re.search(r"\b429\b", str(e)): raise ValueError(f"{e}\nKaggle has been asked too often. Nothing was started. Run the same command again half an hour later") from None
        return ""


def send(left, part, folder, ask, wait, note):
    """Starts a private notebook with this work. Its name. note(name, sure): written before it starts, so that it is not forgotten if the answer is lost."""
    who = owner(ask); needs = sorted({n for j in left for n in make.needs(j)} - {j["out"] for j in left}); W = make.unfit(left, folder)
    if W: raise ValueError(f"{folder}: " + "; ".join(W))
    print("Kaggle allows only personal, non-commercial use (kaggle.com/terms). For a business, or for an ad: \"business\": true in the plan, and Modal. Kaggle is asked to take the work; that can take some minutes", flush=True); pack = tool()
    word = hashlib.sha256(json.dumps([left, [make.digest(make.read(os.path.join(folder, n))) for n in needs], make.digest(pack)]).encode()).hexdigest()[:10]
    with tempfile.TemporaryDirectory() as d:
        i = os.path.join(d, "in"); os.mkdir(i)
        for n in needs: shutil.copyfile(os.path.join(folder, n), os.path.join(i, n))
        with open(os.path.join(i, TOOL), "wb") as f: f.write(pack)
        for again in ("", " 2", " 3", " 4"):                        # a name whose pictures did not arrive cannot be used again
            title = f"videostar in {word}{again}"; data = [f"{who}/{title.replace(' ', '-')}"]; state = asked(ask, "datasets", "status", data[0])
            if not FAILED.search(state): break
        with open(os.path.join(i, "dataset-metadata.json"), "w") as f: json.dump({"title": title, "id": data[0], "licenses": [{"name": "other"}]}, f)
        if not state: ask("datasets", "create", "-p", i)            # they are there, or on their way, if an earlier try got this far
        for pause in (10, 10, 20, 20) + (60,) * 9:                  # a notebook does not see pictures that Kaggle is still taking in. Who asks often is shut out
            state = asked(ask, "datasets", "status", data[0])
            if "ready" in state: break
            if FAILED.search(state): raise ValueError(f"Kaggle could not take in the pictures ({data[0]}: {state}). Nothing was started; run the same command again")
            wait(pause)
        else: raise ValueError(f"Kaggle did not take in the pictures within ten minutes ({data[0]}). Nothing was started; try again")
        k = os.path.join(d, "notebook"); os.mkdir(k); name = f"{who}/videostar-{part}-{word}"
        with open(os.path.join(k, "run.py"), "w") as f: f.write(SCRIPT % (base64.b64encode(json.dumps({"jobs": left, "part": part, "needs": needs, "guess": [seconds(part, j) for j in left], "pip": PIP[part], "hours": HOURS}).encode()).decode(), TOOL))
        with open(os.path.join(k, "kernel-metadata.json"), "w") as f: json.dump({"id": name, "title": f"videostar {part} {word}", "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4", "dataset_sources": data, "competition_sources": [], "kernel_sources": [], "model_sources": []}, f)
        if AT_WORK.search(asked(ask, "kernels", "status", name)): note(name, True); print("this very work is at work already"); return name
        note(name, False)
        try: say = ask("kernels", "push", "-p", k)
        except ValueError as e:
            if re.search(r"kernel push error|\b429\b", str(e), re.I): note(None, False)              # refused. Any other error can hide that it was taken
            raise
        if "successfully pushed" not in say:
            if not say.strip(): raise ValueError("Kaggle did not say whether it took the notebook. Run the same command again: it looks first")
            note(None, False); raise ValueError("Kaggle did not start the notebook: " + say.splitlines()[-1])
        note(name, True)
    return name


def run(film, part, folder, ask=ask, wait=time.sleep, clock=time.time):
    J = plan.jobs(film, part)
    if not J: raise ValueError("nothing to do: the plan has no " + {"finish": "cut"}.get(part, part))
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, make.AWAY)
    if part != "start": make.warn(film, part, J, folder)

    def keep(name, sure):
        if name is None: os.remove(p); return
        with open(p + ".part", "w") as f: json.dump({"notebook": name, "part": part, "sent": clock(), "sure": sure}, f)
        os.replace(p + ".part", p)
    with make.alone(folder):
        problem = done = None; note = make.away(folder)
        if note:
            try: state = ask("kernels", "status", note["notebook"])
            except Shut: raise
            except ValueError as e:
                gone = GONE.search(str(e))
                if note["sure"] and not gone: print(f'{e}\nKaggle did not say how the notebook {note["notebook"]} is getting on; it is not lost. Run the same command again later'); return LATER
                if note["sure"]: raise ValueError(f'{e}\nThe notebook {note["notebook"]} is not to be seen. If you deleted it, delete {p} too: then the work is sent anew') from None
                if not gone: raise
                os.remove(p); note = None                              # the answer to the sending was lost, and the notebook never came to be
        if note:
            said = state; state = (re.search(r'status "([^"]*)"', state) or [state, state])[1].lower()
            if not state.strip(): print(f'Kaggle did not say how the notebook {note["notebook"]} is getting on. Run the same command again later'); return LATER
            if not re.search("complete|error|cancel(?!_requested)", state): print(f'the notebook {note["notebook"]} is at work or waits its turn, for {(clock() - note["sent"]) / 3600:.1f} hours now. Run the same command again later'); return LATER
            problem = fetch(note, folder, ask, "" if "complete" in state else said.strip()); done = note
            if note["part"] != part:
                bring(plan.jobs(film, note["part"]), folder)
                if problem: print(f'In the notebook {note["notebook"]}, which worked on "{note["part"]}", this went wrong:\n{problem}'); problem = None
        left = sorted(bring(J, folder), key=lambda j: j.get("model", ""))           # one model after the other, as make.work does
        if problem and left: print(f'{len(left)} are left. In the notebook {done["notebook"]} this went wrong:\n{problem}\nRun the same command again to send them once more.')
        if done: os.remove(p)                                                  # now that all it brought is placed, and its reason told
        if not left: print(f"all {len(J)} are there"); return 0
        if problem: return 1
        name = send(left, part, folder, ask, wait, keep)
        print(f"sent: {len(left)} to make, in {name}. A rough guess: {sum(seconds(part, j) for j in left) / 3600 + .3:.1f} of the 30 free hours of a week. Run the same command again later: it brings what is done"); return LATER
