"""The realistic film section: a plan's faults, its price, the spending guard, the look, the sound and the cut. No model, no network."""
import contextlib, copy, errno, functools, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, types, unittest
from unittest import mock
import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from film import __main__ as cli, cut, hand, here, kaggle, look, make, plan, sound

MARKS = ["966f7147f805abe8f9b12c64", "fb90782da7f2d2145deacc11", "70c33cb748738776edce0365", "dff73d697d0948c4dbb9adb6"]
FILM = plan.load(os.path.join(HERE, "film", "films", "the_winner.json"))


def small():
    return dict(title="T 1", style="photo.", motion="real speed.", budget=2, people={"ann": {"is": "a tall woman", "sheet": "Portrait of {ann}.", "seed": 3}},
                shots=[dict(id="run", why="she comes", first=dict(draw="{ann} runs", see=["ann"], seeds=[1, 2], use=2), move="{ann} runs at us", frames=17, takes=[5, 6])],
                cut=[{"shot": "run", "take": 5, "from": 2, "to": 10, "sound": [{"what": "punch", "frame": 6, "db": -3}]}, {"shot": "run", "take": 6, "from": 0, "to": 8, "fps": 8}], tail=.5)


def drawn():
    x = small(); x.update(kind="anime", photo="film still."); x["cut"] = [{"shot": "run", "take": 5, "from": 2, "to": 12, "blow": [{"frame": 7, "at": [.5, .4]}], "lines": {"at": [.5, .5], "from": 3, "to": 5}, "sound": [{"what": "punch", "frame": 7}]}, {"shot": "run", "take": 6, "from": 0, "to": 16, "step": 3}]; return x


def write(path, F, fps=16):
    h, w = F[0].shape[:2]; p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for x in F: p.stdin.write(x.tobytes())
    p.stdin.close(); assert p.wait() == 0


def quiet(f, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): r = f(*a, **k)
    return r, o.getvalue()


class Plan(unittest.TestCase):
    def test_the_film_in_the_folder_has_no_faults(self): self.assertEqual(plan.faults(FILM), []); self.assertEqual(plan.faults(small()), [])

    def test_each_fault_is_named(self):
        def bad(word, f):
            x = small(); f(x); F = plan.faults(x); self.assertTrue(any(word in q for q in F), (word, F))
        s = lambda x: x["shots"][0]; c = lambda x: x["cut"][0]
        bad("style", lambda x: x.update(style=" ")); bad("budget", lambda x: x.update(budget=31)); bad("budget", lambda x: x.update(budget=float("nan"))); bad("not known", lambda x: x.update(colour=1))
        bad("frames 17", lambda x: s(x).update(frames=18)); bad("frames 17", lambda x: s(x).update(frames=85)); bad("different whole numbers", lambda x: s(x).update(takes=[5, 5])); bad("different whole numbers", lambda x: s(x)["first"].update(seeds=[]))
        bad("nobody is called", lambda x: s(x).update(move="{bob} runs")); bad("not among the people", lambda x: s(x)["first"].update(see=["bob"])); bad("one of the seeds", lambda x: s(x)["first"].update(use=9)); bad("what the shot is for", lambda x: s(x).pop("why"))
        bad("no such take", lambda x: c(x).update(take=7)); bad("no such shot", lambda x: c(x).update(shot="walk")); bad("inside the take", lambda x: c(x).update(to=17)); bad("inside the take", lambda x: c(x).update(to=1)); bad("fps from 6", lambda x: c(x).update(fps=2))
        bad("is not known", lambda x: c(x)["sound"].append({"what": "trumpet", "at": 0})); bad("not both", lambda x: c(x)["sound"].append({"what": "punch"})); bad("does not know", lambda x: c(x)["sound"].append({"what": "punch", "at": 0, "d": 2})); bad("order of time", lambda x: x.update(score=[[1, 0], [0, 1]]))

    def test_what_is_no_film_is_a_fault_and_no_crash(self):
        for x in (None, [], {}, {"shots": [None]}, {"people": {"a": None}, "shots": [{"id": 3}]}, {"people": 4, "shots": [{"id": "a", "first": 3, "takes": 1}], "cut": [3, {"shot": "a", "from": "x"}], "score": 7}): self.assertTrue(plan.faults(x))
        for f in (lambda x: x["shots"][0]["first"].update(see=None), lambda x: x["cut"][0].update(sound=None), lambda x: x["cut"][0].update(sound=[{"what": ["punch"], "at": 0}]), lambda x: x["people"]["ann"].update(sheet="{bob}"), lambda x: x["shots"][0]["first"].update(see=[["ann"]]),
                  lambda x: x["people"].update(bob=None), lambda x: x.update(score=[[None, 1]]), lambda x: x["cut"][0].update(shot=["run"]), lambda x: x["cut"][0]["sound"].append(None)): x = small(); f(x); self.assertTrue(plan.faults(x))

    def test_what_would_fail_later_is_a_fault_now(self):
        s = lambda x: x["shots"][0]; c = lambda x: x["cut"][0]; q = lambda **k: lambda x: c(x)["sound"].append(k)
        for name, f in {"a seed the card refuses": lambda x: s(x).update(takes=[2 ** 64, 5, 6]), "avoid": lambda x: x.update(avoid=5), "sees": lambda x: s(x)["first"].update(sees=["ann"], see=[]), "a brace": lambda x: s(x).update(move="{ ann } runs"), "a name in avoid": lambda x: x.update(avoid="{bob}"), "a name in is": lambda x: x["people"]["ann"].update({"is": "like {ann}"}),
                        "use 2.0": lambda x: s(x)["first"].update(use=2.0), "take true": lambda x: (s(x).update(takes=[1, 5, 6]), c(x).update(take=True)), "a person's wish": lambda x: x["people"]["ann"].update(hat=1), "one file for two": lambda x: x["people"].update(run_1={"is": "a man", "sheet": "P"}), "a name Windows keeps": lambda x: s(x).update(id="con"), "fps": lambda x: c(x).update(fps=8.1),
                        "d 0": q(what="grunt", at=0, d=0), "size 0": q(what="wood", at=0, size=0), "db": q(what="punch", at=0, db=1e5), "n": q(what="crash", at=0, n=-1), "out": q(what="breath", at=0, out=1), "too many words": lambda x: s(x).update(move="she runs " * 170), "a sum without end": lambda x: x.update(budget=10 ** 400), "tail": lambda x: x.update(tail=3600), "tail below": lambda x: x.update(tail=-5), "rain": lambda x: x.update(rain=1e5)}.items(): x = small(); f(x); self.assertTrue(plan.faults(x), name)
        x = small(); x["rain"] = None; self.assertEqual(plan.faults(x), [])

    def test_a_film_above_its_budget_is_refused(self):
        x = copy.deepcopy(FILM); self.assertLess(sum(plan.cost(x).values()), 4); x["budget"] = 1; self.assertTrue(any("more than the budget" in q for q in plan.faults(x)))

    def test_a_person_is_the_same_words_everywhere(self):
        J = plan.start_jobs(small()); self.assertEqual([j["out"] for j in J], ["ann.png", "run_1.png", "run_2.png"]); self.assertTrue(all("a tall woman" in j["prompt"] and "{" not in j["prompt"] for j in J)); self.assertEqual(J[1]["refs"], ["ann.png"])
        T = plan.take_jobs(small()); self.assertEqual({j["first"] for j in T}, {"run_2.png"}); self.assertIn("a tall woman runs at us real speed.", T[0]["prompt"])

    def test_a_take_is_told_who_is_seen_and_what_they_wear(self):
        x = small(); x["shots"][0]["move"] = "She runs at us"; self.assertIn("a tall woman", plan.take_jobs(x)[0]["prompt"])           # the start picture does not show what is under a coat


@functools.lru_cache(None)
def some(kind, n, tone):
    """A small picture or clip that can really be read."""
    im = np.full((32, 32, 3), tone, np.uint8)
    if kind == ".png": return cv2.imencode(".png", im)[1].tobytes()
    with tempfile.TemporaryDirectory() as d:
        write(d + "/x.mp4", [im] * n)
        with open(d + "/x.mp4", "rb") as f: return f.read()


class Pretend:
    """Stands in for the rented card and its store. Every making gives another picture. did: what was paid for."""
    made = 0

    def __init__(s, store=None): s.did = []; s.far = {} if store is None else store
    def has(s, path): return path in s.far
    def put(s, files): s.far.update(files)
    def result(s, job): Pretend.made += 1; return some(os.path.splitext(job["out"])[1], job.get("frames", 0), Pretend.made * 7 % 250)

    def do(s, part, job):
        for p in job["refs"] if "refs" in job else [job.get("first") or job["clip"]]: assert p in s.far, p
        s.did.append(job); s.far[job["out"]] = s.result(job)

    def get(s, path, to):
        with open(to, "wb") as f: f.write(s.far[path])


def go(film, part, folder, cloud=None, spend=2):
    """How many things were paid for."""
    c = cloud or Pretend(); n = len(c.did); r, o = quiet(make.run, film, part, folder, spend, c); assert r == 0, o; return len(c.did) - n


def data(path):
    with open(path, "rb") as f: return f.read()


def put(path, x):
    with open(path, "wb") as f: f.write(x)


