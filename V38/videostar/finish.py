"""Finishing: conform to delivery size/fps, grade, mux sound, normalize loudness."""
from __future__ import annotations
import subprocess


def conform_filter(width: int, height: int, fps: int, grade: str = "", grain: int = 0) -> str:
    """Scale-to-cover then center-crop, so a 1920x1088 render becomes exact 1920x1080."""
    vf = [f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos",
          f"crop={width}:{height}", f"fps={fps}"]
    if grade:
        vf.append(grade)
    if grain:
        vf.append(f"noise=alls={grain}:allf=t")
    vf.append("format=yuv420p")
    return ",".join(vf)


def finish_cmd(video: str, audio: str | None, out: str, width: int, height: int, fps: int,
               duration: float, grade: str = "", grain: int = 0, lufs: float = -16.0) -> list[str]:
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", video]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-t", f"{duration}", "-map", "0:v:0"]
    if audio:
        cmd += ["-map", "1:a:0", "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "256k"]
    cmd += ["-vf", conform_filter(width, height, fps, grade, grain), "-c:v", "libx264", "-preset", "slow", "-crf", "16",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", out]
    return cmd


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def side_by_side_cmd(inputs: list[str], labels: list[str], out: str, cell_w: int = 960, cell_h: int = 540,
                     cols: int = 2, fps: int = 24, duration: float = 8.0) -> list[str]:
    """Grid of synchronized takes, each letterboxed into a cell with a small label."""
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in inputs:
        cmd += ["-i", p]
    parts = []
    for i, lab in enumerate(labels):
        safe = lab.replace(":", "\\:").replace("'", "")
        parts.append(f"[{i}:v]fps={fps},scale={cell_w}:{cell_h}:force_original_aspect_ratio=decrease,"
                     f"pad={cell_w}:{cell_h}:(ow-iw)/2:(oh-ih)/2:color=black,trim=duration={duration},setpts=PTS-STARTPTS,"
                     f"drawtext=text='{safe}':x=14:y=12:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8[v{i}]")
    rows = (len(inputs) + cols - 1) // cols
    layout = "|".join(f"{(i % cols) * cell_w}_{(i // cols) * cell_h}" for i in range(len(inputs)))
    parts.append("".join(f"[v{i}]" for i in range(len(inputs))) + f"xstack=inputs={len(inputs)}:layout={layout}:fill=black[out]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[out]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out]
    return cmd
