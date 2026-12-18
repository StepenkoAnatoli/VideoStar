"""Tests for the V42 tool trial. Run from versions/V42: python -m unittest -v

Render tests skip when FFmpeg, Node.js, Playwright or a Chromium are missing; the narration test
skips without kokoro-onnx and the model files (README, Run).
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import narrate  # noqa: E402

V40 = os.path.join(HERE, "..", "V40")
V40_RENDERER = os.path.join(V40, "studio", "renderer.mjs")
HF_BIN = os.path.join(HERE, "node_modules", ".bin", "hyperframes")
LOTTIE_PLAYER = os.path.join(HERE, "node_modules", "lottie-web", "build", "player")


def have_playwright() -> bool:
    if not shutil.which("node"):
        return False
    r = subprocess.run(["node", "-e", "require('playwright')"], cwd=HERE, capture_output=True)
    return r.returncode == 0


def frames(video: str, w: int, h: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def probe(video: str) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_read_frames", "-of", "json", video],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"][0]


class TestBadge(unittest.TestCase):
    def test_checked_in_badge_is_what_the_script_writes(self):
        spec = importlib.util.spec_from_file_location("make_badge", os.path.join(HERE, "lottie", "make_badge.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with open(os.path.join(HERE, "lottie", "check-badge.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), json.loads(json.dumps(mod.doc)))

    def test_badge_timing(self):
        with open(os.path.join(HERE, "lottie", "check-badge.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual((doc["fr"], doc["ip"], doc["op"]), (30, 0, 75))
        self.assertEqual([l["nm"] for l in doc["layers"]], ["check", "disc"])   # the tick draws over the disc
        for layer in doc["layers"]:
            self.assertEqual((layer["ip"], layer["op"]), (0, 75))


class TestNarrationPlan(unittest.TestCase):
    def cues(self, **kw):
        c = {"duration": 4.0, "lines": [{"start": 0.3, "text": "Hold short."}, {"start": 1.4, "text": "Check first."}]}
        c.update(kw)
        return c

    def load(self, cues):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(cues, f)
        try:
            return narrate.load_cues(f.name)
        finally:
            os.unlink(f.name)

    def test_bad_cues_are_refused(self):
        bad = [self.cues(lines=[]), self.cues(duration=0),
               self.cues(lines=[{"start": 1.0, "text": "a"}, {"start": 1.0, "text": "b"}]),
               self.cues(lines=[{"start": 4.0, "text": "a"}]),
               self.cues(lines=[{"start": 0.0, "text": "  "}]),
               self.cues(lines=[{"start": "0", "text": "a"}])]
        for c in bad:
            with self.subTest(c=c), self.assertRaises(ValueError):
                self.load(c)

    def test_lines_are_placed_at_their_start(self):
        sr = narrate.SR
        speak = lambda text: np.full(int(0.5 * sr), 0.25, np.float32)   # every line lasts 0.5 s
        track, report = narrate.place(self.load(self.cues()), speak)
        self.assertEqual(len(track), 4 * sr)
        self.assertEqual(track[int(0.3 * sr) - 1], 0)
        self.assertEqual(track[int(0.3 * sr)], np.float32(0.25))
        self.assertEqual(track[int(0.8 * sr)], 0)
        self.assertEqual(track[int(1.4 * sr)], np.float32(0.25))
        self.assertTrue(all(r["fits"] and not r["cut_off"] for r in report))

    def test_a_line_that_runs_into_the_next_is_reported(self):
        sr = narrate.SR
        speak = lambda text: np.zeros(int(1.2 * sr) if "Hold" in text else int(0.3 * sr), np.float32)
        _, report = narrate.place(self.load(self.cues()), speak)
        self.assertFalse(report[0]["fits"])               # 0.3 + 1.2 s ends after the 1.4 s cue
        self.assertEqual(report[0]["must_end_by"], 1.4)
        self.assertTrue(report[1]["fits"])

    def test_a_line_past_the_end_is_cut_and_reported(self):
        speak = lambda text: np.zeros(3 * narrate.SR, np.float32)
        track, report = narrate.place(self.load(self.cues(lines=[{"start": 2.0, "text": "Long"}])), speak)
        self.assertEqual(len(track), 4 * narrate.SR)
        self.assertTrue(report[0]["cut_off"])
        self.assertFalse(report[0]["fits"])


@unittest.skipUnless(shutil.which("ffmpeg") and have_playwright() and os.path.isdir(LOTTIE_PLAYER),
                     "needs ffmpeg, node with playwright, and npm ci")
class TestLottieScene(unittest.TestCase):
    """The Lottie scene, rendered twice on the virtual clock: through V40's renderer when ../V40 exists."""

    W, H, N = 540, 960, 75

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="v42-lottie-")
        cls.v40 = os.path.isfile(V40_RENDERER)
        cls.runs = [cls.render(i) for i in range(2)]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def render(cls, i):
        here = HERE + os.sep
        routes = {"/lottie/": LOTTIE_PLAYER + os.sep, "/lottie-assets/": os.path.join(here, "lottie") + os.sep,
                  "/v42/": here}
        if cls.v40:
            root = os.path.abspath(V40)
            routes.update({"/three/": "node_modules/three/build/", "/three-addons/": "node_modules/three/examples/jsm/",
                           "/fonts/": "../V18/fonts/"})
            script = V40_RENDERER
        else:
            root, script = HERE, os.path.join(HERE, "render_scene.mjs")
        out = os.path.join(cls.tmp, f"run{i}.mp4")
        job = {"root": root, "routes": routes, "scene": "v42/lottie/lottie_badge.js",
               "params": {"caption": "Check first.", "seed": 1}, "width": cls.W, "height": cls.H, "fps": 30,
               "frames": cls.N, "crf": 0, "preset": "ultrafast", "out": out,
               "telemetry": os.path.join(cls.tmp, f"run{i}.jsonl")}
        path = os.path.join(cls.tmp, f"job{i}.json")
        with open(path, "w") as f:
            json.dump(job, f)
        subprocess.run(["node", script, path], cwd=HERE, check=True, timeout=600)
        with open(job["telemetry"]) as f:
            tel = [json.loads(l) for l in f]
        return frames(out, cls.W, cls.H), tel

    def test_two_runs_give_the_same_frames_and_telemetry(self):
        (a, ta), (b, tb) = self.runs
        self.assertEqual(a.shape, (self.N, self.H, self.W, 3))
        self.assertTrue(np.array_equal(a, b))
        self.assertEqual(ta, tb)

    def test_the_animation_follows_the_clock(self):
        px, tel = self.runs[0]
        centre, tick = (396, 270), (428, 257)          # (row, column) of the disc centre and a point on the tick
        bg = px[0][centre]
        self.assertLess(int(bg.max()), 40)             # frame 0: the disc has not grown yet
        r, g, _ = px[20][centre].astype(int)
        self.assertGreater(r, 180); self.assertLess(g, 110)           # 0.67 s: red disc
        r, g, _ = px[74][centre].astype(int)
        self.assertLess(r, 110); self.assertGreater(g, 120)           # end: green disc
        self.assertGreater(int(px[74][tick].min()), 230)              # with a white tick drawn on
        self.assertLess(int(px[30][tick].min()), 230)                 # which is not there at 1 s
        self.assertEqual([t["lottie"]["frame"] for t in tel], list(range(self.N)))

    def test_the_caption_is_reported_to_the_overlay_checks(self):
        _, tel = self.runs[0]
        if not self.v40:
            self.skipTest("overlay boxes come from V40's library/vs.js")
        cap = [o for o in tel[0]["overlay"] if o["id"] == "caption"]
        self.assertEqual(len(cap), 1)
        self.assertEqual(cap[0]["text"], "Check first.")
        self.assertTrue(0 < cap[0]["x"] and cap[0]["x"] + cap[0]["w"] < 1)