class Money(unittest.TestCase):
    def setUp(self): t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = t.name

    def test_nothing_starts_without_a_sum_or_above_it(self):
        for spend in (None, .01): c = Pretend(); r, o = quiet(make.run, small(), "start", self.d, spend, c); self.assertEqual((r, c.did, c.far), (1, [], {})); self.assertIn("dollars", o)

    def test_a_sum_that_is_none_starts_nothing(self):
        for spend in (float("nan"), float("inf"), 0, -1):
            c = Pretend()
            with self.assertRaises(ValueError): make.run(small(), "start", self.d, spend, c)
            self.assertEqual(c.did, [])
        for w in ([], ["nan"], ["inf"], ["-3"], ["much"]): self.assertEqual(quiet(cli.main, ["start", "x.json", "d", "--spend"] + w)[0], 2)

    def test_what_is_there_is_not_paid_for_twice_and_a_change_is_made_again(self):
        f, d = small(), self.d; self.assertEqual([go(f, q, d) for q in ("start", "takes", "finish", "start", "takes", "finish")], [3, 2, 2, 0, 0, 0])
        f["shots"][0]["takes"] = [5, 6, 7]; self.assertEqual(go(f, "takes", d), 1); f["title"] = "Another title"; self.assertEqual([go(f, q, d) for q in ("start", "takes", "finish")], [0, 0, 0])
        f["people"]["ann"]["sheet"] = "Another portrait of {ann}."; self.assertEqual([go(f, q, d) for q in ("start", "takes", "finish", "start", "takes", "finish")], [3, 3, 2, 0, 0, 0])

    def test_a_change_that_is_taken_back_is_not_paid_for_again(self):
        f, d = small(), self.d; go(f, "start", d); go(f, "takes", d); first = data(d + "/run.5.mp4"); f["shots"][0]["first"]["use"] = 1; self.assertEqual(go(f, "takes", d), 2); self.assertNotEqual(data(d + "/run.5.mp4"), first)
        f["shots"][0]["first"]["use"] = 2; self.assertEqual(go(f, "takes", d), 0); self.assertEqual(data(d + "/run.5.mp4"), first); f["shots"][0]["first"]["use"] = 1; self.assertEqual(go(f, "takes", d), 0)

    def test_what_was_paid_for_is_kept_whatever_breaks_after_it(self):
        f, d, store = small(), self.d, {}; go(f, "start", d, Pretend(store))

        class Lost(Pretend):
            def get(s, path, to): raise OSError("no connection")
        with self.assertRaises(OSError): go(f, "takes", d, Lost(store))
        real = make.write
        try:                                                           # the machine stops between the file and its note
            make.write = lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
            with self.assertRaises(KeyboardInterrupt): go(f, "takes", d, c := Pretend(store))
        finally: make.write = real
        self.assertEqual(len(c.did), 0); self.assertEqual(go(f, "takes", d, Pretend(store)), 1); self.assertEqual(go(f, "takes", d, Pretend(store)), 0)

    def test_a_result_that_cannot_be_read_here_is_never_thrown_away(self):
        f, d, store = small(), self.d, {}; go(f, "start", d, Pretend(store)); c = Pretend(store)
        with mock.patch.object(look, "count", lambda p: 0), self.assertRaisesRegex(ValueError, "is safe in the store"): go(f, "takes", d, c)
        self.assertEqual(len(c.did), 1); self.assertEqual([n for n in os.listdir(d) if "part" in n or n.endswith("mp4")], []); self.assertEqual(go(f, "takes", d, Pretend(store)), 1)

    def test_a_folder_with_a_colon_in_its_name(self):
        if os.name == "nt": self.skipTest("Windows has no such names")
        old = os.getcwd(); self.addCleanup(os.chdir, old); os.chdir(self.d); put("x.mp4", some(".mp4", 9, 40)); os.mkdir("14:30"); os.rename("x.mp4", "14:30/x.mp4"); self.assertEqual((look.count("14:30/x.mp4"), len(look.frames("14:30/x.mp4"))), (9, 9))

    def test_takes_from_pictures_of_an_earlier_plan_are_named_before_they_are_paid_for(self):
        f, d = small(), self.d; go(f, "start", d); f["people"]["ann"]["is"] = "a tall woman in a red coat"; r, o = quiet(make.run, f, "takes", d, None); self.assertEqual(r, 1); self.assertIn("run_2.png was made for an earlier plan", o); self.assertNotIn("run_1.png", o)
        go(f, "takes", d); f["shots"][0]["first"].update(seeds=[1, 2, 3], use=3); self.assertEqual(make.behind(f, d) & {"run.5.mp4"}, {"run.5.mp4"})

    def test_a_new_name_for_the_same_thing_costs_nothing(self):
        f, d, store = small(), self.d, {}; [go(f, q, d, Pretend(store)) for q in ("start", "takes", "finish")]; f["shots"][0]["id"] = "dash"
        for c in f["cut"]: c["shot"] = "dash"
        f["cut"][0]["fps"] = 16.0; self.assertEqual([go(f, q, d, Pretend(store)) for q in ("start", "takes", "finish")], [0, 0, 0])

    def test_what_the_store_has_is_not_priced(self):
        f, d, store = small(), self.d, {}; go(f, "start", d, Pretend(store)); go(f, "takes", d, Pretend(store)); e = d + "/new"; os.mkdir(e); put(e + "/run_2.png", data(d + "/run_2.png")); self.assertEqual(go(f, "takes", e, Pretend(store), spend=.01), 0)

    def test_a_file_that_comes_by_hand_while_it_works_saves_its_job(self):
        f, d = small(), self.d; go(f, "start", d)

        class Slow(Pretend):
            def do(s, part, job): super().do(part, job); [put(f"{d}/run.{q}.mp4", some(".mp4", 17, 77)) for q in (5, 6)]
        self.assertEqual(go(f, "takes", d, Slow()), 1); self.assertEqual([data(f"{d}/run.{q}.mp4") for q in (5, 6)], [some(".mp4", 17, 77)] * 2); self.assertEqual(len(os.listdir(d + "/old")), 1); r, o = quiet(make.run, f, "takes", d, None); self.assertIn("2 of them put there by hand", o)

    def test_two_films_in_one_folder_or_one_store_do_not_take_each_others_clips(self):
        a, b, d, store = small(), small(), self.d, {}; b["title"] = "Other"; b["shots"][0]["move"] = "{ann} sleeps"; go(a, "start", d, Pretend(store)); go(a, "takes", d, Pretend(store)); go(a, "finish", d, Pretend(store)); mine = data(d + "/run.5.mp4")
        self.assertEqual([go(b, q, d, Pretend(store)) for q in ("start", "takes", "finish")], [0, 2, 2]); self.assertNotEqual(data(d + "/run.5.mp4"), mine); self.assertEqual((make.behind(b, d), make.behind(a, d)), (set(), {"run.5.mp4", "run.6.mp4"}))
        self.assertEqual([go(a, q, d, Pretend(store)) for q in ("start", "takes", "finish")], [0, 0, 0]); self.assertEqual(data(d + "/run.5.mp4"), mine)

    def test_a_picture_changed_while_the_card_works_is_not_noted_as_the_one_used(self):
        f, d = small(), self.d; go(f, "start", d); other = some(".png", 0, 251)

        class Slow(Pretend):
            def do(s, part, job): super().do(part, job); put(d + "/run_2.png", other)
        c = Slow(); go(f, "takes", d, c); sent = [c.far[j["first"]] for j in c.did]; self.assertNotEqual(sent[0], other); self.assertEqual(sent[1], other); self.assertEqual(go(f, "takes", d), 1)

    def test_a_file_put_there_by_hand_stays(self):
        f, d = small(), self.d; mine = some(".png", 0, 252); put(d + "/run_2.png", mine); self.assertEqual(go(f, "start", d), 2); go(f, "takes", d); clip = some(".mp4", 13, 253); name = plan.finish_job(f["cut"][0])["out"]; put(d + "/" + name, clip); self.assertEqual(go(f, "finish", d), 1)
        put(d + "/run_1.png", mine); f["people"]["ann"]["sheet"] = "new {ann}"; self.assertEqual(go(f, "start", d), 1); self.assertEqual([data(d + p) for p in ("/run_1.png", "/run_2.png", "/" + name)], [mine, mine, clip]); self.assertTrue(cut.finished(f, 0, d))

    def test_what_cannot_work_is_not_sent_to_the_card(self):
        f, d, c = small(), self.d, Pretend()
        with self.assertRaisesRegex(ValueError, "run_2.png is not there"): go(f, "takes", d, c)
        put(d + "/run_2.png", b"")
        with self.assertRaisesRegex(ValueError, "run_2.png is not a picture"): go(f, "takes", d, c)
        put(d + "/run_2.png", some(".png", 0, 3)); go(f, "takes", d, c); n = len(c.did); f["shots"][0]["frames"] = 81; f["cut"][0].update({"from": 60, "to": 70}); self.assertEqual(plan.faults(f), [])
        with self.assertRaisesRegex(ValueError, "run.5.mp4 has 17 pictures, 71 are needed"): go(f, "finish", d, c)
        self.assertEqual(len(c.did), n)

    def test_a_part_that_moves_in_the_cut_is_not_made_again(self):
        f, d = small(), self.d; go(f, "start", d); go(f, "takes", d); go(f, "finish", d); f["cut"].insert(0, {"shot": "run", "take": 5, "from": 0, "to": 4}); f["cut"].append(dict(f["cut"][0])); self.assertEqual(go(f, "finish", d), 1)

    def test_a_slow_card_does_not_pass_the_sum(self):
        f, d = small(), self.d; f["shots"][0]["takes"] = [5, 6, 7, 8]; f["budget"] = 5; go(f, "start", d); t = [0]

        class Slow(Pretend):
            def do(s, part, job): super().do(part, job); t[0] += 800
        c = Slow(); spend = plan.price("takes", plan.take_jobs(f)) * 1.5; r, o = quiet(make.run, f, "takes", d, spend, c, lambda: t[0]); self.assertEqual((r, len(c.did)), (1, 1)); self.assertIn("3 are left", o)

    def test_one_run_at_a_time(self):
        f, d = small(), self.d; go(f, "start", d)

        class Twice(Pretend):
            def do(s, part, job):
                with s.t.assertRaisesRegex(ValueError, "another run"): go(f, "takes", d)
                super().do(part, job)
        c = Twice(); c.t = self; self.assertEqual(go(f, "takes", d, c), 2)

    def test_a_drive_without_locks_still_works(self):
        if os.name == "nt": self.skipTest("another lock")
        import fcntl
        with mock.patch.object(fcntl, "flock", side_effect=OSError(errno.ENOTSUP, "no locks")): self.assertEqual(go(small(), "start", self.d), 3)

    def test_a_slowed_part_costs_more_and_a_long_take_more_than_its_length(self):
        p = lambda **k: plan.price("finish", [dict(a=0, b=10, **k)]); self.assertGreater(p(fps=6, frames=41), p(fps=24, frames=11)); t = lambda n: plan.price("takes", [dict(frames=n)], loaded=True); self.assertGreater(t(81) / t(41), 81 / 41)

    def test_what_a_person_can_put_right_is_said_in_a_sentence(self):
        with open(self.d + "/f.json", "w") as q: json.dump(small(), q)
        r, o = quiet(cli.main, ["takes", self.d + "/f.json", self.d + "/x", "--spend", "2"]); self.assertEqual(r, 1); self.assertIn("run_2.png is not there", o); self.assertEqual(quiet(cli.main, ["look", self.d + "/f.json", self.d + "/none"])[0], 1); put(self.d + "/f.json", b"{"); self.assertEqual(quiet(cli.main, ["faults", self.d + "/f.json"])[0], 1)
        with mock.patch.dict(sys.modules, {"modal": None}), self.assertRaisesRegex(ValueError, "pip install modal"): make.Modal()
        put(self.d + "/made.json", b"")
        with self.assertRaisesRegex(ValueError, "made.json"): make.notes(self.d)
        T = type("NotFoundError", (Exception,), {"__module__": "modal.exception"})
        with mock.patch.object(cli, "do", side_effect=T("no such app")): self.assertEqual(quiet(cli.main, ["start", "x", "y"]), (1, "Modal: no such app\n"))


