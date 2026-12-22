import copy, json, os, shutil, subprocess, tempfile, unittest
from unittest import mock
import cv2
import numpy as np
from director import ROOT, brief, checks, cut, film, picture, sound, takes, watch
from director.spend import Book
from tests.test_brief import GOOD
from tests.test_spend import DAY, plan

FF = shutil.which("ffmpeg")
SHOTS = {"style": "Film still, 35mm.", "world": {"tower": "one colossal black tower split down the middle"}, "max_chars": 1000, "seconds": [3, 15],
         "price": {"currency": "USD", "unit_price": "0.07", "price_source": "list", "priced_on": "2026-12-22"},
         "takes": [{"id": "storm", "shot": "A figure faces {tower}.", "seconds": 4}, {"id": "dawn", "shot": "Sunrise behind {tower}.", "seconds": 5}]}


def clip(path, seconds, fps=24, size="64x36", src="testsrc2", audio=True):
    a = ["-f", "lavfi", "-i", f"sine=440:duration={seconds}"] if audio else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size={size}:rate={fps}:duration={seconds}", *a,
                    "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", path], check=True)


class Takes(unittest.TestCase):
    def test_the_world_is_said_the_same_way_every_time(self):
        a, b = takes.compile_(SHOTS)
        for p in (a, b):
            self.assertIn(SHOTS["world"]["tower"], p["prompt"])
            self.assertTrue(p["prompt"].startswith("Film still, 35mm.") and p["prompt"].endswith(takes.ALWAYS))

    def test_the_plan_can_be_quoted(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(Book(os.path.join(d, "b.json")).quote(takes.plan(SHOTS), DAY)["total"], "0.63")

    def test_faults(self):
        for change, text in (({"style": ""}, "style"), ({"max_chars": 50}, "the model takes 50"), ({"seconds": [5, 9]}, "from 5 to 9"),
                             ({"world": {}}, "{tower} is not in the world"), ({"world": {**SHOTS["world"], "ship": "x"}}, "ship is in no shot"), ({"takes": []}, "no takes")):
            with self.assertRaises(ValueError) as e:
                takes.compile_({**SHOTS, **change})
            self.assertIn(text, str(e.exception))


@unittest.skipUnless(FF, "needs ffmpeg")
class Receive(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.d = d.name; self.m = os.path.join(self.d, "media"); self.c = os.path.join(self.d, "x.mp4")
        clip(self.c, 1)

    def test_only_what_the_guard_let_through(self):
        b = Book(os.path.join(self.d, "b.json")); b.quote(plan(("storm", 1, "1")), DAY); b.approve("1", "O", "yes")
        with self.assertRaisesRegex(ValueError, "never let this job through"):
            takes.receive(self.m, "storm", self.c, 1, b)
        b.reserve("storm")
        r = takes.receive(self.m, "storm", self.c, 1, b)
        self.assertEqual((r["frames"], r["sound"]), (24, True))
        self.assertEqual(takes.find(self.m, "storm")["path"], os.path.join(self.m, "storm.mp4"))

    def test_a_short_clip_and_a_changed_file(self):
        with self.assertRaisesRegex(ValueError, "2 s was ordered"):
            takes.receive(self.m, "a", self.c, 2, source="test")
        takes.receive(self.m, "a", self.c, 1, source="test")
        with open(os.path.join(self.m, "a.mp4"), "ab") as f:
            f.write(b"x")
        with self.assertRaisesRegex(ValueError, "not the file that was received"):
            takes.find(self.m, "a")

    def test_not_a_video(self):
        p = os.path.join(self.d, "y.mp4")
        with open(p, "w") as f:
            f.write("no")
        with self.assertRaisesRegex(ValueError, "not a video"):
            takes.receive(self.m, "a", p, source="test")


class Picture(unittest.TestCase):
    def test_fit_places_the_crop(self):
        img = np.zeros((100, 100, 3), np.uint8); img[:20] = 255
        self.assertGreater(picture.fit(img, 50, 10, 0).mean(), 240)
        self.assertLess(picture.fit(img, 50, 10, 1).mean(), 5)

    def test_enlarging_keeps_the_middle_in_the_middle(self):
        img = np.zeros((36, 64, 3), np.uint8); img[16:20, 30:34] = 255
        for z in (1, 1.5):
            y, x = np.nonzero(picture.fit(img, 256, 144, .5, z)[..., 0] > 128)
            self.assertAlmostEqual(y.mean(), 71.5, delta=.6); self.assertAlmostEqual(x.mean(), 127.5, delta=.6)

    def test_a_long_title_shrinks_to_fit(self):
        a = picture.lettering("WHAT IF THEY CAME TOGETHER AFTER ALL THIS TIME?", 400, 170, .3, "#ffffff", .1)
        ink = np.flatnonzero((a[..., :3].max(2) > 100).any(0))
        self.assertGreater(ink[0], 15); self.assertLess(ink[-1], 385)

    def test_a_title_shows_only_in_its_time(self):
        q = [{"text": "GROK.", "at": 1, "to": 2}]
        for t, seen in ((.9, False), (1.5, True), (2, False)):
            img = np.zeros((170, 400, 3), np.uint8); picture.titles(img, t, q)
            self.assertEqual(img.any(), seen, t)

    def test_the_look_is_the_same_each_time_and_its_grain_moves(self):
        look, img = picture.Look(96, 54, None), np.full((54, 96, 3), 120, np.uint8)
        self.assertTrue(np.array_equal(look(img, 3), look(img, 3)))
        self.assertFalse(np.array_equal(look(img, 3), look(img, 4)))


class Marks(unittest.TestCase):
    def test_meant_wrong_and_idle(self):
        f = [{"check": "pop", "t": 2.1}, {"check": "pop", "t": 9}, {"check": "flash", "t": 2.1}]
        marks = [{"check": "pop", "from": 2, "to": 3, "why": "lightning"}, {"check": "pop", "from": 5, "to": 6, "why": "old"}, {"check": "flash", "from": 0, "to": 9, "why": "x"}]
        wrong, meant, idle = checks.sort_out(f, marks)
        self.assertEqual([x["t"] for x in wrong], [9, 2.1])
        self.assertEqual([x["why"] for x in meant], ["lightning"])
        self.assertEqual(len(idle), 2)
        self.assertTrue(checks.validate(marks, 10), "flashing light cannot be marked away")

    def flashing(self, hz, area=1.0, hi=1.0, n=72, fps=24):
        for i in range(n):
            g = np.full((27, 48), .1, np.float32)
            if int(i * hz * 2 / fps) % 2:
                g[:, :int(48 * area)] = hi
            yield g

    def test_flashes(self):
        self.assertTrue(checks.flashes(self.flashing(6), 24))
        self.assertTrue(checks.flashes(self.flashing(4), 24))
        for calm in (self.flashing(2), self.flashing(6, area=.04), self.flashing(6, hi=.2)):
            self.assertEqual(checks.flashes(calm, 24), [])

    def test_two_places_taking_turns_are_not_one_flash(self):
        def turns(hz):
            for i in range(72):
                g = np.full((27, 48), .1, np.float32)
                on = int(i * hz * 2 / 24) % 2
                g[:, :12] = 1 if on else .1
                g[:, 36:] = .1 if on else 1
                yield g
        self.assertEqual(checks.flashes(turns(2), 24), [])
        self.assertTrue(checks.flashes(turns(5), 24))

    def test_a_slow_pulse_and_a_moving_edge_are_not_flashes(self):
        self.assertEqual(checks.flashes([np.full((27, 48), .3 + .2 * np.sin(i / 24 * 2 * np.pi), np.float32) for i in range(96)], 24), [])
        def sweep():
            for i in range(48):
                g = np.zeros((27, 48), np.float32); g[:, :i] = 1; yield g
        self.assertEqual(checks.flashes(sweep(), 24), [])


@unittest.skipUnless(FF, "needs ffmpeg")
class Films(unittest.TestCase):
    """A small film of footage, black and, where a browser is installed, a code scene."""

    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=ROOT, prefix="work-test-"); self.addCleanup(d.cleanup)
        self.d = d.name; self.rel = os.path.basename(d.name)
        story = copy.deepcopy(GOOD); story["length_s"] = 6
        for b in story["beats"]:
            b["seconds"] = 2
        self.story = story
        self.dump("brief.json", story)
        for t, src in (("a", "testsrc2"), ("b", "smptebars")):
            c = os.path.join(self.d, t + ".src.mp4"); clip(c, 3, size="192x108", src=src)
            takes.receive(os.path.join(self.d, "media"), t, c, 3, source="made by ffmpeg")
        self.film = {"title": "T", "slug": "t", "format": "scope", "fps": 24, "brief": f"{self.rel}/brief.json", "media": f"{self.rel}/media",
                     "shots": [{"id": "one", "beat": "storm", "kind": "clip", "take": "a", "duration": 2},
                               {"id": "two", "beat": "meet", "kind": "clip", "take": "b", "duration": 2, "dissolve": .5},
                               {"id": "end", "beat": "dawn", "kind": "black", "duration": 2}],
                     "titles": [{"text": "IMAGINE.", "at": .5, "to": 1.9}, {"text": "WHAT IF THEY CAME TOGETHER?", "at": 2.2, "to": 3.8}, {"text": "FOR EVERYONE.", "at": 4.2, "to": 5.8}]}

    def dump(self, name, obj):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            json.dump(obj, f)
        return p

    def save(self, **k):
        return self.dump("film.json", {**self.film, **k})

    def test_a_good_film_and_its_faults(self):
        self.assertEqual(film.validate(self.film), [])
        shots = self.film["shots"]
        for change, text in (({"titles": self.film["titles"][:2]}, "never says 'for everyone'"), ({"shots": shots[1:] + shots[:1]}, "the brief's beats are"),
                             ({"shots": shots[:2] + [{**shots[2], "duration": 9}]}, "the brief says 6 s"), ({"shots": [{**shots[0], "duration": 2.01}, *shots[1:]]}, "whole number of frames"),
                             ({"brief": "nowhere.json"}, "a film starts from one"), ({"titles": self.film["titles"] + [{"text": "tiny", "at": 0, "to": 1, "size": .04}]}, "tall on a phone"),
                             ({"intended": [{"check": "pop", "from": 0, "to": 1}]}, "say why")):
            errs = film.validate({**self.film, **change})
            self.assertTrue(any(text in e for e in errs), (text, errs))

    def test_nothing_is_drawn_before_the_yes(self):
        p = self.save()
        for f in (lambda: cut.make(p, "preview", os.path.join(self.d, "w")), lambda: cut.stills(p, os.path.join(self.d, "s"))):
            with self.assertRaisesRegex(ValueError, "nobody has approved"):
                f()
        self.assertFalse(os.path.exists(os.path.join(self.d, "s")))

    def test_the_renderer_itself_asks_for_the_yes(self):
        # review of #38: sources() drew code scenes when it was called without make()
        p = self.save(shots=[self.film["shots"][0], {"id": "code", "beat": "meet", "kind": "scene", "scene": "tests/scenes/square.js", "duration": 2}, self.film["shots"][2]])
        f, story = film.read(p), os.path.join(self.d, "brief.json")
        with mock.patch.object(cut.render, "render_shot", return_value={"video": "x.mp4"}) as drawn:
            with self.assertRaisesRegex(ValueError, "nobody has approved"):
                cut.sources(f, "preview", os.path.join(self.d, "w"))
            brief.approve(story, "Owner", "yes")
            self.dump("brief.json", {**self.story, "feeling": "fear"})
            with self.assertRaisesRegex(ValueError, "changed after it was approved"):
                cut.sources(f, "preview", os.path.join(self.d, "w"))
            drawn.assert_not_called()
            brief.approve(story, "Owner", "yes again")
            self.assertEqual(cut.sources(f, "preview", os.path.join(self.d, "w"))["code"], "x.mp4")

    def test_the_cut(self):
        p = self.save()
        brief.approve(os.path.join(self.d, "brief.json"), "Owner", "yes")
        out = cut.make(p, "draft", os.path.join(self.d, "w"))
        self.assertEqual((out["frames"], takes.probe(out["master"])["width"], takes.probe(out["master"])["height"]), (144, 960, 402))
        self.assertEqual(out["checks"]["faults"], [])
        names = cut.stills(p, os.path.join(self.d, "s"))
        self.assertEqual([cv2.imread(n).shape for n in names], [(804, 1920, 3)] * 3)

    def test_not_enough_footage(self):
        brief.approve(os.path.join(self.d, "brief.json"), "Owner", "yes")
        s = self.film["shots"]
        with self.assertRaisesRegex(ValueError, "one: needs frame"):      # 0.6 s in, 2 s long, and half a second more for the dissolve
            cut.make(self.save(shots=[{**s[0], "in": .6}, *s[1:]]), "preview", os.path.join(self.d, "w"))

    def test_a_dissolve_goes_on_with_the_shot_before(self):
        src = lambda s: s["take"] and takes.find(os.path.join(self.d, "media"), s["take"])["path"]
        f = {**self.film, "titles": [], "look": {"grain": 0, "vignette": 0, "contrast": 0}, "shots": self.film["shots"][:2]}
        got = dict(picture.frames(f, "draft", src))
        plain = dict(picture.frames({**f, "shots": [f["shots"][0], {**f["shots"][1], "dissolve": 0}]}, "draft", src))
        mid = got[48].astype(float); new = plain[48].astype(float)
        old = picture.Footage(src(f["shots"][0]), 2.0); want = picture.fit(old.at(0), 960, 402).astype(float) * 12 / 13 + new / 13; old.close()
        self.assertLess(np.abs(mid - want).max(), 2)
        self.assertTrue(np.array_equal(got[60], plain[60]))

    def test_the_sound_of_the_places(self):
        src = {s["id"]: s.get("take") and takes.find(os.path.join(self.d, "media"), s["take"])["path"] for s in self.film["shots"]}
        x = cut.places({**self.film, "shots": [{**self.film["shots"][0], "sound": 0}, *self.film["shots"][1:]]}, src)
        rms = lambda a, b: np.sqrt((x[int(a * sound.SR):int(b * sound.SR)] ** 2).mean())
        self.assertEqual((len(x), rms(0, 2), rms(4, 6)), (6 * sound.SR, 0, 0))
        self.assertAlmostEqual(rms(2.2, 3.8), .044, 2)

    @unittest.skipUnless(shutil.which("node") and os.path.isdir(os.path.join(ROOT, "node_modules", "three")), "needs node and npm ci")
    def test_a_code_scene_beside_footage(self):
        s = self.film["shots"]
        p = self.save(shots=[s[0], {"id": "code", "beat": "meet", "kind": "scene", "scene": "tests/scenes/square.js", "duration": 2}, s[2]], titles=self.film["titles"],
                      look={"grain": 0, "vignette": 0})
        brief.approve(os.path.join(self.d, "brief.json"), "Owner", "yes")
        where = lambda img: np.flatnonzero(img[20, :, 0] > 128).mean() / img.shape[1]
        out = cut.make(p, "preview", os.path.join(self.d, "w"))
        foot = picture.Footage(out["master"])
        self.assertAlmostEqual(where(foot.at(3.0)), .45, 1); foot.close()
        self.assertAlmostEqual(where(cv2.imread(cut.stills(p, os.path.join(self.d, "s"))[1])), (28 / 24) * .4 + .05, 2)


@unittest.skipUnless(FF, "needs ffmpeg")
class Watch(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.p, v = os.path.join(d.name, "pack"), os.path.join(d.name, "v.mp4")
        clip(v, 10); watch.pack(v, self.p); self.v = v

    def votes(self, *over):
        for i, o in enumerate(over):
            with open(os.path.join(self.p, f"ballot-v{i}.json"), "w") as f:
                json.dump({"stopped_at": None, "felt": "awe", "thought": "It could help everyone.", "dull": [], "best": 3, "wrong": [], "again": True, **o}, f)
        return watch.tally(self.p, GOOD)

    def test_the_pack_does_not_give_the_brief_away(self):
        self.assertEqual(sorted(os.listdir(self.p)), ["QUESTIONS.md", "film.mp4", "frames-1.png", "pack.json"])
        with self.assertRaisesRegex(ValueError, "not empty"):
            watch.pack(self.v, self.p)

    def test_verdicts(self):
        self.assertEqual(self.votes({}, {}, {})["verdict"], "show the owner")
        self.assertEqual(self.votes({"stopped_at": 4}, {}, {})["verdict"], "fix")
        self.assertEqual(self.votes({"again": False}, {"again": False}, {})["verdict"], "fix")
        self.assertEqual(self.votes({"stopped_at": 2}, {"stopped_at": 5}, {})["verdict"], "start over")

    def test_the_last_third_nobody_cared_for(self):
        r = self.votes({"dull": [[6.5, 10, "static"]]}, {"dull": [[7, 9.5, "same view"]]}, {})
        self.assertEqual((r["verdict"], r["dull_to_most"]), ("start over", [7, 8, 9]))

    def test_too_few_and_bad_ballots(self):
        with self.assertRaisesRegex(ValueError, "at least 3 viewers"):
            self.votes({}, {})
        for bad in ({"best": 99}, {"again": 1}, {"dull": [[3, 1, "x"]]}, {"extra": 1}, {"wrong": [["x", 1]]}):
            with self.assertRaises(ValueError):
                self.votes({}, {}, bad)
