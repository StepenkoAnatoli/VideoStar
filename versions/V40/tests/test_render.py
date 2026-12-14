"""Render integration: the probe scene through the real renderer (headless Chromium).

Skipped unless node, ffmpeg and a playwright with Chromium are installed (see README).
"""
import os, shutil, subprocess, tempfile, unittest

from studio import ROOT, perception, physics, render
from studio.ledger import Ledger


def _can_render() -> bool:
    if not (shutil.which("node") and shutil.which("ffmpeg") and shutil.which("ffprobe")):
        return False
    probe = ("import { createRequire } from 'node:module';"
             f"createRequire({os.path.join(ROOT, 'studio', 'renderer.mjs')!r})('playwright');")
    return subprocess.run(["node", "--input-type=module", "-e", probe], capture_output=True).returncode == 0


FILM = {"title": "probe", "format": "square", "fps": 30}


@unittest.skipUnless(_can_render(), "needs node, ffmpeg and playwright with Chromium")
class TestProbeRender(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.work)

    def shot(self, step_fps=0):
        return {"id": f"probe{step_fps}", "scene": "tests/scenes/probe.js", "duration": 2,
                "params": {"duration": 2, "step_fps": step_fps}}

    def test_render_cache_and_cadence(self):
        lg = Ledger(os.path.join(self.work, "ledger.json"), {"max_attempts_per_shot": 3})
        smooth = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        self.assertFalse(smooth["cached"])
        tel = render.load_telemetry(smooth["telemetry"])
        self.assertEqual(len(tel), 60)
        self.assertEqual(perception.watch(smooth["video"])["cadence"], [])

        again = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, lg)
        self.assertTrue(again["cached"])
        self.assertEqual(lg.summary()["cache_hits"], {"preview": 1})

        stepped = render.render_shot(ROOT, FILM, self.shot(step_fps=20), "preview", self.work, lg)
        found = perception.watch(stepped["video"])["cadence"]
        self.assertTrue(found, "a square updating at 20 fps in a 30 fps film should be found")
        self.assertTrue(any(abs(c["effective_fps"] - 20) <= 2 for c in found), found)

    def test_a_scene_stuck_on_a_frame_fails_instead_of_hanging(self):
        lg = Ledger(os.path.join(self.work, "l.json"))
        shot = {**self.shot(), "params": {"duration": 2, "hang_at": 3}}
        with self.assertRaises(subprocess.CalledProcessError):
            render.render_shot(ROOT, {**FILM, "frame_timeout_s": 2}, shot, "preview", self.work, lg)
        self.assertEqual(lg.summary()["failed"], {"preview": 1})

    def test_text_is_measured_where_it_is_drawn(self):
        shot = render.render_shot(ROOT, FILM, self.shot(), "preview", self.work, Ledger(os.path.join(self.work, "l.json")))
        boxes = {o["id"]: o for o in render.load_telemetry(shot["telemetry"])[0]["overlay"]}
        # the unbreakable URL runs past its box (10% to 60%) and is measured where it ends
        self.assertGreater(boxes["url"]["x"] + boxes["url"]["w"], 0.62)
        found = [d["message"] for d in physics.typography([{"t": 0, "overlay": [boxes["url"]]}], (0.06, 0.06, 0.6, 0.9))]
        self.assertEqual(found, ["text 'example.com/AnAddressTooLongToFitItsBox' leaves the safe area"])
        # 'hi' inside a block child that spans 10% to 90% is two letters wide, not 80%
        self.assertEqual(boxes["nested"]["text"], "hi")
        self.assertAlmostEqual(boxes["nested"]["x"], 0.1, places=3)
        self.assertLess(boxes["nested"]["w"], 0.2)
        # the 3D label is reported in screen space: x 0.4 to 0.6, y 0.75 to 0.8
        p = boxes["plate"]
        self.assertEqual(p["text"], "PLATE")
        for got, want in ((p["x"], 0.4), (p["w"], 0.2), (p["y"], 0.75), (p["h"], 0.05)):
            self.assertAlmostEqual(got, want, places=3)

    def test_renders_are_deterministic(self):
        a = render.render_shot(ROOT, FILM, self.shot(), "preview", os.path.join(self.work, "a"), Ledger(os.path.join(self.work, "la.json")))
        b = render.render_shot(ROOT, FILM, self.shot(), "preview", os.path.join(self.work, "b"), Ledger(os.path.join(self.work, "lb.json")))
        ta, tb = render.load_telemetry(a["telemetry"]), render.load_telemetry(b["telemetry"])
        self.assertEqual([r.get("rand") for r in ta], [r.get("rand") for r in tb])   # Math.random is seeded
        self.assertEqual([r["bodies"] for r in ta], [r["bodies"] for r in tb])


if __name__ == "__main__":
    unittest.main()
