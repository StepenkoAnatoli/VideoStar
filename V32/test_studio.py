import unittest, json
from pathlib import Path
import numpy as np
from director import direct
from acting import Actor, speech, walk, knee
from film import camera, Duet
from motion_check import audit

story = "A fox and a bear share a lantern in a snowy forest."


class Studio(unittest.TestCase):
    def test_dialogue(self):
        p = direct(
            story + ' "A star?" "Yes." "Hello!" "Goodbye." Second winks at 8.5 seconds.'
        )
        self.assertEqual(p["gestures"], [[8.5, 1, "wink"]])
        self.assertEqual(p["lines"][0][2], "A star?")
        self.assertNotEqual(*p["voices"])

    def test_validation(self):
        for prompt in [
            "a bear and a lantern",
            story + " and a star",
            story + ' "Oops"',
        ]:
            with self.assertRaises(ValueError):
                direct(prompt)

    def test_stride(self):
        p = direct(story)
        for t in [0, 0.3, 0.7, 1, 1.9, 2.6, 10.2, 11.7]:
            base, feet, swing = walk(p, 0, t)
            self.assertAlmostEqual(min(b[1] for b in feet.values()), 0.152)
            for s, b in feet.items():
                a = base + [s * 0.162, 0, 0]
                self.assertAlmostEqual(np.linalg.norm(knee(a, b) - a), 0.211)

    def test_visemes(self):
        cues = [
            dict(
                start=0,
                end=1,
                speaker=0,
                phones=[[0, 0.4, "m"], [0.4, 0.8, "ɑ"], [0.8, 1, "u"]],
            )
        ]
        self.assertLess(speech(cues, 0, 0.2)[1], 0.1)
        self.assertGreater(speech(cues, 0, 0.6)[1], 1)
        self.assertLess(speech(cues, 0, 0.9)[0], 0.75)
        self.assertEqual(speech(cues, 1, 0.6)[1], 0.12)

    def test_skins(self):
        r = Actor(direct(story), 0, [])
        for skin in r.skins:
            w = skin.weight
            self.assertTrue(w.min() == 0 and w.max() == 1 and ((w > 0) & (w < 1)).any())
            self.assertTrue(np.isfinite(skin.mesh(0.25)).all())
            self.assertFalse(np.allclose(skin.mesh(0.23), skin.mesh(4)))

    def test_prop(self):
        d = Duet(direct(story), [])
        for t in [5.3, 7.5, 10, 11.8]:
            np.testing.assert_allclose(
                d.center(t), (d.grip(0, t) + d.grip(1, t)) / 2 + [0, 0.027, 0.075]
            )

    def test_gaze(self):
        unit = Duet(direct(story), [])
        for i, r in enumerate(unit.cast):
            self.assertGreater(r.pose(3.1)["head"][0, 2] * (1 - i * 2), 0.16)

    def test_gesture(self):
        a = Duet(direct(story + " First winks at 6 seconds."), []).cast[0]
        self.assertLess(np.linalg.det(a.pose(6)["eye1"][:3, :3]), 0.12)
        self.assertGreater(np.linalg.det(a.pose(6)["eye-1"][:3, :3]), 0.95)

    def test_frames(self):
        for h in json.loads(Path("stories.json").read_text()).values():
            p = direct(**h)
            for f in range(288):
                eye, target, angle = camera(p, f / 24)
                self.assertGreater(eye[2] - target[2], 1)
                self.assertTrue(np.isfinite(eye).all())

    def test_custom_cast(self):
        a = Actor(
            direct(
                story,
                coats=["navy", "teal"],
                fur=["aaaaaa", "aabbcc"],
                accessories=["cap", "flower"],
            ),
            1,
            [],
        )
        self.assertEqual(a.p["fur"], "aabbcc")

    def test_timing(self):
        from voice import boundaries

        labels = boundaries("ma", np.array([2, 5, 9, 10]), 6000, 1200, 1, 1.18)
        self.assertEqual(labels, [[1.0, 1.075, "m"], [1.075, 1.175, "a"]])
        with self.assertRaises(ValueError):
            boundaries("ma", np.array([0, 3, 2, 4]), 6000, 0, 1, 1.25)

    def test_alternate(self):
        a = direct("A fox and a fox grow a flower in a garden.")
        self.assertNotEqual(*a["voices"])
        with self.assertRaises(ValueError):
            direct(story, coats=["navy"])
        with self.assertRaises(ValueError):
            direct(story, fur=["wrong", "cc7722"])

    def test_freeze(self):
        for s in (-1, 1):
            r = Actor(direct(story), 0, [])
            prev = None
            for f in range(288):
                foot = r.pose(f / 24)["boot" + str(s)]
                if abs(foot[1, 3] - 0.152) < 1e-8:
                    if prev is not None:
                        np.testing.assert_allclose(foot, prev, atol=1e-6)
                    prev = foot
                else:
                    prev = None
