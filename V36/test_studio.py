from pathlib import Path
import json, unittest
import numpy as np
from film import speech, title
from studio import validate
from head import face
import press, premiere, perform, anime, workstation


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
        self.plans["Encore"]["style"] = 0
        self.assertRaises(ValueError, self.check)

    def test_drift(self):
        self.e["S15b"]["route"] = "direct"
        self.assertRaises(ValueError, self.check)

    def test_cut(self):
        self.plans["Reprice"]["cuts"][0] = 1
        self.assertRaises(ValueError, self.check)

    def test_dialogue(self):
        self.plans["Indent"]["lines"][1][0] = 0.1
        self.assertRaises(ValueError, self.check)

    def test_display(self):
        for p in self.plans.values():
            c = p["case"]
            d = self.e[c]
            rows = title(p["style"], c, d, 0, p.get("revision"))
            if c == "S16":
                self.assertIn("False", str(rows))
                self.assertIn("True", str(rows))
            else:
                self.assertIn(
                    d.get("route", d.get("status")).upper(), str(rows).upper()
                )

    def test_lenses(self):
        for scene in [press, premiere, anime, workstation]:
            for j in range(384):
                eye, aim, angle = scene.lens(j / 24)
                self.assertTrue(
                    0 < angle < 90 and np.linalg.norm(np.subtract(eye, aim)) > 0.1
                )

    def test_screen(self):
        self.assertEqual(
            [workstation.stage(t) for t in [0, 3, 6, 8, 10, 13]], [0, -1, 1, 2, -1, 3]
        )

    def test_braking(self):
        z = np.array([press.travel(i / 24) for i in range(384)])
        self.assertGreaterEqual(np.diff(z).min(), -1e-8)
        self.assertAlmostEqual(z[-1], z[-72])
        self.assertLess(z[-1] + 1.35, 2.12 - 0.075)
        self.assertLess(abs(press.signal(15)), 0.001)

    def test_bones(self):
        for j in range(384):
            a, b, c = perform.solve(j / 24)
            for dist in (a - b, b - c):
                self.assertAlmostEqual(np.linalg.norm(dist), 1.12)

    def test_landing(self):
        for t in np.arange(13.06, 14.92, 0.042):
            m = np.linalg.inv(perform.hand(t)) @ perform.flight(t)
            np.testing.assert_allclose(m[:3, 3], [-0.29, 0.19, 0], atol=1e-6)

    def test_indent(self):
        a, b = (self.e["S16"][k] for k in "AB")
        self.assertNotEqual(a["answer"], b["answer"])
        self.assertEqual(" ".join(a["lines"]).split(), " ".join(b["lines"]).split())
        self.assertEqual(len(a["lines"][3]) - len(b["lines"][3]), 4)

    def test_finite_rig(self):
        for rev in [False, True]:
            parts = []
            perform.sleeves(parts, rev)
            for t in [0, 2.73, 4.03, 6, 8, 11, 12.81, 13.25, 15]:
                for _, fn in parts:
                    m = fn(t)
                    if m is not None:
                        self.assertTrue(np.isfinite(m).all())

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
