import os, shutil, tempfile, unittest
import numpy as np
from director import ROOT, cut


@unittest.skipUnless(shutil.which("node") and os.path.isdir(os.path.join(ROOT, "node_modules", "three")), "needs node and npm ci")
class Library(unittest.TestCase):
    def test_a_light_streak_has_no_stripes(self):
        # The storm trailer's streaks fell apart into vertical bars: its blur took samples too far apart.
        with tempfile.TemporaryDirectory() as d:
            img = cut._one_frame({"format": "scope", "fps": 24}, {"id": "s", "scene": "tests/scenes/streak.js"}, 0, os.path.join(d, "s"), ROOT)
        side = img[400:680, 1000:1500, 0].astype(float).mean(0)      # blue, right of the line, rows averaged so the grain is not counted
        side = np.convolve(side, np.ones(9) / 9, "valid")
        self.assertGreater(side[0] - side[-1], 8, "there is no streak to look at")
        brightest_beyond = np.maximum.accumulate(side[::-1])[::-1]
        self.assertLess((brightest_beyond - side).max(), 1.0, "the streak gets brighter again further from its light")
