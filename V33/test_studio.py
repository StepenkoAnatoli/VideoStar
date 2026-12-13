import unittest
from copy import deepcopy
from plan import *
from motion_check import verify
from film import camera, build, pose, np


class Studio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief = Path("brief.txt").read_text().strip()
        cls.raw = {
            p.stem: json.loads(p.read_text()) for p in Path("plans").glob("*.json")
        }
        cls.items = {k: compile_plan(v, cls.brief) for k, v in cls.raw.items()}

    def test_new_brief(self):
        from tempfile import TemporaryDirectory
        from contextlib import chdir

        with TemporaryDirectory() as tmp, chdir(tmp):
            path, key = commission("Glow", "Find a friend.")
            self.assertEqual(key, digest("Find a friend."))
            self.assertTrue((path / "plans").is_dir())
            with self.assertRaises(FileExistsError):
                commission("Glow", "Overwrite")

    def test_slate(self):
        slate([self.items[n] for n in ["Beacon", "Spare", "Shortcut"]])

    def test_same_cast(self):
        a, b, c = [deepcopy(self.items[n]) for n in ["Beacon", "Spare", "Shortcut"]]
        a["actors"] = b["actors"]
        with self.assertRaises(ValueError):
            slate([a, b, c])

    def test_changed_brief(self):
        with self.assertRaises(ValueError):
            compile_plan(self.raw["Beacon"], "a different story")

    def test_name(self):
        for bad in ["../x", "-v", "x/y", ""]:
            with self.assertRaises(ValueError):
                name_ok(bad)

    def test_missing_subject(self):
        p = deepcopy(self.raw["Spare"])
        p["shots"][0][1] = "ghost"
        with self.assertRaises(ValueError):
            compile_plan(p, self.brief)

    def test_overlapping_edit(self):
        p = deepcopy(self.raw["Beacon"])
        p["shots"][2][0] = p["shots"][1][0] + 0.001
        with self.assertRaises(ValueError):
            compile_plan(p, self.brief)

    def test_motion(self):
        for p in self.items.values():
            self.assertEqual(verify(p), 288)

    def test_socket(self):
        pilot, robot, cell = self.items["Heart"]["actors"][:3]
        for i in range(165, 288):
            t = i / 24
            local = np.linalg.inv(pose(pilot, t)) @ pose(cell, t)
            np.testing.assert_allclose(local[:3, 3], [0, 0.53, 0.51], atol=1e-7)

    def test_arm(self):
        robot = self.items["Heart"]["actors"][1]
        cell = robot["_prop"]
        for t in [4.5, 5.2, 5.95, 6.66]:
            tip = pose(cell, t)[:3, 3] + [0.145, -0.076, 0.058]
            self.assertTrue(
                any(np.linalg.norm(fn(t)[:3, 3] - tip) < 1e-6 for g, fn in build(robot))
            )

    def test_jump(self):
        p = deepcopy(self.items["Heart"])
        p["actors"][2]["attach"][2] = 3
        with self.assertRaisesRegex(ValueError, "jumps"):
            verify(p)

    def test_unknown_track(self):
        with self.assertRaises(ValueError):
            ordered([[0, 1], [1, float("nan")]], 2)

    def test_assembly(self):
        actor = dict(
            shape="assembly",
            path=[[0, 0, 0, 0, 0, 0]],
            components=[dict(type="orb", dimensions=[0.3], color="f1a020")],
        )
        self.assertEqual(len(build(actor)), 1)

    def test_cut(self):
        p = self.items["Beacon"]
        self.assertEqual(camera(p, 2.86)[2], 44)
