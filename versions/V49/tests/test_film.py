"""The realistic film section: a plan's faults, its price, the spending guard, the look, the sound and the cut. No model, no network."""
import contextlib, copy, io, json, os, subprocess, sys, tempfile, unittest
import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from film import __main__ as cli, cut, look, make, plan, sound

FILM = plan.load(os.path.join(HERE, "film", "films", "the_winner.json"))


def small():
    return dict(title="T 1", style="photo.", motion="real speed.", budget=2, people={"ann": {"is": "a tall woman", "sheet": "Portrait of {ann}.", "seed": 3}},
                shots=[dict(id="run", why="she comes", first=dict(draw="{ann} runs", see=["ann"], seeds=[1, 2], use=2), move="{ann} runs at us", frames=17, takes=[5, 6])],
                cut=[{"shot": "run", "take": 5, "from": 2, "to": 10, "sound": [{"what": "punch", "frame": 6, "db": -3}]}, {"shot": "run", "take": 6, "from": 0, "to": 8, "fps": 8}], tail=.5)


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

    def test_a_film_above_its_budget_is_refused(self):
        x = copy.deepcopy(FILM); self.assertLess(sum(plan.cost(x).values()), 3); x["budget"] = 1; self.assertTrue(any("more than the budget" in q for q in plan.faults(x)))

    def test_a_person_is_the_same_words_everywhere(self):
        J = plan.start_jobs(small(), "d"); self.assertEqual([j["out"] for j in J], ["d/ann.png", "d/run_1.png", "d/run_2.png"]); self.assertTrue(all("a tall woman" in j["prompt"] and "{" not in j["prompt"] for j in J)); self.assertEqual(J[1]["refs"], ["d/ann.png"])
        T = plan.take_jobs(small(), "d"); self.assertEqual({j["first"] for j in T}, {"d/run_2.png"}); self.assertIn("a tall woman runs at us real speed.", T[0]["prompt"])

    def test_a_take_is_told_who_is_seen_and_what_they_wear(self):
        x = small(); x["shots"][0]["move"] = "She runs at us"; self.assertIn("a tall woman", plan.take_jobs(x, "d")[0]["prompt"])           # the start picture does not show what is under a coat


class Pretend:
    """Stands in for the rented card."""
    def __init__(s, fail=None): s.did = []; s.sent = []; s.fail = fail
    def put(s, paths, folder): s.sent += paths
    def do(s, part, job):
        if job["out"] == s.fail: raise RuntimeError("card lost")
        s.did.append(job["out"])
    def get(s, path, folder):
        with open(os.path.join(folder, os.path.basename(path)), "w") as f: f.write(f"{path} {id(s)}")            # every making gives another file


class Money(unittest.TestCase):
    def test_nothing_starts_without_a_sum_or_above_it(self):
        with tempfile.TemporaryDirectory() as d:
            for spend in (None, .01):
                c = Pretend(); r, o = quiet(make.run, small(), "takes", d, spend, c); self.assertEqual((r, c.did, c.sent), (1, [], [])); self.assertIn("dollars", o)

    def test_what_is_there_is_not_paid_for_twice_and_a_change_is_made_again(self):
        with tempfile.TemporaryDirectory() as d:
            f = small(); c = Pretend(); self.assertEqual(quiet(make.run, f, "start", d, 1, c)[0], 0); self.assertEqual(len(c.did), 3)
            c = Pretend(); quiet(make.run, f, "start", d, 1, c); self.assertEqual(c.did, [])
            c = Pretend(); self.assertEqual(quiet(make.run, f, "takes", d, 1, c)[0], 0); self.assertEqual((c.did, c.sent), (["t-1/run.5.mp4", "t-1/run.6.mp4"], ["t-1/run_2.png"]))
            f["shots"][0]["first"]["use"] = 1; c = Pretend(); quiet(make.run, f, "takes", d, 1, c); self.assertEqual((len(c.did), c.sent), (2, ["t-1/run_1.png"]))
            f["shots"][0]["takes"] = [5, 6, 7]; c = Pretend(); quiet(make.run, f, "takes", d, 1, c); self.assertEqual(c.did, ["t-1/run.7.mp4"])

    def test_what_was_paid_for_is_kept_when_the_card_is_lost(self):
        with tempfile.TemporaryDirectory() as d:
            open(d + "/run_2.png", "w").close(); c = Pretend(fail="t-1/run.6.mp4")
            with self.assertRaises(RuntimeError): quiet(make.run, small(), "takes", d, 1, c)
            c = Pretend(); quiet(make.run, small(), "takes", d, 1, c); self.assertEqual(c.did, ["t-1/run.6.mp4"])

    def test_a_picture_painted_again_under_its_name_makes_what_follows_again(self):
        with tempfile.TemporaryDirectory() as d:
            f = small(); go = lambda part: (lambda c: (quiet(make.run, f, part, d, 1, c), c.did)[1])(Pretend())
            self.assertEqual([len(go(q)) for q in ("start", "takes", "finish", "start", "takes", "finish")], [3, 2, 2, 0, 0, 0])
            f["people"]["ann"]["sheet"] = "Another portrait of {ann}."; self.assertEqual(go("start"), ["t-1/ann.png", "t-1/run_1.png", "t-1/run_2.png"])      # the portrait, and all that was painted from it
            self.assertEqual([len(go(q)) for q in ("takes", "finish", "start", "takes", "finish")], [2, 2, 0, 0, 0])

    def test_a_picture_put_there_by_hand_stays(self):
        with tempfile.TemporaryDirectory() as d:
            open(d + "/run_2.png", "w").close(); c = Pretend(); quiet(make.run, small(), "start", d, 1, c); self.assertEqual(c.did, ["t-1/ann.png", "t-1/run_1.png"])

    def test_a_missing_start_picture_stops_before_the_card_is_rented(self):
        with tempfile.TemporaryDirectory() as d: c = Pretend(); r, o = quiet(make.run, small(), "takes", d, 1, c); self.assertEqual((r, c.did), (1, [])); self.assertIn("run_2.png", o)

    def test_the_command_refuses_a_sum_that_is_none(self): self.assertEqual(quiet(cli.main, ["start", "x.json", "d", "--spend"])[0], 2)


