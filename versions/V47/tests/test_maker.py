"""Tests of the maker. No model is needed: the painter, the voice, the recogniser and the brain are stand-ins, and the
film is small. Run in versions/V47: python -m unittest -v"""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import unittest
from unittest import mock
import cv2
import numpy as np
from maker import __main__ as command, board, cut, folder, paint, shoot, sound, times, tool, tools, words
from writer import llm, room

SIZE = (270, 480)
SCRIPT = """(A baker opens her oven before sunrise)
Every morning starts in the dark.
MIRA: Somebody has to be first, and today it is me.
Lumo.
SHOW: Lumo
SHOW: The lamp that wakes you gently."""
CHANGE = {"picture": "She laughs out loud with closed eyes and flour on her nose", "size": "close", "angle": "front", "light": "warm"}
LOOK = "A woman of about fifty with a round face, grey hair under a blue scarf and a white jacket"


def shots():
    s = lambda i, ls, size, angle, music, **k: {"id": i, "lines": ls, "picture": "She stands at the glowing oven and looks at the bread in her hands", "who": ["mira"], "size": size, "angle": angle,
                                                "move": "push", "light": "warm", "music": music, **k}
    return {"people": {"mira": LOOK}, "place": "a small bakery with a brick oven", "style": "Film still, soft light", "voices": {"MIRA": "woman"},
            "shots": [s("oven", ["L1", "L2"], "medium", "front", "quiet"), s("face", ["L3"], "close", "front", "hope", new="closer"), s("end", ["L4", "L5", "L6"], "full", "side", "resolve")]}


def picture(seed=1, face=.2):
    """Something with the shape of a person, a room behind it and enough detail to be a picture."""
    g = np.random.default_rng(seed)
    img = np.full((672, 384, 3), (70, 90, 110), np.uint8)
    for _ in range(40):
        x, y = int(g.integers(384)), int(g.integers(672))
        cv2.rectangle(img, (x, y), (x + 40, y + 60), tuple(int(v) for v in g.integers(40, 200, 3)), -1)
    cv2.rectangle(img, (110, 300), (280, 671), (60, 120, 60), -1)
    cv2.ellipse(img, (195, 220), (int(672 * face * .36), int(672 * face / 2)), 0, 0, 360, (150, 180, 220), -1)
    return cv2.GaussianBlur(img, (0, 0), 2)


class Painter:
    def __init__(self, *bad):
        self.jobs, self.bad = [], list(bad)

    def __call__(self, jobs, tell=None):
        for j in jobs:
            self.jobs.append(j)
            assert all(os.path.isfile(r) for r in j["refs"])
            cv2.imwrite(j["out"], self.bad.pop(0) if self.bad else picture(j["seed"] + len(j["prompt"])))


class Tools:
    """Stand-ins with the names of maker.tools.Tools. The voice is a tone as long as its words; what it was told to say is kept, and heard."""
    def __init__(self, *bad):
        self.paint, self.said, self.deaf = Painter(*bad), [], set()

    def rest(self):
        pass

    def cut(self, img):
        m = np.zeros(img.shape[:2], np.float32)
        m[int(.33 * m.shape[0]):, int(.3 * m.shape[1]):int(.7 * m.shape[1])] = 1
        return m

    def depth(self, img):
        return self.cut(img) * 5 + np.linspace(0, 3, img.shape[0], dtype=np.float32)[:, None]

    def to_ipa(self, text):
        return text.lower()

    def speak(self, text, o):
        self.said.append(text)
        n = int(24000 * (.25 * len(text.split()) + .2) / o["speed"])
        return np.sin(np.arange(n) * 2 * np.pi * 180 / 24000) * np.hanning(n) ** .3, 24000

    def hear(self, x):
        n = len(x)
        return "" if n in self.deaf else self.answer(n)

    def answer(self, n):
        return self.text


class Hears(Tools):
    """A recogniser that understands everything: it is told the line that is being checked."""
    def __init__(self, *bad):
        super().__init__(*bad)
        real = sound.heard_wrong
        self.patch = mock.patch.object(sound, "heard_wrong", lambda text, heard, names: real(text, text, names))
        self.text = ""


def brain(b=None, look=None):
    return llm.Scripted({"pictures": [json.dumps({"faults": []})] * 9, "shots": [json.dumps(b or shots())], "look": [json.dumps(look or {"about": "a lamp", "faults": []})]})


