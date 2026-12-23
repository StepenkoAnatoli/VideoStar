"""Tests of the comic-to-film prototype. None of them needs the voice models or renders the film;
the ones that draw use small frames. Run in versions/V46: python -m unittest -v"""
import copy
import json
import os
import unittest
import numpy as np
from comic import anim, art, cast, film, fx, page, scenery, soundfx, spec, stage, voices  # noqa: F401
from comic.voices import V45  # noqa: F401
from director import checks

STORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stories", "sleeping_bridge.json")
KNOWN = dict(painters=art.PAINTERS, layers=fx.LAYERS, posts=fx.POST, sounds=soundfx.SOUNDS)


def story() -> dict:
    return spec.load(STORY, **KNOWN)


class Story(unittest.TestCase):
    def test_the_story_file_is_whole_and_fits_the_brief(self):
        s = story()
        self.assertTrue(35 <= spec.duration(s) <= 50, spec.duration(s))
        self.assertTrue(8 <= len(s["panels"]) <= 14)
        self.assertGreaterEqual(len({l["who"] for l in spec.lines(s)}), 2)
        self.assertEqual(s["size"], [1080, 1920])
        self.assertEqual(s["fps"], 24)
        self.assertEqual(sum(x["frames"] for x in spec.timeline(s)), round(spec.duration(s) * 24))

    def test_every_panel_shows_a_shot_and_every_shot_has_a_panel(self):
        s = story()
        self.assertEqual({p["shot"] for p in s["panels"]}, {x["id"] for x in s["shots"]})

    def test_every_sound_word_on_the_page_is_a_sound_in_the_film(self):
        s = story()
        for p in s["panels"]:
            heard = {x.get("word") for x in next(x for x in s["shots"] if x["id"] == p["shot"]).get("sounds", [])}
            for w in p.get("words", []):
                self.assertIn(w["text"], heard, f"{w['text']} is lettered on the {p['shot']} panel but makes no sound in that shot")

    def test_every_balloon_is_a_spoken_line(self):
        s = story()
        words = lambda t: "".join(ch for ch in t.lower() if ch.isalpha() or ch == " ").split()
        for shot in s["shots"]:
            on_page = sorted(w for p in s["panels"] if p["shot"] == shot["id"] for b in p.get("balloons", []) for w in words(b["text"]))
            self.assertEqual(on_page, sorted(w for l in shot.get("lines", []) for w in words(l["text"])), shot["id"])

    def test_what_is_wrong_with_a_story_is_said(self):
        s = story()
        bad = copy.deepcopy(s)
        bad["shots"][0]["layers"][0]["art"] = "no_such_painter"
        bad["shots"][1]["lines"][0]["who"] = "nobody"
        bad["panels"][0]["shot"] = "nowhere"
        bad["shots"][2]["sounds"][0]["at"] = 99
        errs = " ".join(spec.validate(bad, **KNOWN))
        for part in ("no_such_painter", "nobody", "nowhere", "inside the shot"):
            self.assertIn(part, errs)

    def test_a_character_who_speaks_needs_a_voice(self):
        bad = copy.deepcopy(story())
        del bad["characters"]["wick"]["voice"]
        self.assertTrue(any("wick speaks but has no voice" in e for e in spec.validate(bad, **KNOWN)))


