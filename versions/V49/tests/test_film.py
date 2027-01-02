"""The realistic film section: a plan's faults, its price, the spending guard, the look, the sound and the cut. No model, no network."""
import contextlib, copy, errno, functools, importlib.util, inspect, io, json, os, shutil, subprocess, sys, tempfile, types, unittest
from unittest import mock
import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from film import __main__ as cli, cut, hand, here, kaggle, look, make, moves, plan, sound, stage, human

COST = [0.08, 0.51, 0.07]
MARKS = ["966f7147f805abe8f9b12c64", "fb90782da7f2d2145deacc11", "70c33cb748738776edce0365", "dff73d697d0948c4dbb9adb6"]
FILM = plan.load(os.path.join(HERE, "film", "films", "the_winner.json"))


def small():
    return dict(title="T 1", style="photo.", motion="real speed.", budget=2, people={"ann": {"is": "a tall woman", "sheet": "Portrait of {ann}.", "seed": 3}},
                shots=[dict(id="run", why="she comes", begins="{ann} is far away", ends="{ann} is here", first=dict(draw="{ann} runs", see=["ann"], seeds=[1, 2], use=2), move="{ann} runs at us", frames=17, takes=[5, 6])],
                cut=[{"shot": "run", "take": 5, "from": 2, "to": 10, "sound": [{"what": "punch", "frame": 6, "db": -3}]}, {"shot": "run", "take": 6, "from": 0, "to": 8, "fps": 8}], tail=.5)


def drawn():
    x = small(); x.update(kind="anime", photo="film still.", places={"yard": {"is": "a yard with one door", "sheet": "{yard}, empty."}}); t = x["shots"][0]; t["first"]["see"].append("yard"); t["last"] = dict(draw="{ann} hits the door", see=["ann", "yard"], seeds=[7])
    x["cut"] = [{"shot": "run", "take": 5, "from": 2, "to": 16, "blow": [.5, .4], "lines": {"at": [.5, .5], "from": 3, "to": 5}, "sound": [{"what": "punch", "frame": 16}]}, {"shot": "run", "take": 6, "from": 0, "to": 16, "step": 3}]; return x


def staged():
    """A blow whose bodies are placed: ann hits bob on the jaw."""
    x = drawn(); x["people"]["ann"]["body"] = {"tall": 1.8, "hair": "#aa3311"}; x["people"]["bob"] = {"is": "a small man", "sheet": "Portrait of {bob}.", "body": {"tall": 1.7}}; x["places"]["yard"].update(ground=.93, horizon=.49, metre=.42); t = x["shots"][0]
    stand = lambda looks, x, **k: dict({"looks": looks, "hip": [x, .9], "hands": [[x + (.25 if looks == "right" else -.25), .95], [x + (.4 if looks == "right" else .32), 1.1 if looks == "right" else .9]], "feet": [[x - .1, 0], [x + .15, 0]]}, **k)
    for e in ("first", "last"): t[e]["see"] = ["ann", "bob", "yard"]; t[e]["bodies"] = {"ann": stand("right", 1.5), "bob": stand("left", 2.2)}
    t["last"]["bodies"]["ann"].update(lean=12, hands=["bob.jaw", [2, 1.15]], front=1); x["cut"][0]["blow"] = "bob.jaw"; return x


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
        for p in job["refs"] if "refs" in job else [job[k] for k in make.FILES if k in job]: assert p in s.far, p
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
        named = []; m.Cls.from_name = lambda app, name: (named.append(name), engine)[1]
        with self.assertRaisesRegex(ValueError, "models in the Modal account are not there"): c.do("takes", {"out": "film/5.mp4", "model": "bodies"})          # `fetch` was forgotten, or broke off
        c.do("finish", {"out": "film/8.mp4", "guide": {}}); c.do("start", {"out": "film/9.png", "hands": "figure"}); self.assertEqual(named, ["FinishHands", "Hands"]); named.clear()                      # an older app would leave the hands out, and be paid
        self.assertEqual(named, []); t.names += ["depth/model.safetensors"]; c.do("takes", {"out": "film/5.mp4", "model": "bodies"}); self.assertEqual((named, sent[-1][0]), (["Lead"], {}))          # no model of Take: an older app would make an unled take
        m.Cls.from_name = lambda app, name: lambda **k: types.SimpleNamespace(go=types.SimpleNamespace(spawn=lambda jobs: (_ for _ in ()).throw(KeyError("no Lead")))); c.on.clear()
        with self.assertRaisesRegex(ValueError, "older than this tool"): c.do("takes", {"out": "film/6.mp4", "model": "bodies"})
        self.assertFalse(c.has("film/6.mp4")); t.names = []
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
        if a[:2] == ("kernels", "push") and os.path.getsize(at + "/run.py") > 1e6: raise ValueError("Kaggle: 400 Client Error: Bad Request for url: SaveKernel")          # seen on 29 December 2026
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
        f = drawn(); r, o = self.go(f, "start"); self.assertEqual(r, 3); self.assertIn("sent: 8 to make", o); m = self.k.meta
        self.assertEqual((m["is_private"], m["enable_gpu"], m["enable_internet"], m["machine_shape"], m["dataset_sources"]), (True, True, True, "NvidiaTeslaT4", [m["id"].replace("-start-", "-in-")])); self.assertEqual(m["id"].split("/")[1], m["title"].replace(" ", "-"))
        r, o = self.go(f, "start", 7200); self.assertEqual(r, 3); self.assertIn("for 2.0 hours", o); self.assertEqual(len(self.k.work()), 8); r, o = self.go(f, "start"); self.assertEqual(r, 0, o); self.assertIsNotNone(look.picture(self.d + "/run_2.png"))
        self.assertEqual(self.go(f, "takes")[0], 3); self.assertEqual(sorted(sum((list(x) for x in self.k.data.values()), [])), ["run_2.png", "run_end7.png", kaggle.TOOL, kaggle.TOOL]); self.assertEqual(len(self.k.work()), 2); self.assertEqual(self.go(f, "takes")[0], 0)
        self.assertEqual(self.go(f, "finish")[0], 3); self.k.work(); self.assertEqual(self.go(f, "finish")[0], 0); self.assertTrue(all(cut.finished(f, q, self.d) for q in (0, 1))); n = self.k.said.count(("kernels", "push")); self.assertEqual(n, 3)
        self.assertEqual([self.go(f, q)[0] for q in ("start", "takes", "finish")], [0, 0, 0]); self.assertEqual([go(f, q, self.d) for q in ("start", "takes", "finish")], [0, 0, 0]); self.assertEqual(self.k.said.count(("kernels", "push")), n)          # Modal would not be paid for them either

    def test_what_was_made_before_it_broke_is_kept_and_the_rest_is_not_sent_unasked(self):
        f = drawn(); self.k.breaks = 3; self.go(f, "start"); self.k.work(); r, o = self.go(f, "start"); self.assertEqual(r, 1); self.assertIn("5 are left", o); self.assertIn("out of memory", o); self.assertTrue(os.path.exists(self.d + "/run_1.photo.png"))
        self.k.breaks = None; r, o = self.go(f, "start"); self.assertEqual(r, 3); self.assertIn("sent: 5 to make", o); self.assertEqual(len(self.k.work()), 5); self.assertEqual(self.go(f, "start")[0], 0)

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
        """On 29 December 2026 it was asked sixty times more, which kept it closed, and the reason was not told."""
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.said.clear(); self.k = self.answer("datasets", "status", say=ValueError("Kaggle: 429 Client Error: Too Many Requests"))
        with self.assertRaisesRegex(ValueError, "(?s)429.*Nothing was started.*later"): self.go(f, "takes")
        self.assertEqual(k.said.count(("datasets", "status")), 1); self.assertFalse(os.path.exists(self.d + "/kaggle.json")); self.k = k; self.assertEqual(self.go(f, "takes")[0], 3)

    def test_pictures_that_kaggle_is_still_taking_in_are_not_sent_twice(self):
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.said.clear(); k.took_in = "pending"
        with self.assertRaisesRegex(ValueError, "within ten minutes"): self.go(f, "takes")
        with self.assertRaisesRegex(ValueError, "within ten minutes"): self.go(f, "takes")            # and not: this name is in use
        k.took_in = None; self.assertEqual(self.go(f, "takes")[0], 3); self.assertEqual(k.said.count(("datasets", "create")), 1)

    def test_pictures_that_kaggle_could_not_take_in_get_another_name(self):
        k = self.k; f = small(); self.go(f, "start"); k.work(); self.go(f, "start"); k.data.clear(); k.took_in = "failed"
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

    def test_the_drawings_of_a_shot_that_always_fail_do_not_keep_back_the_others(self):
        f = drawn(); f["shots"][0].pop("last", None); f["cut"] = []; f["shots"] = [dict(copy.deepcopy(f["shots"][0]), id=i) for i in "abc"]
        for s in f["shots"]: s["first"].update(seeds=[1, 2, 3], use=1, draw="{ann} runs " + s["id"])
        do = Pretend.do

        def bad(s, part, job):
            if job["refs"] and job["prompt"].startswith(plan.REDRAW) and job["seed"] and len([j for j in s.did if j["prompt"].startswith(plan.REDRAW)]) == 0 and bad.n < 2: bad.n += 1; raise RuntimeError("out of memory")
            do(s, part, job)
        bad.n = 0; self.k.took = lambda j: 60; self.go(f, "start")
        with mock.patch.object(Pretend, "do", bad): self.k.work()
        r, o = self.go(f, "start"); self.assertEqual(r, 1); self.assertTrue(o.count("a_3.png") and "\n3 are left" in o, o); self.assertTrue(all(os.path.exists(f"{self.d}/{i}_{n}.png") for i in "bc" for n in (1, 2, 3)))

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
        put(self.d + "/kaggle.json", b'{"notebook": "me')
        with self.assertRaisesRegex(ValueError, "film/kaggle.json"): go(small(), "start", self.d)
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

    def test_the_guess_of_a_take_fits_what_was_measured(self):
        for n, led, real in ((25, False, 1924), (25, True, 1673), (33, True, 2798)): j = dict({"guide": {}} if led else {}, frames=n); self.assertLess(abs(kaggle.seconds("takes", j) / real - 1), .1, (n, led))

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
        self.k.state = "COMPLETE"; self.assertEqual(self.go(small(), "start")[0], 3); self.assertEqual(os.listdir(self.d + "/store/film"), ["b" * 24 + ".png"]); self.assertTrue(os.path.exists(f"{self.d}/{make.WAS}")); self.assertFalse(os.path.exists(self.k.root + "/bad.png"))

    def test_the_command(self):
        os.makedirs(self.d); f = small(); f["budget"] = .01
        with open(self.d + "/f.json", "w") as q: json.dump(f, q)
        for w in (["--on"], ["--on", "moon"], ["--on", "kaggle", "--spend", "2"]): self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d] + w)[0], 2)
        put(self.d + "/b.json", json.dumps(dict(small(), business=True)).encode())
        with mock.patch.object(kaggle, "run", return_value=3) as r: z, o = quiet(cli.main, ["start", self.d + "/b.json", self.d, "--on", "kaggle"]); self.assertEqual((z, r.call_count), (1, 0)); self.assertIn("non-commercial", o)          # an ad is not for Kaggle
        r, o = quiet(cli.main, ["start", self.d + "/b.json", self.d]); self.assertEqual(r, 1); self.assertIn("about", o)
        for n in (make.AWAY, make.WAS):                                                                       # what Kaggle made is not for a business either, whoever goes on with it
            put(f"{self.d}/{n}", b"{}")
            for w in (["start"], ["takes"], ["finish"], ["cut"]): r, o = quiet(cli.main, w + [self.d + "/b.json", self.d] + [self.d + "/o.mp4"] * (w == ["cut"])); self.assertEqual(r, 1); self.assertIn("new folder", o)
            os.remove(f"{self.d}/{n}")
        self.assertTrue(any("business" in q for q in plan.faults(dict(small(), business="no")))); self.assertEqual(plan.faults(dict(small(), business=True)), [])
        with mock.patch.object(kaggle, "run", return_value=3) as r: self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d, "--on", "kaggle"])[0], 3); self.assertEqual(r.call_args[0][1:], ("start", self.d))          # the budget is Modal's
        self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d])[0], 1)
        for w in (["look", self.d + "/f.json", self.d], ["cut", self.d + "/f.json", self.d, self.d + "/o.mp4"]): self.assertNotIn("budget", quiet(cli.main, w)[1])                 # these pay nobody
        c = Pretend(); c.free = True
        with mock.patch.object(here, "Here", return_value=c): self.assertEqual(quiet(cli.main, ["start", self.d + "/f.json", self.d, "--on", "here"])[0], 0); self.assertEqual(len(c.did), 3)

    def test_a_machine_without_a_card_says_so(self):
        card = lambda *gb: types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: bool(gb), device_count=lambda: len(gb), get_device_properties=lambda k: types.SimpleNamespace(total_memory=gb[k] * 1e9)))
        for gb, word in ((), "no NVIDIA card"), ((8,), "8 GB"), ((8, 24), "CUDA_VISIBLE_DEVICES=1"):
            if "CUDA" in word:
                with mock.patch.dict(sys.modules, {"torch": card(*gb)}), mock.patch.dict(os.environ, {"CUDA_VISIBLE_DEVICES": "2,3"}), self.assertRaisesRegex(ValueError, "DEVICES=3"): here.beside()
            with mock.patch.dict(sys.modules, {"torch": card(*gb)}), self.assertRaisesRegex(ValueError, word): here.beside()
        with mock.patch.dict(sys.modules, {"torch": None}), self.assertRaisesRegex(ValueError, "torch"): here.beside()
        for gb, n in ((16, 16), "cuda:1"), ((24,), None), ((16, 4), None), ((16, 4, 16), "cuda:2"):
            with mock.patch.dict(sys.modules, {"torch": card(*gb)}): self.assertEqual(here.beside(), n)

    def test_with_two_cards_the_reader_has_one_for_itself(self):
        for n, new in ((2, False), (1, False), (2, True)):
            p = mock.MagicMock(); p.return_value.images[0].convert.return_value.getextrema.return_value = (0, 200); torch = mock.MagicMock(); torch.cuda.is_bf16_supported.return_value = new; made = []

            class Pipe:
                @classmethod
                def from_pretrained(c, *a, **k): made.append(c); return p
            with mock.patch.dict(sys.modules, {"torch": torch, "diffusers": types.SimpleNamespace(Flux2KleinPipeline=Pipe)}): paint = here.painter("shelf", second="cuda:2" if n > 1 else None); new or paint("words")
            two = n > 1 and not new; self.assertEqual(p.enable_model_cpu_offload.called, not two); self.assertEqual("_execution_device" in vars(made[0]), two); self.assertEqual([c.args for c in p.text_encoder.to.call_args_list], [("cuda:2",)] if two else [])
            if not new: self.assertEqual(p.encode_prompt.call_args.kwargs["device"], "cuda:2" if two else "cuda")

    def test_every_engine_is_called_as_it_wants_to_be(self):
        """A merge had left the painter with a word that no longer existed: no picture could have been painted, and no test said so."""
        for part, kind, name in (("start", "start", "painter"), ("takes", "anime", "mover"), ("takes", "bodies", "follower")):
            for second in (None, "cuda:2"):
                with mock.patch.object(here, "beside", return_value=second), mock.patch.dict(sys.modules, {"torch": mock.MagicMock()}), mock.patch.object(here, name, mock.create_autospec(getattr(here, name))) as f: here.Here(self.d + "/store", self.d + "/shelf").engine(part, kind)
                b = inspect.signature(getattr(here, name)).bind(*f.call_args.args, **f.call_args.kwargs); self.assertEqual(b.arguments.get("second"), second)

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
        for v in (None, 7, {}, [], [.5], [.5, 2], ["x", 0], [{"frame": 7, "at": [.5, .5]}]): bad("a blow is [x, y]", lambda x: c(x).update(blow=v))
        bad("the last picture", lambda x: c(x).update(to=12)); bad('needs a shot with a "last" picture', lambda x: x["shots"][0].pop("last")); bad("One action for a shot", lambda x: x["shots"][0].update(move="she runs " * 16))
        for e in ("begins", "ends"): bad(f'"{e}": say who', lambda x: x["shots"][0].pop(e)); bad('nobody is called "mn"', lambda x: x["shots"][0].update({e: "{mn} falls"}))
        bad("a person and a place", lambda x: x["places"].update(ann={"is": "a", "sheet": "b"})); bad("nor a place", lambda x: x["shots"][0]["last"].update(see=["street"])); bad("last.seeds", lambda x: x["shots"][0]["last"].update(seeds=[])); bad("no last picture", lambda x: x["shots"][0].update(last=None)); bad("places", lambda x: x.update(places=[])); bad('"use" is not one', lambda x: x["shots"][0]["last"].update(use=3)); bad('"checked"', lambda x: x["shots"][0].update(checked=""))
        for v in ({"from": 5, "to": 4}, {"from": 17, "to": 20}, {"from": 5, "to": 5}): bad("no drawing for the lines", lambda x: c(x).update(lines=dict(v, at=[.5, .5])))
        for k, v in (("step", 2), ("blow", [0, 0]), ("lines", {"at": [0, 0]})):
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
        def two(gap):
            x = drawn(); x["cut"] = [dict(x["cut"][0], sound=[]), dict(x["cut"][0], take=6, sound=[], fps=24, step=1, **{"from": 16 - gap})]; return any("epilepsy" in q for q in plan.faults(x))
        self.assertTrue(two(3)); x = drawn(); x["shots"][0]["frames"] = 41
        for before in range(12):                                       # a second is a second, wherever the two stand
            f = lambda n: [{"shot": "run", "take": 5, "from": 0, "to": 12 + before, "fps": 24, "step": 1}] + [{"shot": "run", "take": 6, "from": 40 - n, "to": 40, "fps": 24, "step": 1, "blow": [0, 0]}] * 2
            x["cut"] = f(17); self.assertEqual(plan.faults(x), []); x["cut"] = f(16); self.assertTrue(any("epilepsy" in q for q in plan.faults(x)), before)
        im = cv2.merge([np.tile(np.linspace(0, 120, 160).astype(np.uint8), (90, 1))] * 3); L = [60] + [hand.blow(im, k, [.5, .5], 3).mean() for k in range(plan.BLOW)] + [60]; D = [np.sign(b - a) for a, b in zip(L, L[1:]) if abs(b - a) > 25]; self.assertLessEqual(sum(a != b for a, b in zip(D, D[1:])) + 1, 4)      # there and back: two flashes at most

    def test_a_drawing_is_held_and_never_slid_into_the_next(self):
        for step in (1, 2, 3):
            for fps in (8, 12, 16, 24, 32):
                c = {"from": 3, "to": 15, "fps": fps, "step": step}; P = plan.held(c); self.assertEqual(len(P), plan.length(c)); self.assertEqual((P[0], P), (3, sorted(P))); self.assertLessEqual(max(P), 15); self.assertTrue(all(len(set(P[i:i + step])) == 1 for i in range(0, len(P), step)))

    def test_which_drawing_stands_where(self):
        self.assertEqual(plan.held({"from": 0, "to": 8}), [0, 0, 1, 1, 2, 2, 4, 4, 5, 5, 6, 6, 8]); self.assertEqual(plan.held({"from": 3, "to": 7, "fps": 24, "step": 3}), [3, 3, 3, 6, 6]); self.assertEqual(plan.held({"from": 0, "to": 4, "fps": 8, "step": 1}), [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4])

    def test_a_blow_lands_where_it_should_and_the_lines_change(self):
        im = np.full((180, 320, 3), 60, np.uint8); im[:, 160:] = 200
        for k in range(plan.BLOW): b = hand.blow(im, k, [.5, .5], 3).astype(int); self.assertGreater(abs(b[80:100, 170:185].mean() - b[80:100, 135:150].mean()), 100, k)          # what is hit is seen on every frame of it
        self.assertGreater(np.abs(hand.blow(im, 0, [.2, .3], 3).astype(int) - hand.blow(im, 0, [.8, .6], 3)).mean(), 2); self.assertGreater(np.abs(hand.spikes(im, [.5, .5], 1).astype(int) - hand.spikes(im, [.5, .5], 2)).mean(), 1)

    def test_a_blow_and_its_sound_come_with_the_drawing_they_belong_to(self):
        x = drawn(); at = plan.blows(x); n = round(at[0][0] * plan.OUT); P = plan.held(x["cut"][0]); self.assertEqual(P[n:], [16] * plan.BLOW); self.assertEqual(sound.cues(x)[0][0], at[0][0]); self.assertEqual(plan.length(x["cut"][0]), plan.length(dict(x["cut"][0], blow=None)) + plan.BLOW)
        x = drawn(); x["cut"].reverse(); self.assertAlmostEqual(plan.blows(x)[0][0], at[0][0] + plan.length(x["cut"][0]) / plan.OUT)

    def test_every_picture_is_staged_as_a_photo_and_then_drawn(self):
        J = {j["out"]: j for j in plan.start_jobs(drawn())}; self.assertEqual(list(J), ["ann.png", "yard.png", "run_1.photo.png", "run_2.photo.png", "run_1.png", "run_2.png", "run_end7.photo.png", "run_end7.png"]); p, q, e, g = (J[n] for n in ("run_1.photo.png", "run_1.png", "run_end7.photo.png", "run_end7.png"))
        self.assertEqual([x["refs"] for x in (p, q, e, g)], [["ann.png", "yard.png"], ["run_1.photo.png"], ["run_2.photo.png", "ann.png"], ["run_end7.photo.png"]]); self.assertTrue(all(J[n]["prompt"].endswith("film still.") for n in ("ann.png", "yard.png", "run_1.photo.png", "run_end7.photo.png")))      # the last picture is painted from the chosen first one
        self.assertNotIn("film still", q["prompt"]); self.assertIn("photo. In the picture: a tall woman", q["prompt"]); self.assertIn("on the walls, the ground and the things", q["prompt"])
        for x in (p, e): self.assertIn("a yard with one door", x["prompt"]); self.assertIn("natural size", x["prompt"]); self.assertIn("Nobody else", x["prompt"])
        self.assertIn("a moment later", e["prompt"]); self.assertNotIn("a moment later", p["prompt"])
        T = plan.take_jobs(drawn()); self.assertEqual({(j["first"], j["last"], j["model"]) for j in T}, {("run_2.png", "run_end7.png", "anime")}); self.assertTrue(T[0]["prompt"].startswith("Japanese anime style, a tall woman runs")); self.assertIn("Nobody else", T[0]["prompt"])

    def test_the_storyboard_and_the_story(self):
        f = drawn(); f["shots"].append(dict(f["shots"][0], id="fall", begins="{ann} at the door", ends="gone")); S = look.story(f); self.assertIn("a tall woman is here", S[0]); self.assertIn("begins: a tall woman at the door", S[1])
        with tempfile.TemporaryDirectory() as d:
            put(d + "/run_2.png", some(".png", 0, 50)); put(d + "/run_end7.png", some(".png", 0, 200)); look.board(f, d, d + "/board.jpg", 160); b = look.picture(d + "/board.jpg"); self.assertEqual(b.shape, (180, 320, 3)); self.assertLess(b[70:85, 20:60].mean(), 60); self.assertGreater(b[70:85, 180:220].mean(), 190)
            with open(d + "/f.json", "w") as q: json.dump(f, q)
            r, o = quiet(cli.main, ["takes", d + "/f.json", d]); self.assertEqual(r, 1); self.assertIn("board.jpg", o); self.assertIn("run, fall", o)
            for x in f["shots"]: x["checked"] = "the fist touches the door"
            with open(d + "/f.json", "w") as q: json.dump(f, q)
            self.assertNotIn("board.jpg", quiet(cli.main, ["takes", d + "/f.json", d])[1])

    def test_a_real_film_asks_for_what_it_asked_before(self):
        x = small(); x["kind"] = "real"; self.assertEqual([plan.jobs(x, q) for q in ("start", "takes", "finish")], [plan.jobs(small(), q) for q in ("start", "takes", "finish")])
        see = {"ann.png": b"1", "run_2.png": b"2", "run.5.mp4": b"3", "run.6.mp4": b"4"}                       # the marks as V49 made them before it knew anime: other ones would make an owner pay again for all he has
        self.assertEqual([make.mark(plan.jobs(x, q)[k], ".", see) for q, k in (("start", 0), ("start", 1), ("takes", 0), ("finish", 0))], MARKS)

    def test_what_an_anime_film_costs(self):
        c = plan.cost(drawn()); self.assertEqual([round(c[q], 2) for q in ("start", "takes", "finish")], COST)

    def test_work_is_paid_for_once(self):
        with tempfile.TemporaryDirectory() as d:
            f = drawn(); self.assertEqual([go(f, q, d) for q in ("start", "takes", "finish", "start", "takes", "finish")], [8, 2, 2, 0, 0, 0]); f["style"] = "charcoal."; self.assertEqual(make.behind(f, d) & {"run_1.photo.png", "run_1.png", "run.5.mp4"}, {"run_1.png", "run.5.mp4"}); self.assertEqual(go(f, "start", d), 3)
            f["cut"][1]["step"] = 2; self.assertEqual((go(f, "takes", d), go(f, "finish", d)), (2, 2)); f["cut"][1]["step"] = 1; self.assertEqual(go(f, "finish", d), 1); f["cut"].append(dict(f["cut"][1], step=3)); self.assertEqual(len({j["out"] for j in plan.finish_jobs(f)}), 3)
            go(f, "takes", d); f["shots"][0]["last"]["seeds"] = [8]; self.assertEqual((go(f, "start", d), go(f, "takes", d)), (2, 2))                    # another ending is another take

    def test_a_small_film_from_plan_to_file(self):
        f = drawn(); half = np.zeros((144, 256, 3), np.uint8); half[:, 128:] = 50
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [half + np.uint8(20 + 5 * k) for k in range(17)])
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); F = look.frames(d + "/o.mp4"); a, b = map(plan.length, f["cut"]); self.assertEqual(len(F), a + b + 12); self.assertEqual(r["not finished"], [1, 2])
            n = round(plan.blows(f)[0][0] * plan.OUT); self.assertEqual(n + plan.BLOW, a); at = lambda i, x: F[i][60:84, x - 12:x + 12].mean(); self.assertLess(at(n, 90), 60); self.assertGreater(at(n, 166), 200); self.assertGreater(at(n + 2, 90), 200); self.assertLess(at(n + 2, 166), 60)     # the last drawing in ink, and changed over
            P = plan.held(f["cut"][0]); on = lambda i: F[i].max() > 200; self.assertEqual([on(i) for i in range(n)], [3 <= P[i] <= 5 for i in range(n)])                       # speed lines on their drawings only, and light on a dark picture
            M = [x[40:100, 60:200].mean() for x in F[a:a + b]]; self.assertEqual(sum(abs(y - x) > 2 for x, y in zip(M, M[1:])), len(set(plan.held(f["cut"][1]))) - 1)


