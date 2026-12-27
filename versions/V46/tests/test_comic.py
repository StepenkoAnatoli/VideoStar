"""Tests of the comic-to-film prototype. None of them needs the voice models or renders the film;
the ones that draw use small frames. Run in versions/V46: python -m unittest -v"""
import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import cv2
import numpy as np
from PIL import Image
from attention import rules
from comic import anim, art, cast, cues, film, fx, lettering, mixdown, page, review, rig, scenery, soundfx, spec, stage, voices  # noqa: F401
from comic import __main__ as command
from comic.voices import V45  # noqa: F401
from director import checks, score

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

    def test_every_panel_shows_a_shot(self):
        s = story()
        self.assertLessEqual({p["shot"] for p in s["panels"]}, {x["id"] for x in s["shots"]})

    def test_every_sound_word_on_the_page_is_a_sound_in_the_film(self):
        s = story()
        for p in s["panels"]:
            heard = {x.get("word") for x in next(x for x in s["shots"] if x["id"] == p["shot"]).get("sounds", [])}
            for w in p.get("words", []):
                self.assertIn(w["text"], heard, f"{w['text']} is lettered on the {p['shot']} panel but makes no sound in that shot")

    def test_the_page_says_every_line_of_the_film_and_no_other(self):
        s = story()
        words = lambda t: "".join(ch for ch in t.lower() if ch.isalpha() or ch == " ").split()
        on_page = sorted(w for p in s["panels"] for b in p.get("balloons", []) for w in words(b["text"]))
        self.assertEqual(on_page, sorted(w for l in spec.lines(s) for w in words(l["text"])))

    def test_every_word_lettered_on_the_film_is_a_sound_at_that_moment(self):
        s = story()
        for shot in s["shots"]:
            for P in shot.get("post", []):
                if P["fx"] == "word":
                    hits = [x["at"] for x in shot.get("sounds", []) if x.get("word") == P["text"]]
                    self.assertTrue(any(abs(t - P["show"][0]) <= 2 / 24 for t in hits), f"{shot['id']}: {P['text']} is lettered with no such sound within two frames")

    def test_whole_figures_stand_on_the_deck(self):
        """Version 1's courier hovered: her drawing leaves a margin under the boots, and the layer has to sink by it."""
        s = story()
        for shot in s["shots"]:
            for L in shot.get("layers", []):
                if L.get("art") in ("courier_back", "warden_full") and L.get("kind", "upright") == "upright":
                    width = L["width"] / (3 if L.get("args", {}).get("wide") else 1)
                    gap = width * (60 / 600 if L["art"] == "courier_back" else 54 / 900)
                    self.assertAlmostEqual(L["at"][1], -gap, delta=0.03, msg=f"{shot['id']}: {L['art']}")

    def test_what_is_wrong_with_a_story_is_said(self):
        s = story()
        bad = copy.deepcopy(s)
        shot = {x["id"]: x for x in bad["shots"]}
        shot["open"]["layers"][0]["art"] = "no_such_painter"
        shot["tamsin"]["lines"][0]["who"] = "nobody"
        bad["panels"][0]["shot"] = "nowhere"
        shot["strike"]["sounds"][0]["at"] = 99
        errs = " ".join(spec.validate(bad, **KNOWN))
        for part in ("no_such_painter", "nobody", "nowhere", "inside the shot"):
            self.assertIn(part, errs)

    def test_a_character_who_speaks_needs_a_voice(self):
        bad = copy.deepcopy(story())
        del bad["characters"]["wick"]["voice"]
        self.assertTrue(any("wick speaks but has no voice" in e for e in spec.validate(bad, **KNOWN)))