class Moving(unittest.TestCase):
    def test_keys_ease_between_values_and_hold_at_the_ends(self):
        k = [[1, 0.0], [3, 10.0]]
        self.assertEqual(anim.key(k, 0), 0.0)
        self.assertEqual(anim.key(k, 9), 10.0)
        self.assertAlmostEqual(anim.key(k, 2, "linear"), 5.0)
        self.assertLess(anim.key(k, 1.5, "smooth"), 2.5)
        self.assertEqual(anim.key([[0, [0, 0]], [2, [2, 4]]], 1, "linear"), [1.0, 2.0])

    def test_an_argument_named_like_a_generator_is_not_taken_for_one(self):
        """A painter has arguments called blink and mouth; {"blink": 0} is an argument, {"blink": "tamsin"} is her eyelids."""
        c = anim.Clock(0.5, seeds={"tamsin": 3})
        got = anim.resolve({"blink": {"blink": "tamsin"}, "mood": {"keys": [[0, 0], [1, 1]], "ease": "linear"}, "post": {"k": {"keys": [[0, 2], [1, 4]], "ease": "linear"}}}, c)
        self.assertIn(got["blink"], (0.0, 0.5, 0.6, 1.0))
        self.assertEqual(got["mood"], 0.5)
        self.assertEqual(got["post"], {"k": 3.0})
        self.assertEqual(anim.resolve({"blink": 0, "scale": 1.5}, c), {"blink": 0, "scale": 1.5})

    def test_eyes_blink_briefly_and_at_the_same_moments_every_time(self):
        shut = [anim.blink(i / 24, 3) for i in range(24 * 12)]
        self.assertEqual(shut, [anim.blink(i / 24, 3) for i in range(24 * 12)])
        self.assertTrue(0.02 < np.mean(np.array(shut) > 0.5) < 0.12)

    def test_a_mouth_follows_its_line_on_twos_and_is_shut_outside_it(self):
        talk = {"tamsin": [{"at": 2.0, "rate": 24, "open": [0.0, 0.9, 0.9, 0.2, 0.7, 0.7], "wide": [0] * 6}]}
        at = lambda t: anim.resolve({"lip": "tamsin"}, anim.Clock(t, 0.0, talk))
        self.assertEqual(at(1.0), 0.0)
        self.assertEqual(at(2.0 + 1 / 24), at(2.0))                 # held for two frames
        self.assertEqual(at(2.0 + 2 / 24), 0.9)
        self.assertEqual(at(9.0), 0.0)


def _square(color, n=64):
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = color
    a[..., 3] = 255
    return a


class Stage(unittest.TestCase):
    SIZE = (270, 480)

    def test_a_near_card_moves_more_than_a_far_one_when_the_camera_moves(self):
        near, far = stage.upright(_square((0, 0, 255)), 0, 0, 2, 0.5), stage.upright(_square((255, 0, 0)), 0, 0, 20, 0.5)
        a, b = stage.Camera(pos=(0, 0.25, 0)), stage.Camera(pos=(0.5, 0.25, 0))
        move = lambda card: abs(stage.place(card, a, self.SIZE)[1][:, 0].mean() - stage.place(card, b, self.SIZE)[1][:, 0].mean())
        self.assertGreater(move(near), 8 * move(far))

    def test_a_floor_runs_to_a_vanishing_point_and_survives_passing_under_the_camera(self):
        fl = stage.floor(_square((90, 90, 90)), -3, 3, 0, -10, 200)
        hom, poly, inv = stage.place(fl, stage.Camera(pos=(0, 1.5, 0)), self.SIZE)
        self.assertTrue(np.isfinite(poly).all())
        far = poly[np.argsort(poly[:, 1])[:2]]                       # its two highest points on screen: the far end
        self.assertLess(abs(far[0, 0] - far[1, 0]), 12)
        self.assertLess(abs(far[:, 1].mean() - self.SIZE[1] / 2), 6)   # at the horizon
        img = stage.render([fl], stage.Camera(pos=(0, 1.5, 0)), self.SIZE, back=(0, 0, 0))
        self.assertEqual(img[40, 135].tolist(), [0, 0, 0])
        self.assertEqual(img[470, 135].tolist(), [90, 90, 90])

    def test_who_stands_on_the_floor_is_drawn_over_it(self):
        fl = stage.floor(_square((90, 90, 90)), -3, 3, 0, 1, 12)
        man = stage.upright(_square((0, 0, 255)), 0, 0, 8, 1.0)
        for cards in ([fl, man], [man, fl]):
            img = stage.render(cards, stage.Camera(pos=(0, 1.5, 0)), self.SIZE, back=(0, 0, 0))
            y, x = np.argwhere((img == (0, 0, 255)).all(2)).mean(0)
            self.assertLess(abs(x - 135), 3)

    def test_focus_blurs_what_is_off_its_distance_and_only_that(self):
        img = _square((255, 255, 255))
        img[:, ::8] = (0, 0, 0, 255)
        edges = lambda focus: float(np.abs(np.diff(stage.render([stage.upright(img, 0, 0, 4, 1.0)], stage.Camera(pos=(0, 0.5, 0), focus=focus, aperture=60), self.SIZE)[240].astype(int), axis=0)).sum())
        self.assertGreater(edges(4.0), 3 * edges(0.8))

    def test_weather_takes_the_far_card_and_leaves_the_near_one(self):
        fog = {"color": (200, 200, 200), "from": 2, "to": 50, "most": 1.0}
        shade = lambda z: stage.render([stage.upright(_square((0, 0, 0)), 0, 0, z, z * 0.4)], stage.Camera(pos=(0, 0.2 * z, 0)), self.SIZE, fog=fog)[240, 135, 0]
        self.assertLess(shade(2.5), 12)
        self.assertGreater(shade(48), 180)


