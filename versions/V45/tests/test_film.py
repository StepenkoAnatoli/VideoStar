import copy, json, multiprocessing, os, subprocess, tempfile, time, unittest
from unittest import mock
import cv2
import numpy as np
from director import ROOT, brief, checks, cut, film, picture, sound, takes, watch
from director.spend import Book
from director.files import load
from tests import MEDIA, can_render
from tests.test_brief import GOOD
from tests.test_spend import DAY, plan

SHOTS = {"style": "Film still, 35mm.", "world": {"tower": "one colossal black tower split down the middle"}, "max_chars": 1000, "seconds": [3, 15],
         "price": {"currency": "USD", "unit_price": "0.07", "price_source": "list", "priced_on": "2026-12-22"},
         "takes": [{"id": "storm", "shot": "A figure faces {tower}.", "seconds": 4}, {"id": "dawn", "shot": "Sunrise behind {tower}.", "seconds": 5}]}


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def clip(path, seconds, fps=24, size="64x36", src="testsrc2", audio=True):
    a = ["-f", "lavfi", "-i", f"sine=440:duration={seconds}"] if audio else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}=size={size}:rate={fps}:duration={seconds}", *a,
                    "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", path], check=True)


def _yes(path, words):
    return brief.approve(path, "Owner", words, brief.code(load(path)))


def _receive(media, take, path, both):
    real = takes.sha256
    takes.sha256 = lambda p: (real(p), time.sleep(0.3))[0]       # long enough for the other to come in
    both.wait(20)
    takes.receive(media, take, path, source="test")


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
                             ({"world": {}}, "{tower} is not in the world"),
                             ({"takes": SHOTS["takes"] + [{"id": "x", "shot": "{Tower} again", "seconds": 4}]}, "a brace is left"),
                             ({"world": {**SHOTS["world"], "gap": "a gap in {tower}"}, "takes": [{"id": "x", "shot": "{gap}, {tower}", "seconds": 4}]}, "gap has a brace"), ({"world": {**SHOTS["world"], "ship": "x"}}, "ship is in no shot"), ({"takes": []}, "no takes")):
            with self.assertRaises(ValueError) as e:
                takes.compile_({**SHOTS, **change})
            self.assertIn(text, str(e.exception))


