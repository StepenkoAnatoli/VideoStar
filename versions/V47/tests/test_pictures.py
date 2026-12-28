"""The paintings: how near the reference is, two people in one picture, another place, a small change, and somebody who
looks before the owner does. All of it went wrong in The Last King. Run in versions/V47: python -m unittest -v"""
import json
import os
import unittest
import cv2
import numpy as np
from maker import board, folder, paint, tool
from tests import test_maker
from tests.test_maker import LOOK, SCRIPT, brain, picture, shots
from writer import llm

RED = "A giant king in jagged black steel armour with a tall spiked crown and a torn dark red cape"


def two():
    b = shots()
    b["people"]["red"] = RED
    b["shots"][0]["who"] = ["mira", "red"]
    return b


class Reference(unittest.TestCase):
    def test_the_reference_is_as_near_as_the_shot(self):
        """A close shot painted from a picture of the whole man came back as the whole man."""
        whole = np.zeros((1344, 768), np.float32)
        whole[170:1260, 180:590] = 1
        near = {z: paint.near(whole, z, "front", None) for z in board.SIZES}
        self.assertEqual([near[z] for z in ("full", "wide", "insert")], [None] * 3)
        x0, y0, x1, y1 = near["close"]
        self.assertTrue(y0 <= 170 and 170 + .4 * 1090 < y1 < 170 + .65 * 1090, near["close"])
        self.assertTrue(x0 < 385 < x1 and abs((x1 - x0) / (y1 - y0) - 768 / 1344) < .01)
        self.assertGreater(near["medium"][3], y1)
        self.assertIsNone(paint.near(whole, "close", "behind", None))
        self.assertIsNone(paint.near(np.zeros((1344, 768), np.float32), "close", "front", None))

    def test_a_face_says_where_near_is(self):
        half = np.zeros((1344, 768), np.float32)
        half[200:, 150:620] = 1
        x0, y0, x1, y1 = paint.near(half, "close", "front", [.4, .2, .2, .2])
        self.assertTrue(.3 < .2 * 1344 / (y1 - y0) < .6, (y0, y1))
        self.assertTrue(x0 < .5 * 768 < x1 and y0 < .2 * 1344 and min(x0, y0) >= 0 and x1 <= 768 and y1 <= 1344)
        self.assertIsNone(paint.near(half, "medium", "front", [.4, .2, .2, .2]))       # it is painted from the waist up already

    def test_every_crop_lies_in_the_picture(self):
        g = np.random.default_rng(3)
        for _ in range(300):
            m = np.zeros((1344, 768), np.float32)
            x, y, w, h = int(g.integers(0, 700)), int(g.integers(0, 1200)), int(g.integers(60, 700)), int(g.integers(140, 1300))
            m[y:y + h, x:x + w] = 1
            f = [float(v) for v in g.uniform(0, 1, 4) * (.8, .8, .3, .4)] if g.random() < .5 else None
            for z in ("close", "medium"):
                c = paint.near(m, z, "front", f)
                if c:
                    self.assertTrue(0 <= c[0] < c[2] <= 768 and 0 <= c[1] < c[3] <= 1344, c)
                    self.assertLess(abs((c[2] - c[0]) / (c[3] - c[1]) - 768 / 1344), .02)


class Words(unittest.TestCase):
    def test_a_shot_may_be_somewhere_else(self):
        """The throne stood in the middle of the city."""
        b = shots()
        b["shots"][2]["where"] = "high above a giant city at night"
        self.assertNotIn("bakery", board.prompt(b, b["shots"][2]))
        self.assertIn("high above a giant city at night", board.prompt(b, b["shots"][2]))
        self.assertIn("bakery", board.prompt(b, b["shots"][0]))
        b["shots"][2]["where"] = " "
        self.assertIn("end: where", board.faults(b, board.lines_of(SCRIPT))[0])

    def test_a_picture_of_nobody_named_is_not_told_to_be_empty(self):
        """Five kings and "Nobody is in the picture" gave six kings and a crowd."""
        b = shots()
        self.assertNotIn("Nobody is in the picture", board.prompt(b, {**b["shots"][0], "who": []}))

    def test_two_people_are_told_apart(self):
        text = board.prompt(two(), two()["shots"][0])
        self.assertIn(LOOK, text)
        self.assertIn(RED, text)
        self.assertLess(text.index("on the left"), text.index("on the right"))


