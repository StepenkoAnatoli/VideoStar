import json, unittest
from pathlib import Path
import numpy as np
from plan import compile_plan
from sets import pulse, subject
from assembly import movement, build, imported
from shot import camera
from geometry import bake
from studio import fingerprint

base = json.loads(Path("briefs.json").read_text())
rev = json.loads(Path("FirstLight.json").read_text())
bottle = json.loads(Path("Bottle.json").read_text())


class TestStudio(unittest.TestCase):
    def test_brief(self):
        a = compile_plan(dict(rev, brief="Reverse a jade clock with 36 marks"))
        self.assertEqual(
            (a["kind"], a["n"], a["paint"], a["reverse"]), ("gauge", 36, "166059", True)
        )

    def test_refuse(self):
        for brief in ["a lemon", "a lamp and a tide clock", "12 ball cradle"]:
            with self.assertRaises(ValueError):
                compile_plan(dict(rev, brief=brief))

    def test_bad_shots(self):
        with self.assertRaises(ValueError):
            compile_plan(dict(rev, shots=rev["shots"][:4]))

    def test_camera(self):
        p = compile_plan(rev)
        for t in (16, 20):
            np.testing.assert_allclose(
                camera(p, t)[0], camera(p, t - 1e-6)[0], atol=1e-5
            )

    def test_contact(self):
        for i in range(22):
            for side in (-1, 1):
                self.assertAlmostEqual(pulse(0.68 + 1.08 * i, side), 0)
        self.assertLess(pulse(0.14, -1), 0)
        self.assertGreater(pulse(1.22, 1), 0)

    def test_light(self):
        def intensity(p):
            return subject(compile_plan(p))[2](6)

        self.assertGreater(intensity(rev), intensity(base["Dawn"]))

    def test_track(self):
        keys = [[2, [0, 0, 0]], [4, [0, 2, 0]]]
        self.assertEqual([movement(keys, t)[1] for t in [0, 3, 8]], [0, 1, 2])

    def test_hierarchy(self):
        parts, _, _ = build(
            dict(
                bottle,
                objects=[
                    {"id": "a", "shape": "group", "position": [[0, [1, 2, 3]]]},
                    dict(bottle["objects"][0], parent="a"),
                ],
            )
        )
        np.testing.assert_allclose(parts[0][1](0)[:3, 3], [1, 2.08, 3])

    @unittest.skipUnless(Path("assets/bottle.glb").exists(), "fetch assets")
    def test_asset(self):
        m = build(bottle)[0][2][0]
        v, i = bake(m)
        self.assertEqual(v.shape[1], 12)
        self.assertTrue(np.isfinite(v).all() and i.max() < len(v))
        self.assertNotEqual(
            fingerprint(bottle), fingerprint(dict(bottle, brand="Shift"))
        )

    def test_filename(self):
        with self.assertRaises(ValueError):
            imported("../outside.glb")
