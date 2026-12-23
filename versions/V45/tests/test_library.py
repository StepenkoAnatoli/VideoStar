import json, os, subprocess, tempfile, unittest
import numpy as np
from director import ROOT, cut
from tests import can_render


@unittest.skipUnless(can_render(), "needs ffmpeg, node, npm ci and playwright with Chromium")
class Library(unittest.TestCase):
    def test_lightning_does_not_strobe(self):
        # Break test of f7746b8: the strike flickered 9 times a second, and a trailer made with it broke the flash limit.
        code = "import fs from 'node:fs'; const s = fs.readFileSync('library/cinema.js', 'utf8').match(/export const strike = (.*);/)[1];" \
               "const f = eval(s); for (const fps of [24, 30, 60]) console.log(JSON.stringify(Array.from({ length: fps * 2 }, (_, i) => f(i / fps, .3))));"
        out = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        for line in out.split("\n")[:3]:
            v = np.array(json.loads(line))
            self.assertGreater(v.max(), .5)
            turns = [d for d in np.sign(np.diff(v)) if d]
            ups = sum(1 for a, b in zip([-1, *turns], turns) if b > 0 > a)
            self.assertLessEqual(ups, 2, "a strike is one hit and one stronger return")

    def test_a_light_streak_has_no_stripes(self):
        # The storm trailer's streaks fell apart into vertical bars: its blur took samples too far apart.
        with tempfile.TemporaryDirectory() as d:
            img = cut._one_frame({"format": "scope", "fps": 24}, {"id": "s", "scene": "tests/scenes/streak.js"}, 0, os.path.join(d, "s"), ROOT)
        side = img[400:680, 1000:1500, 0].astype(float).mean(0)      # blue, right of the line, rows averaged so the grain is not counted
        side = np.convolve(side, np.ones(9) / 9, "valid")
        self.assertGreater(side[0] - side[-1], 8, "there is no streak to look at")
        brightest_beyond = np.maximum.accumulate(side[::-1])[::-1]
        self.assertLess((brightest_beyond - side).max(), 1.0, "the streak gets brighter again further from its light")
