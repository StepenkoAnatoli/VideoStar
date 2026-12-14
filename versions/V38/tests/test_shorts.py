from pathlib import Path
import json, tempfile, unittest
from unittest.mock import patch
import numpy as np
from videostar.shorts import plan, review, backends
from videostar.shorts.__main__ import rank


class TestShorts(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(
            (Path(__file__).resolve().parents[2] / "V39/treatments.json").read_text()
        )

    def plan(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "README.md"
            p.write_text("# Example\n" + content)
            return plan.plan(p, self.catalog)

    def test_plan_uses_evidence(self):
        for spec in self.catalog:
            p = self.plan(" ".join(spec["terms"]))
            self.assertEqual(p["concept"], spec["concept"])
            self.assertEqual(p["evidence"][0]["line"], 2)
            self.assertEqual(len(set(p["prompts"])), 3)

    def test_no_match(self):
        with self.assertRaises(ValueError):
            self.plan("~~~\n" + " ".join(self.catalog[0]["terms"]) + "\n~~~")

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            self.plan(" ".join(" ".join(s["terms"]) for s in self.catalog))

    def test_shared_prompt(self):
        for provider in ("wan", "ltx", "grok"):
            self.assertEqual(backends.job(provider, "action")["prompt"], "action")

    def test_billing(self):
        with self.assertRaises(PermissionError):
            backends.Generator("grok").render("test", "no-call.mp4")

    def test_occlusion(self):
        self.assertEqual(
            review.merge_aligned([[0, 2, 58, 21], [92, 0, 56, 20]]), [[0, 0, 148, 23]]
        )

    def test_simultaneous_objects(self):
        rule = self.catalog[0]["checks"]["prop"]
        f = np.zeros((654, 360, 3), np.uint8)
        f[205:235, 80:260] = [220, 190, 180]
        f[205:235, 155:183] = 0
        self.assertEqual(len(review.prop_boxes(f, rule)), 1)
        f[490:520, 90:280] = [220, 190, 180]
        self.assertEqual(len(review.prop_boxes(f, rule)), 2)

    def test_multiple_frames_required(self):
        self.assertEqual(review.spans([False, True, False], 24), [])
        self.assertEqual(
            review.spans([True] * 4 + [False] * 2 + [True] * 4, 20),
            [[0, 0.2], [0.3, 0.5]],
        )

    def test_no_false_clearance(self):
        from videostar.shorts.edit import caption_index

        spec = self.catalog[1]
        r = {"metrics": {"signal_intervals": []}}
        self.assertEqual(caption_index(spec, 4, r, True), 1)
        r["metrics"]["signal_intervals"] = [[2.417, 5]]
        self.assertEqual(caption_index(spec, 2.40, r, True), 1)
        self.assertEqual(caption_index(spec, 2.43, r, True), 2)

    def test_signal(self):
        rule = self.catalog[1]["checks"]["signal"]
        img = np.zeros((100, 100, 3), np.uint8)
        img[:10, :, 1] = 255
        self.assertEqual(review.signal(img, rule), 0)
        img[47:50, :, 1] = 255
        self.assertGreater(review.signal(img, rule), rule["min_fraction"])

    def test_gaze_requires_evidence(self):
        self.assertIsNone(review.gaze_error([[[0, 0], [10, 0], [5, 0]]], [30, 0]))
        self.assertLess(review.gaze_error([[[0, 0], [10, 0], [3, 0]]], [30, 0]), 0)

    def test_repair(self):
        self.assertEqual(
            plan.repair(
                "Original.", {"issues": [dict(fix="Hold."), dict(fix="Hold.")]}
            ),
            "Original. Hold.",
        )

    def test_ranking_stable(self):
        with patch(
            "videostar.shorts.__main__.evaluate",
            side_effect=[{"score": 10}, {"score": 92}, {"score": 92}],
        ):
            self.assertEqual(
                [x for x, _ in rank(["a", "b", "c"], {"checks": {}})], ["b", "c", "a"]
            )


class TestBatch(unittest.TestCase):
    def test_retry_only_winning_defective_take(self):
        from videostar.shorts.__main__ import main

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "README.md"
            src.write_text(
                "# Example\nresearch sources builder unknowns preflight claims"
            )
            with patch("videostar.shorts.__main__.Generator") as factory, patch(
                "videostar.shorts.__main__.rank"
            ) as choose, patch("videostar.shorts.__main__.produce") as post:
                factory.return_value.render.side_effect = lambda p, t, i: t
                choose.return_value = [
                    (
                        root / "take-1.mp4",
                        {"issues": [{"code": "extra_prop", "fix": "Single prop."}]},
                    )
                ]
                post.return_value = {
                    "selected": "retry.mp4",
                    "finished": {"file": "test", "issues": []},
                }
                main([str(src), str(root), "--generate", "wan", "--retry"])
                jobs = json.loads((root / "jobs.json").read_text())
                retry = json.loads((root / "retry.json").read_text())
                self.assertEqual(len(jobs), 9)
                self.assertEqual(retry["prompt"], jobs[1]["prompt"] + " Single prop.")
                self.assertEqual(len(post.call_args.args[1]), 4)