class Look(unittest.TestCase):
    def test_a_still_a_camera_move_and_a_moving_man_are_told_apart(self):
        g = np.random.default_rng(1); big = cv2.resize(g.integers(30, 230, (30, 50, 3), np.uint8), (720, 432), interpolation=cv2.INTER_CUBIC); man = cv2.resize(g.integers(30, 230, (12, 8, 3), np.uint8), (130, 220), interpolation=cv2.INTER_CUBIC)
        still, slide, walk = [], [], []
        for k in range(17): still.append(big[50:290, 60:480].copy()); slide.append(big[50:290, 60 + 4 * k:480 + 4 * k].copy()); w = big[50:290, 60:480].copy(); w[10:230, 20 + 12 * k:150 + 12 * k] = man; walk.append(w)
        with tempfile.TemporaryDirectory() as d:
            R = []
            for n, F in (("a", still), ("b", slide), ("c", walk)): write(f"{d}/{n}.mp4", F); R.append(look.moving(f"{d}/{n}.mp4"))
        self.assertLess(R[0]["moves"], .02); self.assertLess(R[1]["moves"], .08); self.assertGreater(R[2]["moves"], .2); self.assertEqual(R[0]["still"], 1); self.assertLess(R[2]["still"], .1)


class Sound(unittest.TestCase):
    def test_every_sound_can_be_made(self):
        for n, (f, *_) in sound.WHAT.items(): x = f(3); self.assertTrue(np.isfinite(x).all(), n); self.assertAlmostEqual(np.abs(x).max(), 1, delta=.02, msg=n)

    def test_a_sound_stays_on_its_picture_when_the_cut_moves(self):
        f = small(); self.assertAlmostEqual(sound.cues(f)[0][0], 4 / 16); f["cut"][0]["from"] = 4; self.assertAlmostEqual(sound.cues(f)[0][0], 2 / 16); f["cut"][0]["fps"] = 8; self.assertAlmostEqual(sound.cues(f)[0][0], 2 / 8)
        f = small(); f["cut"][0]["from"] = 7; self.assertEqual(sound.cues(f), []); f["cut"][0].update({"from": 2, "to": 5}); self.assertEqual(sound.cues(f), [])       # its picture was cut away
        g = small(); g["cut"].reverse(); self.assertAlmostEqual(sound.cues(g)[0][0], plan.length(g["cut"][0]) / 24 + 4 / 16)


class Cut(unittest.TestCase):
    def test_a_small_film_from_plan_to_file(self):
        f = small(); g = np.random.default_rng(0); big = cv2.resize(g.integers(0, 255, (16, 40, 3), np.uint8), (640, 144))
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [big[:, 8 * k:256 + 8 * k].copy() for k in range(17)])
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); n = plan.length(f["cut"][0]) + plan.length(f["cut"][1]); self.assertEqual((plan.length(f["cut"][0]), plan.length(f["cut"][1])), (13, 25)); self.assertEqual(r["starts"], [0, .54])
            s = {x["codec_type"]: x for x in json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", d + "/o.mp4"], capture_output=True, text=True).stdout)["streams"]}
            self.assertEqual(set(s), {"audio", "video"}); self.assertEqual(int(s["video"]["nb_frames"]), n + 12); F = look.frames(d + "/o.mp4"); self.assertGreater(F[n - 1].mean(), 40); self.assertLess(F[n + 1].mean(), 3)

    def test_a_finished_clip_is_used_only_for_the_cut_it_was_made_for(self):
        f = small(); black, white = np.zeros((144, 256, 3), np.uint8), np.full((144, 256, 3), 255, np.uint8)

        class Card(Pretend):
            def get(s, path, folder): write(os.path.join(folder, os.path.basename(path)), [white] * (13 if "cut1" in path else 25), 24)
        with tempfile.TemporaryDirectory() as d:
            for q in (5, 6): write(f"{d}/run.{q}.mp4", [black] * 17)
            quiet(make.run, f, "finish", d, 1, Card()); of = lambda k: cut.clip(f, k, d)[0].mean()
            self.assertGreater(of(0), 250); self.assertGreater(of(1), 250); f["cut"][0].update({"from": 4, "to": 12}); self.assertLess(of(0), 5); self.assertGreater(of(1), 250)      # as long as before, but another part
            f["cut"][0].update({"from": 2, "to": 10}); self.assertGreater(of(0), 250); write(f"{d}/run.5.mp4", [black + 9] * 17); self.assertLess(of(0), 20)                          # the take was made again
            r = cut.film(f, d, d + "/o.mp4", (256, 144)); self.assertEqual(r["not finished"], [1])
            write(f"{d}/cut2.mp4", [white] * 5, 24)
            with self.assertRaisesRegex(ValueError, "run finish again"): cut.film(f, d, d + "/p.mp4", (256, 144))
            self.assertFalse(os.path.exists(d + "/p.mp4"))


if __name__ == "__main__": unittest.main()
