"""Pair identical time ranges. Audio follows the right-hand cut."""

from pathlib import Path
import os, subprocess as sp

font = (
    Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/artifacts"))
    / "inter/Inter_700Bold.ttf"
)
films = [
    ("../V34/RoomService-V34", "Midnight-V35", "V34  /  ROOM SERVICE", 0),
    ("../V34/Monster-V34", "Outbound-V35", "V34  /  MONSTER", 4),
    ("../V34/Shortcut-V34", "OneCent-V35", "V34  /  SHORTCUT", 4),
    ("Midnight-V35", "Receipts-V35", "V35  /  FIRST CUT", 0),
]


def compare():
    args = ["ffmpeg", "-v", "error", "-y", "-filter_complex_threads", "3"]
    filters = []
    for i, (left, right, name, t) in enumerate(films):
        for k, path in enumerate([left, right]):
            args += [
                "-ss",
                str(t),
                "-t",
                "14" if i == 3 else "8",
                "-threads",
                "2",
                "-i",
                path + ".mp4",
            ]
            filters.append(
                f"[{2 * i + k}:v]setpts=PTS-STARTPTS,scale=540:960,setsar=1[x{i}{k}]"
            )

        def title(x, label, col):
            return f"drawtext=fontfile={font}:text='{label}':fontsize=31:fontcolor={col}:x={x}+(540-text_w)/2:y=39"

        header = (
            title(0, name, "white")
            + ","
            + title(
                540,
                [
                    "V35  /  MIDNIGHT",
                    "V35  /  OUTBOUND",
                    "V35  /  ONE CENT",
                    "V35  /  RECEIPTS",
                ][i],
                "0xffbb67",
            )
        )
        end = 13.78 if i == 3 else 7.78
        filters.append(
            f"[x{i}0][x{i}1]hstack,pad=1080:1080:0:120:0x111419,{header}[v{i}]"
        )
        filters.append(
            f"[{2 * i + 1}:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={end}:d=0.2[a{i}]"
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
            "Compare-V35.mp4",
        ],
        check=True,
    )


if __name__ == "__main__":
    compare()