class Cast(unittest.TestCase):
    def setUp(self):
        self.look = story()["characters"]["tamsin"]["look"]

    def test_the_same_look_and_pose_is_the_same_drawing(self):
        a = cast.courier_bust(self.look, scale=0.3, sway=0.2)
        self.assertTrue((a == cast.courier_bust(self.look, scale=0.3, sway=0.2)).all())

    def test_a_blink_changes_the_eyes_and_nothing_else(self):
        a, b = cast.courier_bust(self.look, scale=0.3), cast.courier_bust(self.look, scale=0.3, blink=1.0)
        ys, xs = np.nonzero((a != b).any(2))
        self.assertTrue(len(ys) > 50)
        self.assertTrue(0.36 < ys.min() / a.shape[0] and ys.max() / a.shape[0] < 0.52, (ys.min(), ys.max(), a.shape))

    def test_an_open_mouth_changes_the_mouth_and_nothing_else(self):
        a, b = cast.courier_bust(self.look, scale=0.3), cast.courier_bust(self.look, scale=0.3, mouth=0.9)
        ys, xs = np.nonzero((a != b).any(2))
        self.assertTrue(0.54 < ys.min() / a.shape[0] and ys.max() / a.shape[0] < 0.68, (ys.min(), ys.max(), a.shape))

    def test_the_lamp_warms_what_it_reaches_and_nothing_is_brighter_than_its_alpha(self):
        dark = cast.courier_bust(self.look, scale=0.3, light={"ambient": (0.3, 0.3, 0.3)})
        lit = cast.courier_bust(self.look, scale=0.3, light={"ambient": (0.3, 0.3, 0.3), "lamp": {"color": (1.0, 0.6, 0.2), "power": 1.5}})
        self.assertGreater(lit[..., 2].astype(int).sum(), 1.3 * dark[..., 2].astype(int).sum())           # red rises
        self.assertTrue((lit[..., :3] <= lit[..., 3:]).all())


class Light(unittest.TestCase):
    """Flashing light can hurt people: the film's two hardest moments, drawn small, go through V45's flash check."""

    def flashes(self, shot_id, a, b):
        s = story()
        shot = next(x for x in spec.timeline(s) if x["id"] == shot_id)
        frames = [film.frame(s, shot, i / 24, size=(54, 96)).astype(np.float32) / 255 for i in range(int(a * 24), int(b * 24))]
        return checks.flashes(frames, 24)

    def test_the_lightning_at_the_start_stays_under_three_flashes_a_second(self):
        self.assertEqual(self.flashes("hook", 0, 2.6), [])

    def test_the_impact_frame_is_one_flash(self):
        self.assertEqual(self.flashes("dash", 0.8, 2.0), [])

    def test_the_lantern_flaring_does_not_flicker(self):
        """Sparks were big, bright and fast past the lens: the finished film had more than three flashes a second here."""
        self.assertEqual(self.flashes("flare", 0, 2.4), [])

    def test_the_check_does_see_a_strobe(self):
        self.assertTrue(checks.flashes([np.full((9, 16), float(i % 2)) for i in range(48)], 24))

    def test_an_impact_frame_lasts_three_frames(self):
        img = np.full((96, 54, 3), 40, np.uint8)
        changed = [not (fx.impact(img, anim.Clock(i / 24), at=0.25) == img).all() for i in range(12)]
        self.assertEqual(changed, [False] * 6 + [True] * 3 + [False] * 3)