class Store(unittest.TestCase):
    """The way to Modal, with a store that only keeps."""
    def test_the_store_is_asked_for_its_names_once(self):
        t = self; t.asked = 0; m = types.ModuleType("modal"); m.exception = types.SimpleNamespace(NotFoundError=KeyError); t.names = ["film/in", "film/a.png"]; sent = []

        class Volume:
            def listdir(s, path, **k): t.asked += 1; return [types.SimpleNamespace(path=n) for n in t.names if n.startswith(path)] or (_ for _ in ()).throw(KeyError(path))
        engine = lambda **k: types.SimpleNamespace(go=types.SimpleNamespace(spawn=lambda jobs: (sent.append((k, jobs)), types.SimpleNamespace(get=lambda: None))[1]))
        m.Volume = types.SimpleNamespace(from_name=lambda n: Volume()); m.Cls = types.SimpleNamespace(from_name=lambda *a: engine)
        with mock.patch.dict(sys.modules, {"modal": m}): c = make.Modal()
        self.assertEqual([c.has("film/a.png")] + [c.has(f"film/{k}.png") for k in range(40)], [True] + [False] * 40); self.assertEqual(t.asked, 1)       # Modal refuses who asks too often
        c.do("start", {"out": "film/3.png"}); self.assertTrue(c.has("film/3.png")); self.assertEqual(t.asked, 1)
        c.do("takes", {"out": "film/4.mp4", "model": "anime"}); self.assertEqual([k for k, _ in sent], [{}, {"model": "anime"}])
        t.names = []
        with mock.patch.dict(sys.modules, {"modal": m}): self.assertFalse(make.Modal().has("film/a.png"))              # a store that is still empty


class Notebook:
    """A pretend Kaggle. It answers in the words of Kaggle's program 2.2.6, and runs the script that was sent, with a pretend card. breaks: at which job the card fails."""
    def __init__(s, root, breaks=None): s.never = None; s.root = root; s.breaks = breaks; s.said = []; s.data = {}; s.state = None; s.meta = None; s.slow = 0; s.took_in = None; s.lost = None; s.took = lambda j: 3600; s.pip_says = types.SimpleNamespace(returncode=0, stdout="")

    def __call__(s, *a):
        s.said.append(a[:2]); at = a[a.index("-p") + 1] if "-p" in a else None
        if a[0] == "config": return "Configuration values from x\n- username: me\n- auth_method: OAUTH"
        if a[:2] == ("datasets", "create"):
            m = plan.load(at + "/dataset-metadata.json")
            if m["id"] in s.data: raise ValueError("Kaggle: Dataset creation error: The requested slug is already in use by a dataset. Please choose another slug.")
            s.data[m["id"]] = {n: data(f"{at}/{n}") for n in os.listdir(at) if n != "dataset-metadata.json"}; s.slow = 2; return "Your private Dataset is being created. Please check progress at x"
        if a[:2] == ("datasets", "status"):
            if a[2] not in s.data: raise ValueError("Kaggle: 403")
            s.slow -= 1; return s.took_in or ("pending" if s.slow >= 0 else "ready")
        if a[:2] == ("kernels", "push") and s.lost == "before": s.lost = None; raise ValueError("Kaggle: no connection")
        if a[:2] == ("kernels", "push"): s.meta = plan.load(at + "/kernel-metadata.json"); s.script = data(at + "/run.py").decode(); s.state = "RUNNING"
        if a[:2] == ("kernels", "push") and s.lost == "after": s.lost = None; raise ValueError("Kaggle: no connection")
        if a[:2] == ("kernels", "push"): return "Kernel version 1 successfully pushed.  Please check progress at x"
        if a[:2] == ("kernels", "status") and s.state is None: raise ValueError("Kaggle: Cannot access kernel " + a[2])
        if a[:2] == ("kernels", "status"): return f'{a[2]} has status "KernelWorkerStatus.{s.state}"'
        if a[:2] == ("kernels", "output"): [shutil.copy(os.path.join(s.root, "kaggle/working", n), at) for n in os.listdir(s.root + "/kaggle/working")]; return "Output file downloaded"
        raise AssertionError(a)

    def work(s, hours=None):
        """The notebook runs, somewhere else."""
        k = s.root + "/kaggle"; shutil.rmtree(k, ignore_errors=True); os.makedirs(k + "/working"); card = Pretend(); card.free = True; do = card.do; t = [0]
        for i in s.meta["dataset_sources"]:
            os.makedirs(f"{k}/input/{i}")
            for n, x in s.data[i].items(): put(f"{k}/input/{i}/{n}", x)

        def worker(part, job):
            if s.breaks == len(card.did) or s.never and s.never in job.get("prompt", ""): raise RuntimeError("out of memory")
            do(part, job); t[0] += s.took(job)
        card.do = worker; clock = types.SimpleNamespace(time=lambda: t[0], monotonic=lambda: t[0])
        with mock.patch.object(here, "Here", lambda store: card), mock.patch.object(subprocess, "run", side_effect=lambda c, **q: s.pip(c)), mock.patch.dict(os.environ), mock.patch.object(sys, "path", list(sys.path)), mock.patch.dict(sys.modules, {"time": clock}), contextlib.redirect_stderr(io.StringIO()): quiet(exec, s.script.replace("/kaggle", k), {})
        s.state = "COMPLETE"; return [j["prompt"] if "prompt" in j else j["frames"] for j in card.did]

    def pip(s, c): assert c[1:5] == ["-m", "pip", "install", "-q"] and "torch" not in c, c; return s.pip_says


