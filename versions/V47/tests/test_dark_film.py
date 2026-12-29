"""What the first film with a battle in it showed (The Last King): dark paintings, kings without faces, two swords, a
fight that did not move. Run in versions/V47: python -m unittest -v"""
import os
import subprocess
import tempfile
import unittest
from unittest import mock
import cv2
import numpy as np
from maker import board, cut, shoot, sound, times
from tests.test_maker import SIZE, Tools, picture, shots


def night(lights=((90, 160, (0, 200, 255)), (300, 160, (60, 220, 60)), (100, 260, (255, 255, 255)), (290, 260, (255, 60, 200)), (195, 400, (40, 40, 255)))):
    """A black picture with five small lights in it."""
    img = np.full((672, 384, 3), 3, np.uint8)
    for x, y, c in lights:
        cv2.circle(img, (x, y), 11, c, -1)
    return img


def shot(**k):
    return {"seconds": 2.0, "fps": 24, "move": "push", "light": "night", "size": "medium", "painted_size": "medium", "closer_at": None, "texts": [], "who": [], **k}


def painting(img):
    t = Tools()
    return shoot.Painting(img, shoot.prepare(img, t.cut, t.depth), SIZE)


class Dark(unittest.TestCase):
    def test_a_dark_painting_is_not_made_darker(self):
        dark = (picture() * .22).astype(np.uint8)
        for light in board.LIGHTS:
            got = shoot.frame(painting(dark), shot(light=light), 1, 100, 1000)
            self.assertGreater(got.mean(), dark.mean() * .95, light)

    def test_a_bright_painting_looks_as_it_did(self):
        o = picture().astype(np.float32)
        for light, (tint, gain, sat, contrast, _) in shoot.LIGHT.items():
            grey = shoot._lum(o)[..., None]
            old = ((grey + (o - grey) * sat) * np.float32(tint) * gain - 95) * contrast + 95
            self.assertLess(np.abs(shoot.grade(o, light, 0, shoot.darkness(o)) - old).max(), .01, light)

    def test_lights_in_the_dark_are_no_black_shot(self):
        with tempfile.TemporaryDirectory() as d:
            for name, img, black in (("lights", night(), False), ("nothing", np.full((672, 384, 3), 3, np.uint8), True)):
                path = os.path.join(d, name + ".mp4")
                cut.encode((cv2.resize(img, SIZE) for _ in range(24)), SIZE, 24, path)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-f", "lavfi", "-t", "1", "-i", "sine=300", "-c:v", "copy", path[:-4] + "s.mp4"], check=True)
                got = cut.measure(path[:-4] + "s.mp4", {"fps": 24, "frames": 24, "seconds": 1, "shots": [{"id": "wake", "frame": 0, "frames": 24}]}, [])
                self.assertEqual("shot wake is black" in got["faults"], black, name)


class Group(unittest.TestCase):
    def test_a_jump_closer_keeps_everybody_when_no_one_is_meant(self):
        p = painting(night())
        p.at = (.2, .2)                                 # the cut-out found one of the five
        x0, y0, z = shoot.seen(p, shot(closer_at=1.0), 1.5)
        for x, y in ((90, 160), (300, 160), (100, 260), (290, 260), (195, 400)):
            self.assertTrue(0 < (x / 384 * p.w - x0) * z < p.ow and 0 < (y / 672 * p.h - y0) * z < p.oh, (x, y))
        self.assertLess(shoot.seen(p, shot(closer_at=1.0, who=["red"]), 1.5)[0], x0)          # somebody who is meant is gone to


class SameSound(unittest.TestCase):
    ipa = staticmethod(lambda t: {"kneel": "nˈiːl", "neil": "nˈiːl", "steal": "stˈiːl"}.get(t.lower().strip(" .!?"), t.lower()))

    def test_a_word_that_sounds_the_same_was_heard(self):
        self.assertFalse(sound.misheard("Kneel.", "Neil", [], self.ipa))
        self.assertTrue(sound.misheard("Kneel.", "Steal!", [], self.ipa))
        self.assertTrue(sound.misheard("Kneel.", "", [], self.ipa))

    def test_the_checks_ask_it(self):
        spoken = [{"id": "L1", "text": "Kneel.", "by": "x", "at": .3, "seconds": .5}]
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a.wav")
            sound.sound.write(f, np.zeros((sound.SR * 2, 2)))
            self.assertEqual(sound.listen({"spoken": spoken}, lambda i: f, f, lambda x: "Neil", [], to_ipa=self.ipa), [])


