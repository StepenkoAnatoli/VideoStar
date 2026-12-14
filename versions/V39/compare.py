"""Ten-second A/B reel, sound follows the right-hand master."""

import json, subprocess, sys
from pathlib import Path


def compare(sources, work):
    args = ["ffmpeg", "-v", "error", "-y", "-filter_complex_threads", "3"]
    filters = []
    for i, name in enumerate(("FetchProof", "Holdshort")):
        folder = work / name
        meta = json.loads((folder / "review.json").read_text())
        for j, path in enumerate(
            [sources / meta["selected"], folder / meta["finished"]["file"]]
        ):
            args += ["-t", "5", "-threads", "2", "-i", str(path)]
            k = i * 2 + j
            filters.append(
                f"[{k}:v]scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,setpts=PTS-STARTPTS[p{k}]"
            )
        filters.append(
            f"[p{k-1}][p{k}]hstack,pad=1080:1080:0:120:0x11131a,drawtext=font=DejaVuSans:fontsize=32:text='GROK   /   ORIGINAL':fontcolor=white:x=270-text_w/2:y=44,drawtext=font=DejaVuSans:fontsize=32:text='V39   /   EDIT':fontcolor=0x78efcd:x=810-text_w/2:y=44[v{i}]"
        )
        filters.append(f"[{k}:a]atrim=duration=5,asetpts=PTS-STARTPTS[a{i}]")
    filters.append("[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    subprocess.run(
        args
        + [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-r",
            "24",
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "5",
            "-crf",
            "16",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(work / "Compare-V39.mp4"),
        ],
        check=True,
    )


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
