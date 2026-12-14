"""Geometry and phone checks complement inspection of decoded images."""

import json, sys, numpy as np
from pathlib import Path
from film import Duet
from acting import speech


def audit(name):
    p = json.loads(Path("scripts.json").read_text())[name]
    cues = json.loads(Path("work", name, "timing.json").read_text())
    group = Duet(p, cues)
    frames = [i / 24 for i in range(288)]
    stats = {
        "phones": 0,
        "speech_frames": [0, 0],
        "planted_pairs": 0,
        "slide": 0.0,
        "knee_length_error": 0.0,
        "min_sole": 1.0,
        "max_lift": 0.0,
    }
    for c in cues:
        phones = c["phones"]
        stats["phones"] += len(phones)
        if not phones or any(
            not c["start"] - 0.00001 <= a < b <= c["end"] + 0.00001
            for a, b, _ in phones
        ):
            raise ValueError("phone boundary")
        if any(a[1] > b[0] for a, b in zip(phones, phones[1:])):
            raise ValueError("overlapping phones")
    for i, rig in enumerate(group.cast):
        prev = {}
        for t in frames:
            d = rig.pose(t)
            opening = speech(cues, i, t)[1]
            if opening > 0.23:
                assert speech(cues, 1 - i, t)[1] < 0.23
                stats["speech_frames"][i] += 1
            for side in ["1", "-1"]:
                a, b, c = [d[k + side][:3, 3] for k in ["leg", "knee", "boot"]]
                err = max(
                    abs(np.linalg.norm(a - b) - 0.211),
                    abs(np.linalg.norm(b - c) - 0.211),
                )
                stats["knee_length_error"] = max(stats["knee_length_error"], float(err))
                h = c[1] - 0.152
                stats["min_sole"] = min(stats["min_sole"], float(h))
                stats["max_lift"] = max(stats["max_lift"], float(h))
                if abs(h) < 1e-8:
                    if side in prev:
                        stats["planted_pairs"] += 1
                        stats["slide"] = max(
                            stats["slide"], float(np.linalg.norm(c - prev[side]))
                        )
                    prev[side] = c
                else:
                    prev.pop(side, None)
    assert stats["slide"] < 1e-5 and stats["min_sole"] > -0.00001
    assert stats["knee_length_error"] < 1e-4 and stats["max_lift"] > 0.08
    assert min(stats["speech_frames"]) > 5
    print(name, json.dumps(stats))
    return stats


if __name__ == "__main__":
    for n in sys.argv[1:]:
        audit(n)
