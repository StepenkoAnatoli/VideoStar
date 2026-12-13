"""Decode every delivered frame, check streams and emit a phone-scale review sheet."""

import subprocess as sp, sys, json
import numpy as np
from PIL import Image


def check(name):
    path = name + "-V35.mp4"
    v, a, *additional = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]
    assert len(additional) == 1 and int(additional[0]["nb_frames"]) > 1
    assert all(s["codec_name"] == "mov_text" for s in additional)
    assert (v["width"], v["height"], v["codec_name"], v["avg_frame_rate"]) == (
        1080,
        1920,
        "h264",
        "24/1",
    )
    assert (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2)
    assert max(abs(float(x["duration"]) - 14) for x in [a, v]) < 0.03

    def decode(args):
        return sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-threads",
                "3",
                "-i",
                path,
                *args,
                "-",
            ]
        )

    audio = np.frombuffer(decode(["-f", "f32le"]), np.float32)
    assert 0.12 < abs(audio).max() < 1
    frames = np.frombuffer(
        decode(["-vf", "scale=180:320", "-pix_fmt", "rgb24", "-f", "rawvideo"]),
        np.uint8,
    ).reshape(336, 320, 180, 3)
    contrast = frames.std((1, 2, 3))
    assert contrast.min() > 15
    assert np.all(np.any(frames[1:] != frames[:-1], axis=(1, 2, 3))), "repeated frame"
    sheet = Image.new("RGB", (1080, 640))
    for i, n in enumerate([0, 48, 97, 146, 203, 244, 24, 74, 127, 178, 220, 279]):
        sheet.paste(Image.fromarray(frames[n]), (180 * (i % 6), 320 * (i // 6)))
    sheet.save(name + "-decoded.jpg", quality=94)
    print(
        name,
        "336 frames, minimum contrast %.1f, sample peak %.2f dBFS"
        % (contrast.min(), 20 * np.log10(abs(audio).max())),
        flush=True,
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        check(name)