class Sound(unittest.TestCase):
    def test_every_sound_is_finite_within_scale_and_the_same_each_time(self):
        for name, make in soundfx.SOUNDS.items():
            x = make()
            self.assertTrue(np.isfinite(x).all() and 0.5 < np.abs(x).max() <= 1.0 + 1e-9, name)
            self.assertTrue((x == make()).all(), name)

    def test_the_rain_follows_its_level(self):
        level = np.concatenate([np.ones(40), np.full(40, 0.1)])
        x = soundfx.weather(4.0, level)
        loud, quiet = np.abs(x[:soundfx.SR]).mean(), np.abs(x[3 * soundfx.SR:]).mean()
        self.assertGreater(loud, 3 * quiet)

    def test_a_mouth_opens_on_sound_and_shuts_on_silence(self):
        t = np.arange(voices.SR) / voices.SR
        m = voices.mouth(np.concatenate([np.zeros(voices.SR // 2), 0.8 * np.sin(2 * np.pi * 220 * t), np.zeros(voices.SR // 2)]))
        self.assertEqual(max(m["open"][:10]), 0.0)
        self.assertGreater(min(m["open"][14:34]), 0.6)
        self.assertEqual(max(m["open"][-10:]), 0.0)

    def test_a_far_voice_is_thinner_than_a_close_one_and_the_gorge_answers(self):
        g = np.random.default_rng(1).standard_normal(voices.SR // 2)
        close, far = voices.place(g, "close"), voices.place(g, "far")
        self.assertEqual(close.shape[1], 2)
        self.assertGreater(len(far), len(close))
        top = lambda x: np.abs(np.fft.rfft(x[:, 0]))[6000 * len(x) // voices.SR:].sum() / np.abs(np.fft.rfft(x[:, 0])).sum()
        self.assertLess(top(far), 0.3 * top(close))

    def test_a_line_that_runs_past_its_shot_or_into_the_next_is_reported(self):
        s = copy.deepcopy(story())
        s["shots"] = s["shots"][:2]
        s["panels"] = []
        s["shots"][1]["lines"].append({"who": "warden", "text": "Too soon.", "at": 0.5})
        import tempfile
        long = lambda text, o: (np.ones(int(24000 * 4.0)) * 0.5, 24000)
        with tempfile.TemporaryDirectory() as d:
            rep = voices.make(s, d, speak=long)
            self.assertTrue(any("after its shot" in p for p in rep["problems"]))
            self.assertTrue(any("on top of" in p for p in rep["problems"]))
            with open(os.path.join(d, "voice", "mouths.json")) as f:
                self.assertEqual(set(json.load(f)), {"warden", "tamsin"})


class Page(unittest.TestCase):
    def test_panels_stay_on_the_page_in_reading_order(self):
        s = story()
        lay, places, height = page.layout(s)
        tops = [y for _, y, _, _ in places]
        self.assertEqual(tops, sorted(tops))
        for x, y, w, h in places:
            self.assertTrue(0 <= x and x + w <= lay["width"] and y + h < height)

    def test_long_words_are_wrapped_to_the_balloon(self):
        from comic.draw import Canvas
        lines = page._wrap(Canvas(10, 10), "IT DIES AT DAWN UNLESS I CROSS.", 34, 300)
        self.assertGreater(len(lines), 1)
        self.assertEqual(" ".join(lines), "IT DIES AT DAWN UNLESS I CROSS.")


if __name__ == "__main__":
    unittest.main()
