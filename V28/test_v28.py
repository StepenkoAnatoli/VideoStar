import unittest, json
from pathlib import Path
from brief import prepare
from timing import CLICKS, detent

plans = json.loads(Path("scripts.json").read_text())


class Tests(unittest.TestCase):
    def test_topics(self):
        for prompt, theme in [
            ("A duplicate invoice", "invoices"),
            ("Offline map for camp", "hardware"),
            ("Budget for a coding agent", "budget"),
        ]:
            q = prepare(prompt, "Want to learn more?", plans)
            self.assertEqual(q["theme"], theme)
            self.assertEqual(q["lines"][-1][1:], [q["close"]] * 2)

    def test_limits(self):
        for brief, close in [
            ("planet", "What next?"),
            ("map invoice", "What next?"),
            ("invoice", "a" * 36),
        ]:
            with self.assertRaises(ValueError):
                prepare(brief, close, plans)

    def test_clock(self):
        self.assertEqual(detent(0), 0)
        for i, t in enumerate(CLICKS):
            self.assertEqual(detent(t), i + 1)
            self.assertEqual(detent(t - 0.001), i)
        self.assertEqual(detent(4), 14)

    def test_structure(self):
        for plan in plans.values():
            self.assertEqual(plan["length"], 24)
            self.assertEqual([int(x[0] // 4) for x in plan["lines"]], list(range(6)))
