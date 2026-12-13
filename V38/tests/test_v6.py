import json, os, subprocess, tempfile, unittest
import numpy as np
from videostar import mix, audio, autoscore

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestMixLicences(unittest.TestCase):
    def setUp(self):
        self.reg = json.load(open(os.path.join(HERE, "audio-licenses.json")))

    def test_registry_entries_are_commercial_safe_and_linked(self):
        for k, v in self.reg.items():
            self.assertTrue(v["license"].startswith(mix.SAFE), k)
            self.assertTrue(v["url"].startswith("https://"), k)

    def test_production_mix_spec_passes_licence_check(self):
        spec = json.load(open(os.path.join(HERE, "productions", "first-light-v6.mix.json")))
        self.assertEqual(mix.check_licenses(spec, self.reg), [])

    def test_unlicensed_or_nc_layer_rejected(self):
        reg = dict(self.reg, nc={"license": "CC BY-NC 4.0", "url": "https://example.org"})
        spec = {"layers": [{"source": "nc", "file": "x"}, {"source": "missing", "file": "y"}]}
        errs = mix.check_licenses(spec, reg)
        self.assertEqual(len(errs), 2)


class TestMixRender(unittest.TestCase):
    def test_layer_lands_at_its_time_and_master_hits_target(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "tone.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=1000:d=0.3", src], check=True)
            spec = {"duration": 3.0, "layers": [{"source": "x", "file": src, "at": 1.5, "length": 0.3, "fade_in": 0.01, "fade_out": 0.01}]}
            x = mix.render(spec)
            env = np.abs(x).sum(1)
            onset = np.argmax(env > env.max() * 0.3) / audio.SR
            self.assertAlmostEqual(onset, 1.5, delta=0.03)
            pre, out = os.path.join(d, "pre.wav"), os.path.join(d, "out.wav")
            audio.write_wav(pre, x + 0.01 * np.random.default_rng(0).standard_normal(x.shape), peak_db=-6)
            res = mix.master(pre, out, -16.0, -1.0)
            self.assertAlmostEqual(float(res["input_i"]), -16.0, delta=1.0)
            self.assertLessEqual(float(res["input_tp"]), -0.8)


def synth_clip(path, frames):
    h, w = frames[0].shape[:2]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "24",
                          "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    p.communicate(np.stack(frames).astype(np.uint8).tobytes())


class TestAutoscore(unittest.TestCase):
    def _clip(self, d, flap: bool):
        frames = []
        for i in range(96):
            f = np.full((272, 480, 3), (90, 120, 80), np.uint8)
            x = 100 + i
            half = 20 if not flap else (6 if i % 4 < 2 else 26)
            f[120 - half:120 + half, x:x + 30] = (240, 220, 30)
            frames.append(f)
        p = os.path.join(d, f"c{int(flap)}.mp4")
        synth_clip(p, frames)
        return p

    def test_flap_and_colour_tracking(self):
        with tempfile.TemporaryDirectory() as d:
            steady = autoscore.prop_track(*autoscore.decode_rgb(self._clip(d, False)), window=(0.5, 3.5))
            flapping = autoscore.prop_track(*autoscore.decode_rgb(self._clip(d, True)), window=(0.5, 3.5))
            self.assertGreater(steady["presence"], 0.95)
            self.assertLess(steady["hue_drift"], 0.02)
            self.assertLess(steady["flap"], 0.1)
            self.assertGreater(flapping["flap"], 3 * steady["flap"])

    def test_seam_detector_finds_resolution_splice(self):
        rng = np.random.default_rng(1)
        base = rng.integers(0, 255, (272, 480, 3)).astype(np.uint8)
        sharp = [np.roll(base, i, 1) for i in range(48)]
        soft = []
        for i in range(48):
            s = np.roll(base, 48 + i, 1).astype(np.float32)
            s = (s + np.roll(s, 1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 0) + np.roll(s, -1, 1)) / 5
            soft.append(s.astype(np.uint8))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.mp4")
            synth_clip(p, sharp + soft)
            fr, _ = autoscore.decode_rgb(p)
            self.assertTrue(any(abs(s - 48) <= 1 for s in autoscore.seams(fr)))

    def test_rank_prefers_targeted_improvements(self):
        base = {"flap": 0.06, "contact": 1.0, "hue_drift": 0.03, "presence": 1.0, "parallax": 2.0, "detail": 2.0, "seams": []}
        better = dict(base, flap=0.02, parallax=3.5)
        spliced = dict(base, seams=[60, 132])
        self.assertGreater(autoscore.rank_score(better), autoscore.rank_score(base))
        self.assertLess(autoscore.rank_score(spliced), autoscore.rank_score(base))


if __name__ == "__main__":
    unittest.main()