class Film(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir, self.told, self.tools = os.path.join(d.name, "film"), [], Hears()
        self.tools.patch.start()
        self.addCleanup(self.tools.patch.stop)

    def maker(self, b=None, look=None):
        m = brain(b, look)
        return tool.Maker(self.dir, self.tools, m, m, self.told.append, SIZE)

    def ready(self, **k):
        """A film as far as the second stop."""
        self.maker().new(script=SCRIPT, subject={"name": "Lumo", "say_as": {"Lumo": "LUU-moh"}})
        with self.assertRaises(folder.Stop) as e:
            self.maker(**k).go()
        return str(e.exception)

    def test_from_a_script_to_a_film_with_one_stop_and_nothing_painted_twice(self):
        said = self.ready()
        self.assertIn("3 pictures are ready", said)
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs], ["person-mira.png", "oven.png", "face.png", "end.png"])
        with self.assertRaises(folder.Stop):                            # without his yes nothing goes on
            self.maker().go()
        self.assertFalse(os.path.exists(os.path.join(self.dir, "film (not checked).mp4")))
        self.maker().yes("yes, good")
        path = self.maker().go()
        self.assertEqual(os.path.basename(path), "film.mp4")
        t = self.maker().f.read("times.json")
        got = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,width,height,nb_read_frames", "-of", "json", path], capture_output=True, text=True, check=True)
        video, audio = sorted(json.loads(got.stdout)["streams"], key=lambda s: s["codec_type"], reverse=True)
        self.assertEqual((video["width"], video["height"], int(video["nb_read_frames"])), (*SIZE, t["frames"]))
        self.assertEqual(audio["codec_type"], "audio")
        self.assertEqual(len(self.tools.paint.jobs), 4)
        self.assertTrue(any("LUU-moh" in x for x in self.tools.said))        # the name, said the owner's way

        # going on when all is done does nothing
        before = {n: os.stat(os.path.join(self.dir, "shots", n)).st_mtime_ns for n in os.listdir(os.path.join(self.dir, "shots"))}
        self.maker().go()
        self.assertEqual(before, {n: os.stat(os.path.join(self.dir, "shots", n)).st_mtime_ns for n in before})

        # one picture changed: only it is painted, his old yes does not count, and only its shot is filmed again
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({"picture": "She laughs out loud with closed eyes and flour on her nose", "size": "close", "angle": "front", "light": "warm"})]})
        self.assertEqual(m.change(2, "she looks too sad"), "face")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs[4:]], ["face.png"])
        self.maker().yes("ok")
        self.maker().go()
        after = {n: os.stat(os.path.join(self.dir, "shots", n)).st_mtime_ns for n in before}
        self.assertEqual([n for n in before if before[n] != after[n]], ["face.mp4"])

    def test_a_run_that_dies_in_a_shot_goes_on_from_that_shot(self):
        self.ready()
        self.maker().yes("yes")
        real, n = cut.encode, []

        def dies(frames, size, fps, out):
            n.append(out)
            if len(n) == 2:
                raise KeyboardInterrupt
            return real(frames, size, fps, out)
        with mock.patch.object(cut, "encode", dies), self.assertRaises(KeyboardInterrupt):
            self.maker().go()
        self.assertFalse(os.path.exists(os.path.join(self.dir, "film.mp4")))
        n.clear()
        with mock.patch.object(cut, "encode", lambda *a: n.append(os.path.basename(a[3])) or real(*a)):
            self.maker().go()
        self.assertEqual(n, ["face.mp4", "end.mp4"])

    def test_a_film_with_a_fault_never_gets_the_films_name(self):
        self.ready()
        self.maker().yes("yes")
        with mock.patch.object(cut.checks, "flashes", return_value=[{"t": 1.0, "to": 2.0}]), self.assertRaisesRegex(folder.Trouble, "can hurt people"):
            self.maker().go()
        self.assertFalse(os.path.exists(os.path.join(self.dir, "film.mp4")))
        os.unlink(os.path.join(self.dir, "checks.json"))
        with self.assertRaisesRegex(folder.Trouble, "face: her hand has six fingers"):
            self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "her hand has six fingers"}]}).go()
        self.assertFalse(os.path.exists(os.path.join(self.dir, "film.mp4")))

    def test_a_painting_that_went_wrong_is_painted_again_and_one_that_never_works_stops_the_film(self):
        noise = np.random.default_rng(1).integers(0, 255, (672, 384, 3), np.uint8)
        self.tools.paint.bad = [noise]
        self.ready()
        self.assertEqual(len(self.tools.paint.jobs), 5)
        self.assertNotEqual(self.tools.paint.jobs[0]["seed"], self.tools.paint.jobs[1]["seed"])
        self.assertTrue(any("noise" in x for x in self.told))
        other = self.dir + "2"
        m = tool.Maker(other, Hears(*[noise] * 3), brain(), None, self.told.append, SIZE)
        m.new(script=SCRIPT)
        with self.assertRaisesRegex(folder.Trouble, "failed 3 times"):
            m.go()

    def test_his_own_picture_is_used_as_it_is(self):
        self.maker().new(script=SCRIPT)
        os.makedirs(os.path.join(self.dir, "pictures"))
        own = picture(77)
        cv2.imwrite(os.path.join(self.dir, "pictures", "given-oven.png"), own)
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertTrue(np.array_equal(cv2.imread(os.path.join(self.dir, "pictures", "oven.png")), own))
        self.assertNotIn("oven.png", [os.path.basename(j["out"]) for j in self.tools.paint.jobs])

    def test_a_yes_needs_his_words_and_something_he_was_shown(self):
        self.maker().new(script=SCRIPT)
        with self.assertRaisesRegex(ValueError, "not been shown the pictures"):
            self.maker().yes("yes")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        with self.assertRaisesRegex(ValueError, "his own words"):
            self.maker().yes("  ")

    def test_a_yes_does_not_count_for_a_sheet_that_is_not_the_one_he_was_shown(self):
        self.ready()
        sheet = os.path.join(self.dir, "pictures.jpg")
        with open(sheet, "rb") as f:
            shown = f.read()
        cv2.imwrite(sheet, picture(5))                                  # somebody put another picture in its place
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")
        os.unlink(sheet)
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")
        self.assertEqual(self.maker().f.answers(), [])
        with open(sheet, "wb") as f:
            f.write(shown)
        cv2.imwrite(os.path.join(self.dir, "pictures", "face.png"), picture(6))      # a painting under the sheet is another one now
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")
        with self.assertRaises(folder.Stop):
            self.maker().go()                                           # shown again, and now it counts
        self.maker().yes("yes")

    def test_a_yes_right_after_a_change_does_not_count(self):
        self.ready()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({"picture": "She laughs out loud with closed eyes and flour on her nose", "size": "close", "angle": "front", "light": "warm"})]})
        m.change(2, "she looks too sad")
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")

    def test_an_older_film_does_not_stay_as_the_finished_one(self):
        self.ready()
        self.maker().yes("yes")
        film, old = os.path.join(self.dir, "film.mp4"), os.path.join(self.dir, "film (older version).mp4")

        def finished():
            self.maker().go()
            self.assertTrue(os.path.isfile(film))
        finished()
        finished()                                                      # nothing changed: it stays
        self.assertFalse(os.path.exists(old))

        # another run is busy: that says nothing about the film
        with folder.Folder(self.dir).alone(), self.assertRaises(folder.Trouble):
            self.maker().go()
        self.assertTrue(os.path.isfile(film))

        # a change is asked for: from that moment the film is an older version, before anything is made again
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({"picture": "She laughs out loud with closed eyes and flour on her nose", "size": "close", "angle": "front", "light": "warm"})]})
        m.change(2, "she looks too sad")
        self.assertFalse(os.path.exists(film))
        self.assertTrue(os.path.isfile(old))
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.maker().yes("ok")
        finished()

        # the new version fails its checks, and then the look
        for why in ("checks", "look"):
            b = self.maker().f.read("board.json")
            b["board"]["shots"][0]["move"] = {"checks": "left", "look": "right"}[why]
            self.maker().f.write("board.json", b)
            if why == "checks":
                with mock.patch.object(cut.checks, "flashes", return_value=[{"t": 1.0, "to": 2.0}]), self.assertRaisesRegex(folder.Trouble, "can hurt people"):
                    self.maker().go()
            else:
                with self.assertRaisesRegex(folder.Trouble, "six fingers"):
                    self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}).go()
            self.assertFalse(os.path.exists(film), why)
            b["board"]["shots"][0]["move"] = "push"
            self.maker().f.write("board.json", b)
            finished()

        # the script changes and the run stops to ask for new shots: nothing was made, and still it is not this film any more
        lines = self.maker().f.read("lines.json")
        lines[1]["say"] = "Every morning starts in the cold."
        self.maker().f.write("lines.json", lines)
        m = self.maker()
        m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
        with self.assertRaises(room.Waiting):
            m.go()
        self.assertFalse(os.path.exists(film))

    def test_a_run_that_is_killed_while_it_remakes_leaves_no_finished_film(self):
        """A killed process cleans nothing up, so the old film has to be gone before the first new work begins."""
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        b = self.maker().f.read("board.json")
        b["board"]["shots"][0]["move"] = "left"
        self.maker().f.write("board.json", b)
        seen = []
        real = cut.encode
        with mock.patch.object(cut, "encode", lambda *a: seen.append(os.path.exists(os.path.join(self.dir, "film.mp4"))) or real(*a)):
            self.maker().go()
        self.assertEqual(seen, [False])

    def test_a_change_he_asked_for_is_kept_until_it_is_done(self):
        """By hand the new description comes later: until then no film is his film, no yes counts, and "go" carries on with the change."""
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        m = self.maker()
        m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
        with self.assertRaises(room.Waiting):
            m.change(2, "she looks too sad")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "film.mp4")))
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")
        n = len(self.tools.paint.jobs)
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        with self.assertRaises(folder.Stop):                            # "go", as the guide says: the picture is painted and shown
            m.go()
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs[n:]], ["face.png"])
        self.assertIn("She laughs out loud", self.tools.paint.jobs[-1]["prompt"])
        with self.assertRaises(folder.Stop):                            # and it is done once
            self.maker().go()
        self.assertEqual(len(self.tools.paint.jobs), n + 1)

    def test_a_change_survives_a_kill_at_every_file_it_writes(self):
        """The run dies just before or just after each file gets its name. Either nothing has happened yet and the film
        still stands, or the wish is written down and the next "go" paints it, once."""
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        clean, real, k, died = self.dir + "-clean", os.replace, 0, True
        shutil.copytree(self.dir, clean)
        while died:
            for after in (False, True):
                shutil.rmtree(self.dir)
                shutil.copytree(clean, self.dir)
                n, died = [0], False

                def replace(a, b, **kw):
                    n[0] += 1
                    if n[0] - 1 == k:
                        if after:
                            real(a, b, **kw)
                        raise KeyboardInterrupt
                    return real(a, b, **kw)
                m = self.maker()
                m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
                try:
                    with mock.patch.object(os, "replace", replace):
                        m.change(2, "she looks too sad")
                except KeyboardInterrupt:
                    died = True
                film, wish = os.path.exists(os.path.join(self.dir, "film.mp4")), os.path.exists(os.path.join(self.dir, "wishes.json"))
                with self.subTest(file=k, after=after):
                    if not wish:
                        self.assertTrue(film and died and k == 0 and not after, "the film is gone and the wish is not written down")
                        continue
                    painted = len(self.tools.paint.jobs)
                    m = self.maker()
                    m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
                    with self.assertRaises(folder.Stop):
                        m.go()
                    self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs[painted:]], ["face.png"])
                    self.assertIn("She laughs out loud", self.tools.paint.jobs[-1]["prompt"])
            k += 1
        self.assertGreater(k, 3)

    def test_a_finished_film_stays_finished_when_its_folder_is_moved(self):
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        there = self.dir + "-moved"
        shutil.copytree(self.dir, there)
        m = tool.Maker(there, self.tools, llm.Scripted({}), llm.Scripted({}), tell=lambda t: None, size=SIZE)         # nobody is here to look again
        self.assertEqual(m.go(), os.path.join(there, "film.mp4"))

    def test_the_wish_command_wants_a_number_or_none(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as e:
            command.main(["wish", self.dir, "gone", "abc", "x"])
        self.assertEqual(e.exception.code, 2)
        self.assertIn("a picture's number, or none", err.getvalue())

    def test_a_start_that_is_killed_is_no_film_yet(self):
        """Killed at any file: there is no film and "new" can be given again, or the film is all there."""
        for k in range(8):
            with self.subTest(file=k), tempfile.TemporaryDirectory() as d:
                real, n = os.replace, [0]

                def replace(a, b, **kw):
                    n[0] += 1
                    if n[0] > k:
                        raise KeyboardInterrupt
                    return real(a, b, **kw)
                with contextlib.suppress(KeyboardInterrupt), mock.patch.object(os, "replace", replace):
                    tool.Maker(d, self.tools).new(script="One word.", asks={"brain": "m@http://localhost:1", "eyes": "hand"})
                m = tool.Maker(d, self.tools)
                if m.f.has("film.json"):
                    self.assertEqual(board.words(m.words()[0]), "One word.")
                    self.assertEqual(m.f.read("asks.json")["brain"], "m@http://localhost:1")
                else:
                    m.new("a film about a shop", subject={"name": "Shop"})
                    self.assertFalse(m.f.has("lines.json"))             # nothing of the first start is left in the other film
                    self.assertFalse(m.f.has("asks.json"))

    def twice(self, do):
        """Give a command in a process that is really killed at each file it writes, before or after, and then the same command again.
        Returns what he said, as it is written down, for each of these."""
        first, real, k, died, out = self.dir + "-first", os.replace, 0, True, []
        shutil.rmtree(first, ignore_errors=True)
        shutil.copytree(self.dir, first)
        while died:
            for after in (False, True):
                shutil.rmtree(self.dir)
                shutil.copytree(first, self.dir)
                n = [0]

                def replace(a, b, **kw):
                    n[0] += 1
                    if n[0] - 1 == k:
                        if after:
                            real(a, b, **kw)
                        os.kill(os.getpid(), signal.SIGKILL)
                    return real(a, b, **kw)
                child = os.fork()
                if not child:
                    code = 1
                    try:
                        with mock.patch.object(os, "replace", replace):
                            do()
                        code = 0
                    finally:
                        os._exit(code)
                code = os.waitstatus_to_exitcode(os.waitpid(child, 0)[1])
                self.assertIn(code, (0, -signal.SIGKILL))
                died = code != 0
                with contextlib.suppress(ValueError) if died else contextlib.nullcontext():      # it may say that this is done already
                    do()
                out.append({x: folder.Folder(self.dir).read(x) if folder.Folder(self.dir).has(x) else [] for x in ("answers.json", "wishes.json", "looks.json", "film.json", "board.json")})
            k += 1
        self.assertGreater(len(out), 2)
        return out

    def test_a_command_given_again_after_a_kill_is_written_down_once(self):
        self.ready()
        self.maker().f.write("wishes.json", [{"shot": "gone", "said": "take the hat off", "seed": 2}])
        for n, left in ((1, ["take the hat off\nthe first one"]), (None, [])):
            def wish():
                with contextlib.suppress(ValueError):                   # the second time there may be no such wish any more
                    self.maker().wish("gone", n, "the first one")
            for got in self.twice(wish):
                self.assertEqual([a["words"] for a in got["answers.json"]], ["the first one"])
                self.assertEqual([w["said"] for w in got["wishes.json"]], left)
            shutil.rmtree(self.dir)
            shutil.copytree(self.dir + "-first", self.dir)
        self.maker().f.write("wishes.json", [])
        for got in self.twice(lambda: self.maker().yes("yes")):
            self.assertEqual([a["words"] for a in got["answers.json"]], ["yes"])

        def change():
            m = self.maker()
            m.brain = tool.ByHand(os.path.join(self.dir, "ask"))            # it waits, so the wish is still there
            with contextlib.suppress(room.Waiting):
                m.change(2, "she looks too sad")
        for got in self.twice(change):
            self.assertEqual([w["said"] for w in got["wishes.json"]], ["she looks too sad"])

    def test_a_dismissed_fault_is_written_down_once(self):
        self.ready()
        self.maker().yes("yes")
        with self.assertRaises(folder.Trouble):
            self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}).go()
        for got in self.twice(lambda: self.maker().look("there are five")):
            self.assertEqual([x["why"] for x in got["looks.json"]], ["there are five"])

    def test_a_yes_after_another_yes_is_a_new_one(self):
        f = folder.Folder(self.dir)
        for shown in ("a", "a", "b", "a"):
            f.answer("pictures", shown, "yes")
        f.answer("pictures", "a", "yes, really")
        self.assertEqual(len(f.answers()), 4)

    def test_a_new_wish_is_not_taken_for_one_that_was_just_done(self):
        """Killed between the new shot list and crossing the wish off: the next wish for that picture is another one."""
        self.ready()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        m.change(2, "she looks too sad")
        m.f.write("wishes.json", [{"shot": "face", "said": "she looks too sad", "seed": 2}])
        m = self.maker()
        m.brain = llm.Scripted({"change-face-3": [json.dumps({**CHANGE, "picture": "She yawns with a hand before her mouth and flour on it"})]})
        m.change(2, "now she should yawn")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertIn("She yawns", [j for j in self.tools.paint.jobs if j["out"].endswith("face.png")][-1]["prompt"])

    def test_a_wish_for_a_picture_that_is_gone_waits_for_his_word(self):
        self.ready()
        m = self.maker()
        m.f.write("wishes.json", [{"shot": "gone", "said": "take the hat off", "seed": 2}, {"shot": "face", "said": "she looks too sad", "seed": 2}])
        for _ in range(2):                                              # it stops every time, and the wish is still there
            m = self.maker()
            m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
            with self.assertRaisesRegex(folder.Stop, "(?s)take the hat off.*maker wish"):
                m.go()
            self.assertEqual([w["shot"] for w in m.f.read("wishes.json")], ["gone"])
        with self.assertRaisesRegex(ValueError, "not what he was shown"):
            self.maker().yes("yes")
        for shot, to, said in (("face", 1, "x"), ("gone", 9, "x"), ("gone", None, " ")):
            with self.assertRaises(ValueError):
                self.maker().wish(shot, to, said)
        m = self.maker()
        m.brain = llm.Scripted({"change-oven-2": [json.dumps({**CHANGE, "size": "medium", "angle": "side"})]})
        m.wish("gone", 1, "I meant the first one")
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            m.go()
        self.assertIn("take the hat off", m.brain.requests[0].text())
        self.maker().f.write("wishes.json", [{"shot": "gone", "said": "take the hat off", "seed": 2}])
        self.maker().wish("gone", None, "forget it")
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker().go()
        self.assertEqual(self.maker().f.answers()[-1]["words"], "forget it")

    def test_an_old_fault_is_not_argued_away_for_a_new_film(self):
        self.ready()
        self.maker().yes("yes")
        with self.assertRaisesRegex(folder.Trouble, "six fingers"):
            self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}).go()
        b = self.maker().f.read("board.json")
        b["board"]["shots"][0]["move"] = "left"
        self.maker().f.write("board.json", b)
        m = self.maker()
        m.eyes = tool.ByHand(os.path.join(self.dir, "eyes"))
        with self.assertRaises(room.Waiting):                           # another film, and nobody has looked at it yet
            m.go()
        with self.assertRaisesRegex(ValueError, "nobody found a fault"):
            self.maker().look("there are five")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "looks.json")))

    def test_two_wishes_for_one_picture_are_both_heard(self):
        self.ready()
        for said in ("she looks too sad", "and take the hat off"):
            m = self.maker()
            m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
            with self.assertRaises(room.Waiting):
                m.change(2, said)
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        with self.assertRaises(folder.Stop):
            m.go()
        asked = m.brain.requests[0].text()
        self.assertIn("she looks too sad", asked)
        self.assertIn("and take the hat off", asked)

    def test_a_change_answered_in_the_wrong_shape_is_asked_again(self):
        self.ready()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({**CHANGE, "size": ["close"]}), json.dumps({**CHANGE, "light": {"a": 1}}), json.dumps(CHANGE)]})
        self.assertEqual(m.change(2, "x"), "face")

    def test_the_writers_question_can_be_answered(self):
        self.maker().new("a film about my lamp", subject={"name": "Lumo", "one_line": "A lamp.", "for_whom": "sleepers"})
        asked = []

        def run(r):
            asked.append(r.s.get("answers"))
            raise room.Question("Is it for shops?") if not r.s.get("answers") else room.Waiting("the next question")
        with mock.patch.object(room.Room, "run", run):
            with self.assertRaisesRegex(folder.Stop, "(?s)Is it for shops.*maker answer"):
                self.maker().go()
            self.maker().answer("No, for bedrooms.")
            with self.assertRaisesRegex(room.Waiting, "the next question"):
                self.maker().go()
        self.assertIn("No, for bedrooms.", str(asked[-1]))

    def test_the_same_words_to_two_questions_are_two_answers(self):
        """Is it for shops? No. Is it for homes? No. The writer gets each answer with its question, and each one once."""
        self.maker().new("a film about my lamp", subject={"name": "Lumo", "one_line": "A lamp.", "for_whom": "sleepers"})
        with self.assertRaisesRegex(ValueError, "has not asked"):
            self.maker().answer("No.")
        ask, got = ["Is it for shops?", "Is it for homes?", "Is it for homes?"], []

        def run(r):
            got.append(r.s.get("answers") or [])
            raise room.Question(ask[len(got[-1])]) if len(got[-1]) < len(ask) else room.Waiting("no more")
        with mock.patch.object(room.Room, "run", run):
            for k in range(len(ask)):
                with self.assertRaisesRegex(folder.Stop, re.escape(ask[k])):
                    self.maker().go()
                want = [{"question": q, "he said": "No."} for q in ask[:k + 1]]
                for out in self.twice(lambda: self.maker().answer("No.")):
                    self.assertEqual(out["film.json"]["subject"]["answers"], want)
                shutil.rmtree(self.dir)
                shutil.copytree(self.dir + "-first", self.dir)
                self.maker().answer("Hm, yes.")
                self.maker().answer("No.")                              # until the writer goes on he may still say it another way
            with self.assertRaisesRegex(room.Waiting, "no more"):
                self.maker().go()
        self.assertEqual(got[-1], want)
        with self.assertRaisesRegex(ValueError, "has not asked"):       # the writer went on: what he says now is no answer to that question
            self.maker().answer("The second is too long.")
        self.assertEqual(self.maker().film["subject"]["answers"], want)

    def test_a_script_chosen_twice_is_not_a_yes_to_the_pictures(self):
        self.ready()
        with self.assertRaisesRegex(ValueError, "chosen already"):
            self.maker().yes("the second one", 2)
        self.assertEqual(self.maker().f.answers(), [])

    def test_a_change_of_a_picture_he_gave_is_refused_and_not_forgotten(self):
        self.maker().new(script=SCRIPT)
        os.makedirs(os.path.join(self.dir, "pictures"))
        cv2.imwrite(os.path.join(self.dir, "pictures", "given-face.png"), np.random.default_rng(1).integers(0, 255, (512, 288, 3), np.uint8))
        with self.assertRaises(folder.Stop):
            self.maker().go()
        with self.assertRaisesRegex(ValueError, "given-face.png"):
            self.maker().change(2, "she looks too sad")
        self.maker().f.write("wishes.json", [{"shot": "gone", "said": "take the hat off", "seed": 2}])
        with self.assertRaisesRegex(ValueError, "given-face.png"):
            self.maker().wish("gone", 2, "that one")
        self.assertEqual(len(self.maker().f.read("wishes.json")), 1)

    def test_a_painting_used_again_cannot_show_what_is_not_in_it(self):
        def again(**k):
            b = shots()
            b["people"]["tom"] = b["people"]["mira"]
            b["shots"][2]["size"] = "close"                                # one face has to be near
            b["shots"][1] = {**{x: v for x, v in b["shots"][1].items() if x != "picture"}, "same_as": "oven", **k}
            return b
        lines = board.lines_of(SCRIPT)
        for good in (again(), again(light="cold"), again(size="insert"), again(who=[]), shots()):
            self.assertEqual(board.reused(good), {})
        for size, near, ok in (("wide", "medium", True), ("wide", "close", False), ("wide", "insert", False), ("full", "medium", True), ("full", "close", False), ("medium", "close", True), ("close", "insert", True)):
            b = again(size=near)
            b["shots"][0]["size"] = size
            self.assertEqual(not board.reused(b), ok, (size, near))                 # the camera comes no more than twice as close
        for bad, word in ((again(angle="low"), "angle"), (again(size="full"), "closer"), (again(size="wide"), "closer"), (again(who=["tom"]), "tom")):
            self.assertEqual(len(board.reused(bad)), 1, word)
            told = next(iter(board.reused(bad).values()))
            self.assertIn(word, told)
            asked = llm.Scripted({"shots": [json.dumps(bad), json.dumps(shots())]})                    # the brain is told, and mends it
            m = tool.Maker(os.path.join(self.dir, word + bad["shots"][1]["size"]), self.tools, asked, asked, self.told.append, SIZE)
            m.new(script=SCRIPT)
            self.assertEqual(m.board(m.f.read("lines.json")), shots())
            self.assertIn(told, str(asked.requests[-1]))
        m = self.maker()
        m.new(script=SCRIPT)
        m.f.write("board.json", {"lines": tool.digest(lines), "board": again(angle="low")})              # a list from before this rule is still filmed
        self.assertEqual(m.board(lines)["shots"][1]["angle"], "low")

    def test_a_shot_goes_with_the_painting_it_uses(self):
        b = shots()
        b["shots"][1] = {**{x: v for x, v in b["shots"][1].items() if x != "picture"}, "same_as": "oven"}
        self.maker(b).new(script=SCRIPT)
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker(b).go()
        was = self.maker().f.read("board.json")
        m = self.maker()
        m.brain = llm.Scripted({"change-oven-2": [json.dumps({**CHANGE, "size": "medium", "angle": "low"})]})
        m.change(1, "from below")
        self.assertEqual([s["angle"] for s in self.maker().f.read("board.json")["board"]["shots"]], ["low", "low", "side"])
        self.maker().wish("oven", None, "leave it as it was")
        self.assertEqual(self.maker().f.read("board.json"), was)

    def test_every_change_of_a_painting_that_is_used_again_can_be_done_and_taken_back(self):
        """He never sees the shot that uses it again by itself, so it may not stand in the way of what he asks."""
        used = lambda size, **k: {**{x: v for x, v in shots()["shots"][1].items() if x != "picture"}, "same_as": "oven", "size": size, **k}
        for end, a, sizes, angles, lights in (("full side", {"size": "close"}, "close insert full", "front front side", "warm warm warm"),
                                              ("full side", {"size": "wide"}, "wide medium full", "front front side", "warm warm warm"),
                                              ("medium front", {"size": "wide"}, "wide full medium", "front front front", "warm warm warm"),
                                              ("medium front", {"size": "full"}, "full close medium", "front front front", "warm warm warm"),
                                              ("full side", {"size": "insert"}, "insert close full", "front front side", "warm warm warm"),
                                              ("close low", {"size": "medium", "angle": "low"}, "medium insert close", "low low low", "warm warm warm"),
                                              ("full side", {"size": "medium", "light": "night"}, "medium close full", "front front side", "night night warm")):
            with self.subTest(end=end, **a):
                self.dir = os.path.join(self.dir, "x")
                b = shots()
                b["shots"][1] = used("close")
                b["shots"][2].update(zip(("size", "angle"), end.split()))
                self.maker(b).new(script=SCRIPT)
                with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
                    self.maker(b).go()
                was = self.maker().f.read("board.json")
                m = self.maker()
                m.brain = llm.Scripted({"change-oven-2": [json.dumps({**CHANGE, "size": "medium", **a})]})
                m.change(1, "as I say")
                now = self.maker().f.read("board.json")["board"]
                self.assertEqual([" ".join(s[k] for s in now["shots"]) for k in ("size", "angle", "light")], [sizes, angles, lights])
                with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
                    self.maker().go()
                self.maker().wish("oven", None, "leave it as it was")
                self.assertEqual(self.maker().f.read("board.json"), was)
        b = shots()                                                     # two shots that use one painting
        b["shots"][1:] = [used("close"), {**used("insert"), "id": "bread"}, b["shots"][2]]
        self.assertEqual([s["size"] for s in board.changed(b, b["shots"][0], {"size": "wide"})["shots"]], ["wide", "medium", "full", "full"])

    def test_a_change_from_before_the_rule_is_taken_back_by_the_angle_alone(self):
        b = shots()
        b["shots"][1] = {**{x: v for x, v in b["shots"][1].items() if x != "picture"}, "same_as": "oven", "light": "night"}
        b["shots"][0].update(light="night")
        self.maker(b).new(script=SCRIPT)
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker(b).go()
        f = self.maker().f
        old = f.read("board.json")["board"]
        f.write("before.json", {"oven": {"of": tool.digest(f.read("lines.json")), "said": "nearer", "answers": len(f.answers()), "was": {"picture": "x " * 9, "size": "wide", "angle": "low", "light": "warm", "seed": None}}})
        self.maker().wish("oven", None, "leave it")
        now = f.read("board.json")["board"]["shots"]
        self.assertEqual([(s["size"], s["angle"], s["light"]) for s in now[:2]], [("wide", "low", "warm"), ("close", "low", "night")])

    def test_what_he_asks_for_goes_before_the_rules_of_style(self):
        self.ready()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({**CHANGE, "size": "full", "angle": "low"})]})
        m.change(2, "show her from further away")                       # it was the only face seen close
        self.assertEqual(self.maker().f.read("board.json")["board"]["shots"][1]["size"], "full")
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker().go()

    def test_a_list_from_before_the_rule_on_paintings_used_again_can_be_changed(self):
        b = shots()
        b["shots"][1] = {**{x: v for x, v in b["shots"][1].items() if x != "picture"}, "same_as": "oven", "angle": "low"}
        m = self.maker()
        m.new(script=SCRIPT)
        m.f.write("board.json", {"lines": tool.digest(m.f.read("lines.json")), "board": b})
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker().go()
        m = self.maker()
        m.brain = llm.Scripted({"change-oven-2": [json.dumps({**CHANGE, "size": "medium", "angle": "side"})]})
        m.change(1, "from the side")
        self.assertEqual([s["angle"] for s in self.maker().f.read("board.json")["board"]["shots"]], ["side", "low", "side"])

    def test_no_shot_takes_the_name_of_another_picture_file(self):
        """The painter would wait for ever for a picture that is made from itself."""
        lines = board.lines_of(SCRIPT)
        for name, clash in (("person-mira", True), ("given-oven", True), ("given-mira", True), ("person-x", False), ("given-up", False)):       # a list from before this rule stays good where nothing clashes
            b = shots()
            next(s for s in b["shots"] if s["id"] == "face")["id"] = name
            for s in b["shots"]:
                if s.get("same_as") == "face":
                    s["same_as"] = name
            self.assertEqual(any(name in e and "another picture" in e for e in board.faults(b, lines)), clash, name)
        b = shots()
        b["people"]["a/b"] = b["people"].pop("mira")
        for s in b["shots"]:
            s["who"] = ["a/b" for _ in s["who"]]
        self.assertTrue(any("a/b" in e and "file" in e for e in board.faults(b, lines)))

    def test_a_kept_answer_of_no_use_is_asked_again(self):
        self.ready()
        f = self.maker().f
        kept = f.read("asked/shots.json")
        f.write("asked/shots.json", {**kept, "answer": {"shots": []}})      # kept by an older version, with weaker checks
        os.unlink(f.at("board.json"))
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker().go()
        self.assertEqual(f.read("asked/shots.json"), kept)

    def test_another_pair_of_eyes_looks_for_itself(self):
        self.ready()
        self.maker().yes("yes")
        with self.assertRaisesRegex(folder.Trouble, "six fingers"):
            self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}).go()
        for name, url in (("another", ""), ("scripted", "http://localhost:2")):         # another model, or the same name at another address
            m = self.maker()
            m.eyes = llm.Scripted({"look": [json.dumps({"about": "x", "faults": [{"shot": "face", "what": "seen by " + name}]})]}, name=name)
            if url:
                m.eyes.base_url = url
            with self.assertRaisesRegex(folder.Trouble, "seen by " + name):
                m.go()

    def test_a_film_of_his_own_pictures_paints_nobody(self):
        self.maker().new(script=SCRIPT)
        os.makedirs(os.path.join(self.dir, "pictures"))
        own = [s["id"] for s in shots()["shots"] if s["who"] and s.get("same_as") is None]
        for k, sid in enumerate(own):
            cv2.imwrite(os.path.join(self.dir, "pictures", f"given-{sid}.png"), np.random.default_rng(k).integers(0, 255, (512, 288, 3), np.uint8))
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs if "person-" in j["out"] or os.path.basename(j["out"])[:-4] in own], [])
        os.unlink(os.path.join(self.dir, "pictures", f"given-{own[0]}.png"))
        with self.assertRaises(folder.Stop):
            self.maker().go()                                           # one of them is painted now, and needs the person first
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs if "person-" in j["out"]], ["person-mira.png"])

    def test_a_given_picture_that_cannot_be_read_is_named(self):
        for name in ("given-face.png", "given-mira.png"):
            shutil.rmtree(self.dir, ignore_errors=True)
            self.maker().new(script=SCRIPT)
            os.makedirs(os.path.join(self.dir, "pictures"))
            with open(os.path.join(self.dir, "pictures", name), "w", encoding="utf-8") as f:
                f.write("a photo in another format")
            for _ in range(2):
                with self.assertRaisesRegex(folder.Trouble, name):
                    self.maker().go()

    def test_three_answers_of_no_use_do_not_stop_the_film_for_good(self):
        self.maker().new(script=SCRIPT)
        for turn in range(2):
            for _ in range(3):
                m = self.maker()
                m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
                with self.assertRaises(room.Waiting) as e:
                    m.go()
                with open(str(e.exception).split(" has a question")[0][:-3] + ".json", "w", encoding="utf-8") as f:
                    f.write('{"shots": []}')
            m = self.maker()
            m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
            with self.assertRaisesRegex(llm.GaveUp, "asked afresh"):
                m.go()

    def test_a_change_that_was_just_done_is_not_done_again(self):
        """Killed when the new picture was described and the wish not yet crossed off; then the same command again."""
        self.ready()

        def change():
            m = self.maker()
            m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)], "change-face-3": [json.dumps(CHANGE)]})
            m.change(2, "a little darker")
        got = self.twice(change)
        self.assertEqual([x["wishes.json"] for x in got], [[]] * len(got))
        seeds = [next(s for s in x["board.json"]["board"]["shots"] if s["id"] == "face")["seed"] for x in got]
        self.assertEqual(seeds, [2] * (len(got) - 3) + [3] * 3)         # after its very last file the change is over, and the same words are another one

    def test_the_brain_is_told_when_too_much_is_written_on_one_picture(self):
        n = 12
        many = shots()
        many["shots"] = [{**many["shots"][1], "lines": [f"L{k}" for k in range(1, n + 1)]}]
        fewer = shots()
        fewer["shots"] = [{**fewer["shots"][k % 3], "id": f"s{k}", "new": "closer", "lines": [f"L{j}" for j in range(3 * k + 1, 3 * k + 4)]} for k in range(4)]
        for b in (many, fewer):
            b["voices"] = {}
        self.maker().new(script="\n".join(["SHOW: Hello there."] * n))
        m = self.maker()
        m.brain = llm.Scripted({"shots": [json.dumps(many), json.dumps(fewer)]})
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            m.go()
        self.assertIn(f"face: {n} written lines", m.brain.requests[1].text())

    def test_a_written_line_too_long_to_read_is_refused_at_once(self):
        with self.assertRaisesRegex(ValueError, "too long"):
            self.maker().new(script="SHOW: " + "word " * 60)
        self.maker().new(script="SHOW: Nobody opens the door before the first bell of the morning rings, and not for you.\n" + "word " * 60)

    def test_he_may_take_a_change_back(self):
        """Also one that no description can grant: the only close face, wanted from far away."""
        self.ready()
        far = json.dumps({**CHANGE, "size": "medium"})                       # like the shot before it

        def go(m=None):
            m = m or self.maker()
            m.brain = llm.Scripted({"change-face-2": [far] * 3})
            m.go()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [far] * 3})
        with self.assertRaisesRegex(llm.GaveUp, "(?s)same size and angle.*maker wish FOLDER face none"):
            m.change(2, "show all of her, from far away")
        with self.assertRaisesRegex(llm.GaveUp, "maker wish FOLDER face none"):
            go()
        before = self.maker().f.read("board.json")
        self.maker().wish("face", None, "no, leave it as it was")
        self.assertEqual((self.maker().f.read("wishes.json"), self.maker().f.read("board.json")), ([], before))
        self.maker().yes("yes")                                         # the pictures he saw are still the ones there
        with self.assertRaisesRegex(ValueError, "no wish is waiting"):
            self.maker().wish("face", None, "leave it")

    def test_a_change_that_was_done_can_be_taken_back(self):
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        m = self.maker()
        old, picture_ = m.f.read("board.json"), folder.file_hash(m.f.at("pictures", "face.png"))
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        m.change(2, "let her laugh")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertNotEqual(folder.file_hash(m.f.at("pictures", "face.png")), picture_)

        def back():
            with contextlib.suppress(ValueError):                       # the second time there may be nothing left to take back
                self.maker().wish("face", None, "no, the first one was better")
        got = self.twice(back)
        for x in got:
            self.assertEqual(x["board.json"], old)
        self.assertTrue(os.path.isfile(self.maker().go()))              # these are the very pictures he said yes to
        self.assertEqual(folder.file_hash(m.f.at("pictures", "face.png")), picture_)
        with self.assertRaisesRegex(ValueError, "no wish is waiting"):
            self.maker().wish("face", None, "and the one before that")

    def test_taking_one_change_back_does_not_break_the_list_or_undo_another(self):
        self.ready()
        change = lambda n, said, **k: (setattr(m := self.maker(), "brain", llm.Scripted({f"change-{'oven' if n == 1 else 'face'}-2": [json.dumps({**CHANGE, **k})]})), m.change(n, said))
        change(1, "closer", size="close", angle="three-quarter")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        change(2, "show more of her", size="medium", angle="front")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        kept = self.maker().f.read("board.json")
        with self.assertRaisesRegex(ValueError, "(?s)cannot be taken back.*close"):       # it is the only close face now
            self.maker().wish("oven", None, "leave the oven")
        self.assertEqual(self.maker().f.read("board.json"), kept)
        self.maker().yes("yes")
        m = self.maker()
        m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
        with self.assertRaises(room.Waiting):
            m.change(2, "and darker")
        self.assertEqual(self.maker().wish("face", None, "no, leave it"), "and darker")
        with self.assertRaisesRegex(ValueError, "taken back already"):       # the same command once more: the change he approved stays
            self.maker().wish("face", None, "no, leave it")
        self.assertEqual(self.maker().f.read("board.json"), kept)
        self.assertEqual(self.maker().wish("face", None, "and as it was at first"), "show more of her")
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        m.change(2, "warmer")
        self.maker().wish("face", None, "no, leave it")                 # the words he used before, for a new change
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        with self.assertRaises(folder.Stop):
            m.go()
        m.change(2, "warmer again")
        m.f.write("before.json", {k: {x: y for x, y in v.items() if x not in ("said", "answers")} for k, v in m.f.read("before.json").items()})
        self.maker().wish("face", None, "leave it")                     # a folder of an earlier version did not write down his words

    def test_an_older_shot_list_that_does_not_fit_is_asked_for_again(self):
        self.maker().new(script="\n".join(["SHOW: Hello there."] * 12))
        many = shots()
        many["shots"] = [{**many["shots"][1], "lines": [f"L{k}" for k in range(1, 13)]}]
        good = shots()
        good["shots"] = [{**good["shots"][k % 3], "id": f"s{k}", "new": "closer", "lines": [f"L{j}" for j in range(3 * k + 1, 3 * k + 4)]} for k in range(4)]
        many["voices"] = good["voices"] = {}
        m = self.maker(good)
        m.f.write("board.json", {"lines": tool.digest(m.words()), "board": many})
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            m.go()
        self.assertEqual(len(m.f.read("board.json")["board"]["shots"]), 4)

    def test_his_own_picture_grants_the_change_he_waits_for(self):
        self.ready()
        m = self.maker()
        m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
        with self.assertRaises(room.Waiting):
            m.change(2, "she looks too sad")
        cv2.imwrite(os.path.join(self.dir, "pictures", "given-face.png"), np.random.default_rng(1).integers(0, 255, (512, 288, 3), np.uint8))
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker().go()
        self.assertEqual(self.maker().f.read("wishes.json"), [])

    def test_a_letter_the_font_lacks_is_named_before_there_is_a_film(self):
        with self.assertRaisesRegex(ValueError, "(?s)🙂.*lamp that wakes you"):
            self.maker().new(script=SCRIPT + "\nSHOW: The lamp that wakes you 🙂.")
        with self.assertRaisesRegex(ValueError, "(?s)No. 2, 3/4.*Sale ends 3/4 at No. 2.*as it is to be said"):
            self.maker().new(script=SCRIPT + "\nSale ends 3/4 at No. 2.")
        self.maker().new(script=SCRIPT + "\nSHOW: Sale ends 3/4 at No. 2.")      # that is only read
        os.unlink(self.maker().f.at("film.json"))
        self.maker().new(script=SCRIPT + "\n(A phone with a 🙂 on it)")          # nobody writes that on the film

    def test_a_script_with_a_range_of_things_counted_is_taken_and_spoken_as_a_range(self):
        m = self.maker()
        with self.assertRaisesRegex(ValueError, "guess how to read 5000-12000"):
            m.new(script="We call 5000-12000 people a day.")
        m.new(script="We expect 5000-12001 people.\nOrders range from 5000-12001 units.\nLoans between 5000 and 12001 dollars.")
        said = [x["say"] for x in m.f.read("lines.json") if "say" in x]
        self.assertEqual([sound.aloud(x) for x in said], ["We expect 5000 to 12001 people.", "Orders range from 5000 to 12001 units.", "Loans between 5000 and 12001 dollars."])

    def test_an_older_folder_with_a_doubtful_line_is_told(self):
        self.ready()
        m = self.maker()
        lines = m.f.read("lines.json")
        x = next(x for x in lines if "say" in x)
        x["say"] = "Now 1/2 price."
        m.voices(shots(), lines)
        self.assertEqual([t for t in self.told if "1/2" in t], [f"I can only guess how to say 1/2 in {x['id']}: Now 1/2 price. Listen to {m.f.at('voice', x['id'] + '.wav')}, and if it is wrong start a new film with that line in words."])

    def test_a_film_in_which_nobody_speaks_needs_no_voice_and_no_ear(self):
        class Mute(type(self.tools)):
            speak = hear = ipa = property(lambda t: self.fail("nobody speaks"))
        self.tools = Mute()
        b = shots()
        b["voices"] = {}
        for s, lines in zip(b["shots"], (["L1", "L2"], ["L3"], ["L4"])):
            s["lines"] = lines
        self.maker().new(script="(An oven glows)\nSHOW: 5:40\n(She looks up)\nSHOW: Open at six")
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            self.maker(b).go()
        self.maker(b).yes("yes")
        self.assertTrue(os.path.isfile(self.maker(b).go()))

    def test_a_wish_belongs_to_the_shot_list_it_was_made_for(self):
        self.ready()
        m = self.maker()
        m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
        with self.assertRaises(room.Waiting):
            m.change(2, "take her hat off")
        lines = m.f.read("lines.json")
        next(x for x in lines if "say" in x)["say"] += " Again."
        m.f.write("lines.json", lines)
        with self.assertRaisesRegex(ValueError, "not been shown"):      # there is a new list, and he has not seen it: a number of his means nothing yet
            self.maker().change(2, "warmer")
        with self.assertRaisesRegex(ValueError, "not been shown"):
            self.maker().wish("face", 2, "this one")
        with self.assertRaisesRegex(folder.Stop, "(?s)take her hat off.*maker wish.*pictures.jpg"):
            self.maker().go()                                           # the new "face" is not the one he meant; he is shown the new pictures to say which it is
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps(CHANGE)]})
        m.wish("face", 2, "this one")
        with self.assertRaisesRegex(folder.Stop, "pictures are ready"):
            m.go()
        self.assertIn("take her hat off", m.brain.requests[0].text())

    def test_a_number_counts_only_for_the_pictures_he_was_shown(self):
        self.ready()
        change = lambda n, said: (setattr(m := self.maker(), "brain", llm.Scripted({f"change-{i}-{k}": [json.dumps(CHANGE if i == "face" else {**CHANGE, "size": "medium", "angle": "side"})] for i in ("oven", "face") for k in (2, 3)})), m.change(n, said))
        change(2, "she looks too sad")
        change(1, "warmer")                                             # two changes in a row: it is the same list, and he saw it
        with self.assertRaises(folder.Stop):
            self.maker().go()
        shown = self.maker().f.read("board.json")
        other = json.loads(json.dumps(shown))
        next(s for s in other["board"]["shots"] if s["id"] == "face")["picture"] = "Two men carry a long wooden ladder over a wet street at night"
        named = json.loads(json.dumps(shown))
        ids = {s["id"]: s for s in named["board"]["shots"]}
        ids["oven"]["id"], ids["face"]["id"] = "face", "oven"           # the same lines, and the names of two pictures changed over
        for b in (other, named):
            self.maker().f.write("board.json", b)
            for ask in (lambda: change(2, "warmer"), lambda: self.maker().wish("gone", 2, "this one")):
                self.maker().f.write("wishes.json", [{"shot": "gone", "said": "take the hat off", "seed": 2}])
                with self.assertRaisesRegex(ValueError, "not been shown"):
                    ask()
                self.assertEqual([w["shot"] for w in self.maker()._wishes()], ["gone"])
        self.maker().f.write("wishes.json", [])
        self.maker().f.write("board.json", shown)
        with open(os.path.join(self.dir, "pictures.jpg"), "ab") as f:
            f.write(b"another picture")
        with self.assertRaisesRegex(ValueError, "not been shown"):
            change(2, "warmer")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        change(2, "warmer")

    def test_the_verdict_of_an_older_ear_is_not_kept(self):
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        with mock.patch.object(tool, "EARS", "another"), mock.patch.object(sound, "listen", lambda *a, **k: ["L2 is lost"]):
            with self.assertRaisesRegex(folder.Trouble, "L2 is lost"):
                self.maker().go()

    def test_what_was_measured_reaches_the_eyes(self):
        self.ready()
        self.maker().yes("yes")
        real = cut.measure
        m = self.maker()
        with mock.patch.object(cut, "measure", lambda *a: {**real(*a), "notes": ["almost nothing moves from 1 to 4 s"]}):
            m.go()
        self.assertIn("almost nothing moves from 1 to 4 s", m.eyes.requests[-1].text())

    def test_a_kill_while_an_old_film_is_renamed_leaves_no_empty_one(self):
        self.ready()
        self.maker().yes("yes")
        self.maker().go()
        for after in (False, True):
            real = os.replace

            def replace(a, b, **kw):
                if "older" in str(b):
                    raise KeyboardInterrupt
                return real(a, b, **kw)
            with mock.patch.object(os, "replace", replace), self.assertRaises(KeyboardInterrupt):
                self.maker().f.retire()
        self.maker().f.retire()
        older = [n for n in os.listdir(self.dir) if "older" in n]
        self.assertEqual(older, ["film (older version).mp4"])
        self.assertGreater(os.path.getsize(os.path.join(self.dir, older[0])), 0)

    def test_the_same_fault_found_again_can_be_answered_in_the_same_words(self):
        self.ready()
        self.maker().yes("yes")
        found = {"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}
        for k in (1, 2, 3):
            m = self.maker(look=found)
            with self.assertRaisesRegex(folder.Trouble, "six fingers"):
                m.go()
            self.assertEqual(len([r for r in m.eyes.requests if r.tag == "look"]), 1, "nobody looked again")
            for got in self.twice(lambda: self.maker().look("there are five")):
                self.assertEqual([x["why"] for x in got["looks.json"]], ["there are five"] * k)
            shutil.rmtree(self.dir)
            shutil.copytree(self.dir + "-first", self.dir)
            self.maker().look("there are five")
        self.assertTrue(self.maker().go().endswith("film.mp4"))

    def test_a_wish_that_ends_like_the_one_before_is_not_dropped(self):
        self.ready()
        for said in ("not blue\nred", "red", "red", "the hat off", "red"):
            m = self.maker()
            m.brain = tool.ByHand(os.path.join(self.dir, "ask"))
            with self.assertRaises(room.Waiting):
                m.change(2, said)
        self.assertEqual(m.f.read("wishes.json")[0]["said"], "not blue\nred\nred\nthe hat off\nred")

    def test_the_best_try_of_a_painting_is_kept_even_after_a_ruined_one(self):
        looks = iter([[], ["the picture is noise"], ["the face is 12%"], ["the face is 12%"]] + [[]] * 5)
        with mock.patch.object(paint, "look", lambda *a: next(looks)):
            said = self.ready()
        self.assertIn("the face is 12%", said)
        self.assertEqual(self.tools.paint.jobs[1]["seed"] + 100, self.tools.paint.jobs[2]["seed"])

    def test_a_full_disk_leaves_no_half_painting_and_no_half_film(self):
        real, wrote = cv2.imwrite, []

        def full(path, img, *a):
            if os.path.basename(path).startswith("oven") and len(wrote) < 2:
                wrote.append(path)
                if len(wrote) == 2:                                     # the first is the painter's own, the second the maker's
                    open(path, "wb").close()
                    return False
            return real(path, img, *a)
        self.maker().new(script=SCRIPT)
        with mock.patch.object(cv2, "imwrite", full), self.assertRaises(OSError):
            self.maker().go()
        with self.assertRaises(folder.Stop):                            # with room again it goes on
            self.maker().go()
        self.maker().yes("yes")
        copy_whole = folder.shutil.copyfile

        def half(a, b, **k):
            if os.path.basename(b).startswith("film"):
                with open(b, "wb") as f:
                    f.write(b"half")
                raise OSError(28, "No space left on device")
            return copy_whole(a, b, **k)
        with mock.patch.object(folder.shutil, "copyfile", half), self.assertRaises(OSError):
            self.maker().go()
        self.assertEqual([n for n in os.listdir(self.dir) if n.startswith("film") and n not in ("film.json", "film (not checked).mp4")], [])
        self.maker().go()

    def test_a_line_that_a_person_understands_does_not_block_the_film(self):
        self.ready()
        self.maker().yes("yes")
        with mock.patch.object(sound, "heard_wrong", lambda text, heard, names: text.startswith("Every")):
            with self.assertRaisesRegex(folder.Trouble, "(?s)Every morning.*maker heard"):
                self.maker().go()
            with self.assertRaisesRegex(ValueError, "L9"):
                self.maker().heard("L9", "fine")
            self.maker().heard("L2", "I listened, it is clear")
            self.maker().go()
        self.assertEqual(self.maker().f.answers()[-1]["words"], "I listened, it is clear")

    def test_a_wrong_answer_of_the_eyes_can_be_looked_at_again(self):
        self.ready()
        self.maker().yes("yes")
        with self.assertRaisesRegex(folder.Trouble, "(?s)six fingers.*maker look"):
            self.maker(look={"about": "x", "faults": [{"shot": "face", "what": "six fingers"}]}).go()
        self.maker().look("I counted: there are five")
        m = self.maker()
        m.go()
        self.assertIn("I counted: there are five", m.eyes.requests[-1].text())
        with self.assertRaisesRegex(ValueError, "nobody found a fault"):
            self.maker().look("again")

    def test_a_bad_script_does_not_use_up_the_folder(self):
        with self.assertRaises(ValueError):
            self.maker().new(script="()")
        self.maker().new(script=SCRIPT)

    def test_a_run_that_starts_while_another_works_sees_its_work(self):
        a, b = folder.Folder(self.dir), folder.Folder(self.dir)

        def write():
            with open(a.at("a.txt"), "w", encoding="utf-8") as f:
                f.write("x")
        with a.alone():
            a.do("a", 1, ["a.txt"], write)
        with b.alone():
            self.assertFalse(b.do("a", 1, ["a.txt"], write))

    def test_two_runs_do_not_share_a_folder(self):
        self.maker().new(script=SCRIPT)
        with folder.Folder(self.dir).alone(), self.assertRaisesRegex(folder.Trouble, "another run"):
            self.maker().go()

    def test_a_full_disk_stops_before_the_step_and_says_so(self):
        self.maker().new(script=SCRIPT)
        with mock.patch.object(folder.shutil, "disk_usage", return_value=mock.Mock(free=5e6)), self.assertRaisesRegex(folder.Trouble, "5 MB of free space"):
            self.maker().go()

    def test_from_a_sentence_it_stops_for_the_words_first(self):
        script = {"title": "Dawn", "beats": [{"id": "a", "picture": "A baker opens her oven before sunrise", "lines": [{"say": "Every morning starts in the dark.", "by": "narrator"}]},
                                             {"id": "b", "picture": "The baker looks up", "lines": [{"say": "Lumo.", "by": "narrator"}, {"show": "Lumo", "as": "title"}]}]}
        self.maker().new("a film about my lamp", subject={"name": "Lumo", "one_line": "A lamp.", "for_whom": "sleepers"})

        def run(r):
            for i in (1, 2, 3):
                self.maker().f.write(f"room/script-{i}.json", {**script, "title": f"Dawn {i}"})
            with open(os.path.join(self.dir, "room", "page.html"), "w", encoding="utf-8") as f:
                f.write("Dawn 1, Dawn 2, Dawn 3")
            return [{"script": {**script, "title": f"Dawn {i}"}} for i in (1, 2, 3)]
        with mock.patch.object(room.Room, "run", run):
            with self.assertRaisesRegex(folder.Stop, "1. Dawn 1; 2. Dawn 2; 3. Dawn 3"):
                self.maker().go()
            with self.assertRaisesRegex(ValueError, "1, 2 or 3"):
                self.maker().yes("the second")
            page = os.path.join(self.dir, "room", "page.html")
            with open(page, encoding="utf-8") as f:
                shown = f.read()
            for name, text in (("page.html", "another page"), ("script-2.json", json.dumps({**script, "title": "Other"}))):
                with open(os.path.join(self.dir, "room", name), "w", encoding="utf-8") as f:
                    f.write(text)
                with self.assertRaisesRegex(ValueError, "not what he was shown"):
                    self.maker().yes("the second one", 2)
                with self.assertRaises(folder.Stop):
                    self.maker().go()
            self.assertTrue(shown)
            self.maker().yes("the second one", 2)
            self.assertEqual([board.words(x) for x in self.maker().words()], ["A baker opens her oven before sunrise", "Every morning starts in the dark.", "The baker looks up", "Lumo.", "Lumo"])
        self.assertEqual(self.tools.paint.jobs, [])


class Steps(unittest.TestCase):
    def test_a_step_that_left_no_file_or_an_empty_one_is_not_done(self):
        with tempfile.TemporaryDirectory() as d:
            f = folder.Folder(d)
            for work in (lambda: None, lambda: open(f.at("a.txt"), "w").close()):
                with self.assertRaisesRegex(folder.Trouble, "a.txt"):
                    f.do("a", 1, ["a.txt"], work)
                self.assertFalse(folder.Folder(d).done("a", 1))

    def test_half_a_file_is_never_taken_for_a_whole_one(self):
        with tempfile.TemporaryDirectory() as d:
            f = folder.Folder(d)

            def write(text, die=False):
                with open(f.at("a.txt"), "w", encoding="utf-8") as g:
                    g.write(text)
                if die:
                    raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                f.do("a", 1, ["a.txt"], lambda: write("ha", True))
            self.assertFalse(folder.Folder(d).done("a", 1))
            self.assertTrue(folder.Folder(d).do("a", 1, ["a.txt"], lambda: write("whole")))
            self.assertFalse(folder.Folder(d).do("a", 1, ["a.txt"], lambda: write("again")))
            with self.assertRaises(KeyboardInterrupt):
                folder.Folder(d).do("a", 2, ["a.txt"], lambda: write("whole", True))       # dies after writing what looks like the old file
            self.assertFalse(folder.Folder(d).done("a", 1))


    def test_no_older_film_is_ever_lost(self):
        with tempfile.TemporaryDirectory() as d:
            f = folder.Folder(d)

            def films():
                out = {}
                for n in sorted(os.listdir(d)):
                    if n.startswith("film"):
                        with open(f.at(n), encoding="utf-8") as g:
                            out[n] = g.read()
                return out

            def finish(text):
                with open(f.at("film.mp4"), "w", encoding="utf-8") as g:
                    g.write(text)
            for text in ("A", "B", "C"):
                finish(text)
                f.retire()
            self.assertEqual(films(), {"film (older version).mp4": "A", "film (older version 2).mp4": "B", "film (older version 3).mp4": "C"})
            os.unlink(f.at("film (older version).mp4"))                 # he threw one away: the others stay, and the newest still has the highest number
            finish("D")
            f.retire()
            self.assertEqual(films(), {"film (older version 2).mp4": "B", "film (older version 3).mp4": "C", "film (older version 4).mp4": "D"})
            f.retire()                                                  # nothing to put away
            self.assertEqual(sorted(films().values()), ["B", "C", "D"])
            finish("D")                                                 # the same film again: a copy too many is better than one too few
            f.retire()
            self.assertEqual(sorted(films().values()), ["B", "C", "D", "D"])

    def test_a_link_to_the_film_is_not_a_copy_of_it(self):
        with tempfile.TemporaryDirectory() as d:
            f = folder.Folder(d)
            with open(f.at("film.mp4"), "w", encoding="utf-8") as g:
                g.write("A")
            os.symlink(f.at("film.mp4"), f.at("film (older version).mp4"))
            f.retire()
            with open(f.at("film (older version 2).mp4"), encoding="utf-8") as g:
                self.assertEqual(g.read(), "A")

    def test_a_name_he_gave_a_copy_himself_stops_nothing(self):
        for his in ("film (older version 1).mp4", "film (older version 7).mp4", "film (older version 0).mp4"):
            with tempfile.TemporaryDirectory() as d:
                f = folder.Folder(d)
                for name, text in ((his, "his"), ("film.mp4", "A")):
                    with open(f.at(name), "w", encoding="utf-8") as g:
                        g.write(text)
                f.retire()
                got = {}
                for n in os.listdir(d):
                    if n.startswith("film"):
                        with open(f.at(n), encoding="utf-8") as g:
                            got[g.read()] = n
                self.assertEqual((got["his"], len(got), "film.mp4" in got.values()), (his, 2, False))

    def test_a_film_that_appears_at_the_last_moment_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            f = folder.Folder(d)
            for name, text in (("film (older version).mp4", "his"), ("film.mp4", "A")):
                with open(f.at(name), "w", encoding="utf-8") as g:
                    g.write(text)
            with mock.patch.object(folder.os, "listdir", return_value=[]):         # it was not there yet when the names were read
                f.retire()
            got = []
            for name in ("film (older version).mp4", "film (older version 2).mp4"):
                with open(f.at(name), encoding="utf-8") as g:
                    got.append(g.read())
            self.assertEqual(got, ["his", "A"])


class Script(unittest.TestCase):
    def test_every_line_of_his_script_stays_as_it_is(self):
        got = board.lines_of("OLD MAN: no\n\n(He waits)\nDoha: Who's there?\nSHOW: 3:07\nIt was late: too late, he thought.\nThe time is 3:07.")
        self.assertEqual([{k: v for k, v in x.items() if k != "id"} for x in got],
                         [{"say": "no", "by": "OLD MAN"}, {"see": "He waits"}, {"say": "Who's there?", "by": "Doha"}, {"show": "3:07"}, {"say": "It was late: too late, he thought.", "by": "narrator"},
                          {"say": "The time is 3:07.", "by": "narrator"}])
        with self.assertRaises(ValueError):
            board.lines_of(" \n ")

    def test_brackets_are_seen_only_where_they_are_a_direction(self):
        got = lambda t: [{k: v for k, v in x.items() if k != "id"} for x in board.lines_of(t)]
        n = lambda t: {"say": t, "by": "narrator"}
        self.assertEqual(got("(whispering) Come here. (softly)"), [{"see": "whispering"}, n("Come here."), {"see": "softly"}])
        self.assertEqual(got("MIRA: (whispering) Come here."), [{"see": "whispering"}, {"say": "Come here.", "by": "MIRA"}])
        self.assertEqual(got("(He waits (a long time))"), [{"see": "He waits (a long time)"}])
        self.assertEqual(got("MIRA: Come here (softly)"), [{"say": "Come here", "by": "MIRA"}, {"see": "softly"}])
        self.assertEqual(got("MIRA: We open at nine (ten in winter)."), [{"say": "We open at nine (ten in winter).", "by": "MIRA"}])
        for prose in ("The shop (closed on Sunday) is mine.", "We open at nine (ten in winter)."):
            self.assertEqual(got(prose), [n(prose)])

    def test_a_seed_is_a_whole_number(self):
        for seed, ok in ((1, True), (4, True), ("abc", False), (None, False), (True, False), (1.5, False), (-1, False)):
            self.assertEqual("seed" not in self.faults(lambda b: b["shots"][0].update(seed=seed)), ok, seed)

    def test_a_line_without_words_is_no_line_to_speak(self):
        self.assertEqual([board.words(x) for x in board.lines_of("Hello there.\n---\n* * *\nGoodbye.")], ["Hello there.", "Goodbye."])
        with self.assertRaisesRegex(ValueError, "MIRA: ..."):
            board.lines_of("MIRA: ...")
        with self.assertRaises(ValueError):
            board.lines_of("---")

    def test_a_person_and_a_shot_do_not_share_a_name(self):
        def change(b):
            b["people"] = {"oven": LOOK}
            for s in b["shots"]:
                s["who"] = ["oven"]
        self.assertIn("both called oven", self.faults(change))

    def faults(self, change):
        b = shots()
        change(b)
        return " | ".join(board.faults(b, board.lines_of(SCRIPT)))

    def test_a_good_shot_list_passes(self):
        self.assertEqual(self.faults(lambda b: None), "")

    def test_no_line_is_lost_moved_doubled_or_made_up(self):
        def at(i, v):
            return lambda b: b["shots"][i].update(lines=v)
        self.assertIn("in no shot: 'Every morning", self.faults(at(0, ["L1"])))
        self.assertIn("not in the order", self.faults(at(0, ["L2", "L1"])))
        self.assertIn("used twice", self.faults(at(1, ["L2", "L3"])))
        self.assertIn("'L9' is not a line", self.faults(at(1, ["L3", "L9"])))

    def test_the_directors_rules(self):
        self.assertIn("same size and angle", self.faults(lambda b: b["shots"][1].update(size="medium")))
        b = shots()
        self.assertEqual(board.style(b, board.lines_of(SCRIPT)), [])
        b["shots"][1]["size"] = "insert"
        self.assertIn("no face is seen close", board.style(b, board.lines_of(SCRIPT))[0])
        self.assertIn("split it", self.faults(lambda b: b["shots"][1].update(new="", hold=3)))
        self.assertIn("describe the face", self.faults(lambda b: b["people"].update(mira="a woman")))
        self.assertIn("MIRA speaks and has no voice", self.faults(lambda b: b.update(voices={})))

    def test_nonsense_is_refused_and_never_crashes(self):
        for bad in (None, [], {}, {"shots": []}, {"shots": [1]}, {"shots": [{}]}):
            self.assertTrue(board.faults(bad, board.lines_of(SCRIPT)))
        for k in ("id", "lines", "picture", "size", "angle", "who", "move", "light", "music", "hold", "same_as", "new"):
            for v in (7, "zzz", ["x"], {"x": 1}, [{"id": "mira"}], [["L3"]], [None], True, -1, float("nan")):
                b = shots()
                b["shots"][1][k] = v
                got = board.faults(b, board.lines_of(SCRIPT))
                if not (k == "id" and v == "zzz" or k == "new" and v == "zzz"):
                    self.assertTrue(got, (k, v))

    def test_the_person_and_the_place_are_in_every_prompt_in_the_same_words(self):
        b = shots()
        ps = [board.prompt(b, s) for s in b["shots"]]
        for p in ps:
            self.assertIn(LOOK, p)
            self.assertIn("a small bakery with a brick oven", p)
            self.assertIn("No text", p)
        self.assertIn("fills about half", ps[1])


class Times(unittest.TestCase):
    def setUp(self):
        self.lines, self.b = board.lines_of(SCRIPT), shots()
        self.said = {"L2": 2.0, "L3": 5.0, "L4": .8}
        self.t = times.make(self.b, self.lines, self.said, 24)

    def test_every_line_ends_inside_its_own_shot(self):
        for s in self.t["shots"]:
            for x in s["talk"]:
                self.assertLess(x["at"] + x["seconds"], s["seconds"])
        self.assertEqual(self.t["frames"], sum(s["frames"] for s in self.t["shots"]))

    def test_a_name_said_and_written_comes_at_one_moment(self):
        end = self.t["shots"][-1]
        self.assertEqual(end["titles"][0]["at"], end["talk"][0]["at"])
        self.assertGreater(end["titles"][1]["at"], end["titles"][0]["at"])
        self.assertGreater(end["seconds"] - end["titles"][1]["at"], 1.6)

    def test_a_line_has_its_caption_unless_its_title_is_there_while_it_is_said(self):
        for script, captioned in (("Hello there.\nWe are open today.\nSHOW: Hello there.", ["L1", "L2"]), ("Hello there.\nSHOW: Hello there.\nWe are open today.", ["L3"]), ("SHOW: Hello there.\nHello there.\nWe are open today.", ["L3"]), ("SHOW: Hello there.\nWe are open today.\nHello there.", ["L2"])):
            lines = board.lines_of(script)
            s = {"id": "a", "lines": [x["id"] for x in lines], "picture": "x", "size": "medium", "angle": "front", "who": [], "move": "push", "light": "warm", "music": "quiet"}
            shot = times.make({"shots": [s]}, lines, {x["id"]: 1.2 for x in lines if "say" in x}, 24)["shots"][0]
            self.assertEqual(sorted({x["id"] for x in times.lettering(shot, 1080, 1920, lambda t: []) if x["kind"] == "caption"}), captioned, script)

    def test_written_lines_that_do_not_fit_on_one_picture_get_more_pictures(self):
        lines = board.lines_of("\n".join(["SHOW: Hello there."] * 20))
        s = lambda i, ids: {"id": i, "lines": ids, "picture": "The oven glows in the dark bakery before dawn", "size": "medium", "angle": "front", "who": [], "move": "push", "light": "warm", "music": "quiet", "new": "x"}
        ids = [x["id"] for x in lines]
        self.assertIn("a: 20 written lines", times.crowded({"shots": [s("a", ids)]}, lines, 1080, 1920)[0])
        few = [s(f"s{k}", ids[k:k + 3]) for k in range(0, 20, 3)]
        self.assertEqual(times.crowded({"shots": few}, lines, 1080, 1920), [])
        for x in times.make({"shots": few}, lines, {}, 24)["shots"]:
            for t in times.lettering(x, 1080, 1920, lambda t: []):
                b = words.box(t["text"], t["y"], 1080, 1920, t["size"], t["bold"])
                self.assertTrue(b[1] >= words.SAFE[0] - .001 and b[1] + b[3] <= words.SAFE[1] + .001, b)

    def test_a_long_shot_jumps_closer_and_a_short_one_does_not(self):
        self.assertIsNone(self.t["shots"][0]["closer_at"])
        c = self.t["shots"][1]["closer_at"]
        self.assertTrue(0 < c < self.t["shots"][1]["seconds"])
        s = self.t["shots"][1]
        self.assertGreater(shoot.zoom(s, c + .01, 0), shoot.zoom(s, c - .1, 0))

    def test_music_has_one_piece_for_one_mood_and_covers_the_film(self):
        got = times.music([{"music": m, "start": i, "seconds": 1} for i, m in enumerate(("quiet", "quiet", "hope", "resolve"))])
        self.assertEqual(got, [{"mood": "quiet", "at": 0, "to": 2}, {"mood": "hope", "at": 2, "to": 3}, {"mood": "resolve", "at": 3, "to": 4}])


class Letters(unittest.TestCase):
    def test_the_fonts_are_files_in_the_repository(self):
        with mock.patch.dict(os.environ, {"FONTCONFIG_FILE": "/nowhere"}):
            words.font.cache_clear()
            self.assertGreater(words.font(40).getlength("Aidal"), 60)
        self.assertEqual(words.missing("Aidal – “Yes.” é"), "")
        self.assertEqual(words.missing("日"), "日")

    def test_phrases_keep_every_word_and_are_short(self):
        for text in ("It costs 3.50 a day.", "The time is 3:07.", "Ada has lost this fight 9,000 times, and more.", "Go to example.com today, please.", "Orders. Bills. Staff. Customers.", "If you ever wonder who opens the shop on Saturday, it is you, and it was always you.", "Hi"):
            ps = words.phrases(text)
            self.assertEqual(" ".join(ps), text)
            self.assertTrue(all(len(p.split()) <= words.MOST for p in ps), ps)

    def test_a_title_with_another_number_or_sign_stands_for_no_caption(self):
        for said, shown in (("The temperature is -5 degrees.", "The temperature is 5 degrees."), ("It is −5 now.", "It is 5 now."), ("Save $5 now.", "Save 5% now."), ("It costs $5.", "It costs €5."), ("It weighs .5 grams.", "It weighs 5 grams."),
                            ("It costs 3.50.", "It costs 3, 50."), ("We serve 5-10 people.", "We serve 5, 10 people."), ("Over 200+ cups.", "Over 200 cups.")):
            self.assertFalse(times.same(said, shown), (said, shown))
            b, lines = shots(), board.lines_of(f"{said}\nSHOW: {shown}")
            b["shots"] = [{**b["shots"][0], "lines": [x["id"] for x in lines]}]
            t = times.make(b, lines, {lines[0]["id"]: 2.0}, 24)
            self.assertIn("caption", [x["kind"] for x in times.lettering(t["shots"][0], 384, 672, lambda t: [])], (said, shown))
        for said, shown in (("It is -5 degrees.", "IT IS −5 DEGREES!"), ("Open 9–5, all week.", "Open 9-5 all week"), ("Lumo.", "LUMO"), ("Don't go, “friend”.", "Don’t go friend"), ("A twenty-one day trip.", "A twenty one day trip"), ("Only $9.99!", "only $9.99")):
            self.assertTrue(times.same(said, shown), (said, shown))

    def test_a_caption_keeps_clear_of_a_face_and_inside_the_safe_area(self):
        face = [.2, .45, .6, .3]
        for text in ("You run a business.", "When you run a business, you are its memory."):
            y = words.place(text, words.CAPTION, 1080, 1920, [face])
            b = words.box(text, y, 1080, 1920, words.CAPTION)
            self.assertEqual(words.overlap(b, face), 0)
            self.assertTrue(b[1] >= words.SAFE[0] and b[1] + b[3] <= words.SAFE[1], b)

    def test_no_text_reaches_the_buttons_at_the_side(self):
        """V46's rule R08: 65 to 888 of 1080."""
        for text, size, bold in (("When you run a business, you are its memory.", words.CAPTION, True), ("Helps you manage your whole business, every day of the week.", words.LINE, False),
                                 ("Extraordinarily", words.HERO, True), ("Good morning", words.HERO, True), ("Incomprehensibilities everywhere", words.CAPTION, True)):
            b = words.box(text, .5, 1080, 1920, size, bold)
            self.assertTrue(b[0] >= 65 / 1080 and b[0] + b[2] <= 888 / 1080, (text, b))

    def test_letters_are_readable_on_white_and_on_black(self):
        for grey in (250, 5):
            img = np.full((960, 540, 3), grey, np.float32)
            words.draw(img, "You make the call.", .5, .05, 1)
            ink, _ = words.strip("You make the call.", 540, 960, .05)
            a = 480 - ink.shape[0] // 2
            part, near = img[a:a + ink.shape[0]].mean(2), cv2.dilate(ink, np.ones((7, 7))) - ink
            lin = lambda v: (np.clip(v, 0, 255) / 255) ** 2.2
            self.assertGreater((lin(part[ink > .95]).mean() + .05) / (lin(part[near > .95]).mean() + .05), 3)


class Camera(unittest.TestCase):
    def setUp(self):
        t, img = Tools(), picture()
        self.p = shoot.Painting(img, shoot.prepare(img, t.cut, t.depth), SIZE)

    def shot(self, **k):
        return {"seconds": 2.0, "fps": 24, "move": "push", "light": "warm", "size": "medium", "painted_size": "medium", "closer_at": None, "texts": [], **k}

    def test_every_move_fills_the_frame_and_moves(self):
        for m in board.MOVES:
            a, b = (shoot.frame(self.p, self.shot(move=m), t, 100 + int(t * 24), 1000) for t in (.0, 1.9))
            self.assertEqual(a.shape, (SIZE[1], SIZE[0], 3))
            self.assertGreater(np.abs(a.astype(float) - b).mean(), .5 if m == "still" else 1, m)

    def test_a_close_shot_painted_too_far_away_is_brought_closer(self):
        close = self.shot(size="close", painted_size="close")
        for painted, lo, hi in ((.25, .34, .38), (.40, .40, .42), (.12, .18, .20)):
            self.p.faces = [[.4, .2, .2, painted]]
            self.assertTrue(lo <= shoot.face_boxes(self.p, close, 0)[0][3] <= hi, (painted, shoot.face_boxes(self.p, close, 0)))

    def test_the_same_frame_is_the_same_picture(self):
        a, b = (shoot.frame(self.p, self.shot(), .5, 40, 1000) for _ in range(2))
        self.assertTrue(np.array_equal(a, b))

    def test_a_near_thing_moves_more_than_a_far_one(self):
        flat = np.zeros((672, 384, 3), np.uint8)
        flat[::16], flat[:, ::16] = 255, 255
        know = {"m": np.zeros((672, 384), np.uint8), "d": np.zeros((168, 96), np.float32), "faces": np.zeros((0, 4))}
        know["m"][220:, 120:260], know["d"][55:, 30:65] = 255, 5
        p = shoot.Painting(flat, know, SIZE)
        a, b = p.through(.05, -.05, 0, 0), p.through(.05, .05, 0, 0)
        near, far = (np.abs(cv2.phaseCorrelate(*(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[r].astype(np.float64) for x in (a, b)))[0][0]) for r in ((slice(250, 350), slice(95, 175)), (slice(20, 120), slice(20, 100))))
        self.assertNotAlmostEqual(near, far, delta=.3)


class Sound(unittest.TestCase):
    def test_a_name_is_said_his_way_and_the_rest_is_left_alone(self):
        got = sound.phonemes("Aidal helps you, and Aidal's quick.", {"Aidal": "ˈeɪdˌɑːl"}, lambda t: t.strip().upper())
        self.assertEqual(got.count("ˈeɪdˌɑːl"), 2)
        self.assertIn("HELPS YOU, AND", got)
        self.assertIsNone(sound.phonemes("The Aidals of this world.", {"Aidal": "x"}, str))

    def test_what_a_recogniser_makes_of_a_name_does_not_count_and_a_lost_word_does(self):
        self.assertFalse(sound.heard_wrong("Aidal helps you manage it all.", "A doll helps you manage it all.", ["Aidal"]))
        self.assertFalse(sound.heard_wrong("Aidal.", "A doll.", ["Aidal"]))
        self.assertTrue(sound.heard_wrong("Aidal.", "", ["Aidal"]))
        self.assertTrue(sound.heard_wrong("All on you.", "All on use.", ["Aidal"]))
        for lost in ("A doll helps you.", "", "something unrelated", "A doll.", "I'd all.", "The weather is fine today in Paris.", "helps you", "A doll helps you manage it all and then some more words that nobody wrote."):
            self.assertTrue(sound.heard_wrong("Aidal helps you manage it all.", lost, ["Aidal"]), lost)
        for near in ("Idle helps you manage it all.", "Eye doll helps you manage it all.", "Aidal helps you manage it all.", "Idol helps you to manage it all."):
            self.assertFalse(sound.heard_wrong("Aidal helps you manage it all.", near, ["Aidal"]), near)
        self.assertFalse(sound.heard_wrong("This is Aidal.", "This is a doll.", ["Aidal"]))
        self.assertTrue(sound.heard_wrong("This is Aidal.", "This is.", ["Aidal"]))
        self.assertTrue(sound.heard_wrong("Meet Aidal today.", "Meat a doll two day.", ["Aidal"]))

    def test_a_number_may_be_written_either_way(self):
        for said, heard in (("It costs three dollars.", "It costs $3."), ("We open at seven thirty.", "We open at 7.30."), ("Forty cups by Friday.", "40 cups by Friday."), ("It takes 15 minutes.", "It takes fifteen minutes."),
                            ("Nine thousand times.", "9,000 times."), ("One hundred and five orders came.", "105 orders came."), ("The third time.", "The 3rd time."), ("We save 20% of it.", "We save twenty percent of it."), ("It costs three dollars and five cents.", "It costs $3.05."), ("It costs three fifty.", "It costs $3.50."),
                            ("It costs $3.50.", "It costs three dollars and fifty cents."), ("Three point five metres.", "3.5 metres."), ("At seven oh five.", "At 7:05."), ("We open at seven.", "We open at 7:00."), ("In twenty twenty six.", "In 2026."),
                            ("One, two, three, go.", "1, 2, 3, go."), ("Three and four make seven.", "3 and 4 make 7."), ("A hundred orders.", "100 orders."), ("One point five million cups.", "1.5 million cups."), ("It made $2 million.", "It made two million dollars."),
                            ("The twenty first order.", "The 21st order."), ("Five cents.", "$0.05."), ("Back in the nineties.", "Back in the 90s"), ("Back in the nineteen nineties.", "Back in the 1990s"), ("In the 1980s it was new.", "In the nineteen eighties it was new."), ("You can't lose an order again today.", "You cannot lose an order again today."), ("It is not very late and we work all week.", "It's not very late and we work all week."), ("We are not open on Sundays but we work all week.", "We are not closed on Sundays but we work all week."), ("We cannot do this without you and your people.", "We can not do this without you and your people."), ("It is not true, and we are late, says everybody here.", "It isn't true and we are late says everybody here."), ("Open till 7 p.m. today.", "Open till seven PM today."), ("Two thousand and five was cold.", "2005 was cold."), ("Three hundred and fifty two cups.", "352 cups."), ("It costs three fifty.", "It costs 350."), ("It costs three fifty.", "It costs $350."), ("We open at seven thirty every day.", "We open at 730 every day."), ("It costs $3.00.", "It costs three dollars."), ("Two million five hundred thousand cups.", "2.5 million cups."),
                            ("One in ten of us.", "1 in 10 of us."), ("Budget $350 for delivery and three fifty for tea.", "Budget $350 for delivery and $3.50 for tea."), ("Budget three fifty for delivery and $350 for installation.", "Budget $3.50 for delivery and $350 for installation."),
                            ("Two and two and two is six.", "2 and 2 and 2 is 6."), ("We don't open on Sundays.", "We do not open on Sundays."), ("I cannot help you.", "I can't help you."), ("It will not stop.", "It won’t stop."), ("It's not late.", "It isn't late."),
                            ("It is late.", "It's late."), ("You'll see.", "You will see."), ("We're open.", "We are open."), ("I'm here.", "I am here."), ("They've gone.", "They have gone."), ("Let's go.", "Let us go."), ("That is Ada's shop.", "That's Ada's shop."), ("Our sale ends on the 15th of May.", "Our sale ends on the fifteenth of May."), ("The thirtieth.", "The 30th."), ("The forty first time.", "The 41st time."), ("The ninetieth day.", "The 90th day."),
                            ("The hundredth order.", "The 100th order."), ("The two hundred and fifth order.", "The 205th order."), ("The thousandth order.", "The 1,000th order."), ("It costs five dollars and five cents.", "It costs $5 and 5 cents."), ("It made 1.5 million dollars.", "It made $1.5 million."), ("It costs 3.50 euros.", "It costs €3.50."), ("Studio 54 is open.", "Studio fifty four is open."), ("Three point two five metres.", "3.25 metres."), ("At seven oh five.", "At 7 05."), ("The cable is 3.50 metres long.", "The cable is three point five metres long."), ("It is three point five metres long.", "It is 3.50 metres long."), ("It costs $3.50.", "It costs $3.5."), ("Version two point oh.", "Version 2."), ("It weighs 0.250 grams.", "It weighs 0.25 grams."), ("The temperature is -5 degrees today.", "The temperature is minus five degrees today."), ("It is minus three point five outside.", "It is -3.5 outside."), ("Negative five.", "Minus 5."), ("Ten minus five is five.", "10 minus 5 is 5."), ("It lost -$20 today.", "It lost minus twenty dollars today."), ("We serve 5–10 people every day.", "We serve five to ten people every day."), ("We serve 5-10 people every day.", "We serve 5 to 10 people every day."), ("It costs 150 cents today.", "It costs $1.50 today."), ("Usage costs 0.5 cents per request today.", "Usage costs $0.005 per request today."), ("Usage costs 0.5 cents per request today.", "Usage costs half a cent per request today."), ("It costs 99.9 cents today.", "It costs $0.999 today."), ("It costs half a dollar today.", "It costs $0.50 today."), ("It costs 150.5 cents today.", "It costs $1.505 today."), ("It costs 150 cents today.", "It costs a hundred and fifty cents today."), ("It costs 200 cents today.", "It costs $2 today."), ("It costs 105¢ today.", "It costs $1.05 today."), ("It costs 1050 pence today.", "It costs £10.50 today."), ("It costs 5 dollars and 150 cents.", "It costs $6.50."), ("Our X200 blender is available in store today.", "Our X two hundred blender is available in store today."), ("Our X200 blender is available in store today.", "Our X-200 blender is available in store today."), ("Use code SAVE20 today.", "Use code Save 20 today."), ("Use code SAVE20 today.", "Use code save twenty today."), ("Take the M25 to the F-16 show.", "Take the M 25 to the F16 show."), ("Print it on A4 paper.", "Print it on a four paper."), ("Our B2B offer on MP3s.", "Our B2B offer on MP3s."), ("We are open from 9am to 5pm every day.", "We are open from nine a.m. to five p.m. every day."), ("Come at 7pm tonight and bring a friend.", "Come at 7 p. m. tonight and bring a friend."), ("We are open 7-9pm on every day of the week.", "We are open 7 p.m. to 9 p.m. on every day of the week."), ("Come at 7:00 pm and bring a friend with you.", "Come at 7 PM and bring a friend with you."), ("We expect 5000-12001 people.", "We expect five thousand to twelve thousand and one people."), ("We serve five to ten people every day.", "We serve 5-10 people every day."), ("It costs $5-$10.", "It costs five to ten dollars."), ("Open 7:30-9:00.", "Open 7.30 to 9."), ("A 5-10-day trip.", "A five to ten day trip."),
                            ("Call 555-1234 today.", "Call 5551234 today."), ("Call 0800-123-456 today.", "Call 0800 123456 today."), ("In room 3, 50 people wait.", "In room 3 50 people wait."), ("Tickets cost $5, $10 and $20 today.", "Tickets cost five dollars, ten dollars and twenty dollars today."), ("It costs three dollars fifty.", "It costs $3.50."), ("It costs £3.50.", "It costs three pounds fifty."), ("It costs three fifty dollars.", "It costs $350."),
                            ("We accept one half of the total today.", "We accept 1/2 of the total today."), ("A third of it.", "1/3 of it."), ("Open 24/7.", "Open twenty four seven."), ("Come at 7 o'clock.", "Come at 7:00."), ("Eighty five, twenty three percent, 5 and 3%.", "85, 23%, five and three percent."), ("Forty, one third and eight.", "40, 1/3 and eight."), ("We serve 1 million 500 thousand people every year.", "We serve 1500000 people every year."), ("We sold 3 thousand 200 cups.", "We sold three thousand two hundred cups."), ("We sold 2 hundred and 5 cups.", "We sold 205 cups."), ("It costs £.20.", "It costs twenty pence."), ("It costs £3.05.", "It costs three pounds and five pence."), ("Ready at 7:05.", "Ready at 7 oh 5."), ("Call 555-1234, 24/7.", "Call 555-1234-247."), ("We are here 24/7 for you.", "We are here twenty four seven for you."), ("Rent is $750-1250 a month.", "Rent is $750 to $1,250 a month."), ("Weddings of 100-1000 guests.", "Weddings of 100 to 1,000 guests."), ("8:05, 5,800 cups.", "8 oh 5, 5,800 cups."), ("Built in nineteen oh five.", "Built in 1905."), ("Open 24/7, nine out of ten days.", "Open 24/7, 9/10 days."), ("Call 555-1234, 555-1235.", "Call 5 5 5 1 2 3 4, 5 5 5 1 2 3 5."), ("Call 467-910-3543, 6:13 today.", "Call 467-910-3543, 6:13 today."), ("Prices are 10000, 20000 today. Call 050-1234567.", "Prices are 10000, 20000 today. Call 050-1234567."), ("Call 555-1234 or 555-1235, from 5 to 9.", "Call 555-1234 or 5 5 5 1 2 3 5 from five to nine."), ("We began in the 1910s.", "We began in the nineteen tens."), ("We began in the 1900s.", "We began in the nineteen hundreds."), ("We began in the nineteen tens.", "We began in the 1910s."), ("From 7:30-9:00, 10-2.", "From 7:30 to 9 o'clock, 10 to 2."), ("Call 050-1234567.", "Call 0501234567."), ("Call us at 250-4000.", "Call us at 2-5-0-4-0-0-0."), ("Call 050-1234567 today.", "Call zero five zero one two three four five six seven today."), ("Call 050-1234567 today.", "Call 0 5 0, 1 2 3 4 5 6 7 today."), ("Call 555-1234, 24/7.", "Call five five five one two three four, 24/7."), ("Call 555-1234, 3 lines open.", "Call 5 5 5 1 2 3 4, 3 lines open."), ("Call 555-1234, 24/7.", "Call 555-1234 24-7."), ("Call 050-1234567.", "Call 050-123-4567."), ("A thirty second ad.", "A 30-second ad."), ("A thirty second ad.", "A 30 second ad."), ("Our score is nine out of ten.", "Our score is 9/10."), ("Two thirds of it.", "2/3 of it."), ("Now half price.", "Now 1/2 price."), ("It is five times faster.", "It is 5x faster."), ("We are number one in town.", "We are No. 1 in town."), ("Pay £4.99 a month, cancel anytime.", "Pay £4.99 a month, cancel any time."), ("Only 99¢ each.", "Only 99 cents each."), ("Only 99 cents each.", "Only 99¢ each."), ("Move it minus one half inch today.", "Move it -0.5 inch today."), ("Open every day, 7-9pm.", "Open every day, 7-9 p.m."), ("Open 9am-5pm.", "Open 9 a.m. to 5 p.m."), ("We expect 500-1000 people.", "We expect five hundred to one thousand people."), ("Just $9.99/month.", "Just $9.99 a month."), ("Back in the 2000s.", "Back in the two thousands."), ("Use half a cup.", "Use .5 a cup."), ("A quarter of it.", "0.25 of it."), ("It took two and a quarter hours.", "It took 2.25 hours."), ("It made two and a half million dollars.", "It made $2.5 million."), ("It made half a million.", "It made 500,000."), ("It costs two and a half dollars.", "It costs $2.50."), ("Three and three quarters.", "3 3/4."), ("We open at 7:05 every day.", "We open at 705 every day."), ("We raised $1.5M last year.", "We raised $1.5 million last year."), ("We raised $10k last year.", "We raised ten thousand dollars last year."), ("We are open 24/7 for you.", "We are open 24-7 for you."), ("In two thousand, five hundred of them.", "In 2,500 of them."),
                            ("A twenty-one day trip.", "A 21-day trip."), ("A second look.", "A second look."),
                            ("We are the number one bakery in town.", "We are the No. 1 bakery in town."), ("We're number one!", "We're #1!"), ("Nobody's going to answer the phone.", "Nobody is going to answer the phone."), ("This one is better.", "This one's better."), ("No one's here.", "No one is here."), ("Ten per cent off.", "10% off."),
                            ("Come on May fifth, twenty twenty six.", "Come on May 5th, 2026."), ("Call 0800 123 456 today.", "Call 0800 123456 today."), ("Call 0800 123456 today.", "Call 0800 123 456 today."), ("Call 1545 00 today.", "Call 154500 today."), ("Call 0800 35 00.", "Call 0800 3500."),
                            ("It weighs .5 grams.", "It weighs zero point five grams."), ("It weighs .5 grams.", "It weighs 0.5 grams."), ("It weighs point five grams.", "It weighs .5 grams."), ("It costs $.50.", "It costs fifty cents."), ("It costs fifty cents today.", "It costs $0.5 today."), ("It costs 50 cents today.", "It costs $.5 today."), ("It fell to -.5 today.", "It fell to minus zero point five today."), ("It fell to minus point five today.", "It fell to -.5 today."), ("At this point five people left.", "At this point, 5 people left.")):
            self.assertFalse(sound.heard_wrong(said, heard, []), (said, heard))
        for said, heard in (("It costs three dollars.", "It costs."), ("Forty cups by Friday.", "Cups by Friday."), ("We open at seven thirty.", "We are open."), ("It costs three dollars and five cents.", "It costs three dollars."), ("It costs three dollars and five cents.", "It costs $5."), ("Three and four make seven.", "Four make seven."),
                            ("Three and four make seven.", "Three make seven."), ("Nine thousand times.", "Nine times."), ("We open at seven thirty.", "We open at seven."), ("It takes 15 minutes.", "It takes 50 minutes."), ("It costs $3.50.", "It costs $350."), ("It costs three hundred fifty.", "It costs $3.50."), ("It costs three hundred fifty.", "It costs three fifty."), ("At seven oh five.", "At 7:50."), ("1.5 million cups.", "1.5 cups."), ("One, two, three, go.", "12, 3, go."), ("Twelve three.", "One twenty three."), ("Back in the nineties.", "Back in the 80s."), ("We are not open on Sunday morning.", "We are now open on Sunday morning."),
                            ("You will never lose an order again.", "You will lose an order again."), ("We are not open on Sunday, but open on Monday.", "We are open on Sunday, but not open on Monday."),
                            ("We are the number one bakery.", "We are the number two bakery."),
                            ("Come on May fifth, twenty twenty six.", "Come on May 5th, 2062."), ("Come on May fifth, twenty twenty six.", "Come on May 5th, 2020."), ("Call 0800 123 456 today.", "Call 0800 123465 today."), ("Room one, twenty three.", "Room 12, 3."), ("We serve 5–10 people every day.", "We serve 510 people every day."), ("We serve 5-10 people every day.", "We serve 510 people every day."), ("It costs 150 cents today.", "It costs $0.15 today."), ("Usage costs 0.5 cents per request today.", "Usage costs $0.50 per request today."), ("Usage costs 0.5 cents per request today.", "Usage costs 0.5 dollars per request today."), ("It costs 99.9 cents today.", "It costs $99.90 today."), ("It costs 150 cents today.", "It costs $15.00 today."), ("It costs 105 cents today.", "It costs $1.50 today."), ("It costs 5 dollars and 150 cents.", "It costs $5.15."), ("Our X200 blender is available in store today.", "Our X300 blender is available in store today."), ("Our X200 blender is available in store today.", "Our X blender is available in store today."), ("Use code SAVE20 at the checkout today, friends.", "Use code SAVE30 at the checkout today, friends."), ("Take the M25 to the F-16 show with your family.", "Take the M26 to the F-16 show with your family."), ("We are open from 9am to 5pm every day.", "We are open from 9pm to 5am every day."), ("Come at 7pm tonight and bring a friend with you.", "Come at 7 a.m. tonight and bring a friend with you."), ("Come at 7pm tonight and bring a friend with you.", "Come at 7 tonight and bring a friend with you."), ("Come at seven thirty pm and bring a friend with you.", "Come at 7:30 AM and bring a friend with you."), ("We are open 7-9pm on every day of the week.", "We are open 7 to 9 a.m. on every day of the week."), ("We are open 7-9pm on every day of the week.", "We are open 7 a.m. to 9 p.m. on every day of the week."), ("We expect 5000-12001 people.", "We expect 500012001 people."), ("We expect 5000-12001 people.", "We expect 5000 to 12010 people."), ("We expect 5000-12001 people.", "We expect 5000 people."), ("We serve 5-10 people every day.", "We serve 5 10 people every day."), ("We serve five to ten people every day.", "We serve 510 people every day."),
                            ("In room 3, 50 people wait.", "In room 350 people wait."), ("Tickets cost $5, $10 and $20 today.", "Tickets cost $5.10 and $20 today."), ("Tickets cost $5.10 and $20 today.", "Tickets cost $5 $10 and $20 today."), ("Give five $10 notes to each of them.", "Give $5.10 notes to each of them."), ("We save 5%, 10 times a day.", "We save 5.10 times a day."), ("In room 5, 10 people wait.", "In room 5.10 people wait."),
                            ("Win a £10 M&S voucher.", "Win a 10 million pounds and S-Voucher."), ("Donate $10 to 3 schools.", "Donate $3 to 10 schools."), ("We expect 500-1000 people.", "We expect 5001000 people."), ("We serve 1 million 500 thousand people every year.", "We serve 1000000500000 people every year."), ("We serve 1 million 500 thousand people every year.", "We serve 1 million 500 people every year."), ("It took two and a quarter hours.", "It took 2.5 hours."), ("Rooms 390, 360 and 40.", "Rooms 390, $360.40."), ("Rent is $750-1250 a month.", "Rent is $7.50.1250 a month."), ("We are here 24/7 for you.", "We are here 24/6 for you."), ("A thirty second ad.", "A 13 second ad."), ("Call 050-1234567.", "Call 050-123-4568."), ("Call 050-1234567 today.", "Call zero five zero one two three four five six eight today."), ("Call 050-1234567 today.", "Call zero five zero one two three four five six today."), ("Call 555-1234, 3 lines open.", "Call 5 5 5 1 2 3 4, 4 lines open."), ("We accept one half of the total today.", "We accept 12 of the total today."), ("Our score is nine out of ten.", "Our score is 910."), ("We accept one third of the total today.", "We accept 1/2 of the total today."), ("America's number one pizza.", "America's no one pizza."), ("Today we have one half, seven and seventy for you all.", "Today we have seven and seventy for you all."), ("Take two thirds of all the cups that we have.", "Take two of all the cups that we have."), ("We took half of the total last week.", "We took the total last week."), ("In room 3. 50 people wait.", "In room 350 people wait."), ("Call 1545 00 today.", "Call 1545 today."), ("Call 0800 35 00.", "Call 0800 35."), ("Call 1545 today.", "Call 1545 00 today."), ("It weighs .5 grams.", "It weighs five grams."), ("It weighs five grams.", "It weighs .5 grams."), ("It weighs point five grams.", "It weighs 5 grams."), ("It costs $.50.", "It costs $50."), ("It costs fifty cents today.", "It costs $0.05 today."), ("It costs five cents today.", "It costs $0.5 today."), ("Shops one, two and three.", "Shops 1 and 23."),
                            ("In the summer when it is hot and everybody is at the beach we are not open but open all evening long for you.", "In the summer when it is hot and everybody is at the beach we are open but not open all evening long for you."), ("It is not very very late.", "It is very not very late."),
                            ("We never sleep and you do.", "We sleep and you never do."), ("We are not open on Sundays but we work all week.", "We are closed not on Sundays but we work all week."),
                            ("We are open not on Sundays but we work all week.", "We are not closed on Sundays but we work all week."), ("We are not really open on Sundays but we work all week long now.", "We are closed not down on Sundays but we work all week long now."), ("I can't say it was him today.", "I can say it wasn't him today."), ("You will lose an order again today.", "You will not lose an order again today."), ("3.05 metres.", "3.5 metres."), ("3.50 metres.", "3.05 metres."), ("3.50 metres.", "35 metres."), ("Come at 7:50.", "Come at 7:05."), ("Budget three fifty for delivery and $350 for installation.", "Budget three fifty for delivery and $3.50 for installation."),
                            ("Budget $3.50 for delivery and three fifty for tea and $350 for installation.", "Budget $3.50 for delivery and $3.50 for tea and $3.50 for installation."), ("We don't open on Sundays.", "We do open on Sundays."), ("I can't help you.", "I can help you."), ("It won't stop.", "It will stop."), ("That is Ada's shop.", "That is Ada shop."), ("We have 5 shops and 10 staff working in the city centre.", "We have 5 shops, 10 managers and 20 staff working in the city centre."),
                            ("We have 5 shops and 10 staff working in the city centre.", "We have 10 shops and 5 staff working in the city centre."), ("We have 5 shops and 10 staff working in the city centre.", "We have 5 shops and 10 staff working in the 3 city centre."),
                            ("We work in the city centre every day of the week.", "We work in the 2 city centre every day of the week."), ("On the 15th of May.", "On the sixteenth of May."), ("On the 13th of May.", "On the thirtieth of May."), ("The temperature is -5 degrees today.", "The temperature is 5 degrees today."), ("The temperature is 5 degrees today.", "The temperature is -5 degrees today."), ("It will be minus five degrees again tonight.", "It will be five degrees again tonight."), ("It is 10.5 metres.", "It is 1.5 metres."),
                            ("When you come to us we open the doors at seven thirty every day.", "When you come to us we open the doors at seven every day.")):
            self.assertTrue(sound.heard_wrong(said, heard, []), (said, heard))

    def test_only_a_number_inside_a_name_is_excused(self):
        for said, heard, wrong in (("Lumo 2 is here.", "Lou Moe too is here.", False), ("We have 2 shops.", "We have 10 shops.", True), ("We have 2 shops.", "We have 2 old shops.", True), ("Lumo 2 has 3 lights.", "Loomo has 3 lights.", False), ("Lumo 2 has 3 lights.", "Loomo has 4 lights.", True)):
            self.assertEqual(sound.heard_wrong(said, heard, ["Lumo 2"]), wrong, (said, heard))
        for said, heard, wrong in (("We sell five burgers every day.", "We sell fifty burgers every day.", True), ("Five burgers.", "Fifty burgers.", True), ("Burgers for five guys today.", "Burgers for nine guys today.", True), ("Five Guys Burgers sells five burgers a day.", "Five Guys Burgers sells nine burgers a day.", True),
                                   ("Five Guys Burgers sells five burgers a day.", "Fife guys burgers sells 5 burgers a day.", False), ("Five Guys Burgers.", "Fife guys burgers.", False), ("Burgers.", "Burger.", False)):
            self.assertEqual(sound.heard_wrong(said, heard, ["Five Guys Burgers"]), wrong, (said, heard))

    def test_a_number_of_the_line_is_not_taken_for_the_one_in_the_name(self):
        self.assertFalse(sound.heard_wrong("Studio 54 has 54 chairs.", "Studio has 54 chairs.", ["Studio 54"]))
        self.assertTrue(sound.heard_wrong("Studio 54 has 54 chairs.", "Studio 54 has chairs.", ["Studio 54"]))

    def test_a_not_is_excused_only_inside_the_name_itself(self):
        for said, heard, wrong in (("We offer no refunds after your first visit.", "We offer refunds after your first visit.", True), ("We offer refunds after your first visit.", "We offer no refunds after your first visit.", True), ("No Limits offers no refunds after your visit.", "No limits offers refunds after your visit.", True),
                                   ("No Limits offers no refunds after your visit.", "Know limits offers refunds after your visit.", True), ("No Limits offers no refunds after your visit.", "Know limits offers no refunds after your visit.", False), ("No Limits offers no refunds after your visit.", "No limit offers no refunds after your visit.", False),
                                   ("Come to No Limits today.", "Come to know limits today.", False)):
            self.assertEqual(sound.heard_wrong(said, heard, ["No Limits"]), wrong, (said, heard))

    def test_signs_are_said_as_a_person_says_them(self):
        """The voice reads "5-10" as "five dash ten", ".5" as "five" and "No. 1" as "no: one"."""
        for text, said in (("We serve 5–10 people.", "We serve 5 to 10 people."), ("Open 9-5, or 7:30-9:00.", "Open 9 to 5, or 7:30 to 9 o'clock."), ("From $5-$10.", "From 5 dollars to 10 dollars."), ("A 5-10-day trip.", "A 5 to 10-day trip."), ("Call 555-1234 or 0800-123-456.", "Call 5 5 5, 1 2 3 4 or 0 8 0 0, 1 2 3, 4 5 6."),
                           ("It weighs .5 grams.", "It weighs 0.5 grams."), ("A twenty-one-day trip in the F-16 - all of it.", "A twenty-one-day trip in the F-16 - all of it."), ("It is -5 now... 3 more.", "It is -5 now... 3 more."), ("From 1,000-2,000 cups.", "From 1,000 to 2,000 cups."),
                           ("It costs $5, or $1 a day.", "It costs 5 dollars, or 1 dollar a day."), ("It costs $3.50, not $3.05 or $0.50.", "It costs 3 dollars and 50 cents, not 3 dollars and 5 cents or 50 cents."), ("It costs $3.00.", "It costs 3 dollars."), ("€2.50 or £1.20 or £3 or £3.05.", "2 euros and 50 cents or 1 pound 20 or 3 pounds or 3 pounds and 5 pence."), ("We raised $2 million, $1.5M and $10k.", "We raised 2 million dollars, 1.5 million dollars and 10 thousand dollars."), ("A $5,000 prize.", "A 5,000 dollar prize."), ("A $20-a-month plan.", "A 20 dollar-a-month plan."),
                           ("Open at 7:00 or 7:05, 8:00 pm at the latest.", "Open at 7 o'clock or 7 oh 5, 8 pm at the latest."), ("Back in the 1990s, or the '80s.", "Back in the nineteen nineties, or the eighties."), ("We're #1!", "We're number 1!"), # nothing is changed that may mean something else
                           ("Win a £10 M&S voucher, a £50 B&B or a $20 K-pop shirt.", "Win a 10 pound M&S voucher, a 50 pound B&B or a 20 dollar K-pop shirt."), ("Donate $10 to 3 schools, or $5 to 1 million people.", "Donate 10 dollars to 3 schools, or 5 dollars to 1 million people."), ("Happy hour: $5 to 7 pm.", "Happy hour: 5 dollars to 7 pm."),
                           ("Open 7-9pm, or 9am-5pm.", "Open 7 to 9pm, or 9am to 5pm."), ("Open 9am - 5pm.", "Open 9am to 5pm."), ("It is 50-50.", "It is 50 50."),
                           ("The A$50 ticket for $20/hr.", "The A$50 ticket for 20 dollars an hour."), ("Doors open at 18:00, or 9:00 to 14:00.", "Doors open at 18 o'clock, or 9 o'clock to 14 o'clock."),
                           ("A $100k-a-year job.", "A 100 thousand dollar-a-year job."), ("We expect 500-1000 people, or 250-1500.", "We expect 500 to 1000 people, or 250 to 1500."), ("Call 800-1200.", "Call 8 0 0, 1 2 0 0."),
                           ("Back in the late 20s. Back in 1990s, too.", "Back in the late twenties. Back in nineteen nineties, too."), ("Call 050-1234567, or call us at 250-4000.", "Call 0 5 0, 1 2 3 4 5 6 7, or call us at 2 5 0, 4 0 0 0."), ("May 1st-7th.", "May 1st to 7th."), ("Rent is $750-1250 a month.", "Rent is 750 dollars to 1250 dollars a month."), ("Call now and save $200-1000. Call us for weddings of 100-1000 guests.", "Call now and save 200 dollars to 1000 dollars. Call us for weddings of 100 to 1000 guests."), ("Call today for loans of 5000-50000 dollars.", "Call today for loans of 5000 to 50000 dollars."), ("Call 9123-4567 now.", "Call 9 1 2 3, 4 5 6 7 now."), ("Open till 7.30pm.", "Open till 7:30pm."), ("From the 1910s and 1900s.", "From the nineteen tens and nineteen hundreds."), ("A $3.50 coffee and a $2 million deal.", "A 3 dollar 50 coffee and a 2 million dollar deal.")):
            self.assertEqual(sound.aloud(text), said)
        t = Tools()
        t.answer = lambda n: "We serve 5 to 10 people."
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sound.speak({"say": "We serve 5–10 people.", "by": "narrator"}, {}, {}, [], t, os.path.join(d, "a.wav")), "")
        self.assertEqual(t.said, ["We serve 5 to 10 people."])

    def test_an_unclear_line_is_said_another_way(self):
        t = Tools()
        t.answer = lambda n: "All on use." if t.said[-1].endswith(".") else "All on you."
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.wav")
            self.assertEqual(sound.speak({"say": "All on you.", "by": "narrator"}, {}, {}, [], t, f), "")
            self.assertEqual(t.said, ["All on you.", "All on you"])
            t.answer = lambda n: "Something else"
            self.assertIn("not clear", sound.speak({"say": "All on you.", "by": "narrator"}, {}, {}, [], t, f))


