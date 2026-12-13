import unittest, json
from director import direct, make
from puppet import Rig
from film import camera
from pathlib import Path
import numpy as np


class Acting(unittest.TestCase):
    def test_parser(self):
        p = direct(
            "A sleepy rabbit wearing violet in the observatory catches a star and nods at 4.2 seconds."
        )
        self.assertEqual(
            [p[k] for k in ["animal", "coat", "setting", "mood", "action", "prop"]],
            ["rabbit", "violet", "dome", "sleepy", "catch", "star"],
        )
        self.assertEqual(p["gestures"], [[4.2, "nod", 1]])

    def test_unsupported(self):
        for x in ["a flamingo", "fox and bear", "rabbit winks at 13"]:
            with self.assertRaises(ValueError):
                direct(x)

    def test_bad_cue(self):
        with self.assertRaises(ValueError):
            direct("fox", gestures=[[4, "wait", 1]])

    def test_rig(self):
        r = Rig(direct("a fox catches a star"))
        for k, m in r.pose(4).items():
            if r.parents[k]:
                a = np.linalg.inv(r.pose(4)[r.parents[k]]) @ m
                if not k.startswith(("chest", "brow", "pupil")):
                    np.testing.assert_allclose(a[:3, 3], r.rest[k][:3, 3], atol=1e-6)

    def test_catch(self):
        r = Rig(direct("a fox catches a falling star"))
        for t in [4.12, 5, 6, 7.5, 8]:
            np.testing.assert_allclose(r.visitor(t), r.target(t))
            for side in [-1, 1]:
                self.assertLess(
                    np.linalg.norm(r.pose(t)["paw" + str(side)][:3, 3] - r.visitor(t)),
                    0.29,
                )

    def test_perch(self):
        r = Rig(direct("bear wakes a bee that lands on his head"))
        np.testing.assert_allclose(
            (np.linalg.inv(r.pose(11.8)["head"]) @ np.r_[r.visitor(11.8), 1])[:3],
            [0, 0.799, 0.03],
            atol=1e-6,
        )

    def test_blink(self):
        r = Rig(direct("shy hare", blinks=[2.2]))
        self.assertLess(np.linalg.det(r.pose(2.2)["eye1"][:3, :3]), 0.1)

    def test_wave(self):
        a, b = [Rig(direct("fox", gestures=g)) for g in [[], [[10, "wave", 1]]]]
        self.assertGreater(np.linalg.norm(a.pose(10)["paw1"] - b.pose(10)["paw1"]), 1)
        np.testing.assert_allclose(a.pose(10)["boot1"], b.pose(10)["boot1"])

    def test_camera(self):
        p = direct(**json.loads(Path("plans/Goodnight.json").read_text()))
        for t in (6, 9):
            np.testing.assert_allclose(
                camera(p, t)[0], camera(p, t - 1e-6)[0], atol=1e-5
            )

    def test_plan(self):
        for prompt in json.loads(Path("stories.json").read_text()).values():
            p = direct(prompt)
            self.assertEqual(p, direct(prompt))
            r = Rig(p)
            for t in np.arange(0, 12, 0.25):
                self.assertTrue(np.isfinite(r.visitor(t)).all())
                self.assertGreater(r.visitor(t)[1], 0)

    def test_identity(self):
        a, b = [
            direct("A silver rabbit named Iris " + place)
            for place in ["in a garden", "in a forest"]
        ]
        self.assertEqual(Rig(a).width, Rig(b).width)
        self.assertNotEqual(a["seed"], b["seed"])
        self.assertEqual(a["name"], "Iris")

    def test_directed_tracks(self):
        r = Rig(
            direct(
                "fox",
                bones={"tail": [[0, 0, 0, 0], [2, 0, 0, 90]]},
                flight=[[2, 0, 1, 0], [4, 2, 1, 0]],
            )
        )
        np.testing.assert_allclose(r.visitor(3), [1, 1, 0])
        self.assertFalse(
            np.allclose(r.pose(2)["tail"], Rig(direct("fox")).pose(2)["tail"])
        )
        with self.assertRaises(ValueError):
            Rig(direct("fox", bones={"nose": [[0, 0, 0, 0]]}))

    def test_continuous_takeoff(self):
        r = Rig(direct("bear wakes a bee"))
        self.assertLess(np.linalg.norm(r.visitor(8.56) - r.visitor(8.5601)), 0.001)