class Paints(unittest.TestCase):
    setUp, maker, ready = test_maker.Film.setUp, test_maker.Film.maker, test_maker.Film.ready

    def jobs(self):
        return {os.path.basename(j["out"])[:-4]: j for j in self.tools.paint.jobs}

    def test_two_people_are_both_in_the_reference(self):
        self.ready(b=two())
        js = self.jobs()
        self.assertIn("person-red", js)
        self.assertEqual(len(js["oven"]["refs"]), 1)                    # the painter takes one picture
        ref = cv2.imread(js["oven"]["refs"][0])
        left, right = (cv2.imread(os.path.join(self.dir, "pictures", f"person-{p}.png")) for p in ("mira", "red"))
        self.assertGreater(ref.shape[1] / ref.shape[0], left.shape[1] / left.shape[0])
        half = ref.shape[1] // 2
        self.assertGreater(np.abs(ref[:, :half].astype(float) - ref[:, half:2 * half]).mean(), 1)
        self.assertIsNotNone(right)

    def test_a_close_shot_is_painted_from_a_near_reference_and_nothing_twice(self):
        self.ready()
        js = self.jobs()
        self.assertNotEqual(js["face"]["refs"], js["oven"]["refs"])
        self.assertTrue(js["oven"]["refs"][0].endswith("person-mira.png"))
        n = len(self.tools.paint.jobs)
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertEqual(len(self.tools.paint.jobs), n)

    def change(self, answer, n=2, said="the scarf must be red"):
        m = self.maker()
        m.brain = llm.Scripted({f"change-face-{k}": [json.dumps(answer)] for k in (2, 3, 4)})
        m.change(n, said)
        with self.assertRaises(folder.Stop) as e:
            self.maker().go()
        return str(e.exception)

    EDIT = {"picture": "She stands at the glowing oven in a red scarf and looks at the bread in her hands", "size": "close", "angle": "front", "light": "warm", "edit": "Make the scarf red"}

    def test_a_small_change_is_painted_from_the_painting_itself(self):
        self.ready()
        old = cv2.imread(os.path.join(self.dir, "pictures", "face.png"))
        self.change(self.EDIT)
        j = self.tools.paint.jobs[-1]
        self.assertTrue(np.array_equal(cv2.imread(j["refs"][0]), old))
        self.assertIn("Make the scarf red", j["prompt"])
        self.assertNotIn("bakery", j["prompt"])
        # taken back, it is the first painting again
        self.maker().wish("face", None, "no, as it was")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertTrue(np.array_equal(cv2.imread(os.path.join(self.dir, "pictures", "face.png")), old))

    def test_a_change_after_a_small_change_is_a_new_painting(self):
        self.ready()
        self.change(self.EDIT)
        self.change({k: v for k, v in self.EDIT.items() if k != "edit"}, said="paint her again")
        self.assertIn("bakery", self.tools.paint.jobs[-1]["prompt"])

    def test_a_small_change_cannot_move_the_camera(self):
        self.ready()
        m = self.maker()
        m.brain = llm.Scripted({"change-face-2": [json.dumps({**self.EDIT, "size": "medium", "angle": "low"}), json.dumps(self.EDIT)]})
        m.change(2, "the scarf must be red")
        self.assertIn("edit", m.brain.requests[-1].text())
        self.assertEqual(len(m.brain.requests), 2)

    def eyes(self, *answers):
        e = llm.Scripted({"pictures": [json.dumps({"faults": a}) for a in answers], "look": []})

        def go(mended=()):
            m = self.maker()
            m.eyes, m.brain = e, llm.Scripted({**brain().script, **{f"change-{s}-{n}": [json.dumps({"picture": "She stands alone at the glowing oven and looks at the bread", "size": z, "angle": a, "light": "warm"})] for s, n, z, a in mended}})
            with self.assertRaises(folder.Stop) as stop:
                m.go()
            return str(stop.exception), m
        self.maker().new(script=SCRIPT)
        return e, go

    def test_what_somebody_sees_is_mended_before_the_owner_is_asked(self):
        e, go = self.eyes([{"picture": 1, "what": "there are six women, and there should be one"}], [])
        said, m = go([("oven", 2, "medium", "front")])
        self.assertEqual([os.path.basename(j["out"]) for j in self.tools.paint.jobs], ["person-mira.png", "oven.png", "face.png", "end.png", "oven.png"])
        self.assertIn("six women", m.brain.requests[-1].text())
        self.assertNotIn("Look at these", said)
        self.assertEqual(len([r for r in e.requests if r.tag == "pictures"]), 2)       # what was mended is looked at too
        self.maker().yes("yes")

    def test_mending_ends_and_what_is_left_is_told(self):
        bad = [{"picture": 1, "what": "there are six women"}]
        _, go = self.eyes(bad, bad, bad, bad, bad, bad)
        said, _ = go([("oven", k, "medium", "front") for k in range(2, 9)])
        self.assertEqual(len([j for j in self.tools.paint.jobs if j["out"].endswith("oven.png")]), 1 + tool.MENDS)
        self.assertIn("1: there are six women", said)

    def test_his_own_picture_is_never_mended(self):
        _, go = self.eyes([{"picture": 1, "what": "it is blurred"}], [])
        os.makedirs(os.path.join(self.dir, "pictures"), exist_ok=True)
        cv2.imwrite(os.path.join(self.dir, "pictures", "given-oven.png"), picture(5))
        said, _ = go()
        self.assertNotIn("oven.png", [os.path.basename(j["out"]) for j in self.tools.paint.jobs])
        self.assertIn("1: it is blurred", said)

    def test_what_he_asked_for_can_still_be_taken_back_after_mending(self):
        self.ready()
        first = cv2.imread(os.path.join(self.dir, "pictures", "face.png"))
        m = self.maker()
        m.brain = llm.Scripted({f"change-face-{k}": [json.dumps({k: v for k, v in self.EDIT.items() if k != "edit"})] for k in (2, 3)})
        m.eyes = llm.Scripted({"pictures": [json.dumps({"faults": [{"picture": 2, "what": "two noses"}]}), json.dumps({"faults": []})]})
        m.change(2, "the scarf must be red")
        with self.assertRaises(folder.Stop):
            m.go()
        self.assertEqual(self.maker().wish("face", None, "no, as it was"), "the scarf must be red")
        with self.assertRaises(folder.Stop):
            self.maker().go()
        self.assertTrue(np.array_equal(cv2.imread(os.path.join(self.dir, "pictures", "face.png")), first))

    def test_a_mending_is_no_change_of_his(self):
        _, go = self.eyes([{"picture": 1, "what": "there are six women"}], [])
        go([("oven", 2, "medium", "front")])
        with self.assertRaisesRegex(ValueError, "no change of it to take back"):
            self.maker().wish("oven", None, "as it was")

    def test_his_own_words_make_a_mending_that_waits_his_change(self):
        m, w = self.maker(), []
        m._wish(w, {"id": "oven"}, "six women", "x", mend=True)
        m._wish(w, {"id": "oven"}, "a red scarf", "x")
        self.assertEqual([(x["said"], x.get("mend")) for x in w], [("six women\na red scarf", None)])
