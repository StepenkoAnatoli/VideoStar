"""Add selectable English captions without re-encoding picture or sound."""

from pathlib import Path
import subprocess, sys


def embed(name):
    dest = Path(name + "-V36.mp4")
    tmp = dest.with_suffix(".sub.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(dest),
            "-i",
            str(dest.with_suffix(".srt")),
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-map",
            "1:s",
            "-c",
            "copy",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=eng",
            "-disposition:s:0",
            "0",
            "-movflags",
            "+faststart",
            str(tmp),
        ],
        check=True,
    )
    tmp.replace(dest)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        embed(name)