class Alive(unittest.TestCase):
    lines = [{"id": f"L{i}", "say": w, "by": "MIRA"} for i, w in enumerate(["One.", "Two."], 1)]

    def test_only_effects_and_sounds_that_exist_are_taken(self):
        def faults(**k):
            b = shots()
            b["shots"] = [{**b["shots"][0], "lines": ["L1"], **k}, {**b["shots"][1], "lines": ["L2"]}]
            return board.faults(b, self.lines)
        self.assertEqual(faults(effects=["sparks", "shake"], sounds=["clang"]), [])
        self.assertIn("effects", faults(effects=["explosion"])[0])
        self.assertIn("effects", faults(effects="sparks")[0])
        self.assertIn("sounds", faults(sounds=["scream"])[0])
        self.assertIn("effects", faults(effects=[["sparks"]])[0])

    def test_every_effect_moves_the_picture_and_says_the_same_twice(self):
        img = (picture() * .4).astype(np.uint8)
        cv2.circle(img, (195, 220), 30, (255, 255, 255), -1)            # a lamp: some effects are of the light in the picture
        p = painting(img)
        for e in board.EFFECTS:
            at = .9 if e not in ("shake", "lightning") else .15
            s = shot(effects=[e], texts=[{"kind": "title", "text": "A", "at": .1, "to": 3, "y": .5, "size": .05, "bold": True}])
            with_, again, without = shoot.frame(p, s, at, 100, 1000), shoot.frame(p, s, at, 100, 1000), shoot.frame(p, {**s, "effects": []}, at, 100, 1000)
            self.assertTrue(np.array_equal(with_, again), e)
            self.assertGreater(np.abs(with_.astype(float) - without).mean(), .15, e)

    def test_black_leaves_only_the_words(self):
        s = shot(effects=["black"], texts=[{"kind": "title", "text": "KING", "at": .2, "to": 3, "y": .5, "size": .05, "bold": True}])
        got = shoot.frame(painting(picture()), s, 1.6, 100, 1000)
        self.assertLess(got[:SIZE[1] // 4].mean(), 4)
        self.assertGreater(got.max(), 200)

    def test_lightning_does_not_flash_too_fast(self):
        p = painting((picture() * .5).astype(np.uint8))
        frames = [cv2.resize(shoot.frame(p, shot(effects=["lightning"], seconds=4.0), k / 24, 100 + k, 1000), (90, 160)) for k in range(96)]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.mp4")
            cut.encode((cv2.resize(f, SIZE) for f in frames), SIZE, 24, path)
            self.assertEqual(cut.checks.flashes(cut.checks.small(path), 24), [])

    def test_the_light_goes_out_after_the_last_word_and_before_the_title(self):
        b, lines = shots(), [{"id": "L1", "say": "Hello?", "by": "MIRA"}, {"id": "L2", "show": "THE LAST KING"}]
        b["shots"] = [{**b["shots"][1], "lines": ["L1", "L2"], "effects": ["black"]}]
        s = times.make(b, lines, {"L1": .5}, 24)["shots"][0]
        self.assertGreater(s["titles"][0]["at"] - .7, s["talk"][0]["at"] + .5 + .5)

    def test_a_sound_is_heard_when_its_shot_begins(self):
        b = shots()
        b["shots"] = [{**b["shots"][0], "lines": ["L1"]}, {**b["shots"][1], "lines": ["L2"], "sounds": ["clang"], "effects": ["sparks"]}]
        t = times.make(b, self.lines, {"L1": .5, "L2": .5}, 24)
        self.assertEqual((t["shots"][1]["sounds"], t["shots"][1]["effects"]), (["clang"], ["sparks"]))
        n = int(t["seconds"] * sound.SR)
        x, at = np.abs(sound.effects(t["shots"], n)).max(1), int(t["shots"][1]["start"] * sound.SR)
        self.assertLess(x[:at - 100].max(), 1e-6)
        self.assertGreater(x[at:at + sound.SR // 4].max(), .1)