class Free(unittest.TestCase):
    """Without Modal: Kaggle's notebook, and a card of one's own."""
    def setUp(self): t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = t.name + "/film"; self.k = Notebook(t.name)
    def go(self, f, part, now=0): return quiet(kaggle.run, f, part, self.d, self.k, lambda s: None, lambda: now)

    def test_a_film_is_made_in_notebooks(self):
        f = drawn(); r, o = self.go(f, "start"); self.assertEqual(r, 3); self.assertIn("sent: 5 to make", o); m = self.k.meta
        self.assertEqual((m["is_private"], m["enable_gpu"], m["enable_internet"], m["machine_shape"], m["dataset_sources"]), (True, True, True, "NvidiaTeslaT4", [])); self.assertEqual(m["id"].split("/")[1], m["title"].replace(" ", "-"))
        r, o = self.go(f, "start", 7200); self.assertEqual(r, 3); self.assertIn("for 2.0 hours", o); self.assertEqual(len(self.k.work()), 5); r, o = self.go(f, "start"); self.assertEqual(r, 0, o); self.assertIsNotNone(look.picture(self.d + "/run_2.png"))
        self.assertEqual(self.go(f, "takes")[0], 3); self.assertEqual(sorted(sum((list(x) for x in self.k.data.values()), [])), ["run_2.png"]); self.assertEqual(len(self.k.work()), 2); self.assertEqual(self.go(f, "takes")[0], 0)
        self.assertEqual(self.go(f, "finish")[0], 3); self.k.work(); self.assertEqual(self.go(f, "finish")[0], 0); self.assertTrue(all(cut.finished(f, q, self.d) for q in (0, 1))); n = self.k.said.count(("kernels", "push")); self.assertEqual(n, 3)
        self.assertEqual([self.go(f, q)[0] for q in ("start", "takes", "finish")], [0, 0, 0]); self.assertEqual([go(f, q, self.d) for q in ("start", "takes", "finish")], [0, 0, 0]); self.assertEqual(self.k.said.count(("kernels", "push")), n)          # Modal would not be paid for them either

    def test_what_was_made_before_it_broke_is_kept_and_the_rest_is_not_sent_unasked(self):
        f = drawn(); self.k.breaks = 3; self.go(f, "start"); self.k.work(); r, o = self.go(f, "start"); self.assertEqual(r, 1); self.assertIn("2 are left", o); self.assertIn("out of memory", o); self.assertTrue(os.path.exists(self.d + "/run_1.photo.png"))
        self.k.breaks = None; r, o = self.go(f, "start"); self.assertEqual(r, 3); self.assertIn("sent: 2 to make", o); self.assertEqual(len(self.k.work()), 2); self.assertEqual(self.go(f, "start")[0], 0)

    def test_a_notebook_that_died_or_is_empty_is_told_and_not_sent_again_unasked(self):
        os.makedirs(self.k.root + "/kaggle/working")
        for state in ("ERROR", "COMPLETE"): self.k.said.clear(); self.go(small(), "start"); self.k.state = state; r, o = self.go(small(), "start"); self.assertEqual(r, 1); self.assertIn("nothing came back", o); self.assertIn("3 are left", o); self.assertEqual(self.k.said.count(("kernels", "push")), 1)

    def test_a_lost_answer_does_not_send_the_work_twice(self):
        for lost, pushes in (("after", 1), ("before", 2)):
            self.k.said.clear(); self.k.state = None; self.k.lost = lost; f = small(); f["title"] = lost; f["style"] = lost + "."
            with self.assertRaisesRegex(ValueError, "no connection"): self.go(f, "start")
            self.assertEqual(self.go(f, "start")[0], 3); self.assertEqual(self.k.said.count(("kernels", "push")), pushes); self.k.work(); self.assertEqual(self.go(f, "start")[0], 0)

    def test_a_deleted_notebook_is_named_and_the_way_out_too(self):
        self.go(small(), "start"); self.k.state = None
        with self.assertRaisesRegex(ValueError, "Cannot access(.|\n)*delete .*kaggle.json"): self.go(small(), "start")
        self.assertTrue(os.path.exists(self.d + "/kaggle.json"))

    def answer(self, *q, say):
        """The pretend Kaggle, but this question gets another answer: words, or an error."""
        k = self.k

        def other(*a):
            if a[:2] != q: return k(*a)
            if isinstance(say, Exception): k.said.append(a[:2]); raise say
            return say
        return other

    def test_a_kaggle_that_does_not_answer_is_no_deleted_notebook(self):
        k = self.k; self.go(small(), "start")
        for say in ("429 Client Error: Too Many Requests for url: https://api.kaggle.com/v1/x\nYou have been rate limited.", "no connection at 0x7f403403"):
            self.k = self.answer("kernels", "status", say=ValueError("Kaggle: " + say)); r, o = self.go(small(), "start"); self.assertEqual(r, 3); self.assertIn(say, o); self.assertIn("later", o); self.assertNotIn("delete", o); self.k = k
        k.work(); self.assertEqual(self.go(small(), "start")[0], 0); self.assertEqual(k.said.count(("kernels", "push")), 1)

    def test_a_kaggle_that_is_asked_too_often_is_left_alone(self):
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.said.clear(); self.k = self.answer("datasets", "status", say=ValueError("Kaggle: 429 Client Error: Too Many Requests"))
        with self.assertRaisesRegex(ValueError, "(?s)429.*Nothing was started.*later"): self.go(f, "takes")
        self.assertEqual(k.said.count(("datasets", "status")), 1); self.assertFalse(os.path.exists(self.d + "/kaggle.json")); self.k = k; self.assertEqual(self.go(f, "takes")[0], 3)

    def test_pictures_that_kaggle_is_still_taking_in_are_not_sent_twice(self):
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.took_in = "pending"
        with self.assertRaisesRegex(ValueError, "within ten minutes"): self.go(f, "takes")
        with self.assertRaisesRegex(ValueError, "within ten minutes"): self.go(f, "takes")            # and not: this name is in use
        k.took_in = None; self.assertEqual(self.go(f, "takes")[0], 3); self.assertEqual(k.said.count(("datasets", "create")), 1)

    def test_pictures_that_kaggle_could_not_take_in_get_another_name(self):
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.took_in = "failed"
        with self.assertRaisesRegex(ValueError, "failed(.|\n)*Nothing was started"): self.go(f, "takes")
        old, = k.data; self.k = lambda *a: "failed" if a[:3] == ("datasets", "status", old) else k(*a); k.took_in = None; self.assertEqual(self.go(f, "takes")[0], 3); self.assertEqual(len(k.data), 2); self.assertEqual(len(k.work()), 2); self.k = k; self.assertEqual(self.go(f, "takes")[0], 0)

    def test_the_reason_is_not_lost_when_a_call_is_cut_off(self):
        self.k.breaks = 1; self.go(small(), "start"); self.k.work()
        with mock.patch.object(make, "place", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt): self.go(small(), "start")
        r, o = self.go(small(), "start"); self.assertEqual(r, 1); self.assertIn("out of memory", o); self.assertEqual(self.k.said.count(("kernels", "push")), 1)

    def test_what_went_wrong_in_another_part_is_told(self):
        f = small(); os.makedirs(self.d); [put(f"{self.d}/{n}", some(".png", 0, 1)) for n in ("run_1.png", "run_2.png")]; self.k.breaks = 0; self.go(f, "start"); self.k.work(); r, o = self.go(f, "takes")
        self.assertEqual(r, 3); self.assertIn("out of memory", o); self.assertIn('"start"', o); self.assertNotIn("once more", o)

    def test_kaggles_own_reason_is_told(self):
        self.go(small(), "start"); w = self.k.root + "/kaggle/working"; os.makedirs(w); put(w + "/videostar-start.log", b'[{"stream_name":"stderr","time":9.1,"data":"Killed by the kernel\\n"}]'); self.k = self.answer("kernels", "status", say='x has status "KernelWorkerStatus.ERROR"\nFailure message: "Your notebook tried to allocate more memory than is available."')
        r, o = self.go(small(), "start"); self.assertEqual(r, 1); self.assertIn("more memory than is available", o); self.assertIn("Killed by the kernel", o)

    def test_a_refused_sending_does_not_bring_back_an_older_failure(self):
        k = self.k; k.breaks = 0; self.go(small(), "start"); k.work(); self.assertEqual(self.go(small(), "start")[0], 1); self.k = self.answer("kernels", "push", say=ValueError("Kaggle: Kernel push error: Maximum weekly GPU quota of 30.00 hours reached."))
        with self.assertRaisesRegex(ValueError, "weekly GPU quota"): self.go(small(), "start")
        self.k = k; self.k = self.answer("kernels", "push", say=ValueError("Kaggle: 429 Client Error: Too Many Requests")); self.assertRaisesRegex(ValueError, "429", self.go, small(), "start")
        self.assertFalse(os.path.exists(self.d + "/kaggle.json")); self.k = k; k.breaks = None; self.assertEqual(self.go(small(), "start")[0], 3)

    def test_an_answer_that_says_nothing_is_no_refusal(self):
        k = self.k; self.k = lambda *a: (k(*a), "")[1] if a[:2] == ("kernels", "push") else k(*a)
        with self.assertRaisesRegex(ValueError, "did not say"): self.go(small(), "start")
        self.k = k; self.assertEqual(self.go(small(), "start")[0], 3); self.assertEqual(k.said.count(("kernels", "push")), 1); k.work(); self.assertEqual(self.go(small(), "start")[0], 0)

    def test_the_same_work_in_a_new_folder_does_not_start_while_it_runs(self):
        self.go(small(), "start"); a, self.d = self.d, self.d + "2"; r, o = self.go(small(), "start"); self.assertEqual(r, 3); self.assertIn("at work already", o); self.assertEqual(self.k.said.count(("kernels", "push")), 1)
        self.k.work(); self.assertEqual(self.go(small(), "start")[0], 0); self.d = a; self.assertEqual(self.go(small(), "start")[0], 0)

    def test_one_picture_that_always_fails_does_not_keep_back_the_others(self):
        f = drawn(); k = self.k; k.never = "a tall woman"; f["people"]["cat"] = {"is": "a grey cat", "sheet": "Portrait of {cat}.", "seed": 4}; self.go(f, "start"); k.work(); r, o = self.go(f, "start"); self.assertEqual(r, 1); self.assertIn("ann.png", o); self.assertIn("out of memory", o); self.assertTrue(os.path.exists(self.d + "/cat.png"))
        k.never = None; self.go(f, "start"); k.work(); self.assertEqual(self.go(f, "start")[0], 0)

    def test_a_card_that_cannot_do_it_at_all_is_not_asked_for_every_job(self):
        f = small(); f["shots"][0]["takes"] = list(range(5, 15)); f["budget"] = 30; os.makedirs(self.d); [put(f"{self.d}/{n}", some(".png", 0, 1)) for n in ("run_1.png", "run_2.png")]; self.go(f, "takes"); n = []
        with mock.patch.object(Pretend, "do", lambda s, part, job: (n.append(job), (_ for _ in ()).throw(RuntimeError("out of memory")))): self.k.work()
        self.assertEqual(len(n), 2); self.assertEqual(self.go(f, "takes")[0], 1)

    def test_a_shot_that_always_fails_does_not_keep_back_the_other_shots(self):
        f = small(); f["budget"] = 30; f["shots"] = [dict(f["shots"][0], id=i, move=i + " walks.", takes=[1, 2, 3]) for i in "abc"]; f["cut"] = []; os.makedirs(self.d); [put(f"{self.d}/{i}_{n}.png", some(".png", 0, 1)) for i in "abc" for n in (1, 2)]
        self.k.never = "a walks"; self.go(f, "takes"); self.assertEqual(len(self.k.work()), 6); r, o = self.go(f, "takes"); self.assertEqual(r, 1); self.assertIn("a.1.mp4", o); self.assertIn("a.3.mp4", o); self.assertTrue(all(os.path.exists(f"{self.d}/{i}.{n}.mp4") for i in "bc" for n in (1, 2, 3)))

    def test_an_archive_that_is_cut_off_gives_what_is_whole(self):
        self.go(small(), "start"); self.k.work(); p = self.k.root + "/kaggle/working/made.tar"; b = data(p); put(p, b[:b.rfind(b"PNG") + 20]); r, o = self.go(small(), "start"); self.assertEqual(r, 1); self.assertIn("cut off", o); self.assertTrue(os.path.exists(self.d + "/ann.png")); self.assertEqual(self.go(small(), "start")[0], 3)

    def test_what_lies_in_the_folder_is_not_paid_for(self):
        f = small(); self.go(f, "start"); self.k.work()
        with self.assertRaisesRegex(ValueError, "`start` with --on kaggle"): go(f, "takes", self.d)          # its results are still to be fetched, with the part it worked on
        self.go(f, "start"); x = small(); x["style"] = "other."; go(x, "start", self.d); shutil.rmtree(self.d + "/old"); c = Pretend(); go(f, "start", self.d, c); self.assertEqual(c.did, [])

    def test_a_file_of_that_name_that_is_not_ours(self):
        os.makedirs(self.d); put(self.d + "/kaggle.json", b'{"username": "me", "key": "SECRET"}')
        with self.assertRaisesRegex(ValueError, "kaggle.json") as e: self.go(small(), "start")
        self.assertNotIn("SECRET", str(e.exception))
        with self.assertRaisesRegex(ValueError, "move the file") as e: go(small(), "start", self.d)
        self.assertNotIn("delete", str(e.exception))

    def test_a_card_that_gives_up_is_said_in_a_sentence(self):
        with mock.patch.object(cli, "do", side_effect=RuntimeError("CUDA out of memory")): self.assertEqual(quiet(cli.main, ["start", "x", "y", "--on", "here"]), (1, "The work on this machine broke off: CUDA out of memory\n")); self.assertRaises(RuntimeError, quiet, cli.main, ["start", "x", "y"])

    def test_who_is_not_signed_in_is_not_told_to_wait(self):
        k = self.k; self.go(small(), "start"); say = types.SimpleNamespace(stdout="Authentication required to call the Kaggle API.", stderr="", returncode=1); self.k = lambda *a: kaggle.ask(*a) if a[1] == "status" else k(*a)
        with mock.patch.object(subprocess, "run", return_value=say):
            with self.assertRaisesRegex(ValueError, "auth login"): self.go(small(), "start")
            self.assertTrue(os.path.exists(self.d + "/kaggle.json")); os.remove(self.d + "/kaggle.json")
            f = small(); os.makedirs(self.d, exist_ok=True); put(self.d + "/run_2.png", some(".png", 0, 1)); self.assertRaisesRegex(ValueError, "auth login", self.go, f, "takes")

    def test_a_state_that_kaggle_does_not_name_is_not_called_work(self):
        k = self.k; self.go(small(), "start"); self.k = self.answer("kernels", "status", say=""); r, o = self.go(small(), "start"); self.assertEqual(r, 3); self.assertIn("did not say", o); self.assertNotIn("at work", o)
        self.k = k; k.state = "CANCEL_REQUESTED"; r, o = self.go(small(), "start"); self.assertEqual(r, 3); self.assertIn("at work", o)

    def test_the_name_of_the_account_is_not_the_state(self):
        k = self.k; self.k = lambda *a: k(*a).replace(": me", ": terrorbird") if a[0] == "config" else k(*a); self.go(small(), "start"); self.assertEqual(self.go(small(), "start")[0], 3); self.k = k

    def test_libraries_that_do_not_come_are_explained(self):
        self.go(small(), "start"); self.k.pip_says = types.SimpleNamespace(returncode=1, stdout="no route to pypi"); self.k.work(); r, o = self.go(small(), "start"); self.assertEqual(r, 1); self.assertIn("phone number", o); self.assertIn("no route to pypi", o)

    def test_the_words_go_to_the_card_whole(self):
        d = types.ModuleType("diffusers"); h = types.ModuleType("accelerate.hooks"); h.AlignDevicesHook = h.add_hook_to_module = mock.MagicMock(); class_ = type("P", (), {"from_pretrained": classmethod(lambda c, *a, **k: c()), "scheduler": mock.MagicMock(), "__call__": lambda s, **k: k, "enable_model_cpu_offload": lambda s: None})
        d.WanImageToVideoPipeline = class_; d.AutoencoderKLWan = d.UniPCMultistepScheduler = mock.MagicMock(); word = mock.MagicMock(); word.to = lambda c: ("on", c)
        with mock.patch.dict(sys.modules, {"torch": mock.MagicMock(), "diffusers": d, "accelerate": types.ModuleType("accelerate"), "accelerate.hooks": h}), mock.patch.object(here, "packed", mock.MagicMock()), mock.patch.object(here, "words", lambda shelf: lambda text: word):
            for two in (None, "cuda:2"): self.assertEqual({k: v for k, v in here.mover("s", "anime", two)(prompt="a", negative_prompt="b").items()}, {"prompt_embeds": ("on", "cuda:0"), "negative_prompt_embeds": ("on", "cuda:0")})

    def test_a_notebook_stops_before_kaggle_stops_it(self):
        f = small(); f["shots"][0]["takes"] = list(range(5, 25)); f["budget"] = 30
        for n, q in (("ann.png", 1), ("run_1.png", 2), ("run_2.png", 3)): os.makedirs(self.d, exist_ok=True); put(f"{self.d}/{n}", some(".png", 0, q))
        self.go(f, "takes"); self.assertEqual(len(self.k.work()), 10); r, o = self.go(f, "takes"); self.assertEqual(r, 3); self.assertIn("sent: 10 to make", o); self.k.work(); self.assertEqual(self.go(f, "takes")[0], 0)

    def test_a_long_take_after_short_ones_does_not_run_into_the_limit(self):
        f = small(); f["budget"] = 30; f["shots"] = [dict(f["shots"][0], id=i, frames=n, takes=list(range(q))) for i, n, q in (("a", 81, 4), ("b", 17, 9), ("c", 81, 1))]; f["cut"] = []; os.makedirs(self.d); put(self.d + "/ann.png", some(".png", 0, 1)); [put(f"{self.d}/{i}_2.png", some(".png", 0, 2)) for i in "abc"]
        self.k.took = lambda j: kaggle.seconds("takes", j) * 1.05; self.go(f, "takes"); n = [x for x in self.k.work()]; self.assertLess(len(n), 14); self.assertLess(sum(self.k.took({"frames": q}) for q in ([81] * 4 + [17] * 9 + [81])[:len(n)]), 11 * 3600)

    def test_another_part_while_the_notebook_is_done_loses_nothing(self):
        f = small(); self.go(f, "start"); self.k.work(); self.assertEqual(self.go(f, "takes")[0], 3); self.assertTrue(os.path.exists(self.d + "/run_1.png")); self.assertEqual(self.k.meta["title"].split()[1], "takes")

    def test_what_cannot_work_is_not_sent(self):
        with self.assertRaisesRegex(ValueError, "run_2.png is not there"): self.go(small(), "takes")
        self.assertEqual([q for q in self.k.said if q[0] != "config"], [])

    def test_kaggle_says_no(self):
        say = lambda out, code: mock.patch.object(subprocess, "run", return_value=types.SimpleNamespace(stdout=out, stderr="", returncode=code))
        for out, code, word in (("Authentication required to call the Kaggle API.\nmore", 1, "kaggle auth login"), ("x: No module named kaggle", 1, "pip install kaggle"), ("403: not yours\ntry this instead", 1, "403: not yours"), ("a" * 5000 + "the end", 1, "the end")):
            with say(out, code), self.assertRaisesRegex(ValueError, word): kaggle.ask("config", "view")
        k = self.k; self.k = lambda *a: "Kernel push error: no phone number" if a[:2] == ("kernels", "push") else k(*a)
        with self.assertRaisesRegex(ValueError, "no phone number"): self.go(small(), "start")
        self.assertFalse(os.path.exists(self.d + "/kaggle.json"))

    def test_nothing_but_results_is_taken_from_a_notebook(self):
        import tarfile
        self.go(small(), "start"); w = self.k.root + "/kaggle/working"; os.makedirs(w); put(w + "/x", b"x")
        with tarfile.open(w + "/made.tar", "w") as t: [t.add(w + "/x", n) for n in ("../../bad.png", "a" * 24 + ".sh", "b" * 24 + ".png")]
        self.k.state = "COMPLETE"; self.assertEqual(self.go(small(), "start")[0], 3); self.assertEqual(os.listdir(self.d + "/store/film"), ["b" * 24 + ".png"]); self.assertFalse(os.path.exists(self.k.root + "/bad.png"))

    def test_the_command(self):
        os.makedirs(self.d); f = small(); f["budget"] = .01
        with open(self.d + "/f.json", "w") as q: json.dump(f, q)
        for w in (["--on"], ["--on", "moon"], ["--on", "kaggle", "--spend", "2"]): self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d] + w)[0], 2)
        with mock.patch.object(kaggle, "run", return_value=3) as r: self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d, "--on", "kaggle"])[0], 3); self.assertEqual(r.call_args[0][1:], ("start", self.d))          # the budget is Modal's
        self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d])[0], 1)
        for w in (["look", self.d + "/f.json", self.d], ["cut", self.d + "/f.json", self.d, self.d + "/o.mp4"]): self.assertNotIn("budget", quiet(cli.main, w)[1])                 # these pay nobody
        c = Pretend(); c.free = True
        with mock.patch.object(here, "Here", return_value=c): self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d, "--on", "here"])[0], 0); self.assertEqual(len(c.did), 3)

    def test_a_machine_without_a_card_says_so(self):
        card = lambda *gb: types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: bool(gb), device_count=lambda: len(gb), get_device_properties=lambda k: types.SimpleNamespace(total_memory=gb[k] * 1e9)))
        for gb, word in ((), "no NVIDIA card"), ((8,), "8 GB"), ((8, 24), "CUDA_VISIBLE_DEVICES=1"):
            with mock.patch.dict(sys.modules, {"torch": card(*gb)}), self.assertRaisesRegex(ValueError, word): here.beside()
        with mock.patch.dict(sys.modules, {"torch": None}), self.assertRaisesRegex(ValueError, "torch"): here.beside()
        for gb, n in ((16, 16), "cuda:1"), ((24,), None), ((16, 4), None), ((16, 4, 16), "cuda:2"):
            with mock.patch.dict(sys.modules, {"torch": card(*gb)}): self.assertEqual(here.beside(), n)

    def test_the_own_card_does_the_work_of_cloud_py(self):
        os.makedirs(self.d); put(self.d + "/ann.png", some(".png", 0, 9)); got = []; before = sys.modules.get("modal")

        class Engine:
            def __call__(s, **k): return types.SimpleNamespace(images=[types.SimpleNamespace(save=lambda p: put(p, some(".png", 0, len(got) * 9)))]) if got.append(k) is None else 0
        torch = mock.MagicMock()
        with mock.patch.object(here, "beside", return_value="cuda:1"), mock.patch.dict(sys.modules, {"torch": torch, "PIL": mock.MagicMock()}):
            h = here.Here(self.d + "/store", self.d + "/shelf"); self.assertIs(sys.modules.get("modal"), before); self.assertEqual((h.c.STORE, h.c.SHELF), (self.d + "/store", self.d + "/shelf")); went = []
            h.fetch = lambda kind: went.append(kind); make_engine = h.c.Start(); make_engine.p = Engine(); h.engine = lambda part, kind: make_engine
            r, o = quiet(make.run, small(), "start", self.d, None, h); self.assertEqual(r, 0, o); self.assertEqual((len(got), went), (2, ["start"]))
            for part, job, kind in (("takes", {"model": "anime"}, "anime"), ("takes", {"model": "anime"}, None), ("takes", {}, "real"), ("finish", {}, "finish")): went.clear(); h.engine = lambda *a: mock.MagicMock(); h.do(part, job); self.assertEqual(went, [kind] if kind else [])