@unittest.skipUnless(MEDIA, "needs ffmpeg and ffprobe")
class Receive(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.d = d.name; self.m = os.path.join(self.d, "media"); self.c = os.path.join(self.d, "x.mp4")
        clip(self.c, 1)

    def test_only_what_the_guard_let_through(self):
        b = Book(os.path.join(self.d, "b.json"), DAY); b.quote(plan(("storm", 1, "1")), DAY); b.approve("1", "O", "yes")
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

    def test_the_book_knows_the_length_that_was_ordered(self):
        # break test of f7746b8: without --seconds a 1 s clip was taken for a 4 s order
        b = Book(os.path.join(self.d, "b.json"), DAY); b.quote(takes.plan(SHOTS), DAY); b.approve("1", "O", "yes"); b.reserve("storm")
        with self.assertRaisesRegex(ValueError, "4 s was ordered"):
            takes.receive(self.m, "storm", self.c, None, b)
        p = Book(os.path.join(self.d, "c.json"), DAY); p.quote(plan(("storm", 1, "1")), DAY); p.approve("1", "O", "yes"); p.reserve("storm")
        with self.assertRaisesRegex(ValueError, "how many seconds"):
            takes.receive(self.m, "storm", self.c, None, p)

    def test_the_ordered_length_cannot_be_talked_down(self):
        # review of 6ef5fcb: want_s=1 went over the book's 4 s
        b = Book(os.path.join(self.d, "b.json"), DAY); b.quote(takes.plan(SHOTS), DAY); b.approve("1", "O", "yes"); b.reserve("storm")
        for want in (1, 3.9, 5):
            with self.assertRaisesRegex(ValueError, "the book says 4 s"):
                takes.receive(self.m, "storm", self.c, want, b)
        p = Book(os.path.join(self.d, "c.json"), DAY); p.quote(plan(("storm", 1, "1")), DAY); p.approve("1", "O", "yes"); p.reserve("storm")
        for want in (0, -1, float("nan"), float("inf"), 1e300, True, "1"):
            for k in ({"book": p}, {"source": "a phone"}):
                with self.assertRaisesRegex(ValueError, "positive number of seconds"):
                    takes.receive(self.m, "storm", self.c, want, **k)
        long = os.path.join(self.d, "long.mp4"); clip(long, 4)
        self.assertEqual(takes.receive(self.m, "storm", long, 4, b)["seconds"], 4)

    def test_two_clips_received_at_once_are_both_recorded(self):
        both = multiprocessing.Barrier(2)
        ps = [multiprocessing.Process(target=_receive, args=(self.m, t, self.c, both)) for t in "ab"]
        [p.start() for p in ps]; [p.join() for p in ps]
        self.assertEqual(sorted(load(os.path.join(self.m, "media.json"))), ["a", "b"])

    def test_frames_that_cannot_be_shown_are_not_counted(self):
        long, cut_ = os.path.join(self.d, "l.mp4"), os.path.join(self.d, "t.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=size=64x36:rate=24:duration=6", "-c:v", "libx264", "-g", "48", "-pix_fmt", "yuv420p", long)
        ff("-ss", "1.5", "-i", long, "-c", "copy", cut_)          # keeps the frames from the key frame on, hidden
        foot, n = picture.Footage(cut_), 0
        while foot.cap.read()[0]:
            n += 1
        foot.close()
        self.assertEqual(takes.probe(cut_)["frames"], n)
        with self.assertRaisesRegex(ValueError, "6 s was ordered"):
            takes.receive(self.m, "a", cut_, 6, source="test")

    def test_an_uneven_frame_rate_is_refused(self):
        p = os.path.join(self.d, "v.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=size=64x36:rate=30:duration=4", "-vf", "select='lt(t,2)+gte(t,2)*not(mod(n,3))'", "-fps_mode", "vfr",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", p)
        with self.assertRaisesRegex(ValueError, "uneven times"):
            takes.receive(self.m, "a", p, source="a phone")
        for rate in ("24000/1001", "25", "30", "60"):
            clip(p, 3, fps=rate)
            takes.receive(self.m, "a", p, 3, source="test")

    def test_a_hole_at_the_very_end_is_not_an_uneven_rate(self):
        # break test of c1d9323: trimming by copying drops a few of the last frames that others lean on
        whole, n = os.path.join(self.d, "w.mp4"), 0
        ff("-f", "lavfi", "-i", "testsrc2=size=64x36:rate=24:duration=8", "-c:v", "libx264", "-bf", "3", "-pix_fmt", "yuv420p", whole)
        for at in ("1.1", "1.3", "1.7", "2.0", "2.45"):
            t = os.path.join(self.d, "t.mp4"); ff("-ss", at, "-i", whole, "-c", "copy", "-t", "4", t)
            takes.receive(self.m, "a", t, source="me")
        with mock.patch.object(takes, "_shown", lambda p: (24.0, [i / 24 for i in range(589)] + [29.55 + i / 24 for i in range(11)])):
            self.assertEqual(takes._steady("x"), 589, "five seconds missing before the last half second")

    def test_frames_after_a_hole_near_the_end_are_not_used(self):
        # review of b889311: four frames missing near the end passed, and the picture ran ahead of the sound
        late = [i / 24 for i in range(590)] + [(i + 4) / 24 for i in range(590, 600)]
        with mock.patch.object(takes, "_shown", lambda p: (24.0, late)):
            self.assertEqual(takes._steady("x"), 590)
            r = takes.receive(self.m, "a", self.c, source="me")
            self.assertEqual((r["frames"], r["seconds"]), (590, round(590 / 24, 4)))
            with self.assertRaisesRegex(ValueError, "25 s was ordered"):
                takes.receive(self.m, "a", self.c, 25, source="me")
        with mock.patch.object(takes, "_shown", lambda p: (24.0, [i / 24 for i in range(300)] + [(i + 4) / 24 for i in range(300, 600)])):
            with self.assertRaisesRegex(ValueError, "uneven times"):
                takes.receive(self.m, "a", self.c, source="me")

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

    def test_a_title_can_come_in_at_once(self):
        img = np.zeros((170, 400, 3), np.uint8); picture.titles(img, 1, [{"text": "GROK.", "at": 1, "to": 2, "fade": 0}])
        self.assertTrue(img.any())

    def test_letters_the_font_has(self):
        self.assertEqual(picture.missing("Grok: \"what, if?\" 100% – é @you"), "")
        self.assertEqual(picture.missing("ДА ok"), "АД")
        self.assertEqual(picture.missing("Cafe\u0301"), "")               # an accent typed apart is joined first
        self.assertTrue(np.array_equal(picture.lettering("CAFE\u0301", 960, 402, .11, "#ffffff", .1), picture.lettering("CAFÉ", 960, 402, .11, "#ffffff", .1)))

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

    def test_a_strobe_of_any_rhythm(self):
        # break test of f7746b8: one frame light and two dark, 8 flashes a second at 24 fps, was not seen.
        # Four flashes are eight turns, and the shortest way from the first to the eighth is three rounds and one more part.
        for fps in (24, 25, 30, 50, 60):
            for on in range(1, 13):
                for off in range(1, 13):
                    got = checks.flashes((np.full((27, 48), 1 if i % (on + off) < on else .1, np.float32) for i in range(fps * 3)), fps)
                    self.assertEqual(bool(got), 3 * (on + off) + min(on, off) < fps, (fps, on, off))

    @unittest.skipUnless(MEDIA, "needs ffmpeg and ffprobe")
    def test_colored_flashes(self):
        # whole-repo review: the check looked at a grey picture, where pure red is nearly black
        W, K, R, G, B, D = (255,) * 3, (0,) * 3, (255, 0, 0), (0, 255, 0), (0, 0, 255), (150, 0, 0)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.mp4")
            for a, b, hz, bad in ((W, K, 5, True), (R, K, 5, True), (R, K, 15, True), (R, B, 5, True), (R, G, 5, True), (R, W, 5, True), (D, K, 5, True),
                                  (R, (200, 0, 0), 5, True), (R, K, 2, False), ((90, 90, 90), (80, 80, 80), 5, False), ((60, 0, 0), K, 5, False), ((255, 120, 0), (253, 121, 3), 5, False)):
                on = lambda i: int(i * hz * 2 / 30) % 2
                raw = b"".join(np.full((90, 160, 3), a if on(i) else b, np.uint8).tobytes() for i in range(60))
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "160x90", "-r", "30", "-i", "-",
                                "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", p], input=raw, check=True)
                self.assertEqual(bool(checks.flashes(checks.small(p), 30)), bad, (a, b, hz))

    def test_a_steady_red_on_the_edge_of_saturated_is_not_a_flash(self):
        # break test of cf4fc69: one step of green, invisible, was called a danger
        red = lambda g, b=40, r=200: np.full((27, 48, 3), (b, g, r), np.float32) / 255
        for a, b in ((98, 99), (96, 102), (90, 110)):
            self.assertEqual(checks.flashes([red(a if i // 2 % 2 else b) for i in range(48)], 24), [], (a, b))
        self.assertTrue(checks.flashes([red(20) if i // 2 % 2 else red(150) for i in range(48)], 24))       # to and from a saturated red
        self.assertTrue(checks.flashes([red(0, 0, 150) if i // 2 % 2 else red(0, 0, 0) for i in range(48)], 24))

    @unittest.skipUnless(MEDIA, "needs ffmpeg and ffprobe")
    def test_fine_stripes_that_strobe(self):
        # their light adds up in linear light; averaged as stored, a third of the picture in white was missed
        img = np.zeros((540, 960, 3), np.uint8); img[:, np.arange(960) % 10 < 3] = 255
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "960x540", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "4",
                            "-pix_fmt", "yuv420p", p], input=b"".join((img if i % 3 == 0 else img * 0).tobytes() for i in range(48)), check=True)
            self.assertTrue(checks.flashes(checks.small(p), 24))

    def test_stripes_that_swap_light_and_dark(self):
        # review of b302a64: made small, every cell held as much white as black before and after the swap.
        # WCAG leaves out balanced patterns finer than 0.1 degree, a hundredth of the area it looks at: 1/300 of the width.
        w, h = 1920, 1080
        def seen(wide, frames, color=(255, 255, 255), check=False, rows=False):
            y, x = np.mgrid[:h, :w]
            on = ((y if rows else x) // wide + (y // wide if check else 0)) % 2 == 0
            a, b = np.zeros((h, w, 3), np.uint8), np.zeros((h, w, 3), np.uint8); a[on] = color; b[~on] = color
            return bool(checks.flashes((checks.shrink(a if i // frames % 2 else b) for i in range(36)), 24))
        for wide in (7, 8, 10, 13, 20, 33, 40, 64):
            self.assertTrue(seen(wide, 3), wide)
        self.assertTrue(seen(10, 3, rows=True) and seen(10, 3, check=True) and seen(10, 3, color=(0, 0, 255)))
        for wide in (10, 64, 200):
            self.assertFalse(seen(wide, 9), f"{wide}: less than three flashes a second")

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


@unittest.skipUnless(MEDIA, "needs ffmpeg and ffprobe")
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
                     "titles": [{"text": "Imagine.", "at": .5, "to": 1.9}, {"text": "What if they came together?", "at": 2.02, "to": 3.98}, {"text": "For everyone.", "at": 4.2, "to": 5.8}]}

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
                             ({"titles": self.film["titles"] + [{"text": "WHAT IF THE BEST MINDS CAME TOGETHER TO BUILD IT FOR ALL OF US?", "at": 0, "to": 1}]}, "as drawn"),
                             ({"titles": self.film["titles"] + [{"text": "ДЛЯ ВСЕХ", "at": 0, "to": 1}]}, "the font has no"),
                             ({"titles": [{**t, "color": "white"} for t in self.film["titles"]]}, "#rrggbb"),
                             ({"titles": self.film["titles"] + [{"text": "X", "at": 0, "to": 1, "fade": "0"}]}, "must be from"),
                             *(({"titles": self.film["titles"] + [{"text": t, "at": 0, "to": 1}]}, "one line") for t in ("Two\nlines", "A\tB", "A\u00a0B")),
                             ({"titles": self.film["titles"] + [{"text": "X", "at": 0, "to": 1, "tracking": -.5}]}, "must be from"),
                             ({"titles": self.film["titles"] + [{"text": "HELLO", "at": 1.01, "to": 1.02, "size": .2}]}, "too short to read"),
                             ({"titles": self.film["titles"] + [{"text": "One two three four five six", "at": 0, "to": 1.5}]}, "too short to read"),
                             ({"titles": self.film["titles"] + [{"text": "HELLO", "at": 0, "to": 1, "fade": 5}]}, "too short to read"),
                             *(({"titles": self.film["titles"] + [{"text": "Quay Å", "at": 0, "to": 5, "y": y}]}, "outside the picture") for y in (0, .03, .97, 1)),
                             *(({"titles": self.film["titles"] + [{"text": "Quay", "at": 0, "to": 5, "y": y}]}, "y must be from 0 to 1") for y in (-.1, 2, 900, float("nan"))),
                             ({"intended": [{"check": "pop", "from": 0, "to": 1}]}, "say why")):
            errs = film.validate({**self.film, **change})
            self.assertTrue(any(text in e for e in errs), (text, errs))

    def test_a_film_that_leaves_out_its_clips_sound_says_so(self):
        # break test of c1d9323: with no sound file the film was silent, with 0 faults
        p = self.save()
        _yes(os.path.join(self.d, "brief.json"), "yes")
        out = cut.make(p, "preview", os.path.join(self.d, "w"))
        self.assertEqual([(f["check"], f["severity"]) for f in out["checks"]["faults"]], [("silent", 2)])
        self.assertIn("one, two", out["checks"]["faults"][0]["message"])

    def test_sound_and_picture_of_a_trimmed_clip_stay_together(self):
        # break test of c1d9323: a clip trimmed by copying starts with sound, and its picture 0.7 s later
        whole, media = os.path.join(self.d, "whole.mp4"), os.path.join(self.d, "media")
        ff("-f", "lavfi", "-i", "color=black:size=64x36:rate=24:duration=8", "-f", "lavfi", "-i", "sine=440:duration=8",
           "-vf", "drawbox=color=white:t=fill:enable='gte(t,4)'", "-af", "volume=0:enable='lt(t,4)'", "-c:v", "libx264", "-g", "48", "-bf", "0", "-pix_fmt", "yuv420p", whole)
        slow = os.path.join(self.d, "slow.mp4")             # no whole picture for a while: the first packets show nothing
        ff("-i", whole, "-c:a", "copy", "-c:v", "libx264", "-x264-params", "intra-refresh=1:keyint=48", "-bf", "0", slow)
        for i, args in enumerate((["-i", whole, "-ss", "1.3"], ["-ss", "1.3", "-i", whole], ["-i", whole], ["-i", slow, "-ss", "1.3"])):
            t = os.path.join(self.d, f"t{i}.mp4"); ff(*args, "-c", "copy", t)
            r = takes.receive(media, f"t{i}", t, source="me")
            n = min(r["frames"], 24 * 5)
            f = {"fps": 24, "media": f"{self.rel}/media", "shots": [{"id": "a", "kind": "clip", "take": f"t{i}", "duration": n / 24}]}
            foot = picture.Footage(takes.find(media, f"t{i}")["path"])
            white = next(k for k in range(n) if foot.at(k / 24).mean() > 128) / 24; foot.close()
            tone = np.flatnonzero(np.abs(cut.places(f, {"a": t})).max(1) > .01)[0] / sound.SR
            self.assertAlmostEqual(white, tone, delta=.06, msg=args)

    def test_a_title_the_check_allows_is_drawn_whole(self):
        w, h = 960, 402
        for text, size in (("Quay Å", .11), ("GROK.", .3), ("jÅg", .5)):
            ok = [y / 100 for y in range(101) if not picture.outside(text, w, h, size, .12, y / 100)]
            self.assertTrue(ok)
            for y in (ok[0], ok[-1]):
                big = np.zeros((h * 3, w, 3), np.uint8)                       # the same title with room above and below
                picture.titles(big, 5, [{"text": text, "at": 0, "to": 9, "size": size / 3, "y": (1 + y) / 3, "tracking": .12}])
                ink = np.flatnonzero((big > 60).any((1, 2)))
                self.assertGreaterEqual(ink[0], h - 1, (text, y)); self.assertLessEqual(ink[-1], 2 * h, (text, y))
            self.assertLess(ok[0], .5 - 0 if size == .5 else .3)

    def test_the_edge_a_title_may_reach_to_the_pixel(self):
        # review of 9c8fdd7: the check measures the font, the picture draws a scaled strip; they must agree
        w, h, size, draw = 960, 402, .12, picture.lettering
        with mock.patch.object(picture, "lettering", lambda t, ww, hh, s, c, k: draw(t, ww, h, size, c, k)):
            for row in [*range(10, 60), *range(h - 60, h - 10)]:
                big = np.zeros((h * 3, w, 3), np.uint8)
                picture.titles(big, 5, [{"text": "Quay Å", "at": 0, "to": 9, "y": (row + h) / (3 * h)}])
                ink = np.flatnonzero((big > 90).any((1, 2))) - h
                over = max(-ink[0], ink[-1] - (h - 1))
                self.assertEqual(picture.outside("Quay Å", w, h, size, .12, row / h), over > 0, (row, over)) if abs(over) > 2 else None

    def test_the_film_says_nothing_the_owner_did_not_see(self):
        # whole-repo review, found twice: words added after the yes were drawn and spoken
        add = lambda t: {**self.film, "titles": self.film["titles"] + [{"text": t, "at": 4.2, "to": 5.8, "y": .3}]}
        for t in ("BUY GROK NOW.", "FOR EVERYONE NOW.", "EVERYONE FOR"):
            self.assertTrue(any("not in the brief" in e for e in film.validate(add(t))), t)
        self.assertEqual(film.validate(add("For everyone.")), [])
        self.dump("sound.json", {"duration": 6, "script": {"lines": [{"id": "a", "text": "Trust me.", "at": 1, "by": 2}]}})
        self.assertTrue(any("'Trust me.' is not in the brief" in e for e in film.validate({**self.film, "sound": f"{self.rel}/sound.json"})))
        self.dump("brief.json", {**self.story, "also": ["Trust me."]})
        self.assertEqual(film.validate({**self.film, "sound": f"{self.rel}/sound.json"}), [])

    def test_only_whole_lines_of_the_brief_may_be_shown_alone(self):
        # reviews of c29f8ee and d79872b: "Buy Grok." passed from "We should not buy Grok.", and "Smith." from "Never trust Dr. Smith."
        def refused(text, title):
            self.dump("brief.json", {**self.story, "also": [text]})
            errs = film.validate({**self.film, "titles": self.film["titles"] + [{"text": title, "at": 4.2, "to": 5.8, "y": .3}]})
            self.assertFalse([e for e in errs if e.startswith("brief:")], text)
            return any("not in the brief" in e for e in errs)
        for text, title in (("We should not own Grok.", "Own Grok."), ("We should not, ever, own Grok", "Own Grok"), ("We should not... own Grok", "Own Grok"),
                            ("Nobody says: own Grok", "Own Grok"), ("Never trust Dr. Smith.", "Smith."), ("It is false. Grok is best.", "Grok is best."),
                            ("Not at 3 p.m. Never!", "Never"), ("One line\nTwo lines", "line two"), ("One line\nTwo\nThree", "One line three")):
            self.assertTrue(refused(text, title), (text, title))
        for text, title in (("Never trust Dr. Smith.", "Never trust Dr. Smith."), ("Not promised.\nProven.", "Proven."), ("Not promised.\nProven.", "Not promised. Proven."),
                            ("One\n\n Two \nThree", "Two Three")):
            self.assertFalse(refused(text, title), (text, title))

    def test_signs_that_change_the_message_must_match(self):
        # break test of cf4fc69: only letters and digits were compared
        def ok(line, title):
            self.dump("brief.json", {**self.story, "also": [line]})
            self.dump("sound.json", {"duration": 6, "script": {"lines": [{"id": "a", "text": title, "at": 1, "by": 2}]}})
            return not any("not in the brief" in e for e in film.validate({**self.film, "sound": f"{self.rel}/sound.json"}))
        for a, b in (("Costs down 20%", "Costs down $20"), ("Sales +20%", "Sales -20%"), ("Grok > GPT", "Grok < GPT"), ("$5", "5%"), ("Is it safe?", "Is it safe!"),
                     ("@someone", "@someone_"), ("@someone", "someone"), ("It is 3.5", "It is 35"), ("दिन", "दान"), ("?", "!"),
                     # review of b302a64: a minus set apart from its number was taken for a pause; the rest is the same mistake with other signs
                     ("Change: - 20%", "Change: 20%"), ("Change: − 20%", "Change: 20%"), ("Change – $20", "Change $20"), ("Change: - twenty", "Change: twenty"), ("- 20%", "20%"),
                     ("5 - three", "5 three"), ("Only .5% fees", "Only 5% fees"), ("Profit (20%)", "Profit 20%"), ("Profit ($20)", "Profit $20"), ("a != b", "a = b"),
                     # review of f96ff31: three more ways round. No sign is guessed to be only a pause any more
                     ("A − B", "A B"), ("A - B", "A B"), ("Profit ( 20%)", "Profit 20%"), ("Profit (20% )", "Profit 20%"), ("Balance - twenty dollars", "Balance twenty dollars"),
                     ("Balance – twenty", "Balance twenty"), ("No. Grok wins", "No Grok wins"), ("Let's eat, Grok", "Let's eat Grok"), ("One – two", "One, two"), ("Ready!", "Ready"), ("5\"", "5"),
                     ("1:2", "1 2"), ("a;b", "a b"), ("«A»", "A"), ("...", "."), ("x\u2212y", "x-y"),
                     # review of 12371a7: a capital can be a unit, and a last point can be part of a number
                     ("Revenue: $10m", "Revenue: $10M"), ("Revenue: $10m", "REVENUE: $10M"), ("10 mm", "10 Mm"), ("It weighs 1.", "It weighs 1"), ("Proven.", "Proven"), ("Call us", "Call US"),
                     ("The patient has aids.", "THE PATIENT HAS AIDS."), ("Grok.", "GROK.")):          # review of d32e287: so can a whole line in capitals
            self.assertFalse(ok(a, b), (a, b)); self.assertTrue(ok(a, a), a)
        for a, b in (("It’s here.", "It's here."), ("Wait... now", "Wait…  now"), ("Caf\u00e9", "Cafe\u0301"), ("“Yes,” she said", '"Yes," she said'), ("One – two", "One  – two"), ("...", "…")):
            self.assertTrue(ok(a, b), (a, b))

    def test_what_the_voice_is_told_to_say_is_approved_too(self):
        line = {"id": "a", "text": "For everyone.", "at": 1, "by": 2}
        def errs(**k):
            self.dump("sound.json", {"duration": 6, "script": {"lines": [{**line, **k}]}})
            return [e for e in film.validate({**self.film, "sound": f"{self.rel}/sound.json"}) if "not in the brief" in e or "the voice is told" in e]
        self.assertTrue(errs(say="Buy it now"))
        # review of b302a64: "say" was another approved line, so the voice said one thing and the record another
        self.dump("brief.json", {**self.story, "also": ["The system is safe.", "The system is unsafe."]})
        self.assertTrue(errs(text="The system is safe.", say="The system is unsafe."))
        self.assertEqual(errs(text="The system is safe.", say="The system  is safe."), [])
        self.assertTrue(errs(text="The system is safe.", say="The system is safe?"))
        self.assertEqual(errs(say="For everyone.") + errs(say="fɔːɹ ˈɛvɹɪwˌʌn", phonemes=True), [])

    def test_the_time_to_read_leaves_out_the_fades(self):
        # review of c29f8ee: six words for 2 s passed with a fade of 1 s
        self.dump("brief.json", {**self.story, "also": ["One two three four five six."]})
        short = lambda to, fade: any("too short to read" in e for e in film.validate(
            {**self.film, "titles": self.film["titles"] + [{"text": "One two three four five six", "at": 1, "to": to, "fade": fade, "y": .3}]}))
        self.assertEqual([short(*x) for x in ((3, 1), (3, .2), (3.2, .2), (3.2, 1), (3.6, 1), (3.0, 0), (3.1, 0))], [True, True, False, True, False, True, False])

    def test_tight_letters_are_allowed(self):
        self.assertEqual(film.validate({**self.film, "titles": [{**t, "tracking": -.02} for t in self.film["titles"]]}), [])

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
            _yes(story, "yes")
            self.dump("brief.json", {**self.story, "feeling": "fear"})
            with self.assertRaisesRegex(ValueError, "changed after it was approved"):
                cut.sources(f, "preview", os.path.join(self.d, "w"))
            drawn.assert_not_called()
            _yes(story, "yes again")
            self.assertEqual(cut.sources(f, "preview", os.path.join(self.d, "w"))["code"], "x.mp4")

    def test_the_cut(self):
        p = self.save(shots=[{**s, "sound": 0} for s in self.film["shots"]])
        _yes(os.path.join(self.d, "brief.json"), "yes")
        out = cut.make(p, "draft", os.path.join(self.d, "w"))
        self.assertEqual((out["frames"], takes.probe(out["master"])["width"], takes.probe(out["master"])["height"]), (144, 960, 402))
        self.assertEqual(out["checks"]["faults"], [])
        names = cut.stills(p, os.path.join(self.d, "s"))
        self.assertEqual([cv2.imread(n).shape for n in names], [(804, 1920, 3)] * 3)

    def test_no_report_or_still_of_an_earlier_film_stays(self):
        p, w, o = self.save(), os.path.join(self.d, "w"), os.path.join(self.d, "s")
        _yes(os.path.join(self.d, "brief.json"), "yes")
        out, report = cut.make(p, "preview", w), os.path.join(w, "preview", "checks.md")
        with open(report) as f:
            self.assertIn(takes.sha256(out["master"]), f.read())
        cut.stills(p, o)
        with open(os.path.join(o, "mine.png"), "w"):
            pass
        s = self.film["shots"]
        p = self.save(shots=[{**s[0], "duration": 2.5}, {**s[1], "duration": 1.5}, s[2]])
        with mock.patch.object(cut.checks, "run", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            cut.make(p, "preview", w)
        self.assertFalse(os.path.exists(report))
        self.assertEqual(sorted(os.listdir(o) and [os.path.basename(n) for n in cut.stills(p, o)] + ["mine.png"]), sorted(os.listdir(o)))

    def test_not_enough_footage(self):
        _yes(os.path.join(self.d, "brief.json"), "yes")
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

    def test_sound_that_starts_late_stays_late(self):
        p = os.path.join(self.d, "late.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=size=64x36:rate=24:duration=3", "-itsoffset", "1", "-f", "lavfi", "-i", "sine=440:duration=2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", p)
        takes.receive(os.path.join(self.d, "media"), "late", p, 3, source="test")
        x = cut.places({**self.film, "shots": [{"id": "l", "kind": "clip", "take": "late", "duration": 3}]}, {"l": p})
        rms = lambda a, b: np.sqrt((x[int(a * sound.SR):int(b * sound.SR)] ** 2).mean())
        self.assertLess(rms(.1, .9), .002); self.assertGreater(rms(1.2, 2.8), .02)

    @unittest.skipUnless(can_render(), "needs node, npm ci and playwright with Chromium")
    def test_a_code_scene_beside_footage(self):
        s = self.film["shots"]
        p = self.save(shots=[s[0], {"id": "code", "beat": "meet", "kind": "scene", "scene": "tests/scenes/square.js", "duration": 2}, s[2]], titles=self.film["titles"],
                      look={"grain": 0, "vignette": 0})
        _yes(os.path.join(self.d, "brief.json"), "yes")
        where = lambda img: np.flatnonzero(img[20, :, 0] > 128).mean() / img.shape[1]
        out = cut.make(p, "preview", os.path.join(self.d, "w"))
        foot = picture.Footage(out["master"])
        self.assertAlmostEqual(where(foot.at(3.0)), .45, 1); foot.close()
        self.assertAlmostEqual(where(cv2.imread(cut.stills(p, os.path.join(self.d, "s"))[1])), (28 / 24) * .4 + .05, 2)
        f = load(p); f["shots"][1]["fade_out"] = 1.5; self.dump("film.json", f)       # a still is as dark as the film is there
        self.assertAlmostEqual(cv2.imread(cut.stills(p, os.path.join(self.d, "s"))[1])[:200].max() / 255, 19 / 36, 1)      # above the title


@unittest.skipUnless(MEDIA, "needs ffmpeg and ffprobe")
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
