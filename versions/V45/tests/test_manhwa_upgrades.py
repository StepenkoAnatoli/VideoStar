"""Tests for V45 manhwa overlays, keyframed camera/transitions, multi-char bible, delivery presets, and SFX."""
import os, tempfile, unittest
import numpy as np
from director import checks, film, manhwa, picture, sfx, soundtrack, takes, voice


class ManhwaUpgrades(unittest.TestCase):
    def test_manhwa_overlays_render_pixels(self):
        base = np.zeros((960, 540, 3), np.uint8)
        items = [
            {"style": "speech", "text": "Not like this!\nNot again!", "speaker": "DO-HYUN", "tail": "bottom_left", "at": 0.0, "to": 3.0, "y": 0.78},
            {"style": "speech", "variant": "jagged", "text": "WEAK VESSEL.", "speaker": "WARDEN", "tail": "top_right", "at": 0.0, "to": 3.0, "y": 0.55},
            {"style": "narration", "text": "FLOOR 99. THE LAST RAID FAILED.", "at": 0.0, "to": 3.0, "y": 0.14},
            {"style": "system", "header": "SYSTEM", "text": "[REGRESSION COMPLETE — FLOOR 0]", "at": 0.0, "to": 3.0, "y": 0.30},
            {"style": "sfx", "text": "쾅! CRASH!", "at": 0.0, "to": 1.5, "x": 0.72, "y": 0.42},
        ]
        img = base.copy()
        picture.titles(img, 0.5, items)
        self.assertGreater(int(img.sum()), 100_000)

    def test_camera_fit_crop_x_and_shake(self):
        src = np.arange(100 * 100 * 3, dtype=np.uint8).reshape(100, 100, 3)
        a = picture.fit(src, 50, 50, crop_y=0.5, zoom=1.5, crop_x=0.1)
        b = picture.fit(src, 50, 50, crop_y=0.5, zoom=1.5, crop_x=0.9)
        self.assertFalse(np.array_equal(a, b))
        c = picture.fit(src, 50, 50, crop_y=0.5, zoom=1.5, crop_x=0.5, shift_px=(8.0, -6.0))
        self.assertEqual(c.shape, (50, 50, 3))

    def test_takes_multi_character_bible_and_punctuation(self):
        shots = {
            "style": "Korean action manhwa",
            "characters": {
                "hero": {"prompt": "black-haired hunter in charcoal coat", "sheet_ref": "/refs/hero.png"},
                "boss": {"prompt": "obsidian gate warden knight", "sheet_ref": "/refs/boss.png"},
            },
            "locations": {
                "citadel": {"prompt": "rain-swept obsidian citadel", "sheet_ref": "/refs/citadel.png"},
            },
            "seconds": [4, 10],
            "takes": [
                {"id": "clash", "shot": "{hero} faces {boss} inside {citadel}", "seconds": 6},
            ],
        }
        compiled = takes.compile_(shots)
        self.assertEqual(len(compiled), 1)
        self.assertIn("Korean action manhwa.", compiled[0]["prompt"])
        self.assertEqual(compiled[0]["reference_images"], ["/refs/boss.png", "/refs/citadel.png", "/refs/hero.png"])

    def test_delivery_presets_exist(self):
        for name in ("mobile_9x16", "youtube_4k", "cinema", "archive"):
            self.assertIn(name, picture.DELIVERY_PRESETS)
            crf, maxrate, bufsize = picture.DELIVERY_PRESETS[name]
            self.assertIsInstance(crf, int)
            self.assertTrue(maxrate.endswith("M"))
            self.assertTrue(bufsize.endswith("M"))

    def test_sfx_validate_and_render(self):
        spec = [
            {"kind": "rain", "at": 0.0, "duration": 2.0, "gain": 0.3},
            {"kind": "system_chime", "at": 0.5, "gain": 0.6},
            {"kind": "sword_draw", "at": 1.0, "gain": 0.7},
            {"kind": "clang", "at": 1.3, "gain": 0.75},
            {"kind": "impact", "at": 1.6, "gain": 0.8},
        ]
        self.assertEqual(sfx.validate(spec, 3.0), [])
        buf = sfx.render(spec, 3.0)
        self.assertEqual(buf.shape, (3 * sfx.SR, 2))
        self.assertGreater(float(np.abs(buf).max()), 0.1)

    def test_voice_multi_speaker_merge(self):
        seen_opts = []
        def fake_speak(text, opts):
            seen_opts.append((text, opts.get("edge_voice"), opts.get("speaker")))
            t = np.linspace(0, 0.35, int(0.35 * 24000), endpoint=False)
            return np.sin(2 * np.pi * 220 * t) * 0.5, 24000

        script = {
            "speakers": {
                "hero": {"edge_voice": "en-US-AndrewNeural"},
                "healer": {"edge_voice": "en-US-AriaNeural"},
            },
            "lines": [
                {"id": "l1", "speaker": "hero", "text": "Stay behind me.", "at": 0.0, "by": 1.0},
                {"id": "l2", "speaker": "healer", "text": "Watch out!", "at": 1.1, "by": 2.0},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            rep = voice.make(script, td, fake_speak)
            self.assertEqual(rep["problems"], [])
            self.assertEqual(seen_opts[0][1], "en-US-AndrewNeural")
            self.assertEqual(seen_opts[1][1], "en-US-AriaNeural")

    def test_timeskip_and_format_aware_validation(self):
        self.assertIn("timeskip", film.KINDS)
        self.assertLess(film.DESKTOP_MIN_PX, film.PHONE_MIN_PX)

    def test_pop_suggestion_markdown(self):
        rep = {
            "faults": [{"t": 3.85, "shot": "s1", "check": "pop", "severity": 2,
                        "message": "the picture jumps inside a shot",
                        "suggestion": "tail jump near end of s1: trim duration by -0.19 s (or re-take)"}],
            "intended": [], "marks_with_nothing_there": [], "not_checked": [],
        }
        md = checks.markdown(rep, "Test")
        self.assertIn("tail jump near end of s1", md)



    def test_jagged_bubble_differs_from_normal_and_props_locking(self):
        a = np.zeros((960, 540, 3), np.uint8)
        b = np.zeros((960, 540, 3), np.uint8)
        picture.titles(a, 0.5, [{"style": "speech", "variant": "normal", "text": "SILENCE!", "at": 0.0, "to": 2.0, "y": 0.5}])
        picture.titles(b, 0.5, [{"style": "speech", "variant": "jagged", "text": "SILENCE!", "at": 0.0, "to": 2.0, "y": 0.5}])
        self.assertFalse(np.array_equal(a, b))
        self.assertGreater(int(b.sum()), 50_000)

        shots = {
            "style": "Korean xianxia manhwa",
            "characters": {"han_jue": {"prompt": "black-haired Daoist master", "sheet_ref": "/refs/han_jue.png"}},
            "locations": {"temple": {"prompt": "jade Daoist temple", "sheet_ref": "/refs/temple.png"}},
            "props": {"jade_slip": {"prompt": "glowing jade message slip", "sheet_ref": "/refs/jade_slip.png"}},
            "seconds": [6, 12],
            "takes": [{"id": "s1", "shot": "{han_jue} inspects {jade_slip} inside {temple}", "seconds": 10}],
        }
        compiled = takes.compile_(shots)
        self.assertEqual(compiled[0]["reference_images"], ["/refs/han_jue.png", "/refs/jade_slip.png", "/refs/temple.png"])

    def test_social_long_preset_and_kokoro_voice_resolution(self):
        self.assertEqual(picture.DELIVERY_PRESETS["social_long"], (23, "2.5M", "5M"))
        self.assertEqual(voice._kokoro_blend({"voice": "am_michael"}), {"am_michael": 1.0})
        self.assertEqual(voice._kokoro_blend({"blend": {"am_onyx": 0.7, "am_fenrir": 0.3}}), {"am_onyx": 0.7, "am_fenrir": 0.3})
        self.assertEqual(voice._kokoro_blend({}), {"am_onyx": 1.0})


if __name__ == "__main__":
    unittest.main()
