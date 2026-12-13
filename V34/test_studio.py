import unittest, json, copy
from pathlib import Path
from studio import verify
from film import *
from acting import speech
from voice import boundaries


class Production(unittest.TestCase):
    def setUp(self):
        self.slate = json.loads(Path("slate.json").read_text())
        self.p = json.loads(Path("scripts.json").read_text())
        self.brief = Path("brief.txt").read_text()

    def check(self):
        return verify(self.brief, self.slate, self.p)

    def test_valid(self):
        self.assertEqual(len(self.check()), 4)

    def test_prompt(self):
        self.brief += "x"
        self.assertRaises(ValueError, self.check)

    def test_repeat(self):
        self.slate["films"]["Monster"][2] = self.slate["films"]["Knock"][2]
        self.assertRaises(ValueError, self.check)

    def test_commit(self):
        self.slate["source"]["commit"] = "main"
        self.assertRaises(ValueError, self.check)

    def test_bad_time(self):
        self.p["Knock"]["lines"][1][0] = 0
        self.assertRaises(ValueError, self.check)

    def test_revision(self):
        self.slate["revision"]["parent"] = "Monster"
        self.assertRaises(ValueError, self.check)

    def test_invalid_alignment(self):
        self.assertRaises(ValueError, boundaries, "a", [1, 1, 2], 300, 0, 0, 2)

    def test_lips(self):
        cues = [dict(speaker=0, start=0, end=1, phones=[[0, 0.4, "m"], [0.4, 1, "a"]])]
        self.assertLess(speech(cues, 0, 0.24)[1], 0.1)
        self.assertGreater(speech(cues, 0, 0.74)[1], 1)

    def test_motion(self):
        for plan in self.p.values():
            a = Actor(plan, 0, [])
            for i in range(288):
                t = i / 24
                d = a.pose(t)
                self.assertTrue(np.isfinite(list(d.values())).all())
                for start, end, n in [
                    ("arm1", "elbow1", 0.271),
                    ("elbow1", "paw1", 0.31),
                    ("leg1", "knee1", 0.211),
                    ("knee1", "boot1", 0.211),
                ]:
                    self.assertAlmostEqual(
                        np.linalg.norm(d[start][:3, 3] - d[end][:3, 3]), n, places=5
                    )

    def test_drop(self):
        p = self.p["Shortcut"]
        parts = []
        a = Actor(p, 0, [])
        ice(parts, a, [], p)
        f = parts[1][1]
        self.assertLess(np.linalg.norm(f(5.65001) - f(5.64999)), 0.001)
        self.assertGreater(f(6.01)[1, 3], 0.19)
        self.assertLess(f(6.11)[1, 3], 0.19)

    def test_bounce(self):
        self.assertAlmostEqual(cap_height(6.28), 0)
        self.assertGreater(cap_height(6.62), 0.59)
        self.assertGreaterEqual(
            min(cap_height(t) for t in np.arange(6.81, 7.6, 0.001)), 0.439 - 1e-7
        )
        self.assertAlmostEqual(cap_height(8), 0.439)

    def test_camera(self):
        for p in self.p.values():
            for i in range(288):
                eye, aim, f = camera(p, i / 24)
                c = project(f) @ look(eye, np.array(aim)) @ np.array([*aim, 1])
                self.assertTrue(c[3] > 0 and np.linalg.norm(c[:2]) < 1e-5)

    def test_shots(self):
        for rows in shots.values():
            times = [r[0] for r in rows] + [12]
            self.assertEqual(times[0], 0)
            self.assertGreater(min(np.diff(times)), 0.5)


if __name__ == "__main__":
    unittest.main()