class Pictures(unittest.TestCase):
    def test_code_sees_nothing_noise_and_a_face_at_the_wrong_distance(self):
        self.assertEqual(paint.look(None, None), ["there is no picture"])
        self.assertEqual(paint.look(np.full((672, 384, 3), 9, np.uint8), None), ["the picture is empty"])
        self.assertEqual(paint.look(np.random.default_rng(0).integers(0, 255, (672, 384, 3), np.uint8), None), ["the picture is noise"])
        self.assertEqual(paint.look(picture(), None), [])
        with mock.patch.object(shoot, "faces", return_value=[[.4, .2, .1, .12]]):
            self.assertIn("a close shot needs", paint.look(picture(), {"who": ["a"], "size": "close", "angle": "front"})[0])
            self.assertEqual(paint.look(picture(), {"who": ["a"], "size": "medium", "angle": "front"}), [])


class Cutting(unittest.TestCase):
    def test_a_folder_may_have_an_apostrophe_in_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "Anna's film")
            os.makedirs(f)
            for src, out in (("color=c=red:s=64x64:d=1:r=24", "a.mp4"), ("sine=d=1", "m.wav")):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", src, *(["-pix_fmt", "yuv420p"] if out == "a.mp4" else []), os.path.join(f, out)], check=True)
            cut.join([os.path.join(f, "a.mp4")], os.path.join(f, "m.wav"), os.path.join(f, "film.mp4"))
            self.assertEqual(len(cut.small(os.path.join(f, "film.mp4"))), 24)