class Look(unittest.TestCase):
    def test_a_still_a_camera_move_and_a_moving_man_are_told_apart(self):
        g = np.random.default_rng(1); big = cv2.resize(g.integers(30, 230, (30, 50, 3), np.uint8), (720, 432), interpolation=cv2.INTER_CUBIC); man = cv2.resize(g.integers(30, 230, (12, 8, 3), np.uint8), (130, 220), interpolation=cv2.INTER_CUBIC)
        still, slide, walk = [], [], []
        for k in range(17): still.append(big[50:290, 60:480].copy()); slide.append(big[50:290, 60 + 4 * k:480 + 4 * k].copy()); w = big[50:290, 60:480].copy(); w[10:230, 20 + 12 * k:150 + 12 * k] = man; walk.append(w)
        with tempfile.TemporaryDirectory() as d:
            R = []
            for n, F in (("a", still), ("b", slide), ("c", walk)): write(f"{d}/{n}.mp4", F); R.append(look.moving(f"{d}/{n}.mp4"))
        self.assertLess(R[0]["moves"], .02); self.assertLess(R[1]["moves"], .08); self.assertGreater(R[2]["moves"], .2); self.assertEqual(R[0]["still"], 1); self.assertLess(R[2]["still"], .1)


    def test_one_clip_that_cannot_be_read_does_not_hide_the_others(self):
        with tempfile.TemporaryDirectory() as t:
            d = t + "/Фильм"
            try: os.mkdir(d)
            except UnicodeEncodeError: d = t + "/film"; os.mkdir(d)        # a machine that knows no such letters
            put(d + "/run.5.mp4", b"no clip"); put(d + "/run.6.mp4", some(".mp4", 17, 90)); T = look.takes(small(), d, d + "/takes.jpg"); self.assertEqual(T["run.5"], "cannot be read"); self.assertEqual(T["run.6"]["still"], 1); look.starts(small(), d, d + "/starts.jpg"); self.assertEqual(look.picture(d + "/starts.jpg").shape[1], 960); self.assertIsNotNone(look.picture(d + "/takes.jpg"))