class Layers(unittest.TestCase):
    def test_a_picture_file_of_any_common_kind_becomes_a_layer(self):
        """Black and white, with and without transparency, in colour, and with 16 bits a channel: all of one middle grey."""
        g = np.full((4, 6), 128, np.uint8)
        clear = np.dstack([g, g, g, np.full_like(g, 255)])
        clear[0] = (128, 128, 128, 0)
        with tempfile.TemporaryDirectory() as d:
            for name, pixels in (("grey", g), ("colour", np.dstack([g] * 3)), ("clear", clear), ("grey16", g.astype(np.uint16) * 257), ("clear16", clear.astype(np.uint16) * 257)):
                path = os.path.join(d, name + ".png")
                cv2.imwrite(path, pixels)
                a = art.image(path)
                self.assertEqual((a.shape, a.dtype, a[2, 3].tolist()), ((4, 6, 4), np.uint8, [128, 128, 128, 255]), name)
                self.assertEqual(a[0, 0].tolist(), [0, 0, 0, 0] if name.startswith("clear") else [128, 128, 128, 255], name)
            Image.new("LA", (6, 4), (128, 255)).save(os.path.join(d, "la.png"))
            self.assertEqual(art.image(os.path.join(d, "la.png"))[2, 3].tolist(), [128, 128, 128, 255])

    def test_a_picture_file_painted_over_is_read_again(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.png")
            for value in (10, 200):
                cv2.imwrite(f + ".new.png", np.full((4, 4, 3), value, np.uint8))
                os.utime(f + ".new.png", (1, 1))                       # copied with its old date
                os.replace(f + ".new.png", f)
                self.assertEqual(art.paint("image", {"path": f})[0, 0, 0], value)
            self.assertIs(art.paint("image", {"path": f}), art.paint("image", {"path": f}))

    def test_a_shot_is_stale_when_its_picture_file_is_another_one(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.png")
            layer = {"art": "image", "args": {"path": path}}
            for s in ({"fps": 10, "size": [64, 64], "characters": {}, "shots": [{"id": "a", "seconds": 1.0, "layers": [layer]}]},
                      {"fps": 10, "size": [64, 64], "characters": {}, "sets": {"room": [layer]}, "shots": [{"id": "a", "seconds": 1.0, "sets": ["room"]}]}):
                got = []
                for grey in (10, 200, 10):
                    cv2.imwrite(path, np.full((8, 8, 3), grey, np.uint8))
                    got.append(film.drawn_from(s, spec.timeline(s)[0], {}, []))
                self.assertEqual((got[0] == got[2], got[0] == got[1]), (True, False))
                os.unlink(path)
                self.assertNotEqual(film.drawn_from(s, spec.timeline(s)[0], {}, []), got[0])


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

    def test_a_run_is_stepped_on_twos(self):
        at = lambda t: anim.resolve({"ramp": 1.5, "hold": 1 / 12, "base": 2.0}, anim.Clock(t))
        self.assertEqual(at(0.0), at(1 / 24))
        self.assertAlmostEqual(at(2 / 24) - at(0.0), 1.5 / 12)
        self.assertAlmostEqual(anim.resolve({"ramp": 1.5}, anim.Clock(0.5)), 0.75)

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

    def test_lightning_then_an_impact_frame_in_the_first_two_seconds_stay_under_three_flashes_a_second(self):
        s = story()
        tl = {x["id"]: x for x in spec.timeline(s)}
        frames = [film.frame(s, tl[name], i / 24, size=(54, 96)).astype(np.float32) / 255 for name in ("open", "strike") for i in range(tl[name]["frames"])]
        self.assertEqual(checks.flashes(frames, 24), [])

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

    def test_the_heartbeat_can_be_heard_on_a_phone(self):
        """Rule 11 of the owner's rulebook: a plot sound may lose 12 dB at most through a 300 Hz high-pass. Version 1 lost 25."""
        x = soundfx.thoom()
        db = lambda v: 10 * np.log10((v ** 2).mean())
        self.assertLess(db(x) - db(soundfx.sound.band(x, 300, 20000)), 12.0)

    def test_a_shout_is_brighter_and_denser_than_the_same_voice_speaking(self):
        t = np.arange(voices.SR) / voices.SR
        said = sum(np.cos(2 * np.pi * 110 * k * t) / k ** 1.2 for k in range(1, 40)) * np.clip(np.sin(2 * np.pi * 3 * t), 0, 1) ** 2     # pulses of a voice, in syllables
        said /= np.abs(said).max()
        loud = voices.shout(said)
        top = lambda x: np.abs(np.fft.rfft(x))[1200:4200].sum() / np.abs(np.fft.rfft(x)).sum()
        self.assertGreater(top(loud), 1.3 * top(said))
        self.assertGreater(np.sqrt((loud ** 2).mean()), 1.2 * np.sqrt((said ** 2).mean()))
        self.assertLessEqual(np.abs(loud).max(), 1.0 + 1e-9)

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
        s["shots"] = s["shots"][:3]
        s["panels"] = []
        s["shots"][0]["lines"][0]["over"] = 0.0
        s["shots"][2]["lines"].append({"who": "warden", "text": "Too soon.", "at": 0.5})
        import tempfile
        long = lambda text, o: (np.ones(int(24000 * 4.0)) * 0.5, 24000)
        with tempfile.TemporaryDirectory() as d:
            rep = voices.make(s, d, speak=long)
            self.assertTrue(any("after its shot" in p for p in rep["problems"]))
            self.assertTrue(any("on top of" in p for p in rep["problems"]))
            with open(os.path.join(d, "voice", "mouths.json")) as f:
                self.assertEqual(set(json.load(f)), {"warden", "tamsin"})


class Captions(unittest.TestCase):
    def test_a_number_or_an_address_is_not_cut_at_its_point(self):
        for text in ("It costs 3.50 a day.", "The time is 3:07, and version 2.0 is out.", "Go to example.com today."):
            self.assertEqual(" ".join(lettering.phrases(text)), text)
            self.assertTrue(all(w in " ".join(lettering.phrases(text)).split() for w in text.split()))

    def test_a_line_is_cut_into_phrases_of_at_most_seven_words_at_its_stops(self):
        self.assertEqual(lettering.phrases("I can't. It dies at dawn unless I cross."), ["I can't.", "It dies at dawn unless I cross."])
        self.assertEqual(lettering.phrases("Nothing lit crosses. Not tonight."), ["Nothing lit crosses. Not tonight."])
        long = "He told me that the river, which no one had crossed in a hundred years, was only sleeping under the ice."
        got = lettering.phrases(long)
        self.assertEqual(" ".join(got), long)
        self.assertTrue(all(len(p.split()) <= 7 for p in got))

    def test_the_phrases_of_a_fast_line_all_come_before_the_next_line_and_the_end_of_the_film(self):
        fast = {"id": "a", "who": "t", "text": "We can do it if you let us. You can do it if we let you.", "at": 0.0}
        for ev, stop in ((lettering.schedule([fast, {"id": "b", "who": "w", "text": "Go now.", "at": 2.4}], {"a": 2.3, "b": 0.5}), 2.4), (lettering.schedule([fast], {"a": 2.3}, 2.4), 2.4)):
            self.assertEqual([e["text"] for e in ev[:4]], ["WE CAN DO IT", "IF YOU LET US.", "YOU CAN DO IT", "IF WE LET YOU."])
            for e in ev[:4]:
                self.assertGreater(min(e["to"], stop) - e["at"], 0.55, e)
            for a, b in zip(ev, ev[1:]):
                self.assertLessEqual(a["to"], b["at"])
        self.assertEqual([e["at"] for e in lettering.schedule([fast], {"a": 2.3})], [0.0, 0.83, 1.66, 2.49])       # with time left each stays as long as before

    def test_a_long_word_is_drawn_smaller_and_whole(self):
        for text in ("CONGRATULATIONS!", "WWW.A-VERY-LONG-ADDRESS-OF-A-SMALL-SHOP.EXAMPLE", "GO TO WWW.A-VERY-LONG-ADDRESS-OF-A-SMALL-SHOP.EXAMPLE NOW", "W" * 120):
            for loud in lettering.SIZE:
                for width in (1080, 540):
                    x0, _, x1, _ = lettering.box(lettering.caption(text, loud, "#ffffff", width), 1000, width)
                    self.assertTrue(x0 >= lettering.SAFE[0] * width / 1080 - 1 and x1 <= lettering.SAFE[2] * width / 1080 + 1, (text, loud, width, x0, x1))

    def test_letters_made_smaller_to_fit_are_not_called_large(self):
        s = lambda t: {"title": "T", "fps": 10, "size": [1080, 1920], "characters": {"ada": {"voice": 1}}, "shots": [{"id": "a", "seconds": 3.0, "lines": [{"who": "ada", "at": 0.0, "text": t}]}]}
        for text, large in (("Good morning.", True), ("www.a-very-long-address-of-a-small-shop.example", False)):
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual([t["large"] for t in cues.sheet(s(text), d)["texts"]], [large], text)

    def test_each_phrase_stays_long_enough_to_read_and_none_overlap(self):
        ev = lettering.schedule([{"id": "a", "who": "t", "text": "I can't. It dies at dawn unless I cross.", "at": 2.0}, {"id": "b", "who": "w", "text": "No.", "at": 4.5}], {"a": 2.3, "b": 0.3})
        self.assertEqual([e["text"] for e in ev], ["I CAN'T.", "IT DIES AT DAWN UNLESS I CROSS.", "NO."])
        for e in ev[:2] + ev[2:]:
            self.assertGreaterEqual(e["to"] - e["at"], lettering.SHORTEST - 1e-6, e)
        for a, b in zip(ev, ev[1:]):
            self.assertLessEqual(a["to"], b["at"] + 1e-9)
        self.assertEqual(ev[0]["at"], 2.0)

    def test_a_caption_is_inside_the_safe_area_wherever_it_is_put_and_has_two_lines_at_most(self):
        x0, y0, x1, y1 = lettering.SAFE
        for text, loud in (("PUT OUT THAT LIGHT!", "shout"), ("IT DIES AT DAWN UNLESS I CROSS.", "say"), ("WHICH NO ONE HAD CROSSED IN A HUNDRED", "shout"), ("LISTEN.", "small")):
            pic = lettering.caption(text, loud)
            self.assertLessEqual(pic.shape[0], 2 * lettering.SIZE[loud] * 1.18 + 31, text)
            for y in lettering.TRIES:
                frame = np.zeros((1920, 1080, 3), np.uint8)
                lettering.draw(frame, pic, y)
                ys, xs = np.nonzero(frame.any(2))
                b = lettering.box(pic, y)
                self.assertEqual((int(xs.min()) >= b[0], int(ys.min()) >= b[1], int(xs.max()) < b[2], int(ys.max()) < b[3]), (True,) * 4)
                if b[1] >= y0 and b[3] <= y1:
                    self.assertTrue(xs.min() >= x0 and xs.max() <= x1, (text, y, xs.min(), xs.max()))

    def test_a_shout_is_bigger_than_speech_and_speech_than_a_small_voice(self):
        tall = lambda loud: lettering.caption("COVER IT!", loud).shape[0]
        self.assertGreater(tall("shout"), tall("say"))
        self.assertGreater(tall("say"), tall("small"))

    def test_letters_stand_out_from_a_white_frame_and_a_black_one(self):
        """Outlined on a plate: 4.5 to 1 at least between the letters and what is round them, whatever is behind."""
        import cv2
        pic = lettering.caption("NO, DON'T!", "say")
        for ground in (255, 0):
            frame = np.full((1920, 1080, 3), ground, np.uint8)
            lettering.draw(frame, pic, 700)
            x0, y0, x1, y1 = lettering.box(pic, 700)
            lum = (frame[y0:y1, x0:x1].astype(np.float32) / 255).mean(2) ** 2.2
            letters = (lum > 0.7).astype(np.uint8)
            round_them = cv2.dilate(letters, np.ones((9, 9), np.uint8)) - cv2.dilate(letters, np.ones((3, 3), np.uint8))
            self.assertGreater((lum[letters > 0].mean() + 0.05) / (lum[round_them > 0].mean() + 0.05), 4.5, ground)

    def test_a_caption_goes_where_no_eye_or_mouth_is(self):
        pic = lettering.caption("I KNOW THAT HEARTBEAT.", "small")
        self.assertEqual(lettering.place(pic, []), lettering.TRIES[0])
        low = lettering.box(pic, lettering.TRIES[0])
        y = lettering.place(pic, [(low[0] + 50, low[1] + 10, low[0] + 200, low[1] + 60)])
        self.assertNotEqual(y, lettering.TRIES[0])
        b = lettering.box(pic, y)
        self.assertTrue(b[1] >= lettering.SAFE[1] and b[3] <= lettering.SAFE[3])

    def test_a_caption_is_in_the_picture_whatever_the_shape_of_the_frame(self):
        for size in ((1920, 800), (2160, 1080), (1080, 608), (1920, 1080), (1080, 1080), (1080, 1350), (1080, 1920), (1080, 2400)):
            for text in ("Good morning.", "We never open the bridge before the first bell, not for you."):
                s = {"title": "T", "fps": 10, "size": size, "characters": {"ada": {"look": {}, "voice": {}}}, "panels": [], "shots": [{"id": "a", "seconds": 4.0, "lines": [{"who": "ada", "text": text, "at": 0.0, "shout": True}]}]}
                for e in film.captions(s):
                    b = lettering.box(lettering.caption(e["text"], e["loud"], e["color"], size[0]), e["y"], size[0])
                    self.assertTrue(b[0] >= 0 and b[1] >= (.1 if size[1] / size[0] > .55 else 0) * size[1] and b[2] <= size[0] and b[3] <= (.7 if size[1] / size[0] > .55 else 1) * size[1], (size, b))
                line = s["shots"][0]["lines"][0]
                self.assertTrue(any("needs text" in x for x in spec.validate({**s, "shots": [{**s["shots"][0], "lines": [{**line, "text": "..."}]}]})))
                self.assertFalse(any("caption_y" in x for x in spec.validate(s)))
                line["caption_y"] = 1080 * size[1] / size[0] + 1
                self.assertTrue(any("caption_y" in x for x in spec.validate(s)))

    def test_every_line_of_the_film_is_captioned_readably_clear_of_faces_and_inside_the_safe_area(self):
        s = story()
        words = film.captions(s)
        self.assertEqual({e["line"] for e in words}, {l["id"] for l in spec.lines(s)})
        x0, y0, x1, y1 = lettering.SAFE
        for e in words:
            self.assertLessEqual(len(e["text"].split()), lettering.MOST_WORDS, e["text"])
            self.assertGreaterEqual(e["to"] - e["at"], lettering.SHORTEST - 1e-6, e["text"])
            b = lettering.box(lettering.caption(e["text"], e["loud"], e["color"]), e["y"])
            self.assertTrue(b[0] >= x0 and b[1] >= y0 and b[2] <= x1 and b[3] <= y1, (e["text"], b))
            for t in (e["at"], (e["at"] + e["to"]) / 2):
                for f in film.keep_clear(s, t):
                    self.assertFalse(b[0] < f[2] and f[0] < b[2] and b[1] < f[3] and f[1] < b[3], f"{e['text']} at {t:.2f} s lies over an eye or mouth")
        loud = {e["line"]: e["loud"] for e in words}
        self.assertEqual(loud["open-1"], "shout")
        self.assertEqual(loud["mother-1"], "small")


class Joints(unittest.TestCase):
    def setUp(self):
        self.s = story()
        self.look = self.s["characters"]["tamsin"]["look"]

    def test_a_joint_keeps_its_bones_and_reaches_what_is_in_reach(self):
        knee, end = rig.ik((0, 0), (30, 40), 30, 30)
        self.assertAlmostEqual(np.hypot(*knee), 30, places=5)
        self.assertAlmostEqual(np.hypot(knee[0] - end[0], knee[1] - end[1]), 30, places=5)
        self.assertEqual(end, (30.0, 40.0))
        _, short = rig.ik((0, 0), (300, 0), 30, 30)
        self.assertLess(short[0], 60.001)

    def test_in_a_run_one_heel_is_up_while_the_other_foot_is_down_and_the_stride_comes_round(self):
        self.assertEqual(rig.stride(0.0, 0.0), (1.0, 0.0))
        for ph in np.linspace(0, 1, 13)[:-1]:
            (_, a), (_, b) = rig.stride(ph, 0.0), rig.stride(ph, 0.5)
            self.assertTrue(min(a, b) < 0.35, ph)
        a = cast.courier_back(self.look, scale=0.3, run=1.0, phase=0.25)
        self.assertTrue((a == cast.courier_back(self.look, scale=0.3, run=1.0, phase=1.25)).all())
        self.assertFalse((a == cast.courier_back(self.look, scale=0.3, run=1.0, phase=0.75)).all())

    def test_her_weight_comes_down_as_a_foot_lands(self):
        top = lambda ph: int(np.nonzero(cast.courier_back(self.look, scale=0.3, run=1.0, phase=ph)[..., 3].any(1))[0][0])
        self.assertGreater(top(0.04), top(0.29))            # lower in the picture (a larger row) on landing than in mid-air

    def test_her_boots_reach_the_line_the_story_stands_her_on(self):
        a = cast.courier_back(self.look, scale=0.5)
        rows = np.nonzero(a[..., 3].any(1))[0]
        self.assertTrue(0.94 <= rows[-1] / a.shape[0] <= 0.965, rows[-1] / a.shape[0])

    def test_the_wardens_hands_go_with_the_pole(self):
        look = self.s["characters"]["warden"]["look"]
        up, across = cast.warden_full(look, scale=0.25, wide=True), cast.warden_full(look, scale=0.25, wide=True, lean=-80, grip=1.0, slide=0.85)
        self.assertEqual(up.shape[1], 3 * cast.warden_full(look, scale=0.25).shape[1])
        cols = lambda img: np.nonzero(img[..., 3].any(0))[0]
        self.assertGreater(cols(up)[0] - cols(across)[0], 0.15 * up.shape[1])           # the levelled pole reaches far to one side, uncut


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


class Cues(unittest.TestCase):
    def test_the_film_describes_itself_to_the_attention_checks(self):
        s = story()
        sheet = rules.load(cues.sheet(s, "no such folder"))
        self.assertEqual([x["id"] for x in sheet["shots"]], [x["id"] for x in s["shots"]])
        self.assertAlmostEqual(sheet["shots"][-1]["to"], spec.duration(s), places=6)
        self.assertEqual({e["line"] for e in sheet["texts"]}, {l["id"] for l in sheet["lines"]})
        self.assertGreater(sheet["shots"][0]["look_at"]["box"][3], 0.2)
        seen = {x["id"]: x.get("picture_at") for x in sheet["sounds"]}
        self.assertAlmostEqual(seen["THOOM (deck)"], 20.65)
        self.assertIsNone(seen["THOOM (below)"])            # nothing in the story says when that one is seen


class Check(unittest.TestCase):
    """python -m comic check, as another program sees it: a real film in a real folder, and the exit code."""

    def run_check(self, size: list) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as d:
            s = json.load(open(STORY, encoding="utf-8"))
            seconds = spec.duration(story())
            os.makedirs(os.path.join(d, "sound"))
            with open(os.path.join(d, "sound", "sound.json"), "w", encoding="utf-8") as f:
                json.dump({"lost": []}, f)
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x404040:s={size[0]}x{size[1]}:r={s['fps']}:d={seconds}", "-f", "lavfi", "-i", f"sine=f=997:r=48000:d={seconds}",
                            "-af", "loudnorm=I=-15:TP=-2:LRA=7,aresample=48000", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ac", "2", "-shortest", os.path.join(d, "film.mp4")], check=True)
            r = subprocess.run([sys.executable, "-m", "comic", "check", STORY], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, "COMIC_OUT": d}, capture_output=True, text=True)
            self.assertTrue(os.path.exists(os.path.join(d, "checks.json")), r.stderr)
            with open(os.path.join(d, "checks.json"), encoding="utf-8") as f:
                return r.returncode, json.load(f)

    def test_a_film_of_the_wrong_size_fails_the_command(self):
        code, rep = self.run_check([540, 960])
        self.assertTrue(any("540x960" in f for f in rep["faults"]), rep["faults"])
        self.assertEqual(code, 1)

    def test_the_exit_code_follows_the_faults_of_both_lists(self):
        for faults, broken, code in (([], [], 0), (["it flashes"], [], 1), ([], ["R03: no question is open"], 1)):
            with mock.patch("comic.review.check", return_value={"faults": faults, "rules": {"faults": broken}}), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(command.main(["check", STORY]), code, (faults, broken))


class Mixdown(unittest.TestCase):
    CUES = [{"mood": "drive", "at": 0.0, "to": 4.0}, {"mood": "hit", "at": 4.0, "to": 7.0}]

    def test_the_silence_before_a_hit_is_not_filled_by_the_reverb(self):
        """V45 cuts the silence and then adds the hall, whose tail fills it: 8 to 13 dB where 26 were meant."""
        sr = mixdown.SR
        db = lambda x: 10 * np.log10((x ** 2).mean() + 1e-12)
        drop = lambda m: db(m[int(3.4 * sr):int(3.88 * sr)]) - db(m[int(3.935 * sr):int(3.995 * sr)])
        self.assertGreater(drop(mixdown.compose(self.CUES, 7.0)), 20)

    def test_the_sound_belongs_to_everything_the_story_puts_into_it(self):
        """What effects() and make() read from the story: a change of it asks for the sound again, and a change of the picture alone does not."""
        spec = {"fps": 10, "music_gain": 1.0, "shots": [{"id": "a", "seconds": 1.0, "rain": 0.5, "sounds": [{"sound": sorted(soundfx.SOUNDS)[0], "at": 0.1, "gain": 1.0, "pan": 0.0}], "layers": []}, {"id": "b", "seconds": 1.0, "layers": []}]}
        first = mixdown.made_for(spec)

        def other(change):
            s = json.loads(json.dumps(spec))
            change(s)
            return mixdown.made_for(s)
        a = lambda s: s["shots"][0]
        for change in (lambda s: s.update(music_gain=0.4), lambda s: a(s).update(rain=0.9), lambda s: a(s).pop("rain"), lambda s: a(s)["sounds"][0].update(at=0.5), lambda s: a(s)["sounds"][0].update(gain=3.0),
                       lambda s: a(s)["sounds"][0].update(pan=1.0), lambda s: a(s)["sounds"][0].update(sound=sorted(soundfx.SOUNDS)[1]), lambda s: a(s).pop("sounds"), lambda s: (a(s).update(seconds=0.5), s["shots"][1].update(seconds=1.5))):
            self.assertNotEqual(other(change), first)
        self.assertEqual(other(lambda s: a(s).update(layers=[{"image": "x.png"}])), first)
        self.assertEqual(other(lambda s: s.pop("music_gain")), first)

    def test_what_was_heard_counts_only_for_a_film_with_that_sound(self):
        """voice and sound are run again, and film is not: the new report must not speak for the old film."""
        s = {"title": "T", "fps": 10, "size": [64, 64], "characters": {}, "shots": [{"id": "a", "seconds": 1.0}]}
        with tempfile.TemporaryDirectory() as d:
            at = lambda *p: os.path.join(d, *p)
            os.makedirs(at("shots"))
            os.makedirs(at("sound", "stems"))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x64:r=10:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", at("shots", "a.mp4")], check=True)

            def sound(level):
                mixdown.sound.write(at("sound", "master.wav"), np.sin(np.arange(mixdown.SR) / 20) * level)
                with open(at("sound", "sound.json"), "w", encoding="utf-8") as f:
                    json.dump({"made_for": mixdown.made_for(s), "heard": mixdown.file_hash(at("sound", "master.wav")), "lost": []}, f)
            join = lambda wav=None: film.assemble(s, d, wav or at("sound", "master.wav"), at("film.mp4"))
            stems = []

            def report():
                with mock.patch.object(review, "rules", side_effect=lambda *a: stems.append(a[3]) or {"faults": []}):
                    return [f for f in review.check(s, d)["faults"] if "sound" in f or "listened" in f]
            sound(.3)
            join()
            self.assertEqual(report(), [])
            sound(.2)
            self.assertIn("run film again", report()[0])
            join()
            self.assertEqual(report(), [])
            shutil.copy(at("shots", "a.mp4"), at("film.mp4"))               # a film from somewhere else under the same name
            self.assertIn("run film again", " ".join(report()))
            join()
            os.unlink(at("film.mp4.json"))                                  # and one that nobody wrote anything down for
            self.assertIn("run film again", report()[0])
            self.assertEqual([bool(x) for x in stems], [True, False, True, False, False])       # nor do the parts of another mix

    def test_a_film_with_the_pictures_of_another_story_is_told(self):
        """The words are changed, and voice, sound and film are run again, but not the shot: the old caption is in the picture."""
        s = {"title": "T", "fps": 4, "size": [90, 160], "characters": {"ada": {"look": {}, "voice": 1}, "bo": {"look": {}, "voice": 1}},
             "shots": [{"id": "a", "seconds": 1.0, "lines": [{"id": "l1", "who": "ada", "at": 0.0, "text": "One."}]}, {"id": "b", "seconds": 1.0, "sounds": []}]}
        other = lambda f: (lambda x: (f(x), x)[1])(copy.deepcopy(s))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(film, "frame", lambda spec, *a, **k: np.zeros((160, 90, 3), np.uint8)):
            at = lambda *p: os.path.join(d, *p)
            for x in "ab":
                film.render_shot(s, x, d)
            film.assemble(s, d, None, at("film.mp4"))
            self.assertEqual(review.pictures(s, d), [])
            words = other(lambda x: x["shots"][0]["lines"][0].update(text="Two."))
            self.assertEqual(review.pictures(words, d), ["a"])
            film.assemble(words, d, None, at("film.mp4"))                   # joined again, and nothing drawn again
            self.assertEqual(review.pictures(words, d), ["a"])
            rep = review.check(words, d)
            self.assertTrue(any("shot a" in f and "run shot" in f for f in rep["faults"]), rep["faults"])
            with open(at("attention.md"), encoding="utf-8") as f:
                self.assertNotIn("lines are captioned", f.read())           # nor is it said that the new words are on screen
            film.render_shot(words, "a", d)
            self.assertEqual(review.pictures(words, d), ["a"])              # drawn, and not joined yet
            film.assemble(words, d, None, at("film.mp4"))
            self.assertEqual(review.pictures(words, d), [])
            film.assemble(s, d, None, at("film.mp4"))
            film.render_shot(s, "a", d)
            film.assemble(s, d, None, at("film.mp4"))
            for change, stale in ((lambda x: x.update(title="U", questions=[], music=[]), []), (lambda x: x["characters"]["ada"].update(voice=2), []), (lambda x: x["shots"][1].update(rain=.4, sounds=[1]), []),
                                  (lambda x: x["shots"][1].update(back="#ffffff"), ["b"]), (lambda x: x["characters"]["bo"].update(look={"coat": 1}), ["a", "b"]), (lambda x: x["shots"][0].update(seconds=1.25), ["a", "b"]), (lambda x: x.update(post=[1]), ["a", "b"])):
                self.assertEqual(review.pictures(other(change), d), stale)
            os.makedirs(at("voice"))
            with open(at("voice", "mouths.json"), "w", encoding="utf-8") as f:
                json.dump({"ada": [{"at": 0.0, "rate": 10, "open": [0.5] * 5, "wide": [0.1] * 5}]}, f)
            self.assertEqual(review.pictures(s, d), ["a"])                  # the mouths follow another voice
            shutil.copy(at("shots", "b.mp4"), at("shots", "a.mp4"))         # a file of another shot
            film.assemble(s, d, None, at("film.mp4"))
            self.assertEqual(review.pictures(s, d), ["a"])
            os.unlink(at("film.mp4.json"))
            self.assertEqual(review.pictures(s, d), ["a", "b"])

    def test_a_sound_report_never_stands_beside_another_mix(self):
        """The recogniser fails after the new mix is written: the old report, which lost nothing, must not speak for it."""
        s = spec.load(STORY)
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "voice"))
            timed = spec.lines(s)
            for l in timed:
                mixdown.sound.write(os.path.join(d, "voice", l["id"] + ".wav"), np.sin(np.arange(9600) / 20) * .3)
            with open(os.path.join(d, "voice", "lines.json"), "w", encoding="utf-8") as f:
                json.dump({"made_for": voices.made_for(s), "problems": [], "lines": timed}, f)
            with mock.patch.object(mixdown.voice, "listen", return_value=[]):
                mixdown.make(s, d, hear=lambda x: "")
            self.assertEqual(review.lost(s, d), ([], None))
            with mock.patch.object(mixdown.voice, "listen", side_effect=RuntimeError("the recogniser is not here")), self.assertRaises(RuntimeError):
                mixdown.make(s, d, hear=lambda x: "")
            self.assertIn("nobody listened", review.lost(s, d)[1])
            with mock.patch.object(mixdown.voice, "listen", return_value=[]):
                mixdown.make(s, d, hear=lambda x: "")
            other = copy.deepcopy(s)
            next(x for x in other["shots"] if x.get("lines"))["lines"][0]["say"] = "Something else entirely."
            self.assertIn("another version of the story", review.lost(other, d)[1])

    def test_old_voices_are_not_mixed_into_a_changed_story(self):
        """The recogniser lets one word in five pass, so it cannot be the one to notice."""
        s = copy.deepcopy(spec.load(STORY))
        s["shots"], s["panels"], s["music"] = [next(x for x in s["shots"] if x.get("lines"))], [], None
        tone = lambda text, o: (np.sin(np.arange(9600) / 20) * .3, 24000)

        def other(change):
            x = copy.deepcopy(s)
            change(x, x["shots"][0]["lines"][0])
            return x
        with tempfile.TemporaryDirectory() as d, mock.patch.object(mixdown.voice, "listen", return_value=[]):
            voices.make(s, d, speak=tone)
            for change in (lambda x, l: l.update(text="We leave at dawn."), lambda x, l: l.update(say="At dawn."), lambda x, l: l.update(shout=not l.get("shout")), lambda x, l: l.update(place="near" if l.get("place") == "far" else "far"),
                           lambda x, l: x["characters"][l["who"]]["voice"].update(speed=1.3)):
                with self.assertRaisesRegex(ValueError, "run voice again"):
                    mixdown.make(other(change), d, hear=lambda x: "")
                self.assertNotEqual(mixdown.made_for(other(change)), mixdown.made_for(s))       # and with new voices, the old mix is not theirs
            mixdown.make(other(lambda x, l: x.update(title="Another", questions=[])), d, hear=lambda x: "")       # nothing that is heard
            with self.assertRaises(RuntimeError):
                voices.make(other(lambda x, l: l.update(text="We leave at dawn.")), d, speak=mock.Mock(side_effect=RuntimeError("stopped")))
            with self.assertRaisesRegex(ValueError, "run voice"):
                mixdown.make(s, d, hear=lambda x: "")                   # some voices may be the new ones by now

    def test_a_film_in_which_nobody_speaks_gets_its_sound_and_its_checks(self):
        s = {"title": "Rain", "fps": 10, "size": [90, 160], "characters": {}, "panels": [], "shots": [{"id": "a", "seconds": 2.0, "rain": .6, "layers": []}, {"id": "b", "seconds": 2.0, "rain": .2, "layers": []}]}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(mixdown.voice, "whisper", side_effect=AssertionError("nobody has to listen")), mock.patch.object(voices.voice, "kokoro", side_effect=AssertionError("nobody speaks")):
            voices.make(s, d)
            rep = mixdown.make(s, d)
            self.assertEqual((rep["lost"], review.lost(s, d)), ([], ([], None)))
            for x in s["shots"]:
                film.render_shot(s, x["id"], d)
            film.assemble(s, d, rep["master"], os.path.join(d, "film.mp4"))
            self.assertFalse([f for f in review.check(s, d)["faults"] if "sound" in f or "listened" in f or "say" in f])

    def test_a_picture_saved_while_its_shot_is_drawn_leaves_the_shot_stale(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.png")
            paint = lambda v: cv2.imwrite(f, np.full((160, 90, 3), v, np.uint8))
            paint(20)
            s = {"title": "T", "fps": 10, "size": [90, 160], "characters": {}, "panels": [], "shots": [{"id": "a", "seconds": 0.5, "layers": [{"art": "image", "args": {"path": f}, "at": [0, 0, 5], "width": 8}]}]}
            drawn, count = film.frame, []

            def frame(*a, **k):
                count.append(1)
                if len(count) == 3:
                    paint(200)
                return drawn(*a, **k)
            with mock.patch.object(film, "frame", frame):
                film.render_shot(s, "a", d)
            now = lambda: film.drawn_from(s, spec.timeline(s)[0], film.mouths(d), film.captions(s, d))
            self.assertNotEqual(film.made(os.path.join(d, "shots", "a.mp4"))["drawn"], now())
            film.render_shot(s, "a", d)
            self.assertEqual(film.made(os.path.join(d, "shots", "a.mp4"))["drawn"], now())

    def test_the_sheet_shows_a_film_of_any_number_of_shots(self):
        for n in (1, 2, 3):
            s = {"title": "T", "fps": 10, "size": [90, 160], "characters": {}, "panels": [], "shots": [{"id": f"s{i}", "seconds": 0.5} for i in range(n)]}
            with tempfile.TemporaryDirectory() as d:
                for x in s["shots"]:
                    film.render_shot(s, x["id"], d)
                film.assemble(s, d, None, os.path.join(d, "film.mp4"))
                self.assertIsNotNone(cv2.imread(review.sheet(s, d)), n)
        self.assertIn("a film needs at least one shot", spec.validate({**s, "shots": []}))

    def test_the_page_is_the_same_each_time_it_is_drawn(self):
        """Python gives a text another hash in every run; the outline of a balloon must not follow it."""
        code = ("import sys, hashlib; from comic import page, draw; c = draw.Canvas(400, 300); "
                "page.balloon(c, {'who': 'a', 'text': 'Run!', 'at': [.5, .5], 'style': 'shout'}, 0, 0, 400, 300, {}); print(hashlib.sha256(c.array().tobytes()).hexdigest())")
        got = {subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONHASHSEED": k}, capture_output=True, text=True, check=True).stdout for k in ("1", "2")}
        self.assertEqual(len(got), 1)

    def test_a_kill_while_a_note_is_written_leaves_no_half_note(self):
        s = {"shots": [{"id": "a", "seconds": 1.0}], "fps": 24}
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "shots"))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=1:r=24", "-pix_fmt", "yuv420p", os.path.join(d, "shots", "a.mp4")], check=True)
            out = os.path.join(d, "film.mp4")

            def cut(obj, f, **k):
                f.write('{"film"')
                f.flush()
                raise KeyboardInterrupt
            with mock.patch.object(film.json, "dump", cut), self.assertRaises(KeyboardInterrupt):
                film.assemble(s, d, None, out)
            self.assertEqual(film.made(out), {})

    def test_a_film_in_a_folder_with_an_apostrophe_is_joined(self):
        with tempfile.TemporaryDirectory() as d:
            work = os.path.join(d, "Anna's film")
            os.makedirs(os.path.join(work, "shots"))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=1:r=24", "-pix_fmt", "yuv420p", os.path.join(work, "shots", "a.mp4")], check=True)
            film.assemble({"shots": [{"id": "a", "seconds": 1.0}], "fps": 24}, work, None, os.path.join(work, "out.mp4"))
            self.assertGreater(os.path.getsize(os.path.join(work, "out.mp4")), 500)

    def test_the_rain_is_as_long_as_the_film(self):
        for fps, seconds in ((24, (1.0, 1.1)), (24, (1.0,)), (30, (1.1, 0.7))):
            rain, hits = mixdown.effects({"fps": fps, "shots": [{"seconds": x} for x in seconds]})
            self.assertEqual(rain.shape, hits.shape, (fps, seconds))

    def test_the_parts_of_the_mix_add_up_to_v45s_mix(self):
        n, g = 3 * mixdown.SR, np.random.default_rng(1)
        music, weather, hits = (g.normal(0, s, (n, 2)) for s in (0.5, 0.05, 0.4))
        spoken = [(np.sin(np.arange(30000) / 20) * np.hanning(30000), 0.7)]
        parts = mixdown.mix(music, spoken, weather, hits, 0.55)
        self.assertEqual(set(parts), {"voice", "music", "ambience", "effects"})
        self.assertLess(np.abs(sum(parts.values()) - score.mix(music, spoken, weather + hits, 0.55)).max(), 1e-9)


if __name__ == "__main__":
    unittest.main()
