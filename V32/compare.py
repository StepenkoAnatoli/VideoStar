"""Pair identical time ranges. Audio follows the right-hand cut."""

from pathlib import Path
import os, subprocess as sp

font = (
    Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
    / "inter/Inter_700Bold.ttf"
)
films = [
    ("../V31/Goodnight-V31", "Wick-V32", "WALK", 0.0),
    ("../V31/Pollen-V31", "June-V32", "RESPONSE", 3.0),
    ("../V31/Brass-V31", "Hush-V32", "GAZE", 4.0),
    ("Wick-V32", "Together-V32", "LANTERN", 4.0),
]


def compare():
    args = ["ffmpeg", "-v", "error", "-y", "-filter_complex_threads", "3"]
    filters = []
    for i, (left, right, name, t) in enumerate(films):
        for k, path in enumerate([left, right]):
            args += ["-ss", str(t), "-t", "8", "-threads", "2", "-i", path + ".mp4"]
            filters.append(
                f"[{2 * i + k}:v]setpts=PTS-STARTPTS,scale=540:960,setsar=1[x{i}{k}]"
            )

        def title(x, label, col):
            return f"drawtext=fontfile={font}:text='{label}':fontsize=31:fontcolor={col}:x={x}+(540-text_w)/2:y=39"

        header = (
            title(0, "V31   /   " + name if i < 3 else "V32   /   FIRST CUT", "white")
            + ","
            + title(
                540, "V32   /   " + name if i < 3 else "V32   /   REVISION", "0xff9e46"
            )
        )
        filters.append(
            f"[x{i}0][x{i}1]hstack,pad=1080:1080:0:120:0x111419,{header}[v{i}]"
        )
        filters.append(
            f"[{2 * i + 1}:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=7.78:d=0.2[a{i}]"
        )
    filters.append(
        "".join(f"[v{i}][a{i}]" for i in range(4)) + "concat=n=4:v=1:a=1[outv][outa]"
    )
    sp.run(
        args
        + [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[outv]",
            "-map",
            "[outa]",
            "-r",
            "24",
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-threads",
            "4",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "Compare-V32.mp4",
        ],
        check=True,
    )


if __name__ == "__main__":
    compare()