class Sound(unittest.TestCase):
    def test_every_sound_can_be_made(self):
        for n, (f, known, *_) in sound.WHAT.items():
            for k in known - {"out"}:                                   # whatever the plan allows can be made
                for v in sound.RANGE[k]: self.assertTrue(np.isfinite(f(3, **{k: v})).all(), (n, k, v))
            x = f(3); self.assertTrue(np.isfinite(x).all(), n); self.assertAlmostEqual(np.abs(x).max(), 1, delta=.02, msg=n)

    def test_a_sound_stays_on_its_picture_when_the_cut_moves(self):
        f = small(); self.assertAlmostEqual(sound.cues(f)[0][0], 4 / 16); f["cut"][0]["from"] = 4; self.assertAlmostEqual(sound.cues(f)[0][0], 2 / 16); f["cut"][0]["fps"] = 8; self.assertAlmostEqual(sound.cues(f)[0][0], 2 / 8)
        f = small(); f["cut"][0]["from"] = 7; self.assertEqual(sound.cues(f), []); f["cut"][0].update({"from": 2, "to": 5}); self.assertEqual(sound.cues(f), [])       # its picture was cut away
        g = small(); g["cut"].reverse(); self.assertAlmostEqual(sound.cues(g)[0][0], plan.length(g["cut"][0]) / 24 + 4 / 16)


    def test_every_sound_can_be_put_to_a_side(self):
        for n, (f, *_) in sound.WHAT.items():
            x = f(3); a, b = (np.zeros((len(x) + 9, 2)) for _ in range(2)); sound.put(a, x, 0, 0, -1); sound.put(b, x, 0, 0, 1); self.assertLess(np.abs(a[:, 1]).max(), .1 * np.abs(a[:, 0]).max(), n); self.assertLess(np.abs(b[:, 0]).max(), .1 * np.abs(b[:, 1]).max(), n)

    def test_a_quiet_film_stays_quiet(self):
        f = small(); f["cut"][0]["sound"] = []; f["rain"] = -60
        with tempfile.TemporaryDirectory() as d: sound.mix(f, d + "/s.wav"); q = np.abs(sound.P.read(d + "/s.wav")).max(); f["rain"] = -40; sound.mix(f, d + "/s.wav"); self.assertAlmostEqual(np.abs(sound.P.read(d + "/s.wav")).max() / q, 10, delta=1)