class Command(unittest.TestCase):
    def test_what_a_run_was_started_with_is_remembered(self):
        """After his yes, "go" without --brain must not ask somebody else for everything again."""
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            f, s = os.path.join(d, "f"), os.path.join(d, "s.txt")
            with open(s, "w", encoding="utf-8") as g:
                g.write(SCRIPT)
            command.main(["new", f, "--script", s, "--brain", "small@http://localhost:8080/v1"])
            seen = []
            with mock.patch.object(tool.Maker, "go", lambda m: seen.append((m.brain.name, m.eyes.name)) or "x"):
                command.main(["go", f])
                command.main(["go", f, "--eyes", "other@http://localhost:8081/v1"])
                command.main(["go", f, "--brain", "hand"])
                command.main(["go", f])
            self.assertEqual(seen, [("small", "somebody else, by hand"), ("small", "other"), ("by hand", "other"), ("by hand", "other")])      # until another one is named: a finished film would be looked at again by somebody else

    def test_a_script_saved_with_a_mark_at_its_start_is_read_right(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            with open(os.path.join(d, "s.txt"), "w", encoding="utf-8-sig") as g:
                g.write("MIRA: Hello there.")
            command.main(["new", os.path.join(d, "f"), "--script", os.path.join(d, "s.txt")])
        self.assertIn("L1 MIRA says: Hello there.", out.getvalue())

    def test_the_painter_makes_the_folder_for_its_small_copy(self):
        with tempfile.TemporaryDirectory() as d:
            there, new, taken = os.path.join(d, "model"), os.path.join(d, "not", "yet"), os.path.join(d, "file")
            os.makedirs(there)
            open(taken, "w").close()
            for int8, ok in ((new, True), (there, True), (taken, False), (None, False)):
                p = {"painter": there, **({"painter_int8": int8} if int8 else {})}
                with mock.patch.object(tools, "places", lambda: p):
                    self.assertEqual("painter_int8" not in " ".join(tools.missing()), ok, int8)
                    if ok:
                        self.assertEqual(tools.Tools().paint.env["KLEIN_INT8"], int8)
                    else:
                        with self.assertRaises(folder.Trouble):
                            tools.Tools().paint
            with mock.patch.object(tools, "places", lambda: {"painter": new, "painter_int8": there}), self.assertRaises(folder.Trouble):
                tools.Tools().paint                                     # the model itself must be there

    def test_the_doctor_misses_ffmpeg_and_the_voice_files(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(tools, "places", return_value={"voice": d}), mock.patch.object(tools.shutil, "which", return_value=None):
            got = " ".join(tools.missing())
        for x in ("ffmpeg", "ffprobe", "kokoro-v1.0.onnx", "voices-v1.0.bin"):
            self.assertIn(x, got)

    def test_a_broken_file_or_a_failed_program_is_told_in_words(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"), contextlib.redirect_stderr(io.StringIO()) as err:
            f = os.path.join(d, "f")
            os.makedirs(f)
            with open(os.path.join(f, "state.json"), "w", encoding="utf-8") as g:
                g.write("{broken")
            self.assertEqual(command.main(["go", f]), 1)
            os.unlink(os.path.join(f, "state.json"))
            with mock.patch.object(tool.Maker, "go", side_effect=subprocess.CalledProcessError(1, "ffmpeg")):
                self.assertEqual(command.main(["go", f]), 1)
        self.assertEqual(err.getvalue().count("Stopped: "), 2)

    def test_a_model_that_is_not_there_is_named_in_plain_words(self):
        with mock.patch.object(tools, "PLACES", "/nowhere/models.json"):
            t = tools.Tools()
            for use in (lambda: t.paint, lambda: t.cut(picture()), lambda: t.depth(picture()), lambda: t.speak):
                with self.assertRaisesRegex(folder.Trouble, "is not on this machine.*doctor"):
                    use()

    def test_exit_codes_and_no_paid_model(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            f, s = os.path.join(d, "f"), os.path.join(d, "s.txt")
            with open(s, "w", encoding="utf-8") as g:
                g.write(SCRIPT)
            self.assertEqual(command.main(["go", f]), 1)                    # no film there
            self.assertEqual(command.main(["new", f, "--script", s]), 0)
            self.assertEqual(command.main(["new", f, "--script", s]), 1)
            self.assertEqual(command.main(["go", f]), 3)                    # waiting for the shot list
            self.assertEqual(command.main(["new", f + "2", "The AIs fight for the world"]), 0)      # with nothing to sell it is a story
            self.assertEqual(command.main(["go", f + "2"]), 3)
            self.assertEqual(command.main(["new", f + "3"]), 1)             # neither a sentence nor a script
            for argv in (["go", f, "--brain", "big@https://api.example.com/v1"],):
                with self.assertRaises(SystemExit) as e:
                    command.main(argv)
                self.assertEqual(e.exception.code, 2)

    def test_a_question_with_a_picture_names_its_file(self):
        with tempfile.TemporaryDirectory() as d:
            hand, pic = tool.ByHand(os.path.join(d, "ask")), os.path.join(d, "frames.jpg")
            ask = lambda: hand.send(llm.Request("s", [{"role": "user", "parts": [{"text": "look"}, {"image": pic}]}], tag="look"))
            cv2.imwrite(pic, picture(1))
            with self.assertRaises(room.Waiting):
                ask()
            name = os.path.join(d, "ask", os.listdir(os.path.join(d, "ask"))[0])
            with open(name, encoding="utf-8") as f:
                self.assertIn(pic, f.read())
            with open(name[:-3] + ".json", "w", encoding="utf-8") as f:
                f.write("{}")
            self.assertEqual(ask().text, "{}")
            cv2.imwrite(pic, picture(2))                                    # another film in the same file: the old answer does not count
            with self.assertRaises(room.Waiting):
                ask()


if __name__ == "__main__":
    unittest.main()
