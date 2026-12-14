"""Exercise both source-specific checks with real takes and perturbed controls."""

import argparse, json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "V38"))
from videostar.shorts.__main__ import rank, write


def run(sources, work):
    result = {}
    for name, filter_, fault in [
        ("FetchProof", "tpad=stop_mode=clone:stop_duration=5", "freeze"),
        ("Holdshort", "hue=s=0", "signal_timing"),
    ]:
        folder = work / name
        meta = json.loads((folder / "review.json").read_text())
        plan = json.loads((folder / "plan.json").read_text())
        original = sources / meta["selected"]
        edit = folder / meta["finished"]["file"]
        with tempfile.TemporaryDirectory() as td:
            control = Path(td) / "control.mp4"
            args = ["ffmpeg", "-v", "error", "-i", str(original)]
            if fault == "freeze":
                filter_ = "trim=end=2," + filter_
            subprocess.run(
                args
                + [
                    "-vf",
                    filter_,
                    "-t",
                    "5",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-threads",
                    "4",
                    "-c:a",
                    "copy",
                    str(control),
                ],
                check=True,
            )
            ranked = rank([original, control, edit], plan)
            table = {path.name: report for path, report in ranked}
            raw = table[original.name]
            assert raw["sha256"] == meta["candidates"][0]["sha256"]
            assert [p for p, _ in ranked] == [edit, original, control]
            assert fault in [issue["code"] for issue in table[control.name]["issues"]]
            if name == "FetchProof":
                intervals = next(
                    x["intervals"] for x in raw["issues"] if x["code"] == "extra_prop"
                )
                assert len(intervals) == 1 and 3.35 <= intervals[0][0] <= 3.65
            else:
                assert 2.2 < raw["metrics"]["signal_intervals"][0][0] < 2.7
            result[name] = table
    write(work / "benchmark.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sources", type=Path)
    p.add_argument("work", type=Path)
    a = p.parse_args()
    run(a.sources, a.work)
