"""Example agent response to 'Show a brass eclipse pendant waking up at dawn.'"""

import json
from pathlib import Path


def eclipse():
    plan = dict(
        set="assembly",
        seed=66,
        samples=16,
        brief="A brass eclipse pendant wakes at dawn. Aim at design collectors.",
        voice="af_heart",
        music="field",
        color="#eca951",
        materials={
            "brass": {
                "color": "df9339",
                "wear": True,
                "rough": 0.22,
                "metal": 0.88,
                "bump": 0.12,
            },
            "stone": {"color": "152e39", "rough": 0.27, "coat": 0.52},
            "core": {"color": "ff9c42", "lit": 3.6},
        },
        objects=[
            dict(
                id="stage",
                kind="box",
                at=[0, 0, -0.14],
                size=[14, 14, 0.14],
                material="stone",
            ),
            dict(
                id="pendant",
                kind="joint",
                at=[0, 0, 1.58],
                motion={
                    "rotate": [
                        [0, [0, 20, -50]],
                        [8, [0, -9, 15]],
                        [16, [0, 0, -8]],
                        [24, [0, 0, 0]],
                    ]
                },
            ),
            dict(
                id="sun",
                parent="pendant",
                kind="sphere",
                material="core",
                size=[0.57, 0.17, 0.57],
            ),
            dict(
                id="moon",
                parent="pendant",
                kind="sphere",
                material="stone",
                at=[0, -0.27, 0],
                size=[0.55, 0.12, 0.55],
                motion={
                    "at": [
                        [5, [0, -0.27, 0]],
                        [12, [0.45, -0.27, 0.31]],
                        [22, [0, -0.27, 0]],
                    ]
                },
            ),
            dict(
                id="key",
                kind="light",
                at=[-3, -2, 4],
                color="ffdf99",
                energy=620,
                size=3,
                aim=[0, 0, 1],
            ),
            dict(
                id="rim",
                kind="light",
                at=[2, 2, 3],
                color="76ceff",
                energy=890,
                size=2,
                aim=[0, 0, 1],
            ),
        ],
        shots=[],
        script={},
        kickers=["ECLIPSE   /   CONCEPT"] * 6,
    )
    for k in range(4):
        plan["objects"].append(
            dict(
                id=f"band{k}",
                parent="pendant",
                kind="ring",
                material="brass",
                size=[0.73 + 0.152 * k, 0.042],
                motion={
                    "rotate": [
                        [0, [90, 0, 0]],
                        [9, [90, 55 * k, 42 * k]],
                        [19, [90, 90 * k, 180 * k]],
                        [24, [90, 180 * k, 180 * k]],
                    ]
                },
            )
        )
    for k, (words, title) in enumerate(
        [
            ("What if a pendant could hold an eclipse?", "An eclipse."),
            ("The rim catches the first light.", "First light."),
            ("One dark stone drifts aside.", "A sliver of gold."),
            ("Four brass rings turn around the sun.", "Four orbits."),
            ("For a moment, they line up.", "In alignment."),
            ("Eclipse. Would you wear one?", "Eclipse"),
        ]
    ):
        plan["script"][str(k)] = [words, title]
        a = [-2, 1.5, -0.5, 2, -1, 1][k]
        plan["shots"].append(
            [
                [a, -5.8, 2.5],
                [-a / 2, -7, 1.8],
                [0, 0, 1.58],
                [0, 0, 1.58],
                43 if k != 1 else 67,
            ]
        )
    return plan


if __name__ == "__main__":
    Path("eclipse.json").write_text(json.dumps(eclipse(), indent=2))
