"""Test the complete take, including the moving contact interval."""

import numpy as np
from anatomy import A, B, W, S, Q, bones
from motion import acting, perch, tip
from stage import butterfly_pos, rest
import unittest


class Performance(unittest.TestCase):
    def test_weights(self):
        np.testing.assert_allclose(W.sum(1), 1)
        np.testing.assert_allclose(S.sum(1), 1)
        self.assertEqual(len(bones), 163)
        self.assertIn(1924, tip)

    def test_animation(self):
        edge = np.unique(
            np.sort(
                np.stack((Q, np.roll(Q, -1, axis=1)), axis=2).reshape(-1, 2), axis=1
            ),
            axis=0,
        )
        a, b = edge[
            (abs(rest[edge, 1].mean(1) + 1.19) < 0.27)
            & (abs(rest[edge, 0].mean(1)) < 0.54)
            & (rest[edge, 2].mean(1) < 0.02)
        ].T
        length = np.linalg.norm(rest[a] - rest[b], axis=1)
        positions = []
        ratios = []
        for frame in range(240):
            t = frame / 30
            p, tr, blink, smile = acting(t)
            self.assertTrue(np.isfinite(p).all())

            def map_point(k, v):
                U, d = tr[k]
                return U @ v + d

            for child in [
                "neck01",
                "neck02",
                "neck03",
                "head",
                "upperarm01.R",
                "lowerarm01.R",
                "wrist.R",
                "finger2-2.R",
                "finger2-3.R",
            ]:
                parent = bones[child]["parent"]
                np.testing.assert_allclose(
                    map_point(parent, A[child]), map_point(child, A[child]), atol=1e-8
                )
                np.testing.assert_allclose(A[child], B[parent], atol=1e-7)
            roll = tr["wrist.R"][0] @ tr["lowerarm02.R"][0].T
            self.assertLess(
                np.arccos(np.clip((np.trace(roll) - 1) / 2, -1, 1)), np.deg2rad(55)
            )
            positions.append(
                [perch(p), butterfly_pos(t, p), map_point("head", np.zeros(3))]
            )
            if 3.75 <= t <= 6.77:
                np.testing.assert_allclose(perch(p), butterfly_pos(t, p), atol=1e-8)
            ratios.append(np.linalg.norm(p[a] - p[b], axis=1) / length)
        step = np.linalg.norm(np.diff(positions, axis=0), axis=2).max(axis=0)
        print("Peak per-frame travel, fingertip / butterfly / face", step)
        print("Neck-region edge ratio range", np.min(ratios), np.max(ratios))
        self.assertLess(step[0], 0.19)
        self.assertLess(step[1], 0.27)
        self.assertLess(step[2], 0.09)
        self.assertGreater(np.min(ratios), 0.25)
        self.assertLess(np.max(ratios), 2)
