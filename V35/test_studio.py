from pathlib import Path
import json, unittest
import numpy as np
from film import speech, title
from studio import validate
from head import face
import press, noir, anime, workstation


class TestCommission(unittest.TestCase):
    def setUp(self):
        self.plans = json.loads(Path("scripts.json").read_text())
        self.e = json.loads(Path("evidence.json").read_text())
        self.brief = Path("brief.txt").read_text()

    def check(self):
        validate(self.brief, self.plans, self.e)

    def test_known(self):
        self.check()

    def test_stale(self):
        self.brief += " new"
        self.assertRaises(ValueError, self.check)

    def test_duplicates(self):
        self.plans["Outbound"]["style"] = 0
        self.assertRaises(ValueError, self.check)

    def test_drift(self):
        self.e["S03"]["route"] = "direct"
        self.assertRaises(ValueError, self.check)

    def test_cut(self):
        self.plans["OneCent"]["cuts"][0] = 1
        self.assertRaises(ValueError, self.check)

    def test_dialogue(self):
        self.plans["Midnight"]["lines"][1][0] = 0.1
        self.assertRaises(ValueError, self.check)

    def test_display(self):
        for p in self.plans.values():
            c = p["case"]
            d = self.e[c]
            rows = title(p["style"], c, d, 0, p.get("revision"))
            self.assertIn(d.get("route", d.get("status")).upper(), str(rows).upper())
            if c == "S08":
                self.assertIn("11¢  >  10¢", str(rows))

    def test_lenses(self):
        for scene in [press, noir, anime, workstation]:
            for j in range(336):
                eye, aim, angle = scene.lens(j / 24)
                self.assertTrue(
                    0 < angle < 90 and np.linalg.norm(np.subtract(eye, aim)) > 0.1
                )

    def test_screen(self):
        self.assertEqual(
            [workstation.stage(t) for t in [0, 3, 5, 7, 10, 13]], [0, -1, 1, -1, 2, -1]
        )

    def test_coin(self):
        self.assertEqual(press.pulse(5.5), 6)
        self.assertEqual(press.pulse(7.55), 10)
        self.assertEqual(press.pulse(8.22), 11)

    def test_lips(self):
        cues = [dict(speaker=0, start=0, end=1, phones=[[0, 0.4, "p"], [0.4, 1, "a"]])]
        self.assertLess(speech(cues, 0, 0.2)[1], 0.1)
        self.assertGreater(speech(cues, 0, 0.8)[1], 1)

    def test_head(self):
        v, f, g = face()
        self.assertGreater(len(f), 500)
        self.assertTrue(np.isfinite(v[f]).all())
        self.assertGreater(v[f, 1].min(), -2.2)


if __name__ == "__main__":
    unittest.main()