class Stage(unittest.TestCase):
    def test_a_hand_lies_on_what_it_hits_and_bones_keep_their_length(self):
        x = staged(); self.assertEqual(plan.faults(x), []); d = x["shots"][0]["last"]; J, short = stage.joints(d["bodies"], x["people"]); self.assertEqual(short, []); self.assertLess(np.linalg.norm(J["ann"]["hand_near"] - J["bob"]["jaw"]), .05)
        K, _ = stage.joints(x["shots"][0]["first"]["bodies"], x["people"])
        for n in J:
            for q in stage.SIDES:
                for mid, end in (("knee_", "foot_"), ("elbow_", "hand_")): self.assertAlmostEqual(np.linalg.norm(J[n][mid + q] - J[n][end + q]), np.linalg.norm(K[n][mid + q] - K[n][end + q]), delta=.004)
        for looks, way in (("right", 1), ("left", -1)):                                                          # knees go forward, elbows back
            p = {"looks": looks, "hip": [2, .8], "hands": [[2 + way * .3, 1.2]] * 2, "feet": [[2, 0]] * 2}; j = stage.joints({"ann": p}, x["people"])[0]["ann"]; self.assertGreater((j["knee_near"][0] - 2) * way, .05); self.assertLess(j["elbow_near"][1], 1.2)

    def test_a_body_is_made_like_a_human(self):
        """From every side, in every shape: true lengths, joints that bend the right way, five fingers, soles on the ground."""
        for kind in human.SHAPES:
            for angle in range(0, 360, 45):
                b = human.Body(1.8, kind, 1.2, angle).trunk((0, .9, 0), 8, -5); f, l = b.B[:, 2], b.B[:, 0]; rest = {n: b.bone(n) for n in b.at}
                for x, w in human.SIDE.items(): self.assertLess(b.arm(x, b.to("upperarm01." + x) + .42 * f + (0, -.05 * w, 0), "fist"), .01); self.assertLess(b.leg(x, .18 * w * f + .1 * w * l + (0, .08, 0), flat=True), .01)
                D = human.data(); N = [str(n) for n in D["labels"]]
                for i in range(1, len(N)): p = N[D["parents"][i]]; self.assertAlmostEqual(np.linalg.norm(b.to(N[i]) - b.to(p)), np.linalg.norm(rest[N[i]] - rest[p]), 6, (kind, angle, N[i]))                          # no bone grows, and none comes off
                for x in "LR":
                    hip, knee, foot = (b.to(n + x) for n in ("upperleg01.", "lowerleg01.", "foot.")); self.assertGreater((knee - (hip + foot) / 2) @ f, 0); a, e, h = (b.to(n + x) for n in ("upperarm01.", "lowerarm01.", "wrist.")); self.assertLess((e - (a + h) / 2)[1], 0)
                v = b.skin(); self.assertTrue(np.isfinite(v).all()); self.assertGreater(v[:, 1].min(), -.04); self.assertLess(v[:, 1].min(), .02); self.assertLess(np.linalg.norm(v.max(0) - v.min(0)), 2.2)
            v, _ = human.shape(kind); self.assertAlmostEqual(np.ptp(v[:, 1]), 1, 6)

    def test_back_chest_head_and_wrists_bend(self):
        b = lambda **k: human.Body(1.8).trunk((0, .95, 0), **k); ahead = lambda q, n: q.W(n)[:, 2]; a, c = b(), b(curl=50); self.assertGreater(c.to("head")[0], a.to("head")[0] + .1); self.assertLess(c.to("head")[1], a.to("head")[1]); self.assertTrue(np.allclose(a.to("upperleg01.L"), c.to("upperleg01.L")))
        t = b(twist=40, turn=60)
        for n, deg in (("root", 0), ("spine01", 40), ("head", 100)): self.assertTrue(np.allclose(ahead(t, n), (np.cos(np.radians(deg)), 0, np.sin(np.radians(deg))), atol=1e-6), n)                # towards us, like the degrees of "looks"
        self.assertLess(np.linalg.norm(np.diff([ahead(t, n) for n in human.SPINE], axis=0), axis=1).max(), .2)                      # no single joint does it alone
        for x in "LR":
            for deg in (-60, 0, 60):
                b = human.Body(1.8).trunk((0, .95, 0)); end = b.to("upperarm01." + x) + (.45, -.1, 0); self.assertLess(b.arm(x, end, "open", wrist=deg), .01); k, n = b.palm(x); w = b.to("wrist." + x); hand = b.W("wrist." + x) @ k; fore = w - b.to("lowerarm01." + x); self.assertLess(np.linalg.norm(w + hand - end), .02)
                self.assertAlmostEqual(np.degrees(np.arccos(human.unit(hand) @ human.unit(fore))), abs(deg), delta=2); self.assertGreaterEqual((human.unit(b.W("wrist." + x) @ n) @ human.unit(fore)) * -np.sign(deg), 0)

    def test_what_no_human_joint_does_is_a_fault(self):
        def said(f): x = staged(); x["cut"] = []; f(x["shots"][0]["last"]["bodies"]["ann"]); return " ".join(plan.faults(x))
        self.assertEqual(said(lambda a: 0), ""); self.assertEqual(said(lambda a: a.update(chest=15, face="right", curl=10, wrists=[0, 20])), "")
        self.assertIn("the chest looks 90 degrees away from the hips", said(lambda a: a.update(chest="us"))); self.assertIn("the face looks 180 degrees away from the chest", said(lambda a: a.update(face="left"))); self.assertNotIn("the face looks", said(lambda a: a.update(looks=345, chest=20, face=60)))        # over the zero
        self.assertIn("far elbow would bend", said(lambda a: a.update(hands=["bob.jaw", [1.62, 1.38]]))); self.assertIn("near knee would bend", said(lambda a: a.update(hip=[1.5, .3], feet=[[1.5, .2], [1.7, 0]])))
        for k, v in (("curl", 90), ("curl", "a"), ("chest", "up"), ("face", 400), ("face", None), ("wrists", [0, 99]), ("wrists", 5), ("wrists", [0])): self.assertTrue(said(lambda a: a.update({k: v})), (k, v))

    def test_an_arm_behind_the_body_goes_out_to_the_side(self):
        for angle in (0, 180):
            b = human.Body(1.8, angle=angle).trunk((0, .95, 0)); q = b.side; S = b.to("upperarm01." + q); self.assertLess(b.arm(q, S - .42 * b.B[:, 2] - (0, .2, 0), "fist"), .01); self.assertEqual([j for j in b.strain() if j[0] == "shoulder"], []); self.assertGreater((b.to("lowerarm01." + q) - S) @ b.B[:, 0] * human.SIDE[q], -.02)

    def test_a_hand_has_five_fingers_and_closes_into_a_fist(self):
        tips = {}
        for how in human.FINGERS:
            for x, w in human.SIDE.items():
                b = human.Body(1.8, angle=90).trunk((0, .95, 0)); b.arm(x, np.array([.3 * w, 1.2, .35]), how); v = b.skin(); main = np.array([str(human.data()["labels"][i]) for i in human.data()["main"]]); wrist = b.to("wrist." + x)
                T = [v[main == f"finger{k}-3.{x}"] for k in range(1, 6)]; self.assertTrue(all(len(t) > 20 for t in T)); tips[how, x] = np.array([np.linalg.norm(t - wrist, axis=1).max() for t in T])
            self.assertLess(np.abs(tips[how, "L"] - tips[how, "R"]).max(), .002)                                  # one is the other in the mirror
        self.assertTrue((tips["fist", "R"][1:] < .7 * tips["open", "R"][1:]).all()); self.assertTrue((tips["grip", "R"][1:] < tips["loose", "R"][1:]).all()); self.assertLess(tips["fist", "R"].max(), .13); self.assertAlmostEqual(tips["open", "R"].max(), .108 * 1.8, delta=.02)       # a hand is a ninth of the height

    def test_an_arm_that_was_twisted_is_laid_the_way_an_arm_goes(self):
        """The fist that the man of the first anime film drew back: as it was drawn until 2 January 2027 his upper arm was turned 144 degrees about itself, and his forearm 173."""
        g = {"man": {"looks": "right", "hip": [1.75, .9], "fingers": ["fist", "fist"], "lean": 8, "chest": 40, "face": "right", "hands": [[1.28, 1.5], [2.3, 1.3]], "elbows": [-1, 1], "feet": [[1.4, 0], [2.1, 0]]}}; who = {"man": {"body": {"tall": 1.88, "wide": 1.5, "shape": "strong"}}}
        for e in ([-1, 1], [1, 1]): g["man"]["elbows"] = e; B, J, short = stage.posed(g, who); self.assertEqual((B["man"].strain(), short), ([], [])); self.assertLess(np.abs(J["man"]["hand_near"][:2] - (1.28, 1.5)).max(), .03)                     # the hand is where the plan puts it
        b = human.Body(1.8).trunk((0, .95, 0)); q = human.unit
        for x in "LR":
            out = np.array([0, 0, 1 if x == "L" else -1.]) @ np.eye(3); d = b.C[:, 0] * human.SIDE[x]; down, fwd = np.array([0, -1., 0]), b.C[:, 2]
            for F, want in ((fwd, 0), (d, 90), (-d, -90)): self.assertAlmostEqual(b.rolled(x, down, F), want, delta=.01)
            self.assertIsNone(b.rolled(x, down, down)); self.assertIsNone(b.rolled(x, -down, fwd)); self.assertAlmostEqual(b.twisted(x, down, fwd, -d), 0, delta=.01); self.assertAlmostEqual(abs(b.twisted(x, down, fwd, down)), 90, delta=.01); self.assertGreater(b.twisted(x, down, fwd, down) * b.twisted(x, down, fwd, -down), -1e9); self.assertLess(b.twisted(x, down, fwd, down) * b.twisted(x, down, fwd, -down), 0)

    def test_the_heel_comes_up_where_an_ankle_ends(self):
        g = lambda hip: stage.posed({"a": {"looks": "left", "hip": hip, "lean": 34, "curl": 34, "hands": [[2.42, .72], [2.48, .8]], "feet": [[2.7, 0], [3.45, 0]]}}, {"a": {}})[0]["a"]
        b = g([3.07, .62]); up = {x: b.to("foot." + x)[1] - b.to("toe3-1." + x)[1] for x in "LR"}; high, flat = max(up, key=up.get), min(up, key=up.get); self.assertGreater(up[high], up[flat] + .05); self.assertEqual(b.strain(), []); self.assertAlmostEqual(b.to("toe3-1." + high)[1], b.to("toe3-1." + flat)[1], delta=.01); self.assertGreater(b.skin()[:, 1].min(), -.03)
        b = g([3.07, .85]); self.assertLess(abs(b.to("foot.L")[1] - b.to("foot.R")[1]), .06)

    def test_back_head_and_shoulders_go_to_the_side(self):
        base = {"looks": "us", "hip": [2, .93], "hands": [[1.7, 1.1], [2.3, 1.1]], "feet": [[1.88, 0], [2.12, 0]]}; b = lambda **k: stage.posed({"a": dict(base, **k)}, {"a": {}})[1]["a"]; o = b()
        self.assertLess(b(tilt=20)["neck"][0], o["neck"][0] - .1); self.assertGreater(b(tilt=-20)["neck"][0], o["neck"][0] + .1); self.assertAlmostEqual(b(ear=30)["neck"][0], o["neck"][0], delta=.01); self.assertLess(b(ear=30)["head"][0], o["head"][0] - .03)
        B = lambda **k: stage.posed({"a": dict(base, **k)}, {"a": {}})[0]["a"]; h = lambda q: [q.to("upperarm01." + x)[1] for x in "RL"]; a, c = h(B()), h(B(shoulders=[20, 0])); self.assertGreater(c[0], a[0] + .03); self.assertAlmostEqual(c[1], a[1], delta=.001); self.assertEqual(B(tilt=20, ear=20, shoulders=[20, -5]).strain(), [])
        for k, v in (("tilt", 36), ("tilt", "a"), ("ear", -46), ("shoulders", [40, 0]), ("shoulders", 5), ("shoulders", [1])): x = staged(); x["cut"] = []; x["shots"][0]["first"]["bodies"]["ann"][k] = v; self.assertTrue(any(k in q for q in plan.faults(x)), (k, v))

    def test_who_cannot_stay_as_he_is_drawn_is_named(self):
        g = lambda **k: (lambda P: stage.balance(stage.posed(P, {"a": {}})[0], P))({"a": dict({"looks": "right", "hip": [2, .9], "hands": [[2.2, 1], [2.3, 1.1]], "feet": [[1.9, 0], [2.15, 0]]}, **k)})
        self.assertEqual(g(), []); F, = g(hip=[2.45, .8]); self.assertIn("fall to the right", F); F, = g(hip=[1.5, .8]); self.assertIn("fall to the left", F); self.assertEqual(g(hip=[2.45, 1.5], feet=[[2.4, .6], [2.6, .6]]), [])                     # in the air he falls anyway
        self.assertEqual(g(hip=[2, .13], lean=-88, hands=[[2, .2], [3, .15]], feet=[[1.25, 0], [1.35, 0]]), []); self.assertEqual(look.doubts(plan.load(os.path.join(HERE, "film", "films", "the_winner_anime.json"))), [])

    def test_near_is_the_side_towards_us_from_every_side(self):
        for angle in range(0, 360, 15):
            b = human.Body(1.8, angle=angle).trunk((0, .95, 0)); q = b.side; o = "LR"["RL".index(q)]; a, c = b.to("upperarm01." + q), b.to("upperarm01." + o); self.assertTrue(a[0] < c[0] if angle in (90, 270) else a[2] > c[2], angle)
        x = staged(); S = {}
        for looks in ("right", 45, "us", 135, "left", 225, "away", 300):
            x["shots"][0]["first"]["bodies"]["ann"].update(looks=looks, hands=[[1.2, .9], [1.8, .9]], fingers=["open", "fist"]); self.assertEqual([q for q in plan.faults(x) if "looks" in q or "fingers" in q or "short" in q], [], looks); d = x["shots"][0]["first"]; S[looks] = stage.draw(None, d["bodies"], x["people"], x["places"]["yard"], None, (640, 360))
        P = list(S.values()); self.assertTrue(all(np.abs(a.astype(int) - b).mean() > .2 for i, a in enumerate(P) for b in P[:i]))

    def test_the_body_goes_along_to_kaggle_and_modal(self):
        import zipfile
        self.assertLessEqual({"film/human.py", "film/human.npz", "film/moves.py", "film/stage.py", "film/hands.py", "film/close.py"}, set(zipfile.ZipFile(io.BytesIO(kaggle.tool())).namelist())); c = data(os.path.join(HERE, "film", "cloud.py")).decode(); self.assertTrue(all(f'"{n}"' in c for n in ("stage.py", "hands.py", "human.py", "human.npz", "moves.py", "close.py")))

    def test_what_cannot_be_is_a_fault(self):
        def bad(word, f):
            x = staged(); x["cut"] = x["cut"][:"blow" in word]; f(x); F = plan.faults(x); self.assertTrue(any(word in q for q in F), (word, F))
        t = lambda x: x["shots"][0]; a = lambda x: t(x)["last"]["bodies"]["ann"]; b = lambda x: t(x)["last"]["bodies"]["bob"]
        bad("short of bob.jaw", lambda x: b(x).update(hip=[2.7, .9])); bad("short of [1.4, 0]", lambda x: a(x).update(hip=[1.5, 1.4])); bad("in the ground", lambda x: a(x).update(hip=[1.5, .2], feet=[[1.5, -.6], [1.5, 0]])); bad("outside the picture", lambda x: t(x)["last"].update(view={"at": [.6, .5], "wide": 1})); bad("a view is", lambda x: t(x)["last"].update(view={"at": [1, 1]})); bad("needs \"bodies\"", lambda x: t(x)["first"].pop("bodies") and t(x)["first"].update(view={"at": [1, 1], "wide": 2}))
        bad("no part of a body", lambda x: a(x).update(hands=["bob.nose", [1, 1]])); bad("no part of a body", lambda x: a(x).update(hands=["tom.jaw", [1, 1]])); bad("are two", lambda x: a(x).update(feet=[[1, 0]])); bad("looks", lambda x: a(x).update(looks="up")); bad("looks", lambda x: a(x).update(looks=400)); bad("looks", lambda x: a(x).update(looks=[1])); bad("fingers are", lambda x: a(x).update(fingers=["fist", "six"])); bad("fingers are", lambda x: a(x).update(fingers="fist")); bad("hip is", lambda x: a(x).pop("hip")); bad("lean from", lambda x: a(x).update(lean=999)); bad("elbows are", lambda x: a(x).update(elbows=[0, 1])); bad('"hat" is not known', lambda x: a(x).update(hat=1)); bad("cannot be touched", lambda x: b(x).update(back=2))
        bad("of those whom", lambda x: t(x)["last"]["bodies"].pop("bob")); bad("bodies is", lambda x: t(x)["last"].update(bodies=[])); bad("bodies is", lambda x: t(x)["last"].update(bodies={"ann": 1, "bob": 2})); bad("one place", lambda x: [x["places"]["yard"].pop(k) for k in ("ground", "horizon", "metre")]); bad("belong together", lambda x: x["places"]["yard"].pop("metre")); bad("lies above", lambda x: x["places"]["yard"].update(horizon=.95))
        for k, v in (("tall", 9), ("top", "red"), ("skin", None), ("hat", 1), ("shape", "giant"), ("shape", []), ("cloth", 1)): bad("ann, body", lambda x: x["people"]["ann"]["body"].update({k: v}))
        bad('"body" is not an object', lambda x: x["people"]["ann"].update(body=3)); bad('a blow is "person.part"', lambda x: x["cut"][0].update(blow=[.5, .5])); bad('a blow is "person.part"', lambda x: x["cut"][0].update(blow="bob.chest")); bad('a blow is "person.part"', lambda x: a(x).update(hands=[[1.9, 1.2], [1.7, 1.2]]))
        for v in (None, 7, [], {}, "x", {"ann": None, "bob": None}, {"ann": {"hands": 3, "feet": None}, "bob": {"hands": [None, {}], "feet": [["a", "b"], [1, 2, 3]]}}): x = staged(); t(x)["last"]["bodies"] = v; self.assertTrue(plan.faults(x), v)

    def test_between_two_shots_nobody_jumps_or_changes_sides(self):
        x = staged(); x["shots"].append(dict(copy.deepcopy(x["shots"][0]), id="next")); self.assertEqual(plan.faults(x), []); B = x["shots"][1]["first"]["bodies"]; y = copy.deepcopy(x)
        B["bob"]["hip"] = [3.2, .9]; B["bob"].update(hands=[[3, .9], [3, 1]], feet=[[3.1, 0], [3.3, 0]]); self.assertTrue(any("next: bob is 1.0 metres from where shot run left him" in q for q in plan.faults(x)), plan.faults(x))
        B = y["shots"][1]["first"]["bodies"]; go = lambda p, d: dict(p, hip=[p["hip"][0] + d, .9], **{k: [[v[0] + d, v[1]] for v in p[k]] for k in ("hands", "feet")}); B["ann"], B["bob"] = go(B["ann"], .4), go(B["bob"], -.4); B["bob"]["hands"] = [[1.45, .95], [1.35, 1.2]]; self.assertTrue(any("changed sides" in q for q in plan.faults(y)), plan.faults(y))

    def test_a_blow_flashes_where_the_fist_is_drawn(self):
        for view in (None, {"at": [1.9, 1.2], "wide": 2}):
            x = staged(); d = x["shots"][0]["last"]; people = {n: dict(p, body=dict(p["body"], skin="#ff00ff")) for n, p in x["people"].items()}
            if view: d["view"] = view
            (_, (u, v)), = plan.blows(x); im = stage.draw(np.zeros((720, 1280, 3), np.uint8), d["bodies"], people, x["places"]["yard"], view); y, z = int(v * 720), int(u * 1280); q = im[y - 25:y + 25, z - 25:z + 25].astype(int); self.assertGreater(((q[..., 0] > 90) & (q[..., 1] < 60)).mean(), .3)

    def test_people_are_as_tall_as_the_place_says_and_smaller_further_back(self):
        x = staged(); place = x["places"]["yard"]; p = lambda **k: {"ann": dict({"looks": "us", "hip": [2.1, .96], "hands": [[1.9, .9], [2.3, .9]], "feet": [[2, 0], [2.2, 0]]}, **k)}

        def tall(b, view=None): im = stage.draw(np.full((720, 1280, 3), 255, np.uint8), b, {"ann": {"body": {"tall": 1.8, "top": "#0000ff", "skin": "#0000ff", "legs": "#0000ff", "shoes": "#0000ff"}}}, place, view).astype(int); y = np.where((im[..., 0] - im[..., 2] > 60).any(1))[0]; return y[-1] - y[0]
        a = tall(p()); self.assertAlmostEqual(a, 1.8 * .42 * 720, delta=45); self.assertLess(tall(p(back=3)), .75 * a); self.assertAlmostEqual(stage.camera(place, None, (1, 1)).size(0), 1)

    def test_a_picture_with_bodies_is_painted_over_the_figures(self):
        x = staged(); J = {j["out"]: j for j in plan.start_jobs(x)}; self.assertEqual(list(J), ["ann.png", "bob.png", "yard.png", "ann.drawn.png", "bob.drawn.png", "yard.drawn.png", "run_1.png", "run_2.png", "run_end7.png"]); e = J["run_end7.png"]
        self.assertEqual(e["refs"], ["yard.drawn.png", "ann.drawn.png", "bob.drawn.png"]); self.assertEqual(e["stage"]["bodies"], x["shots"][0]["last"]["bodies"]); self.assertEqual(json.loads(json.dumps(e["stage"])), e["stage"])
        self.assertIn("The mannequin at the left, with the grey top, the red hair becomes the person of image 2, a tall woman.".replace(", the red", " and the red"), e["prompt"]); self.assertIn("The mannequin at the right, with the grey top and the bald head becomes the person of image 3, a small man.", e["prompt"]); self.assertIn("Exactly 2 people", e["prompt"]); self.assertIn("empty plain", J["ann.drawn.png"]["prompt"]); self.assertIn("Nobody is there", J["yard.drawn.png"]["prompt"])
        with tempfile.TemporaryDirectory() as d:
            for n in e["refs"]: put(f"{d}/{n}", some(".png", 0, 9))
            m = make.mark(e, d); y = staged(); y["shots"][0]["last"]["bodies"]["ann"]["lean"] = 13; self.assertNotEqual(m, make.mark({j["out"]: j for j in plan.start_jobs(y)}["run_end7.png"], d))             # another pose is another picture

    def test_a_realistic_film_has_placed_bodies_too(self):
        x = staged(); x["kind"] = "real"; x.pop("photo"); x["cut"] = []; self.assertEqual(plan.faults(x), []); J = {j["out"]: j for j in plan.start_jobs(x)}; self.assertEqual(list(J), ["ann.png", "bob.png", "yard.png", "ann.drawn.png", "bob.drawn.png", "run_1.png", "run_2.png", "run_end7.png"])
        self.assertEqual(J["run_end7.png"]["refs"], ["yard.png", "ann.drawn.png", "bob.drawn.png"]); self.assertIn("same photograph", J["ann.drawn.png"]["prompt"]); self.assertFalse(any("anime" in j["prompt"] for j in J.values())); t = plan.take_jobs(x)[0]; self.assertEqual((t["model"], t["plate"]), ("bodies", "yard.png")); self.assertNotIn("anime", t["prompt"])
        x["shots"] = []; self.assertEqual([j["out"] for j in plan.start_jobs(x)], ["ann.png", "bob.png", "yard.png", "ann.drawn.png", "bob.drawn.png"])                # --cast

    def test_a_drawn_ending_without_bodies_after_a_beginning_with_them(self):
        for first, last in ((1, 1), (1, 0), (0, 1), (0, 0)):
            x = staged(); s = x["shots"][0]; x["cut"] = []; first or s["first"].pop("bodies"); last or s["last"].pop("bodies"); self.assertEqual(plan.faults(x), []); made = set()
            for j in plan.start_jobs(x): self.assertLessEqual(set(j["refs"]), made, (first, last)); made.add(j["out"])

    def test_a_take_is_told_of_who_comes_in_at_its_end(self):
        x = drawn(); x["cut"] = []; x["people"]["bob"] = {"is": "a small man in a red coat", "sheet": "Portrait of {bob}."}; before = plan.take_jobs(x)[0]["prompt"]; x["shots"][0]["last"]["see"] = ["ann", "bob", "yard"]
        self.assertEqual(plan.faults(x), []); p = plan.take_jobs(x)[0]["prompt"]; self.assertIn("a tall woman; a small man in a red coat", p); x["shots"][0]["last"]["see"] = ["yard", "ann"]; self.assertEqual(plan.take_jobs(x)[0]["prompt"], before)

    def test_the_place_can_be_measured_before_there_are_shots(self):
        x = staged(); x.update(shots=[], cut=[]); y = dict(x); del y["shots"]; z = drawn(); z.update(shots=[], cut=[])
        for f, want in ((x, 0), (y, 0), (dict(x, shots=None), 0), (z, 1)):
            with tempfile.TemporaryDirectory() as t: put(t + "/f.json", json.dumps(f).encode()); r, o = quiet(cli.main, ["stage", t + "/f.json", t]); self.assertEqual(r, want, o); self.assertIn("measures" if want else "stage.jpg", o); self.assertEqual(look.picture(t + "/stage.jpg") is None, bool(want))

    def test_a_hidden_hand_is_a_fault(self):
        """The painter gives a third one to whom he sees with one."""
        def said(f): x = staged(); x["cut"] = []; f(x["shots"][0]["last"]["bodies"]); return [q for q in plan.faults(x) if "hidden" in q]
        self.assertEqual(said(lambda b: 0), []); self.assertIn("the far hand of ann is hidden behind a body", said(lambda b: b["ann"].update(hands=["bob.jaw", [1.6, 1.2]]))[0]); self.assertEqual(said(lambda b: b["ann"].update(hands=[[1.6, 1.2], [2, 1.1]])), [])      # the near one is drawn in front
        big = {"man": {"body": {"tall": 1.88, "wide": 1.18}}}; man = lambda far: stage.hidden({"man": {"looks": "right", "hip": [1.85, .88], "lean": 24, "hands": [[2.71, 1.43], far], "feet": [[1.45, 0], [2.3, 0]]}}, big); self.assertEqual(len(man([2.1, 1.1])), 1); self.assertEqual(man([1.5, 1.15]), [])       # the picture the owner circled: the hand peeped out before the belly
        self.assertIn("the near hand of ann is hidden", said(lambda b: (b["ann"].update(hip=[1.7, .9], lean=0, front=0, hands=[[2.2, 1.15], [1.9, 1.35]]), b["bob"].update(front=1)))[0]); self.assertEqual(said(lambda b: (b["ann"].update(front=0, hands=["bob.chest", [1.95, .85]]), b["bob"].update(front=1))), [])      # a hand that lies on somebody is where it should be

    def test_a_hand_that_is_nobodys_is_found(self):
        from film import hands
        x = staged(); d = x["shots"][0]["last"]; P = {n: x["people"][n] for n in d["bodies"]}; J, _ = stage.joints(d["bodies"], P); see = stage.camera(x["places"]["yard"], None, (1, 1)); at = [(*map(float, see(J[n]["hand_" + q])), .8) for n in J for q in stage.SIDES]

        def odd(F):
            with mock.patch.object(hands, "find", lambda im: F): return hands.odd(np.zeros((36, 64, 3), np.uint8), d["bodies"], P, x["places"]["yard"])
        a, b = at[2][:2]; self.assertEqual(odd(at), []); self.assertEqual(odd(at[1:]), []); self.assertEqual(odd([]), [q[:2] for q in at]); self.assertEqual(odd([(at[0][0], at[0][1] + .5, .3)]), [q[:2] for q in at]); self.assertEqual(odd([(*q[:2], .3) for q in at]), []); self.assertEqual(odd([q for q in at if q != at[2]] + [(a + .02, b, .8)]), []); self.assertEqual(odd(at + [(.05, .1, .8)]), [(.05, .1)]); self.assertEqual(odd(at + [(.05, .1, .3)]), [])      # far from everybody; and one the finder doubts
        self.assertEqual(len(odd([(q[0], q[1], .8) for q in at] + [(a + .01, b + .02, .7)])), 1)               # one too many in the right place

    def test_a_hand_that_the_plan_covers_is_not_missed(self):
        """An arm round a back: the picture painted as planned was called wrong, and painted four times."""
        from film import hands
        x = staged(); d = x["shots"][0]["last"]; x["cut"] = []; P = {n: x["people"][n] for n in ("ann", "bob")}; d["bodies"] = {"ann": {"looks": "right", "hip": [1.65, .9], "hands": [[1.5, 1.6], "bob.back"], "feet": [[1.55, 0], [1.8, 0]]}, "bob": {"looks": "us", "hip": [2.05, .9], "front": 1, "hands": [[1.9, .75], [2.6, 1.4]], "feet": [[1.95, 0], [2.15, 0]]}}; self.assertEqual(plan.faults(x), [])
        J, _ = stage.joints(d["bodies"], P); see = stage.camera(x["places"]["yard"], None, (1, 1)); at = {(n, q): (*map(float, see(J[n]["hand_" + q])), .8) for n in J for q in stage.SIDES}; gone = stage.covered(d["bodies"], P, x["places"]["yard"]); self.assertEqual(gone, {("ann", "far")})
        for F, wrong in (([v for k, v in at.items() if k not in gone], 0), (list(at.values()), 0), ([v for k, v in at.items() if k != ("bob", "far")], 1)):
            with mock.patch.object(hands, "find", return_value=F): self.assertEqual(len(hands.odd(None, d["bodies"], P, x["places"]["yard"])), wrong)
        f = plan.load(os.path.join(HERE, "film", "films", "the_winner_anime.json")); s = next(s for s in f["shots"] if s["id"] == "body")["last"]; self.assertEqual(stage.covered(s["bodies"], f["people"], f["places"][plan.stands(f, s)], s.get("view")), set())      # a third of that hand is seen: an empty sleeve there is wrong

    def test_without_the_finder_the_way_out_is_named(self):
        from film import hands
        with tempfile.TemporaryDirectory() as t, mock.patch.object(hands, "net", None), mock.patch.object(hands.urllib.request, "urlopen", side_effect=OSError("no way")), self.assertRaisesRegex(ValueError, '"hands": "counted"'): hands.finder(t)

    def test_the_finder_of_hands_is_fetched_whole_or_not_at_all(self):
        import io
        from film import hands
        with tempfile.TemporaryDirectory() as t, mock.patch.object(hands, "net", None):
            for b, why in ((b"half of it", "damaged"), (OSError("no way"), "did not come")):
                with mock.patch.object(hands.urllib.request, "urlopen", side_effect=[b if isinstance(b, OSError) else io.BytesIO(b)]), self.assertRaisesRegex(ValueError, why): hands.finder(t)
                self.assertEqual(os.listdir(t), [])

    def test_a_wrong_hand_does_not_get_into_a_take(self):
        from film import hands
        x = staged(); x["shots"][0]["checked"] = "fist on jaw"
        with tempfile.TemporaryDirectory() as t:
            for n in ("run_1.png", "run_2.png", "run_end7.png"): put(f"{t}/{n}", some(".png", 0, 90))
            put(t + "/f.json", json.dumps(x).encode()); bad = lambda im, *a, **k: [(.5, .5)]; chosen = plan.picture(x["shots"][0], "first")
            with mock.patch.object(hands, "odd", bad), mock.patch.object(kaggle, "run", lambda *a: 3):
                r, o = quiet(cli.main, ["takes", t + "/f.json", t, "--on", "kaggle"]); self.assertEqual(r, 1); self.assertIn(chosen, o); self.assertIn("run_end7.png", o)
                r, o = quiet(cli.main, ["look", t + "/f.json", t]); self.assertEqual(r, 0); self.assertIn("run_1.png, run_2.png, run_end7.png", o); im = look.picture(t + "/board.jpg"); b, g, q = im[225, 400 - 28:400 + 29].astype(int).T; self.assertTrue(((q > 150) & (b < 110)).any())
                for e in ("first", "last"): x["shots"][0][e]["hands"] = "counted"
                put(t + "/f.json", json.dumps(x).encode()); r, o = quiet(cli.main, ["takes", t + "/f.json", t, "--on", "kaggle"]); self.assertEqual(r, 1); self.assertIn("count the fingers first", o); self.assertIn("run_2.png, run_end7.png", o)
                for e in ("first", "last"): x["shots"][0][e]["fingers"] = "counted"
                put(t + "/f.json", json.dumps(x).encode()); self.assertEqual(quiet(cli.main, ["takes", t + "/f.json", t, "--on", "kaggle"])[0], 3)
            x["shots"][0]["first"]["hands"] = "fine"; self.assertTrue(any("hands" in q for q in plan.faults(x))); x["shots"][0]["first"]["fingers"] = "fine"; self.assertTrue(any("fingers" in q for q in plan.faults(x))); x["shots"][0]["first"].pop("fingers")
            with mock.patch.object(hands, "odd", side_effect=ValueError("no finder")): x["shots"][0]["first"].pop("hands"); put(t + "/f.json", json.dumps(x).encode()); r, o = quiet(cli.main, ["look", t + "/f.json", t]); self.assertEqual(r, 0); self.assertIn("no finder", o)

    def test_colours_have_names(self):
        for c, n in (("#17130f", "black"), ("#d9b866", "blond"), ("#9a9ea6", "light grey"), ("#2030c0", "blue"), ("#c02020", "red"), ("#20a040", "green"), ("#ffffff", "white"), ("#5a3a20", "brown")): self.assertEqual(stage.hue(c), n, c)

    def test_the_cast_can_be_painted_before_the_shots_are_written(self):
        x = staged(); x["shots"] = [{"id": "run"}]; x["cut"] = [{"shot": "run"}]
        with tempfile.TemporaryDirectory() as t:
            put(t + "/f.json", json.dumps(x).encode()); seen = []
            with mock.patch.object(kaggle, "run", lambda film, part, folder: seen.append([j["out"] for j in plan.jobs(film, part)]) or 3): r, o = quiet(cli.main, ["start", t + "/f.json", t, "--on", "kaggle", "--cast"]); self.assertEqual(r, 3, o)
            self.assertEqual(seen, [["ann.png", "bob.png", "yard.png", "ann.drawn.png", "bob.drawn.png", "yard.drawn.png"]]); self.assertEqual(quiet(cli.main, ["start", t + "/f.json", t, "--on", "kaggle"])[0], 1); self.assertEqual(quiet(cli.main, ["takes", t + "/f.json", t, "--cast"])[0], 2)
            x["people"]["ann"].pop("is"); put(t + "/f.json", json.dumps(x).encode()); r, o = quiet(cli.main, ["start", t + "/f.json", t, "--on", "kaggle", "--cast"]); self.assertEqual(r, 1); self.assertIn("ann, is", o)

    def test_the_figures_are_laid_out_for_nothing(self):
        x = staged(); x["shots"].append(dict(copy.deepcopy(drawn()["shots"][0]), id="walk")); x["shots"][1].pop("last")
        with tempfile.TemporaryDirectory() as t:
            d = t + "/new"; put(t + "/f.json", json.dumps(x).encode()); r, o = quiet(cli.main, ["stage", t + "/f.json", d]); self.assertEqual(r, 0, o); self.assertIn("begins:", o); b = look.picture(d + "/stage.jpg"); self.assertEqual(b.shape, (1350, 1600, 3)); self.assertEqual(sorted(os.listdir(d)), ["moves.jpg", "stage.jpg"]); self.assertGreater(b[450:900, :800].std(), 10); self.assertLess(b[950:, 900:].std(), 3)             # first the measures of the place


