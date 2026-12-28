"""Shots to files, files to a film, and what can be measured on the finished film."""
from __future__ import annotations
import os
import subprocess
import cv2
import numpy as np
from director import checks
from studio.cut import loudness
from . import sound

BT709 = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
QUALITY = ["-crf", "20", "-maxrate", "6M", "-bufsize", "9M"]
MB_A_MINUTE = 50                                    # above this a phone or a chat refuses the file
STILL, STILL_S = .45, 2.6                           # frame change (of 255) under which a picture looks frozen, and for how long it may


def encode(frames, size: tuple[int, int], fps: int, out: str) -> int:
    """Frames (BGR) to one H.264 file. It gets its name only when it is whole."""
    tmp, n = out[:-4] + ".tmp.mp4", 0
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                          "-c:v", "libx264", "-preset", "veryfast", *QUALITY, "-pix_fmt", "yuv420p", "-profile:v", "high", "-g", str(fps), *BT709, tmp], stdin=subprocess.PIPE)
    try:
        for f in frames:
            p.stdin.write(f.tobytes())
            n += 1
        p.stdin.close()
    except BrokenPipeError:
        pass
    if p.wait():
        raise RuntimeError("the encoder stopped")
    os.replace(tmp, out)
    return n


def join(shots: list[str], master: str, out: str) -> None:
    lst, tmp = out + ".txt", out[:-4] + ".tmp.mp4"
    with open(lst, "w", encoding="utf-8") as f:
        f.writelines("file '" + os.path.abspath(s).replace("'", "'\\''") + "'\n" for s in shots)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", master, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.unlink(lst)
    os.replace(tmp, out)


def small(path: str) -> list[np.ndarray]:
    cap, out = cv2.VideoCapture(path), []
    while True:
        ok, img = cap.read()
        if not ok:
            cap.release()
            return out
        out.append(cv2.cvtColor(cv2.resize(img, (90, 160), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32))


def measure(path: str, times: dict, lost: list[str]) -> dict:
    """faults stop the film. notes are for whoever looks at it."""
    fps, faults, notes = times["fps"], [], []
    grey = small(path)
    if abs(len(grey) - times["frames"]) > 1:
        faults.append(f"the film has {len(grey)} frames and should have {times['frames']}")
    for f in checks.flashes(checks.small(path), fps):
        faults.append(f"the light flashes too fast at {f['t']:.1f} s: that can hurt people")
    loud = loudness(path)
    if loud["integrated_lufs"] is None or abs(loud["integrated_lufs"] - sound.LUFS) > 1.5:
        faults.append(f"the sound is at {loud['integrated_lufs']} LUFS and should be at {sound.LUFS:g}")
    if loud["true_peak_dbtp"] is not None and loud["true_peak_dbtp"] > -.5:
        faults.append(f"the sound peaks at {loud['true_peak_dbtp']} dBTP and will crackle")
    faults += lost
    size = os.path.getsize(path) / 1e6
    if size > MB_A_MINUTE * max(times["seconds"], 6) / 60:
        faults.append(f"the file is {size:.0f} MB: too big for its length")
    for s in times["shots"]:
        part = grey[s["frame"]:s["frame"] + s["frames"]]
        if part and max(float(p.mean()) for p in part) < 12 and max(float(np.percentile(p, 99.5)) for p in part) < 70:       # small lights in the dark are a picture
            faults.append(f"shot {s['id']} is black")
    move = [float(np.abs(b - a).mean()) for a, b in zip(grey, grey[1:])]
    k, still = max(1, fps // 4), []
    for i in range(0, len(move) - k, k):
        if np.mean(move[i:i + k]) < STILL:
            still.append(i)
        elif still:
            if (len(still) * k) / fps > STILL_S:
                notes.append(f"almost nothing moves from {still[0] / fps:.1f} to {i / fps:.1f} s")
            still = []
    return {"seconds": round(len(grey) / fps, 2), "megabytes": round(size, 1), "loudness": loud, "movement": round(float(np.mean(move)), 2) if move else 0, "faults": faults, "notes": notes}


def contact(path: str, out: str, every: float = .5, cols: int = 8) -> None:
    """The film as one picture, two frames a second, for whoever looks at it."""
    cap, cells, i = cv2.VideoCapture(path), [], 0
    fps = cap.get(cv2.CAP_PROP_FPS)
    step = max(1, round(every * fps))
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if i % step == step // 2:
            c = cv2.resize(img, (216, 384), interpolation=cv2.INTER_AREA)
            cv2.putText(c, f"{i / fps:.1f}", (6, 378), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 4, cv2.LINE_AA)
            cv2.putText(c, f"{i / fps:.1f}", (6, 378), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA)
            cells.append(c)
        i += 1
    cap.release()
    cells += [np.zeros_like(cells[0])] * (-len(cells) % cols)
    if not cv2.imwrite(out, np.vstack([np.hstack(cells[r:r + cols]) for r in range(0, len(cells), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 85]):
        raise OSError(f"{os.path.basename(out)} could not be written: is the disk full?")
