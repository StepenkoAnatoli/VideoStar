import json, unittest, tempfile, os
from pathlib import Path
from example import eclipse
from studio import validate, brief
from copyplan import write


class Tests(unittest.TestCase):
    def test_current(self):
        for n in ["field", "cost", "paper"]:
            plan = json.loads(Path(n + ".json").read_text())
            self.assertEqual(len(validate(plan)["lines"]), 6)

    def test_custom(self):
        p = eclipse()
        self.assertEqual(validate(p)["titles"][2], "A sliver of gold.")
        p["objects"][-1]["motion"]["rotate"][2][0] = 6
        with self.assertRaises(ValueError):
            validate(p)

    def test_hierarchy(self):
        p = eclipse()
        p["objects"][0]["parent"] = "missing"
        with self.assertRaises(ValueError):
            validate(p)

    def test_prompt(self):
        p = brief("Show an invoice for $7,096 with a macro opening")
        self.assertEqual(p["amount"], 7096)
        self.assertIn("$7,096", write(p)["lines"][0][1])
        self.assertGreater(p["shots"][0][4], 49)

    def test_math(self):
        p = brief("Budget edit 3 check 4 limit 5")
        self.assertEqual(write(p)["titles"][3], "$7 total.")
        with self.assertRaises(ValueError):
            brief("budget edit 3 check 1 limit 6")

    def test_ambiguous(self):
        for s in ("new lens commercial", "invoice and trail"):
            with self.assertRaises(ValueError):
                brief(s)

    def test_flow_endpoints(self):
        import cv2, numpy as np
        from edit import frames

        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "clean").mkdir()
            for k, v in enumerate([30, 120, 220, 244]):
                cv2.imwrite(
                    str(p / "clean" / f"{k:04d}.png"),
                    np.full((128, 128, 3), v, np.uint8),
                )
            out = list(frames(p, 1, 2, 8))
            self.assertEqual([int(x.mean()) for x in (out[0], out[-1])], [220, 244])

    def test_direct_render(self):
        import cv2, numpy as np
        from edit import frames

        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "clean").mkdir()
            for k in range(3):
                cv2.imwrite(
                    str(p / "clean" / f"{k:04d}.png"), np.full((16, 16, 3), k, np.uint8)
                )
            self.assertEqual([int(x.mean()) for x in frames(p, 0, 3, 3)], [0, 1, 2])


class InsertTests(unittest.TestCase):
    def test_contact_replaces_only_selected_frame(self):
        import cv2, numpy as np
        from edit import frames

        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "clean").mkdir()
            for k in range(2):
                cv2.imwrite(
                    str(p / "clean" / f"{k:04d}.png"),
                    np.full((96, 96, 3), 40, np.uint8),
                )
            cv2.imwrite(str(p / "0000.png"), np.full((96, 96, 3), 200, np.uint8))
            result = [round(frame.mean()) for frame in frames(p, 0, 2, 5, native=p)]
            self.assertEqual(result, [200, 40, 40, 40, 40])

    def test_glb(self):
        p = eclipse()
        p["objects"].append(dict(id="imported", kind="glb", asset="part.glb"))
        validate(p)
        p["objects"][-1]["asset"] = "../part.glb"
        with self.assertRaises(ValueError):
            validate(p)

    def test_revision(self):
        p = json.loads(Path("revision.json").read_text())
        data = validate(p)
        self.assertEqual(data["lines"][3][0], 12.97)
        self.assertEqual(p["inserts"], [[3, 0, 95]])