@unittest.skipUnless(shutil.which("ffmpeg") and os.path.exists(HF_BIN), "needs ffmpeg and npm ci")
class TestHyperFramesCard(unittest.TestCase):
    """The caption card, rendered by HyperFrames: twice with the default words, once with others."""

    W, H = 1080, 1920
    DOTS = [(994, 130 + 104 * i) for i in range(3)]       # (row, column) of each light's centre
    TEXT = (slice(660, 900), slice(96, 864))

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="v42-hf-")
        cls.default = [cls.render(f"d{i}") for i in range(2)]
        cls.other = cls.render("v", '{"line1":"Ready?","line2":"Then go."}')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def render(cls, name, variables=None):
        out = os.path.join(cls.tmp, name + ".mp4")
        cmd = [HF_BIN, "render", "-o", out, "--fps", "30", "--quiet", "--strict"]
        if variables:
            cmd += ["--variables", variables]
        env = dict(os.environ, DO_NOT_TRACK="1")      # HyperFrames sends usage telemetry unless this is set
        subprocess.run(cmd, cwd=os.path.join(HERE, "hyperframes", "caption-card"), env=env, check=True,
                       timeout=600, stdout=subprocess.DEVNULL)
        return out

    def test_a_vertical_four_second_shot(self):
        s = probe(self.default[0])
        self.assertEqual((s["width"], s["height"], s["r_frame_rate"], s["nb_read_frames"]), (1080, 1920, "30/1", "120"))

    def test_two_renders_give_the_same_frames(self):
        a, b = (frames(p, self.W, self.H) for p in self.default)
        self.assertTrue(np.array_equal(a, b))

    def test_the_card_animates(self):
        px = frames(self.default[0], self.W, self.H)
        text = lambda f: int((px[f][self.TEXT].min(axis=2) > 200).sum())   # white pixels where the words go
        self.assertEqual(text(0), 0)
        self.assertGreater(text(119), 5000)
        for row, col in self.DOTS:
            r, g, _ = px[72][row, col].astype(int)      # 2.4 s: all three lights on, still red
            self.assertGreater(r, 180); self.assertLess(g, 110)
            r, g, _ = px[119][row, col].astype(int)     # end: all green
            self.assertLess(r, 110); self.assertGreater(g, 120)

    def test_variables_change_the_words(self):
        a = frames(self.default[0], self.W, self.H)[119][self.TEXT]
        b = frames(self.other, self.W, self.H)[119][self.TEXT]
        self.assertFalse(np.array_equal(a, b))