class Anime(unittest.TestCase):
    def test_the_films_in_the_folder_and_a_small_one_have_no_faults(self):
        d = os.path.join(HERE, "film", "films"); [self.assertEqual(plan.faults(plan.load(os.path.join(d, n))), [], n) for n in os.listdir(d)]; self.assertEqual(plan.faults(drawn()), [])

    def test_each_fault_is_named(self):
        def bad(word, f):
            x = drawn(); f(x); F = plan.faults(x); self.assertTrue(any(word in q for q in F), (word, F))
        c = lambda x: x["cut"][0]
        bad('"real" or "anime"', lambda x: x.update(kind="manga")); bad('"real" or "anime"', lambda x: x.update(kind=["anime"])); bad("photo", lambda x: x.pop("photo")); bad("nobody is called", lambda x: x.update(photo="{bob}")); bad("only an anime film", lambda x: x.update(kind="real"))
        for v in (0, 4, 1.5, True, None, "2"): bad("step 1, 2 or 3", lambda x: c(x).update(step=v))
        for v in (None, {}, "7"): bad("blow is not a list", lambda x: c(x).update(blow=v))
        for v in (None, 7, {}, {"frame": 7}, {"frame": 7, "at": [.5]}, {"frame": 7, "at": [.5, 2]}, {"frame": 99, "at": [.5, .5]}, {"frame": "7", "at": [.5, .5]}, {"frame": 7, "at": [.5, .5], "size": 2}): bad("a blow is", lambda x: c(x).update(blow=[v]))
        for v in (None, [.5, .5], {}, {"at": [.5, float("nan")]}, {"at": [.5, .5], "to": "x"}, {"at": [.5, .5], "until": 5}): bad("lines are", lambda x: c(x).update(lines=v))
        for v in (1, 13, 16, 60): bad("lies outside its part", lambda x: c(x).update(blow=[{"frame": v, "at": [.5, .5]}]))              # it would never be seen
        for v in (12, 11): bad("ends before its blow", lambda x: c(x).update(blow=[{"frame": v, "at": [.5, .5]}]))                       # it would run on into the next part
        for v in ({"from": 5, "to": 4}, {"from": 13, "to": 20}, {"from": 5, "to": 5}): bad("no drawing for the lines", lambda x: c(x).update(lines=dict(v, at=[.5, .5])))
        for k, v in (("step", 2), ("blow", []), ("lines", {"at": [0, 0]})):
            x = small(); x["cut"][0][k] = v; self.assertTrue(any(f'"{k}" is not known' in q for q in plan.faults(x)))           # a real film has no such things

    def test_a_blow_shows_the_drawing_on_every_background(self):
        """On a white page the coat and the page became one tone: two almost black pictures."""
        for page in (30, 128, 200, 250):
            im = np.full((180, 320, 3), page, np.uint8); im[40:180, 120:200] = 90 if page != 128 else 40; im[15:60, 140:180] = 190; g = hand.two_tones(im)[..., 2].astype(int); body, behind = g[90:170, 135:185].mean(), g[90:170, 20:90].mean(); self.assertGreater(abs(body - behind), 100, page)

    def test_ink_reaches_the_edge_from_a_corner(self):
        for at, far in (([0, 0], (-20, -20)), ([1, 1], (0, 0))):
            im = hand.spikes(np.full((180, 320, 3), 255, np.uint8), at, 3, 210, .2, 1.5); y, x = far; self.assertGreater((im[y:y + 20 or None, x:x + 20 or None] < 128).mean(), .1, at)

    def test_a_sound_on_a_skipped_last_picture_is_heard_when_the_last_drawing_appears(self):
        x = drawn(); x["cut"] = [{"shot": "run", "take": 5, "from": 0, "to": 5, "step": 3, "sound": [{"what": "punch", "frame": 5}]}]; self.assertEqual(plan.faults(x), []); P = plan.held(x["cut"][0]); self.assertNotIn(5, P); self.assertAlmostEqual(plan.moment(x, 0, 5), P.index(P[-1]) / plan.OUT)

    def test_flashes_that_could_harm_are_a_fault(self):
        x = drawn(); x["shots"][0]["frames"] = 49; c = x["cut"][0]; c["to"] = 40; c["blow"] = [{"frame": q, "at": [.5, .5]} for q in (5, 30)]; self.assertEqual(plan.faults(x), []); c["blow"][1]["frame"] = 15; self.assertTrue(any("epilepsy" in q for q in plan.faults(x)))
        x = drawn(); x["cut"] = [dict(x["cut"][0], take=q, blow=[{"frame": 7, "at": [0, 1]}]) for q in (5, 6)]; self.assertTrue(any("epilepsy" in q for q in plan.faults(x)))          # in two parts as well
        for before in range(0, 24):                                    # a second is a second, wherever the two stand
            x = drawn(); x["shots"][0]["frames"] = 81; x["cut"] = [{"shot": "run", "take": 5, "from": 0, "to": 24 + before, "fps": 24, "step": 1}, {"shot": "run", "take": 6, "from": 0, "to": 80, "fps": 24, "step": 1, "blow": [{"frame": q, "at": [0, 0]} for q in (5, 40, 64)]}]
            self.assertEqual(plan.faults(x), []); x["cut"][1]["blow"][2]["frame"] = 63; self.assertTrue(any("epilepsy" in q for q in plan.faults(x)), before)
        im = cv2.merge([np.tile(np.linspace(0, 120, 160).astype(np.uint8), (90, 1))] * 3); red = hand.blow(im, 5, [.5, .5], 3); self.assertGreater(red[..., 2].mean(), red[..., 1].mean() + 40); L = [60] + [hand.blow(im, k, [.5, .5], 3).mean() for k in range(hand.BLOW)] + [60]; self.assertGreater(L[1], 110); D = [np.sign(b - a) for a, b in zip(L, L[1:]) if abs(b - a) > 25]; self.assertLessEqual(sum(a != b for a, b in zip(D, D[1:])) + 1, 4)      # there and back: two flashes at most

    def test_a_drawing_is_held_and_never_slid_into_the_next(self):
        for step in (1, 2, 3):
            for fps in (8, 12, 16, 24, 32):
                c = {"from": 3, "to": 15, "fps": fps, "step": step}; P = plan.held(c); self.assertEqual(len(P), plan.length(c)); self.assertEqual((P[0], P), (3, sorted(P))); self.assertLessEqual(max(P), 15); self.assertTrue(all(len(set(P[i:i + step])) == 1 for i in range(0, len(P), step)))

    def test_which_drawing_stands_where(self):
        self.assertEqual(plan.held({"from": 0, "to": 8}), [0, 0, 1, 1, 2, 2, 4, 4, 5, 5, 6, 6, 8]); self.assertEqual(plan.held({"from": 3, "to": 7, "fps": 24, "step": 3}), [3, 3, 3, 6, 6]); self.assertEqual(plan.held({"from": 0, "to": 4, "fps": 8, "step": 1}), [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4])

    def test_a_blow_lands_where_it_should_and_the_lines_change(self):
        im = np.full((180, 320, 3), 60, np.uint8)
        for x, y in ((.2, .3), (.8, .6)): b = hand.blow(im, 0, [x, y], 3).astype(int); q = lambda u, v: b[int(v * 180) - 6:int(v * 180) + 6, int(u * 320) - 6:int(u * 320) + 6].mean(); self.assertGreater(q(x, y), 240)
        self.assertGreater(np.abs(hand.blow(im, 0, [.2, .3], 3).astype(int) - hand.blow(im, 0, [.8, .6], 3)).mean(), 30); self.assertGreater(np.abs(hand.spikes(im, [.5, .5], 1).astype(int) - hand.spikes(im, [.5, .5], 2)).mean(), 1)

    def test_a_blow_and_its_sound_come_with_the_drawing_they_belong_to(self):
        x = drawn(); at = plan.blows(x); n = round(at[0][0] * plan.OUT); P = plan.held(x["cut"][0]); self.assertGreaterEqual(P[n], 7); self.assertLess(P[n - 1], 7); self.assertEqual(sound.cues(x)[0][0], at[0][0]); 
        x = drawn(); x["cut"].reverse(); self.assertAlmostEqual(plan.blows(x)[0][0], at[0][0] + plan.length(x["cut"][0]) / plan.OUT)

    def test_every_picture_is_staged_as_a_photo_and_then_drawn(self):
        J = plan.start_jobs(drawn()); self.assertEqual([j["out"] for j in J], ["ann.png", "run_1.photo.png", "run_2.photo.png", "run_1.png", "run_2.png"]); a, p, _, q = J[:4]
        self.assertEqual((p["refs"], q["refs"], p["seed"], q["seed"]), (["ann.png"], ["run_1.photo.png"], 1, 1)); self.assertTrue(p["prompt"].endswith("film still.") and a["prompt"].endswith("film still.")); self.assertNotIn("film still", q["prompt"]); self.assertIn("photo. In the picture: a tall woman", q["prompt"]); self.assertIn("on the walls, the ground and the things", q["prompt"])
        T = plan.take_jobs(drawn()); self.assertEqual({(j["first"], j["model"]) for j in T}, {("run_2.png", "anime")}); self.assertTrue(T[0]["prompt"].startswith("Japanese anime style, a tall woman runs"))

    def test_a_real_film_asks_for_what_it_asked_before(self):
        x = small(); x["kind"] = "real"; self.assertEqual([plan.jobs(x, q) for q in ("start", "takes", "finish")], [plan.jobs(small(), q) for q in ("start", "takes", "finish")])
        see = {"ann.png": b"1", "run_2.png": b"2", "run.5.mp4": b"3", "run.6.mp4": b"4"}                       # the marks as V49 made them before it knew anime: other ones would make an owner pay again for all he has
        self.assertEqual([make.mark(plan.jobs(x, q)[k], ".", see) for q, k in (("start", 0), ("start", 1), ("takes", 0), ("finish", 0))], MARKS)

    def test_the_price_of_the_film_in_the_folder(self):
        c = plan.cost(plan.load(os.path.join(HERE, "film", "films", "the_winner_anime.json"))); self.assertEqual([round(c[q], 2) for q in ("start", "takes", "finish")], [.16, 1.6, .11])

    def test_work_is_paid_for_once(self):
        with tempfile.TemporaryDirectory() as d:
            f = drawn(); self.assertEqual([go(f, q, d) for q in ("start", "takes", "finish", "start", "takes", "finish")], [5, 2, 2, 0, 0, 0]); f["style"] = "charcoal."; self.assertEqual(make.behind(f, d) & {"run_1.photo.png", "run_1.png", "run.5.mp4"}, {"run_1.png", "run.5.mp4"}); self.assertEqual(go(f, "start", d), 2)
            f["cut"][1]["step"] = 2; self.assertEqual((go(f, "takes", d), go(f, "finish", d)), (2, 2)); f["cut"][1]["step"] = 1; self.assertEqual(go(f, "finish", d), 1); f["cut"].append(dict(f["cut"][1], step=3)); self.assertEqual(len({j["out"] for j in plan.finish_jobs(f)}), 3)

    def test_a_small_film_from_plan_to_file(self):
        f = drawn(); tone = lambda k: 40 + 10 * k
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [np.full((144, 256, 3), tone(k), np.uint8) for k in range(17)])
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); F = look.frames(d + "/o.mp4"); a, b = map(plan.length, f["cut"]); self.assertEqual(len(F), a + b + 12); self.assertEqual(r["not finished"], [1, 2])
            n = round(plan.blows(f)[0][0] * plan.OUT); self.assertGreater(F[n].mean(), F[n - 1].mean() + 20); self.assertLess(F[n + 2].mean(), F[n].mean())
            P = plan.held(f["cut"][0]); on = lambda i: F[i].max() > 200; self.assertEqual([on(i) for i in range(n)], [3 <= P[i] <= 5 for i in range(n)])                       # speed lines on their drawings only, and light on a dark picture
            M = [x[40:100, 60:200].mean() for x in F[a + hand.BLOW:a + b]]; self.assertEqual(sum(abs(y - x) > 3 for x, y in zip(M, M[1:])), len(set(plan.held(f["cut"][1])[hand.BLOW:])) - 1)


