"""Tests of the maker. No model is needed: the painter, the voice, the recogniser and the brain are stand-ins, and the
film is small. Run in versions/V47: python -m unittest -v"""
import copy
import json
import os
import re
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
    return llm.Scripted({"shots": [json.dumps(b or shots())], "look": [json.dumps(look or {"about": "a lamp", "faults": []})]})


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
        self.assertIn("no face is seen close", self.faults(lambda b: b["shots"][1].update(size="insert")))
        self.assertIn("split it", self.faults(lambda b: b["shots"][1].update(new="", hold=3)))
        self.assertIn("describe the face", self.faults(lambda b: b["people"].update(mira="a woman")))
        self.assertIn("MIRA speaks and has no voice", self.faults(lambda b: b.update(voices={})))

    def test_nonsense_is_refused_and_never_crashes(self):
        for bad in (None, [], {}, {"shots": []}, {"shots": [1]}, {"shots": [{}]}):
            self.assertTrue(board.faults(bad, board.lines_of(SCRIPT)))
        for k in ("id", "lines", "picture", "size", "angle", "who", "move", "light", "music", "hold", "same_as", "new"):
            for v in (7, "zzz", ["x"], {"x": 1}, True, -1, float("nan")):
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
        for text in ("Orders. Bills. Staff. Customers.", "If you ever wonder who opens the shop on Saturday, it is you, and it was always you.", "Hi"):
            ps = words.phrases(text)
            self.assertEqual(" ".join(ps), text)
            self.assertTrue(all(len(p.split()) <= words.MOST for p in ps), ps)

    def test_a_caption_keeps_clear_of_a_face_and_inside_the_safe_area(self):
        face = [.2, .45, .6, .3]
        for text in ("You run a business.", "When you run a business, you are its memory."):
            y = words.place(text, words.CAPTION, 1080, 1920, [face])
            b = words.box(text, y, 1080, 1920, words.CAPTION)
            self.assertEqual(words.overlap(b, face), 0)
            self.assertTrue(b[1] >= words.SAFE[0] and b[1] + b[3] <= words.SAFE[1] and b[0] >= 0 and b[0] + b[2] <= 1, b)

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
        self.assertTrue(sound.heard_wrong("Aidal helps you manage it all.", "A doll helps you.", ["Aidal"]))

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


class Command(unittest.TestCase):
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
            for argv in (["new", f + "2", "a sentence"], ["go", f, "--brain", "big@https://api.example.com/v1"]):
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