MODEL, VOICES = os.environ.get("KOKORO_MODEL", ""), os.environ.get("KOKORO_VOICES", "")


@unittest.skipUnless(shutil.which("ffmpeg") and importlib.util.find_spec("kokoro_onnx")
                     and os.path.isfile(MODEL) and os.path.isfile(VOICES),
                     "needs ffmpeg, kokoro-onnx and KOKORO_MODEL / KOKORO_VOICES")
class TestKokoroNarration(unittest.TestCase):
    def test_holdshort_cues(self):
        tmp = tempfile.mkdtemp(prefix="v42-vo-")
        try:
            outs = []
            for i in range(2):
                out = os.path.join(tmp, f"vo{i}.wav")
                self.assertEqual(narrate.main([os.path.join(HERE, "cues-holdshort.json"), out]), 0)
                outs.append(out)
            with open(os.path.splitext(outs[0])[0] + ".json") as f:
                rep = json.load(f)
            self.assertTrue(rep["all_fit"])
            self.assertTrue(all(0.3 < l["spoken_s"] < 2.0 for l in rep["lines"]))
            self.assertLess(abs(rep["integrated_lufs"] - narrate.TARGET_LUFS), 1.0)
            self.assertLessEqual(rep["true_peak_dbfs"], -1.0)
            with open(outs[0], "rb") as a, open(outs[1], "rb") as b:
                self.assertEqual(a.read(), b.read())          # the same words give the same audio
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