class Card(unittest.TestCase):
    """cloud.py itself, with a card that only copies."""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.v = t.name; same = lambda *a, **k: lambda c: c; m = types.ModuleType("modal"); m.is_local = lambda: False
        m.Image = types.SimpleNamespace(debian_slim=lambda: None); m.App = lambda n: types.SimpleNamespace(function=same, cls=same); m.enter = m.method = same; m.parameter = lambda default: default; m.Volume = types.SimpleNamespace(from_name=lambda *a, **k: types.SimpleNamespace(reload=lambda: None, commit=lambda: None))
        spec = importlib.util.spec_from_file_location("cloud", os.path.join(HERE, "film", "cloud.py")); self.c = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, {"modal": m}): spec.loader.exec_module(self.c)
        self.c.STORE = self.v; self.f = self.c.Finish(); self.asked = 0

        class Big:
            def inference_image(s, x): self.asked += 1; return cv2.resize(x, None, fx=2, fy=2)
        self.f.big = Big(); self.f.between = lambda a, b, u: cv2.addWeighted(a, 1 - u, b, u, 0); write(self.v + "/t.mp4", [np.full((48, 84, 3), 10 * k, np.uint8) for k in range(17)])

    def test_the_parts_have_the_pictures_the_plan_counts(self):
        for fps in (6, 11, 16, 24, 32):
            c = {"shot": "run", "take": 5, "from": 3, "to": 13, "fps": fps}; j = dict(plan.finish_job(c), clip="t.mp4"); self.f.go([j]); F = look.frames(f"{self.v}/{j['out']}"); self.assertEqual((len(F), F[0].shape), (plan.length(c), (1080, 1920, 3))); q = 3 + (len(F) - 1) * fps / 24; T = [x.mean() for x in look.frames(self.v + "/t.mp4")]; self.assertLess(abs(F[0].mean() - T[3]), 5); self.assertLess(abs(F[-1].mean() - np.interp(q, range(17), T)), 5)      # a picture is ten brighter than the one before: half of that

    def test_an_anime_part_has_only_drawings_that_were_there(self):
        x = drawn(); self.f.lines = types.SimpleNamespace(inference_image=lambda im: cv2.resize(im, None, fx=4, fy=4)); self.f.between = None; write(self.v + "/t.mp4", [np.full((48, 84, 3), 14 * k, np.uint8) for k in range(17)])
        for c in x["cut"]: j = dict(plan.finish_job(c, x), clip="t.mp4"); self.f.go([j]); F = look.frames(f"{self.v}/{j['out']}"); self.assertEqual(F[0].shape, (1080, 1920, 3)); self.assertEqual([round((q.mean() + 3) / 14) for q in F], plan.held(c))
        self.assertEqual(self.asked, 0)

    def test_a_job_that_is_asked_for_twice_is_done_once(self):
        j = dict(plan.finish_job({"shot": "run", "take": 5, "from": 3, "to": 13}), clip="t.mp4"); self.f.go([j]); n = self.asked; self.assertEqual(n, 11); self.f.go([j]); self.assertEqual(self.asked, n)
        for engine in (self.c.Start, self.c.Take): engine().go([dict(out=j["out"], refs=[], first="none")])            # it is there: not even the models are asked

    def test_an_anime_take_is_moved_by_the_anime_model(self):
        got = []; model = lambda n: types.SimpleNamespace(from_pretrained=lambda path, **k: (got.append((n, path, k.get("subfolder"))), mock.MagicMock())[1]); d = types.ModuleType("diffusers")
        for n in ("WanImageToVideoPipeline", "AutoencoderKLWan", "UniPCMultistepScheduler", "WanTransformer3DModel"): setattr(d, n, model(n))
        d.UniPCMultistepScheduler.from_config = lambda *a, **k: None
        for kind, own in (("real", []), ("anime", ["transformer", "transformer_2"])):
            got.clear(); t = self.c.Take(); t.model = kind
            with mock.patch.dict(sys.modules, {"torch": mock.MagicMock(), "diffusers": d}): t.up()
            self.assertEqual([x[2] for x in got if x[:2] == ("WanTransformer3DModel", "/m/animegen")], own)

    def test_a_clip_that_is_not_whole_gets_no_name(self):
        with self.assertRaisesRegex(ValueError, "17 pictures"): self.f.go([dict(out="x.mp4", clip="t.mp4", a=0, b=40, fps=16, frames=61)])
        with self.assertRaisesRegex(RuntimeError, "not whole"): self.c.keep(self.v + "/t.mp4", "y.mp4", 18)
        self.assertEqual([n for n in os.listdir(self.v) if n in ("x.mp4", "y.mp4")], [])


class Cut(unittest.TestCase):
    def test_a_small_film_from_plan_to_file(self):
        f = small(); g = np.random.default_rng(0); big = cv2.resize(g.integers(0, 255, (16, 40, 3), np.uint8), (640, 144))
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [big[:, 8 * k:256 + 8 * k].copy() for k in range(17)])
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); n = plan.length(f["cut"][0]) + plan.length(f["cut"][1]); self.assertEqual((plan.length(f["cut"][0]), plan.length(f["cut"][1])), (13, 25)); self.assertEqual(r["starts"], [0, .54])
            s = {x["codec_type"]: x for x in json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", d + "/o.mp4"], capture_output=True, text=True).stdout)["streams"]}
            self.assertEqual(set(s), {"audio", "video"}); self.assertEqual(int(s["video"]["nb_frames"]), n + 12); F = look.frames(d + "/o.mp4"); self.assertGreater(F[n - 1].mean(), 40); self.assertLess(F[n + 1].mean(), 3)

    def test_a_finished_clip_is_used_only_for_the_cut_it_was_made_for(self):
        f = small(); black = np.zeros((144, 256, 3), np.uint8)

        class Card(Pretend):
            def result(s, job): return some(".mp4", job["frames"], 255)
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [black] * 17)
            go(f, "finish", d, Card()); of = lambda k: cut.clip(f, k, d)[0].mean()
            self.assertGreater(of(0), 250); self.assertGreater(of(1), 250); f["cut"][0].update({"from": 4, "to": 12}); self.assertLess(of(0), 5); self.assertGreater(of(1), 250)      # as long as before, but another part
            f["cut"][0].update({"from": 2, "to": 10}); self.assertGreater(of(0), 250); write(f"{d}/run.5.mp4", [black + 9] * 17); self.assertLess(of(0), 20)                          # the take was made again
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); self.assertEqual((r["not finished"], r["from an earlier plan"]), ([1], []))
            put(f"{d}/{plan.finish_job(f['cut'][1])['out']}", some(".mp4", 5, 80)); was = data(d + "/o.mp4")
            with self.assertRaisesRegex(ValueError, "by hand and has 5 pictures"): cut.film(f, d, d + "/o.mp4", (256, 144))
            self.assertEqual(data(d + "/o.mp4"), was); self.assertEqual([n for n in os.listdir(d) if "part" in n], [])

    def test_the_film_is_not_written_over_a_clip(self):
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): put(f"{d}/run.{q}.mp4", some(".mp4", 17, 90))
            with self.assertRaisesRegex(ValueError, "a file of the plan"): cut.film(small(), d, d + "/run.5.mp4", (256, 144))
            for out, why in ((d + "/f.json", "mp4"), (d + "/none/f.mp4", "no folder")):
                with self.assertRaisesRegex(ValueError, why): cut.film(small(), d, out, (256, 144))
            self.assertEqual(data(d + "/run.5.mp4"), some(".mp4", 17, 90))


if __name__ == "__main__": unittest.main()