class Moves(unittest.TestCase):
    """How the bodies get from the first picture of a shot to its last."""
    def test_who_goes_away_grows_smaller_little_by_little(self):
        x = staged(); s = x["shots"][0]; s["last"]["bodies"] = copy.deepcopy(s["first"]["bodies"]); s["last"]["bodies"]["bob"]["back"] = 2; g = plan.lead(x, s)["guide"]; B = [moves.order(g, k, 25)["bob"].get("back", 0) for k in range(25)]
        self.assertEqual((B[0], B[-1]), (0, 2)); self.assertLess(max(np.diff(B)), .25); self.assertGreaterEqual(min(np.diff(B)), 0); D = moves.depths(g, 25, np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160))); self.assertLess(max(np.abs(a.astype(int) - b).mean() for a, b in zip(D, D[1:])), 4)
        self.assertNotIn("back", s["first"]["bodies"]["bob"])

    def test_nobody_goes_further_in_a_shot_than_a_step(self):
        x = staged(); s = x["shots"][0]; s["last"]["bodies"] = copy.deepcopy(s["first"]["bodies"]); x["cut"][0].pop("blow"); a = s["first"]["bodies"]["ann"]; b = s["last"]["bodies"]["ann"]

        def by(m): b["hip"] = [a["hip"][0] - m, .9]; b["hands"] = [[p[0] - m, p[1]] for p in a["hands"]]; b["feet"] = [[p[0] - m, 0] for p in a["feet"]]; return plan.faults(x)
        self.assertEqual(by(1), []); b["back"] = 5; self.assertIn("step", by(0)[0]); del b["back"]; F = by(1.45); self.assertEqual(len(F), 1, F); self.assertIn("step", F[0]); s["guide"] = False; self.assertEqual(by(1.45), [])

    A = plan.load(os.path.join(HERE, "film", "films", "the_winner_anime.json"))
    def shot(self, i): s = next(s for s in self.A["shots"] if s["id"] == i); return s, plan.lead(self.A, s)["guide"]

    def test_the_arm_that_is_drawn_back_is_the_one_that_strikes(self):
        s, g = self.shot("duck"); L = [M["man"] for M, _ in moves.moments(g, 25)]; x = L[0].side; y = "LR"["RL".index(x)]; at = lambda b, q: b.to("wrist." + q)
        self.assertLess(at(L[0], x)[0], at(L[0], y)[0] - .5); self.assertGreater(at(L[-1], x)[0], at(L[-1], y)[0] + .5); X = [at(b, x)[0] for b in L]; self.assertTrue(all(b > a - .02 for a, b in zip(X, X[1:])))                       # in the first real take it was the other one
        self.assertGreater(min(at(b, x)[1] for b in L), 1.2)                                       # over the one who ducks, not up from below
        self.assertLess(max(np.linalg.norm(at(b, x) - at(a, x)) for a, b in zip(L, L[1:])), .35)          # it flies, and does not jump

    def test_it_begins_and_ends_in_the_two_poses_and_every_bone_keeps_its_length(self):
        for i in ("charge", "kick", "empty"):
            s, g = self.shot(i); L = moves.moments(g, s["frames"]); ends = [stage.posed(B, g["people"])[0] for B in g["bodies"]]
            for (M, _), E in ((L[0], ends[0]), (L[1], ends[0]), (L[-2], ends[1]), (L[-1], ends[1])):
                for n in E: self.assertLess(np.abs(M[n].skin() - E[n].skin()).max(), 1e-6)
            for M, _ in L[3::5]:
                for n, b in M.items():
                    for x in "LR": self.assertAlmostEqual(np.linalg.norm(b.to("lowerarm01." + x) - b.to("upperarm01." + x)), np.linalg.norm(ends[0][n].to("lowerarm01." + x) - ends[0][n].to("upperarm01." + x)), 6)

    def test_who_walks_sets_one_foot_after_the_other_and_nobody_sinks_into_the_ground(self):
        _, g = self.shot("charge"); a, b = (stage.posed(B, g["people"])[0]["man"] for B in g["bodies"]); F = [[moves.between(a, b, u).to("foot." + x)[0] for x in "LR"] for u in np.linspace(.01, .99, 15)]; step = np.abs(np.diff(F, axis=0)) > .03
        self.assertTrue(step.any(0).all()); self.assertLess(np.mean(step.all(1)), .4)
        for i in ("charge", "empty", "fall", "kick"):
            s, g = self.shot(i); low = [min(moves.lowest(b) for b in stage.posed(B, g["people"])[0].values()) for B in g["bodies"]]
            for M, _ in moves.moments(g, s["frames"])[2:-2:3]: self.assertGreater(min(map(moves.lowest, M.values())), min(low) - .005)

    def test_a_blow_is_fastest_where_it_lands_and_other_movements_come_to_rest(self):
        self.assertEqual([moves.lands(*self.shot(i)[1]["bodies"]) for i in ("body", "kick", "duck", "light", "eyes")], [True, True, False, False, False])
        for hits, last in ((True, True), (False, False)): p = [moves.pace(u, hits) for u in np.linspace(0, 1, 21)]; d = np.diff(p); self.assertEqual((p[0], round(p[-1], 6)), (0, 1)); self.assertGreater(d.min(), 0); self.assertEqual(d[-1] > d[10], last)

    def test_the_depth_shows_the_bodies_nearer_than_the_street_behind_them(self):
        s, g = self.shot("duck"); G = np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160)); D = moves.depths(g, 25, G); self.assertEqual((len(D), D[0].shape, D[0].dtype), (25, (480, 832), np.uint8))
        w = g["place"]; see = stage.camera(w, g["views"][0], (854, 480)); J, _ = stage.joints(g["bodies"][0], g["people"])
        for n in ("man", "boy"): x, y = see(J[n]["chest"]); self.assertGreater(int(D[0][int(y), int(x) - 11]), int(D[0][int(y), 5]) + 60)
        self.assertGreater(np.abs(D[0].astype(int) - D[-1]).max(), 60)
        x = staged(); d = x["shots"][0]; g = plan.lead(x, d)["guide"]; self.assertNotIn("views", g); [b["bob"].update(back=2) for b in g["bodies"]]; g["bodies"][1]["ann"]["hands"][0] = [1.75, .95]; D = moves.depths(g, 17, np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160))); J, _ = stage.joints(g["bodies"][0], g["people"]); see = stage.camera(g["place"], None, (854, 480))
        near, far = (int(D[0][int(q[1]), int(q[0]) - 11]) for q in (see(J["ann"]["chest"]), see(J["bob"]["chest"], 2))); self.assertGreater(near, far + 20)

    def test_a_take_with_bodies_is_led_and_known_by_them(self):
        x = staged(); s = x["shots"][0]; j = plan.take_jobs(x)[0]; self.assertEqual((j["model"], j["plate"]), ("bodies", "yard.drawn.png")); self.assertEqual(make.needs(j), ["run_2.png", "run_end7.png", "yard.drawn.png"]); self.assertEqual(j["guide"]["bodies"], [s["first"]["bodies"], s["last"]["bodies"]])
        with tempfile.TemporaryDirectory() as d:
            for k, n in enumerate(make.needs(j)): put(f"{d}/{n}", some(".png", 0, k))
            m = make.mark(j, d)
            with mock.patch.object(make, "FIGURES", make.FIGURES + 1): self.assertNotEqual(make.mark(j, d), m)            # the same words, drawn another way
            m = make.mark(j, d); s["last"]["bodies"]["ann"]["lean"] = 13; self.assertNotEqual(make.mark(plan.take_jobs(x)[0], d), m); s["last"]["bodies"]["ann"]["lean"] = 12; self.assertEqual(make.mark(plan.take_jobs(x)[0], d), m); s["when"] = [.2, 1]; self.assertNotEqual(make.mark(plan.take_jobs(x)[0], d), m); s.pop("when")
            put(d + "/yard.drawn.png", some(".png", 0, 9)); self.assertNotEqual(make.mark(j, d), m)
        s["guide"] = False; j = plan.take_jobs(x)[0]; self.assertEqual(j["model"], "anime"); self.assertNotIn("guide", j); self.assertNotIn("plate", j); self.assertEqual([j.get("model") for j in plan.take_jobs(small())], [None, None])

    def test_what_goes_wrong_on_the_way_is_named(self):
        """Both poses are possible; what lies between them is not."""
        x = staged(); s = x["shots"][0]; s["first"]["bodies"]["bob"]["hands"] = s["last"]["bodies"]["bob"]["hands"] = [[2.45, .9], [2.5, .95]]; a = s["first"]["bodies"]["ann"]; b = s["last"]["bodies"]["ann"]; n = lambda: moves.notes(plan.lead(x, s)["guide"], 17); self.assertEqual(n(), [])
        a["hands"] = [[1.9, 1.15], [1.85, 1.1]]; b["hands"] = [[2.3, 1.5], [1.9, 1.1]]; b.update(hip=[1.7, .9]); N = n(); self.assertTrue(any("goes up to" in q and "of bob" in q for q in N), N); b["hands"][0] = "bob.jaw"; self.assertEqual([q for q in n() if "of bob" in q], [])             # a blow is meant to touch

    def test_what_moves_nobody_is_a_fault(self):
        def bad(word, f): x = staged(); f(x["shots"][0]); F = plan.faults(x); self.assertTrue(any(word in q for q in F), (word, F))
        for v in ([.8, 1], [.4, .6], [.1, .3]): x = staged(); x["shots"][0]["when"] = v; self.assertEqual(plan.faults(x), [])
        for v in ([.5, .6], [.9, .1], [0, 2], 3, [0], ["a", 1]): bad('"when" is [from, to]', lambda s: s.update(when=v))
        bad("true or false", lambda s: s.update(guide="no")); bad("for bodies that move", lambda s: s.update(when=[0, 1], guide=False)); x = staged(); x["shots"][0]["when"] = [.2, 1]; self.assertEqual(plan.faults(x), [])

    def test_modal_leads_bodies_too(self):
        with tempfile.TemporaryDirectory() as d:
            x = staged(); x["shots"][0]["checked"] = "seen."; [x["shots"][0][e].update(fingers="counted") for e in ("first", "last")]; put(d + "/f.json", json.dumps(x).encode()); J = plan.take_jobs(x); c = Pretend()
            for k, n in enumerate(make.needs(J[0])): put(f"{d}/{n}", some(".png", 0, k))
            with mock.patch.object(look, "odd", lambda *a, **k: {}), mock.patch.object(make, "Modal", lambda: c): r, o = quiet(cli.main, ["takes", d + "/f.json", d, "--spend", "2"])
            self.assertEqual(r, 0, o); self.assertEqual(len(c.did), len(J)); self.assertTrue(all(os.path.exists(f"{d}/{j['out']}") for j in J))

    def test_led_takes_have_their_own_price_and_every_model_its_own_loading(self):
        j = plan.take_jobs(staged())[0]; led = lambda **k: dict(j, **k); R = plan.RATE["takes"]; p = lambda *J, **k: plan.price("takes", list(J), **k)
        self.assertAlmostEqual(p(led(frames=57), loaded=True), sum(plan.LED) * R); self.assertNotAlmostEqual(p(led(frames=57), loaded=True), p(led(frames=57, model="anime"), loaded=True))
        self.assertAlmostEqual(p(j, j) - p(j, j, loaded=True), 270 * R); self.assertAlmostEqual(p(j, led(model="anime")) - p(j, led(model="anime"), loaded=True), 540 * R)

    def test_one_model_is_used_after_the_other_and_its_loading_is_counted_when_it_comes(self):
        x = staged(); J = plan.take_jobs(x); J = [dict(J[0], out=f"{k}.mp4", seed=k, model=m) for k, m in enumerate(("bodies", "anime", "bodies", "anime"))]; now = [0]; did = []

        class Slow(Pretend):
            def do(s, part, job): did.append(job["model"]); now[0] += 60; super().do(part, job)
        with tempfile.TemporaryDirectory() as d:
            for k, n in enumerate(make.needs(J[0])): put(f"{d}/{n}", some(".png", 0, k))
            enough = plan.price("takes", J); R = plan.RATE["takes"]
            r, o = quiet(make.work, J, "takes", d, enough, Slow(), lambda: now[0]); self.assertEqual((r, did), (0, ["anime", "anime", "bodies", "bodies"]), o)
        now[0] = 0; did.clear()
        with tempfile.TemporaryDirectory() as d:
            for k, n in enumerate(make.needs(J[0])): put(f"{d}/{n}", some(".png", 0, k))

            class Slower(Slow):
                def do(s, part, job): now[0] += 200; super().do(part, job)
            self.assertLess(520 * R + plan.price("takes", J[:1], loaded=True), enough); r, o = quiet(make.work, J, "takes", d, enough, Slower(), lambda: now[0]); self.assertEqual((r, did), (1, ["anime", "anime"]), o); self.assertIn("2 are left", o)

    def test_the_cards_are_paid_until_they_are_given_back(self):
        x = staged(); J = plan.take_jobs(x); J = [dict(J[0], out=f"{k}.mp4", seed=k, model=m) for k, m in enumerate(("anime", "anime", "bodies", "bodies"))]; R = plan.RATE["takes"]
        for load in (100, 239, 255, 270):
            now = [0]; up = set()

            class Real(Pretend):
                def do(s, part, job): now[0] += plan.price(part, [job], loaded=job["model"] in up) / R - (0 if job["model"] in up else 270 - load); up.add(job["model"]); super().do(part, job)
            with tempfile.TemporaryDirectory() as d:
                for k, n in enumerate(make.needs(J[0])): put(f"{d}/{n}", some(".png", 0, k))
                spend = plan.price("takes", J); r, o = quiet(make.work, J, "takes", d, spend, Real(), lambda: now[0]); bill = (now[0] + plan.WAIT * len(up)) * R
                self.assertLessEqual(bill, spend + 1e-9)
                if load < 240: self.assertEqual(r, 0, o)

    def test_the_painter_is_told_whose_back_we_see(self):
        x = staged(); f = x["shots"][0]["first"]["bodies"]["ann"]; P = lambda: {j["out"]: j["prompt"] for j in plan.start_jobs(x)}["run_2.png"]; self.assertNotIn("from behind", P()); f["chest"] = 325; self.assertIn("a tall woman. Seen from behind", P()); f["chest"] = 30; self.assertNotIn("from behind", P())

    def test_the_card_is_given_the_pictures_at_the_ends_and_the_depth_between(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = staged(); j = plan.take_jobs(x)[0]; got = []; done = []
        with tempfile.TemporaryDirectory() as d:
            for n, c in (("run_2.png", 200), ("run_end7.png", 90), ("yard.drawn.png", 30)): cv2.imwrite(f"{d}/{n}", np.full((72, 128, 3), c, np.uint8))
            c = here.without_modal(d, d); c.clip = lambda F, j: done.append((F, j["out"])); go = lambda **k: got.append(k) or types.SimpleNamespace(frames=["the take"])
            with mock.patch.object(here, "follower", lambda shelf, second: go), mock.patch.object(c, "ground", lambda im: np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160))), mock.patch.dict(sys.modules, {"torch": mock.MagicMock()}): here.Follow(c, d).go([j])
            k, = got; n = j["frames"]; M = [round(np.array(q).mean()) for q in k["mask"]]; self.assertEqual((len(k["video"]), k["num_frames"], len(M)), (n, n, n)); self.assertEqual(M, [0, 0] + [255] * (n - 4) + [0, 0]); self.assertEqual([round(np.array(k["video"][q]).mean()) for q in (0, 1, -2, -1)], [200, 200, 90, 90])
            self.assertEqual({q.size for q in k["video"]}, {(832, 480)}); self.assertGreater(np.array(k["video"][n // 2]).std(), 10); self.assertEqual(done, [("the take", j["out"])]); F = here.FILES["bodies"]; self.assertTrue(all(any(p.split("/")[0] == to for _, _, to in F) for p in here.PACKED["bodies"]))


def onward():
    """Two shots of one movement: the second goes on from where the first one ends."""
    x = staged(); t = x["shots"][0]; x["shots"].append(dict(id="off", why="she goes on", begins="{ann} has hit {bob}", ends="{ann} stands again", goes_on={"take": 6}, last=dict(draw="{ann} stands", see=["ann", "bob", "yard"], seeds=[8], bodies=copy.deepcopy(t["first"]["bodies"])), move="{ann} steps back", frames=21, takes=[1, 2]))
    x["cut"] = [{"shot": "run", "take": 6, "from": 0, "to": 16}, {"shot": "off", "take": 2, "from": 6, "to": 20}]; return x


class Onward(unittest.TestCase):
    """A shot that begins with the last pictures of the one before it."""
    def test_what_cannot_go_on_is_a_fault(self):
        said = lambda f: (lambda x: (f(x), " ".join(plan.faults(x)))[1])(onward()); b = lambda x: x["shots"][1]
        self.assertEqual(said(lambda x: 0), ""); self.assertEqual(said(lambda x: (b(x).update(goes_on=True), x["cut"][0].update(take=5))), ""); self.assertEqual(said(lambda x: x.update(cut=[])), "")
        for f, w in ((lambda x: b(x).update(first=x["shots"][0]["first"]), 'instead of "first"'), (lambda x: x["shots"].reverse(), "no shot before"), (lambda x: b(x).update(goes_on=5), '"goes_on" is true'), (lambda x: b(x).update(goes_on={"take": 99}), "no such take"), (lambda x: b(x).update(goes_on={"take": 6, "to": 3}), "from 5 to 16"),
                     (lambda x: b(x).update(goes_on={"take": 6, "to": 12}), "led from where shot run ends"), (lambda x: x["cut"][1].update({"from": 5}), '"from" is 6 or more'), (lambda x: x["cut"][0].update(take=5), "goes on from picture 16 of take 6"), (lambda x: x["cut"][0].update(to=15), "ends on picture 15"),
                     (lambda x: (b(x)["last"].pop("bodies"), x["shots"][0].pop("last"), x.update(cut=[])), 'needs bodies, or a "last" picture')): self.assertIn(w, said(f))
        self.assertEqual(said(lambda x: (b(x).update(goes_on={"take": 6, "to": 12}, guide=False), x["cut"][0].update(to=12))), "")

    def test_it_is_made_from_the_take_before_it_and_after_it(self):
        x = onward(); J = plan.take_jobs(x); j = J[2]; self.assertEqual((j["before"], j["to"], j["keep"], j["model"], j["last"], j["plate"]), ("run.6.mp4", 16, plan.KEEP, "bodies", "off_end8.png", "yard.drawn.png")); self.assertNotIn("first", j); self.assertEqual(j["guide"]["bodies"], [x["shots"][0]["last"]["bodies"], x["shots"][1]["last"]["bodies"]])
        self.assertNotIn("off_1.png", [q["out"] for q in plan.start_jobs(x)]); self.assertIn("a small man", j["prompt"]); self.assertEqual(json.loads(json.dumps(j)), j)
        x["shots"][1]["guide"] = x["shots"][0]["guide"] = False; J = plan.take_jobs(x); self.assertEqual([q.get("model") for q in J], ["anime", "anime", "bodies", "bodies"]); self.assertNotIn("guide", J[2]); self.assertEqual([q["out"] for q in plan.ordered(J)], ["run.5.mp4", "run.6.mp4", "off.1.mp4", "off.2.mp4"])
        x["shots"][0]["last"].pop("bodies"); self.assertEqual(plan.faults(dict(x, cut=[])), []); x["shots"][1]["last"].pop("bodies"); self.assertEqual(next(q for q in plan.start_jobs(x) if q["out"] == "off_end8.photo.png")["refs"][0], "run_end7.photo.png")
        a, b = (dict(out=n, model=m, frames=17, **k) for n, m, k in (("b.mp4", "anime", {}), ("a.mp4", "anime", {"before": "b.mp4"}))); self.assertEqual([q["out"] for q in plan.ordered([b, a])], ["b.mp4", "a.mp4"])

    def test_both_takes_come_in_one_run_and_the_second_is_made_from_the_first(self):
        x = onward(); J = plan.take_jobs(x)[::-1]; seen = []

        class Watch(Pretend):
            def do(s, part, job): seen.append((job["out"], job.get("before"))); assert "before" not in job or s.has(job["before"]); super().do(part, job)
        with tempfile.TemporaryDirectory() as d:
            for j in J:
                for n in make.needs(j):
                    if n.endswith(".png"): put(f"{d}/{n}", some(".png", 0, 50))
            c = Watch(); r, o = quiet(make.work, J, "takes", d, 20, c, lambda: 0); self.assertEqual(r, 0, o); self.assertEqual([bool(b) for _, b in seen], [False, False, True, True]); self.assertTrue(all(os.path.exists(f"{d}/{j['out']}") for j in J)); r, o = quiet(make.work, J, "takes", d, 20, c, lambda: 0); self.assertIn("all 4 are there", o)
            r, o = quiet(make.run, dict(x, cut=[]), "takes", d, None); self.assertEqual(r, 0, o)

    def test_another_end_before_it_is_another_take(self):
        x = onward(); j = plan.take_jobs(x)[2]
        with tempfile.TemporaryDirectory() as d:
            for n in make.needs(j): put(f"{d}/{n}", some(os.path.splitext(n)[1], 17, 40))
            m = make.mark(j, d); self.assertTrue(m); self.assertNotEqual(m, make.mark(dict(j, to=15), d)); put(f"{d}/run.6.mp4", some(".mp4", 17, 90)); self.assertNotEqual(m, make.mark(j, d)); self.assertEqual(make.unfit([j], d), []); put(f"{d}/run.6.mp4", some(".mp4", 9, 90)); self.assertIn("17 are needed", make.unfit([j], d)[0])

    def test_the_movement_does_not_stand_still_between_two_shots(self):
        x = onward(); a, b = (plan.lead(x, s)["guide"] for s in x["shots"]); self.assertEqual((a["runs"], b["runs"], b["keep"]), ([False, True], [True, False], plan.KEEP)); self.assertNotIn("runs", plan.lead(staged(), staged()["shots"][0])["guide"])
        x["shots"][0]["last"]["bodies"]["ann"]["hands"][0] = [1.9, 1.2]; a = plan.lead(x, x["shots"][0])["guide"]                               # without a blow, which is fastest at its end anyway
        U = [moves.gone(a, k, 17) for k in range(17)]; W = [moves.gone(b, k, 21) for k in range(21)]; self.assertEqual((U[0], U[-1], W[-1]), (0, 1, 1)); self.assertEqual(W[:plan.KEEP], [0] * plan.KEEP); self.assertGreater(W[plan.KEEP], .02); self.assertGreater(U[-3] - U[-4], U[3] - U[2]); self.assertTrue(all(q >= p for V in (U, W) for p, q in zip(V, V[1:])))

    def test_the_card_is_shown_the_last_pictures_and_their_colours_come_back(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = onward()
        for led in (True, False):
            x["shots"][1]["guide"] = led; x["shots"][1].update({} if led else {"goes_on": {"take": 6, "to": 12}}); j = plan.take_jobs(x)[2]; got = []; done = []; n = j["frames"]; g = np.random.default_rng(1); shade = lambda k: np.clip(g.normal(60 + 6 * k, 20, (480, 832, 3)), 0, 255).astype(np.uint8)
            with tempfile.TemporaryDirectory() as d:
                write(d + "/run.6.mp4", [shade(k) for k in range(17)]); cv2.imwrite(d + "/off_end8.png", np.full((72, 128, 3), 90, np.uint8)); cv2.imwrite(d + "/yard.drawn.png", np.full((72, 128, 3), 30, np.uint8)); c = here.without_modal(d, d); c.clip = lambda F, j: done.append(F)
                def go(**k): got.append(k); return types.SimpleNamespace(frames=[np.stack([np.array(q, np.float32) / 255 * .9 + .08 for q in k["video"]])])              # a model that washes the colours out
                with mock.patch.object(here, "follower", lambda shelf, second: go), mock.patch.object(c, "ground", lambda im: np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160))), mock.patch.dict(sys.modules, {"torch": mock.MagicMock()}): here.Follow(c, d).go([j])
            k, = got; mean = lambda q: round(np.array(q).mean()); to = j["to"]; self.assertEqual([mean(q) for q in k["mask"]], [0] * plan.KEEP + [255] * (n - plan.KEEP - 2) + [0, 0]); self.assertEqual({q.size for q in k["video"]}, {(832, 480)})
            for i in range(plan.KEEP): self.assertAlmostEqual(mean(k["video"][i]), 60 + 6 * (to - plan.KEEP + 1 + i), delta=5)
            self.assertEqual((mean(k["video"][-1]), mean(k["video"][-2])), (90, 90)); self.assertEqual(np.array(k["video"][n // 2]).std() > 1, led); F, = done; self.assertEqual(len(F), n)
            self.assertAlmostEqual(F[2].mean() * 255, np.array(k["video"][2]).mean(), delta=2); self.assertAlmostEqual(F[-1].mean() * 255, (90 / 255 * .9 + .08) * 255, delta=1)             # the painted end stays as the model gave it

    def test_a_jump_between_two_takes_is_named(self):
        x = onward(); F = lambda a, n: [cv2.circle(np.full((120, 208, 3), 60, np.uint8), (30 + 4 * (a + k), 60), 20, (200, 200, 200), -1) for k in range(n)]
        with tempfile.TemporaryDirectory() as d:
            write(d + "/run.6.mp4", F(0, 17)); write(d + "/off.1.mp4", F(11, 21)); write(d + "/off.2.mp4", F(25, 21)); a, b = look.seams(x, d); self.assertIn("off.1 goes on from run.6.mp4, picture 16: smoothly", a); self.assertIn("with a jump", b)
            write(d + "/off.2.mp4", F(11, 7)); self.assertEqual(look.seams(x, d), [a])                               # a clip that breaks off is passed over
            look.board(x, d, d + "/b.jpg"); im = look.picture(d + "/b.jpg"); self.assertGreater(im[450 + 60:900, :800].max(), 150); look.figures(x, d, d + "/s.jpg"); self.assertEqual(look.picture(d + "/s.jpg").shape[0], 450 * 3); self.assertEqual(look.seams(staged(), d), [])


class Hands(unittest.TestCase):
    """The sheets on which fingers are counted, and the hand that is painted anew."""
    def figures(self, d, x):
        for s in x["shots"]:
            for e in ("first", "last"): look.save(f"{d}/{plan.picture(s, e)}", stage.draw(None, s[e]["bodies"], x["people"], x["places"]["yard"], s[e].get("view")))

    def test_every_hand_is_shown_large_beside_the_hand_of_the_figure(self):
        x = staged()
        with tempfile.TemporaryDirectory() as d:
            self.figures(d, x); self.assertEqual(look.hands(x, d, d + "/h.jpg"), 16); im = look.picture(d + "/h.jpg"); C = look.CLOSE; self.assertEqual(im.shape, (2 * C, 8 * C, 3))
            for r in range(2):
                for c in range(0, 8, 2): a, b = (im[r * C + 24:r * C + C, q * C:q * C + C].astype(int) for q in (c, c + 1)); self.assertLess(np.abs(a - b).mean(), 6); mid = a[C // 2 - 60:C // 2 + 16, C // 2 - 30:C // 2 + 30]; self.assertTrue(((mid[..., 2] - mid[..., 0]) > 40).any(), (r, c))             # skin in the middle
            from film import hands
            y = small(); cv2.imwrite(d + "/run_2.png", np.full((72, 128, 3), 90, np.uint8))
            with mock.patch.object(hands, "find", lambda im: [(.5, .5, .9), (.2, .3, .6), (.9, .9, .6)]): self.assertEqual(look.hands(y, d, d + "/h.jpg"), 4)
            with mock.patch.object(hands, "find", lambda im: []): self.assertEqual(look.hands(y, d, d + "/h.jpg"), 0)

    def test_the_hands_of_a_take_are_followed_through_it(self):
        x = staged(); s = x["shots"][0]; g = plan.lead(x, s)["guide"]; n = s["frames"]; H = moves.hands(g, n); self.assertEqual(len(H), n); at = cv2.resize(np.zeros((1, 1)), (1, 1))
        for k in (0, n - 1):
            B = s["first" if k == 0 else "last"]["bodies"]; from film import hands; W = hands.where(B, x["people"], x["places"]["yard"])
            for m in W: self.assertAlmostEqual((H[k][m][0] * 832 + 11) / 854, W[m][0], delta=.004); self.assertAlmostEqual(H[k][m][1], W[m][1], delta=.004)
        with tempfile.TemporaryDirectory() as d:
            F = [stage.draw(None, moves.order(g, k, n), x["people"], x["places"]["yard"], v, (854, 480), M)[:, 11:843] for k, (M, v) in enumerate(moves.moments(g, n))]; write(f"{d}/run.5.mp4", F); self.assertEqual(look.taken(x, d, d + "/t.jpg"), 32); self.assertEqual(look.picture(d + "/t.jpg").shape, (4 * look.CLOSE, 8 * look.CLOSE, 3)); self.assertEqual(look.strayed(x, d), [])
            G = [q.copy() for q in F]
            for q in G[9:]: q[..., 1] = np.where(np.ptp(q, 2) < 9, q[..., 1] // 2, q[..., 1])                            # what was grey turns violet: both tops, and the yard
            write(f"{d}/run.5.mp4", G); S = " ".join(look.strayed(x, d)); self.assertIn("the top of ann changes its colour", S); self.assertIn("of the place around the bodies", S); self.assertNotIn("skin", S)

    def test_a_clip_of_another_size_or_length_is_looked_at_too(self):
        x = staged(); s = x["shots"][0]; g = plan.lead(x, s)["guide"]; n = s["frames"]
        with tempfile.TemporaryDirectory() as d:
            F = [stage.draw(None, moves.order(g, k, n), x["people"], x["places"]["yard"], v, (1280, 720), M) for k, (M, v) in enumerate(moves.moments(g, n))]; write(f"{d}/run.5.mp4", F + F[-1:] * 3); self.assertEqual(look.strayed(x, d), []); self.assertEqual(look.taken(x, d, d + "/t.jpg"), 32); big = look.picture(d + "/t.jpg").astype(int)
            write(f"{d}/run.5.mp4", [cv2.resize(q, (854, 480), interpolation=cv2.INTER_AREA)[:, 11:843] for q in F]); look.taken(x, d, d + "/t.jpg"); self.assertLess(np.abs(big - look.picture(d + "/t.jpg")).mean(), 4)
            for q in F[9:]: q[..., 1] = np.where(np.ptp(q, 2) < 9, q[..., 1] // 2, q[..., 1])
            write(f"{d}/run.5.mp4", F); self.assertIn("the top of ann changes its colour", " ".join(look.strayed(x, d)))
        im = np.zeros((720, 1280, 3), np.uint8); self.assertEqual([look.level(im).shape, look.level(im, 832).shape, look.level(im[:, :300], 832).shape, look.level(im[:480, :832]).shape], [(720, 1248, 3), (480, 832, 3), (480, 832, 3), (480, 832, 3)])

    def test_the_sheet_shows_the_hands_that_the_finished_part_will_have(self):
        from film import close
        x = staged(); s = x["shots"][0]; x["cut"] = [dict(x["cut"][0], **{"from": a, "to": b, "sound": []}, **k) for a, b, k in ((0, 4, {"fingers": "figure"}), (10, 16, {"fingers": "counted"}))]; x["cut"][0].pop("blow", None); got = []; fake = lambda F, g, m: got.append((sorted(F), m)) or {k: np.full_like(v, 255) for k, v in F.items()}; fake.missed = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(close, "redrawn", fake):
            write(f"{d}/run.5.mp4", [np.full((480, 832, 3), 20, np.uint8) for k in range(s["frames"])]); look.taken(x, d, d + "/t.jpg"); im = look.picture(d + "/t.jpg"); C = look.CLOSE; self.assertEqual(got, [(sorted(set(plan.held(x["cut"][0]))), s["frames"])]); self.assertEqual([im[r * C + 60:r * C + 190].mean() > 200 for r in range(8)], [True] * 4 + [False] * 4)

    def test_the_hands_of_every_part_of_the_cut_are_shown(self):
        from film import hands
        for x in (small(), staged()):
            s = x["shots"][0]; x["cut"] = [dict(x["cut"][0], **{"from": a, "to": b, "sound": []}) for a, b in ((0, 4), (10, 16), (0, 4))]; told = []
            with tempfile.TemporaryDirectory() as d, mock.patch.object(hands, "find", lambda im: [(.5, .5, .9)]), mock.patch.object(look, "tag", lambda im, words: told.append(words) or im):
                write(f"{d}/run.5.mp4", [np.full((480, 832, 3), 10 * k, np.uint8) for k in range(s["frames"])]); N = look.taken(x, d, d + "/t.jpg"); self.assertEqual(N, 2 * 8 * (4 if x.get("places") else 1))
            self.assertEqual({int(w.split()[1]) for w in told}, {0, 1, 2, 3, 4, 10, 11, 12, 13, 14, 15, 16})

    def test_a_third_hand_in_a_take_is_named(self):
        from film import hands
        with tempfile.TemporaryDirectory() as d:
            write(d + "/run.5.mp4", [np.full((48, 84, 3), 10 * k, np.uint8) for k in range(17)]); two = [(.2, .5, .9), (.8, .5, .6), (.5, .5, .4)]
            with mock.patch.object(hands, "find", lambda im: two): self.assertEqual(look.crowded(small(), d), [])                     # the finder is not sure of the third
            with mock.patch.object(hands, "find", lambda im: two + [(.5, .9, .8)] * int(im.mean() > 85)): self.assertEqual(look.crowded(small(), d), ["run.5: 3 hands at picture 9, and one person has 2"]); self.assertEqual(look.crowded(staged(), d), [])

    def test_a_picture_that_differs_from_the_others_is_named(self):
        x = staged(); t = copy.deepcopy(x["shots"][0]); t["id"] = "two"; x["shots"].append(t)
        with tempfile.TemporaryDirectory() as d:
            self.figures(d, x); self.assertEqual(look.strayed(x, d), []); y = copy.deepcopy(x); y["people"]["bob"]["body"]["top"] = "#8a2a2a"; s = y["shots"][1]; look.save(f"{d}/two_end7.png", stage.draw(None, s["last"]["bodies"], y["people"], y["places"]["yard"])); S = look.strayed(x, d); self.assertEqual(len(S), 1, S); self.assertIn("two_end7.png: the top of bob", S[0])

    def test_a_drawn_film_gets_the_hands_of_its_figures(self):
        from film import close
        x = staged(); s = x["shots"][0]; g = plan.lead(x, s)["guide"]; n = s["frames"]; y = copy.deepcopy(x)
        for e in ("first", "last"): s[e]["fingers"] = "figure"
        x["cut"] = [dict(x["cut"][0], fingers="figure")]; self.assertEqual(plan.faults(x), []); J = {j["out"]: j for j in plan.start_jobs(x)}; j = J[plan.picture(s)]; self.assertEqual((plan.picture(s), j["refs"], j["hands"]), ("run_2.figure.png", ["run_2.png"], "figure")); self.assertEqual(sorted(j["stage"]), ["bodies", "people", "place"])
        self.assertEqual(plan.take_jobs(x)[0]["first"], "run_2.figure.png"); f, = plan.finish_jobs(x); self.assertEqual(f["guide"], g); self.assertIn(".figure.", f["out"]); self.assertNotIn("guide", plan.finish_jobs(y)[0])
        q = copy.deepcopy(x); q["shots"][0].pop("last"); q["shots"][0].pop("first"); q["shots"][0]["goes_on"] = True; self.assertTrue(any("no shot before it" in w for w in plan.faults(q)))
        for bad in (lambda q: q.update(kind="real"), lambda q: q["shots"][0]["first"].update(mend=["ann.near"]), lambda q: q["shots"][0].update(guide=False), lambda q: q["cut"][0].update(fingers="five")): q = copy.deepcopy(x); bad(q); self.assertTrue(any("fingers" in w for w in plan.faults(q)))
        M = moves.moments(g, n); F = {k: stage.draw(None, moves.order(g, k, n), x["people"], x["places"]["yard"], M[k][1], (854, 480), M[k][0])[:, 11:843].copy() for k in (0, 3, n - 1)}; H = moves.hands(g, n); W = {}
        for k in F:
            for m, (X, Y, w) in H[k].items(): r = round(w * 832 * .2); cv2.circle(F[k], (round(X * 832), round(Y * 480)), r, (40, 120, 190), -1); W.setdefault(k, np.zeros((480, 832), np.uint8)); cv2.circle(W[k], (round(X * 832), round(Y * 480)), round(w * 832 * .6), 1, -1)
        R = close.redrawn(F, g, n); self.assertLess(len(close.redrawn.missed), 3); self.assertEqual(list(R), list(F)); S = close.Scene(g, n)
        for k in F:
            self.assertEqual(np.abs(R[k].astype(int) - F[k])[W[k] == 0].max(), 0)                                                                # nothing changes but around the hands
            for m in H[k]:
                t = close.track(g, n, m)[k]; f = close.figure(S, k, t, m); own = f["limb"] == f["own"]
                if own.sum() < 4000 or (k, m) in close.redrawn.missed: continue
                y, z = np.where(own); box = slice(y.min() + 12, y.max() - 12), slice(z.min() + 12, z.max() - 12); grey = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); like = lambda im: float(cv2.matchTemplate(grey(close.cut([im], [t])[0]), grey(f["picture"])[box], cv2.TM_CCOEFF_NORMED).max())
                self.assertGreater(like(R[k]), like(F[k]) + .15, (k, m))                     # a ball has no fingers, and this hand has those of the figure
        big = close.redrawn({k: cv2.resize(v, (1664, 960)) for k, v in F.items()}, g, n); self.assertLess(np.abs(cv2.resize(big[3], (832, 480), interpolation=cv2.INTER_AREA).astype(int) - R[3]).mean(), 1.5)
        d = s["first"]; im = stage.draw(None, d["bodies"], x["people"], x["places"]["yard"]); self.assertEqual(close.still(im, **j["stage"]).shape, im.shape)

    def test_the_painters_hand_is_found_beside_its_place(self):
        from film import close
        x = staged(); s = x["shots"][0]; g = plan.lead(x, s)["guide"]; n = s["frames"]; M = moves.moments(g, n); k = 2; wall = np.full((720, 1280, 3), (150, 90, 30), np.uint8); im = stage.draw(wall, moves.order(g, k, n), x["people"], x["places"]["yard"], M[k][1], (854, 480), M[k][0]); S = close.Scene(g, n); metre = S.see(k).metre(0); skin = close.lab(np.uint8([[stage.colour(stage.LOOK["skin"])]]))[0, 0]
        for a, b in ((0, 0), (.03, 0), (0, .05), (-.05, 0)):
            I = cv2.warpAffine(im, np.float32([[1, 0, a * metre], [0, 1, b * metre]]), (854, 480), borderMode=cv2.BORDER_REPLICATE)[:, 11:843].copy(); R = close.redrawn({k: I}, g, n)[k]; self.assertEqual(close.redrawn.missed, [], (a, b))
            for m in moves.hands(g, n)[k]:
                t = close.track(g, n, m)[k]; f = close.figure(S, k, t, m); z = close.SIDE / t[2] * metre; own = cv2.warpAffine((f["limb"] == f["own"]).astype(np.uint8), np.float32([[1, 0, a * z], [0, 1, b * z]]), (close.SIDE,) * 2); core = cv2.erode(own, np.ones((15, 15), np.uint8)) > 0; L = close.lab(close.cut([R], [t])[0])
                self.assertLess(np.hypot(*(np.median(L[core], 0) - skin)[1:]), 8, (a, b, m)); self.assertGreater((np.hypot(*np.moveaxis(L[core] - skin, -1, 0)[1:]) < 20).mean(), .7, (a, b, m))                     # it has the colour of skin, and lies where the painted one lay
        I[:] = (150, 90, 30); R = close.redrawn({k: I}, g, n); self.assertTrue(np.array_equal(R[k], I)); self.assertEqual(len(close.redrawn.missed), 4)                                                 # no hand is added where none was painted

    def test_a_hand_outside_the_picture_spoils_nothing(self):
        from film import close
        x = staged(); s = x["shots"][0]; b = s["first"]["bodies"]["bob"]; b.update(hands=[[1.95, 1.0], [3.05, 1.35]], hip=[2.5, .9], feet=[[2.4, 0], [2.65, 0]]); how = dict(bodies={"bob": b}, people={"bob": x["people"]["bob"]}, place=x["places"]["yard"], view={"at": [1.85, 1.1], "wide": 1.9}); im = stage.draw(np.full((720, 1280, 3), (150, 90, 30), np.uint8), *how.values()); R = close.still(im, **how)
        (X, Y, w), = [v for v in __import__("film.hands", fromlist=["x"]).where(*how.values()).values()][:1]; r = int(w * 1280 * .1); at = np.s_[round(Y * 720) - r:round(Y * 720) + r, round(X * 1280) - r:round(X * 1280) + r]; d = np.median(close.lab(R[at]), (0, 1)) - np.median(close.lab(im[at]), (0, 1)); self.assertLess(np.hypot(*d[1:]), 8); self.assertEqual(close.redrawn.missed, [])

    def test_the_sheet_is_what_the_finished_part_will_be(self):
        from film import close
        x = staged(); s = x["shots"][0]; n = s["frames"]; x["cut"] = [{"shot": "run", "take": 5, "from": 2, "to": n - 1, "fingers": "figure"}]; g = plan.lead(x, s)["guide"]; M = moves.moments(g, n); got = []; real = close.redrawn; rng = np.random.default_rng(1)
        F = [cv2.warpAffine(stage.draw(None, moves.order(g, k, n), x["people"], x["places"]["yard"], M[k][1], (854, 480), M[k][0]), np.float32([[1, 0, d[0]], [0, 1, d[1]]]), (854, 480), borderMode=cv2.BORDER_REPLICATE)[:, 11:843] for k, d in zip(range(n), rng.integers(-5, 6, (n, 2)))]
        F = [cv2.copyMakeBorder(f, 72, 72, 0, 0, cv2.BORDER_REPLICATE) for f in F]                                          # a clip of 4:3, as somebody may supply it
        with tempfile.TemporaryDirectory() as d, mock.patch.object(close, "redrawn", lambda F, g, m: got.append(({k: v.shape for k, v in F.items()}, real(F, g, m))) or got[-1][1]):
            write(f"{d}/run.5.mp4", F); close.redrawn.missed = []; look.taken(x, d, d + "/t.jpg"); j, = plan.finish_jobs(x); self.assertEqual(list(got[0][0]), sorted(set(j["picks"]))); self.assertTrue(all(v == (624, 832, 3) for v in got[0][0].values()))
            c = look.frames(f"{d}/run.5.mp4"); P = {k: c[k] for k in sorted(set(j["picks"]))}; same = real(P, j["guide"], j["of"]); self.assertTrue(all(np.array_equal(same[k], got[0][1][k]) for k in P)); self.assertTrue(all(np.array_equal(same[k][:72], P[k][:72]) for k in P))

    def test_a_hand_is_painted_anew_and_nothing_else(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = staged(); d = x["shots"][0]["last"]; d["mend"] = ["ann.far"]; self.assertEqual(plan.faults(x), []); J = {j["out"]: j for j in plan.start_jobs(x)}; self.assertEqual(list(J)[-1], "run_end7.mended.png"); j = J["run_end7.mended.png"]; self.assertEqual((j["refs"], j["mend"], sorted(j["stage"])), (["run_end7.png"], ["ann.far"], ["bodies", "people", "place"])); self.assertEqual(plan.take_jobs(x)[0]["last"], "run_end7.mended.png")
        self.assertIn("four fingers and one thumb", j["prompt"]); self.assertIn("mannequin", j["prompt"])
        for bad in ([], "ann.far", ["ann"], ["eve.near"], [[.5, .5]], ["ann.left"], [5]): d["mend"] = bad; self.assertTrue(any("mend" in q for q in plan.faults(x)), bad)
        y = small(); y["shots"][0]["first"]["mend"] = [[.5, .4]]; self.assertEqual(plan.faults(y), []); self.assertEqual(plan.take_jobs(y)[0]["first"], "run_2.mended.png"); self.assertNotIn("stage", plan.start_jobs(y)[-1]); y["shots"][0]["first"]["mend"] = ["ann.near"]; self.assertTrue(plan.faults(y)); from film import hands
        with tempfile.TemporaryDirectory() as t:
            c = here.without_modal(t, t); g = np.random.default_rng(2); im = cv2.GaussianBlur(g.integers(0, 255, (720, 1280, 3), np.uint8), (0, 0), 3); cv2.imwrite(t + "/run_end7.png", im); got = []; e = c.Start(); e.p = lambda **k: got.append(k) or types.SimpleNamespace(images=[Image.new("RGB", (768, 768), (250, 10, 10))])
            with mock.patch.dict(sys.modules, {"torch": mock.MagicMock()}): e.go([j])
            k, = got; self.assertEqual([q.size for q in k["image"]], [(768, 768)] * 2); o = look.picture(t + "/run_end7.mended.png"); X, Y, w = hands.where(x["shots"][0]["last"]["bodies"], x["people"], x["places"]["yard"])["ann.far"]; yy, xx = np.mgrid[:720, :1280]; far = np.hypot(xx - X * 1280, yy - Y * 720) / (w * 640); self.assertEqual(int(np.abs(o.astype(int) - im)[far > 1.02].max()), 0)
            self.assertGreater(np.abs(o.astype(int) - im)[far < .6].mean(), 20); a = np.array(k["image"][0]).astype(int)[:, :, ::-1]; self.assertLess(np.abs(a - hands.window(im, X, Y, w, 768)).mean(), 2)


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

    def test_the_hands_of_the_figures_are_laid_into_the_drawings(self):
        from film import close
        x = staged(); s = x["shots"][0]; n = s["frames"]; x["cut"] = [{"shot": "run", "take": 5, "from": 3, "to": 9, "fingers": "figure"}]; self.assertEqual(plan.faults(x), []); self.f.lines = types.SimpleNamespace(inference_image=lambda im: cv2.resize(im, None, fx=4, fy=4)); write(self.v + "/t.mp4", [np.full((480, 832, 3), 8 * k, np.uint8) for k in range(n + 4)]); got = []                       # a clip may be longer than its shot
        with mock.patch.object(close, "redrawn", lambda F, g, m: got.append((sorted(F), g, m)) or {k: 255 - v for k, v in F.items()}): j = dict(plan.finish_jobs(x)[0], clip="t.mp4"); self.f.go([j])
        self.assertEqual(got, [(sorted(set(j["picks"])), plan.lead(x, s)["guide"], n)]); F = look.frames(f"{self.v}/{j['out']}"); self.assertEqual([round((255 - q.mean()) / 8) for q in F], j["picks"])
        d = s["first"]; d["fingers"] = "figure"; j = next(j for j in plan.start_jobs(x) if j["out"] == "run_2.figure.png"); look.save(self.v + "/run_2.png", stage.draw(None, d["bodies"], x["people"], x["places"]["yard"])); self.c.Hands().go([j])
        self.assertEqual(look.picture(self.v + "/run_2.figure.png").shape, (720, 1280, 3))

    def test_a_job_that_is_asked_for_twice_is_done_once(self):
        j = dict(plan.finish_job({"shot": "run", "take": 5, "from": 3, "to": 13}), clip="t.mp4"); self.f.go([j]); n = self.asked; self.assertEqual(n, 11); self.f.go([j]); self.assertEqual(self.asked, n)
        for engine in (self.c.Start, self.c.Take, self.c.Lead): engine().go([dict(out=j["out"], refs=[], first="none")])            # it is there: not even the models are asked

    def test_the_painter_is_given_the_figures_in_the_place(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = staged(); j = next(j for j in plan.start_jobs(x) if j["out"] == "run_end7.png"); got = []
        for n in j["refs"]: put(f"{self.v}/{n}", some(".png", 0, 40))
        e = self.c.Start(); e.p = lambda **k: got.append(k) or types.SimpleNamespace(images=[Image.new("RGB", (64, 36))])
        with mock.patch.dict(sys.modules, {"torch": mock.MagicMock()}), mock.patch.object(self.c, "wrong", lambda *a, **k: 0): e.go([j])
        a, b, c = got[0]["image"]; self.assertEqual(a.size, (1280, 720)); self.assertGreater(np.array(a).std(), 10); self.assertLess(np.array(b).std(), 2); self.assertEqual(os.path.exists(self.v + "/run_end7.png"), True)
        r, g, b = np.array(a).reshape(-1, 3).T.astype(int); self.assertGreater((r - b > 30).sum(), 500); self.assertGreater((r - b > 30).sum(), 4 * (b - r > 30).sum())       # skin is skin: red and blue are not changed over

    def test_a_picture_with_a_third_hand_is_painted_again(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = staged(); j = next(j for j in plan.start_jobs(x) if j["out"] == "run_end7.png"); from film import hands
        for n in j["refs"]: put(f"{self.v}/{n}", some(".png", 0, 40))

        def go(j, wrong):
            """wrong: how many hands are wrong in the first picture, in the second, ..."""
            seeds = []; torch = mock.MagicMock(); torch.Generator.return_value.manual_seed = lambda q: seeds.append(q); e = self.c.Start(); W = iter(wrong); e.p = lambda **k: types.SimpleNamespace(images=[Image.new("RGB", (64, 36), (20 * len(seeds), 0, 0))])

            def odd(im, **k):
                self.assertEqual(int(im[0, 0, 2]), 20 * len(seeds)); self.assertEqual(k["bodies"], j["stage"]["bodies"]); w = next(W)
                if w is None: raise ValueError("no finder")
                return [(.5, .5)] * w
            with mock.patch.dict(sys.modules, {"torch": torch}), mock.patch.object(hands, "odd", odd), mock.patch.object(hands, "finder"): quiet(e.go, [j])
            p = f"{self.v}/{j['out']}"; kept = round(look.picture(p)[0, 0, 2] / 20); os.remove(p); return seeds, kept
        self.assertEqual(go(j, [0]), ([7], 1)); self.assertEqual(go(j, [1, 2, 0]), ([7, 1007, 2007], 3)); self.assertEqual(go(j, [3, 1, 2, 2]), ([7, 1007, 2007, 3007], 2))       # never for ever: the least bad one is kept, and look names it
        self.assertEqual(go(j, [None]), ([7], 1)); y = dict(j); y.pop("stage"); self.assertEqual(go(y, []), ([7], 1))

    def test_an_anime_take_is_moved_by_the_anime_model(self):
        got = []; model = lambda n: types.SimpleNamespace(from_pretrained=lambda path, **k: (got.append((n, path, k.get("subfolder"))), mock.MagicMock())[1]); d = types.ModuleType("diffusers")
        for n in ("WanImageToVideoPipeline", "AutoencoderKLWan", "UniPCMultistepScheduler", "WanTransformer3DModel"): setattr(d, n, model(n))
        d.UniPCMultistepScheduler.from_config = lambda *a, **k: None
        for kind, own in (("real", []), ("anime", ["transformer", "transformer_2"])):
            got.clear(); t = self.c.Take(); t.model = kind
            with mock.patch.dict(sys.modules, {"torch": mock.MagicMock(), "diffusers": d}): t.up()
            self.assertEqual([x[2] for x in got if x[:2] == ("WanTransformer3DModel", "/m/animegen")], own)

    def test_bodies_are_led_by_their_own_model_on_modal_too(self):
        try: from PIL import Image
        except ImportError: self.skipTest("no Pillow")
        x = staged(); j = plan.take_jobs(x)[0]; got = []; made = []; n = j["frames"]; d = types.ModuleType("diffusers"); tr = types.ModuleType("transformers"); model = lambda n, how: types.SimpleNamespace(**{how: lambda path, **k: (got.append((n, path, k.get("subfolder"))), (n, path))[1]})
        for q in ("UniPCMultistepScheduler",): setattr(d, q, model(q, "from_pretrained"))
        d.AutoencoderKLWan = types.SimpleNamespace(from_pretrained=lambda *a, **k: mock.MagicMock()); d.WanVACETransformer3DModel = model("half", "from_single_file"); d.WanVACEPipeline = lambda **k: made.append(k) or mock.MagicMock(side_effect=lambda **q: got.append(q) or types.SimpleNamespace(frames=["the take"])); tr.AutoTokenizer = model("tokenizer", "from_pretrained"); tr.UMT5EncoderModel = model("text", "from_pretrained")
        for q, c in (("run_2.png", 200), ("run_end7.png", 90), ("yard.drawn.png", 30)): cv2.imwrite(f"{self.v}/{q}", np.full((72, 128, 3), c, np.uint8))
        e = self.c.Lead(); done = []
        with mock.patch.dict(sys.modules, {"torch": mock.MagicMock(), "diffusers": d, "transformers": tr}), mock.patch.object(self.c, "ground", lambda im: np.tile(np.linspace(.1, 3, 90)[:, None], (1, 160))), mock.patch.object(self.c, "clip", lambda F, j: done.append((F, j["out"]))): e.up(); self.assertEqual(e.go([j]), [j["out"]])
        self.assertEqual([made[0][q][1] for q in ("transformer", "transformer_2")], [f"/m/vace/{q}_noise_model/diffusion_pytorch_model.safetensors" for q in ("high", "low")]); self.assertEqual(made[0]["boundary_ratio"], .875)
        self.assertTrue(all(any(path.startswith("/m/" + to) for _, _, to in self.c.MODELS) for _, path, _ in got[:-1])); k = got[-1]; self.assertEqual([round(np.array(q).mean()) for q in k["mask"]], [0, 0] + [255] * (n - 4) + [0, 0]); self.assertEqual([round(np.array(k["video"][q]).mean()) for q in (0, 1, -2, -1)], [200, 200, 90, 90]); self.assertEqual(done, [("the take", j["out"])])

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
