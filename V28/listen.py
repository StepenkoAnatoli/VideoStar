"""A second model's reading of the final mixes, for manual comparison."""

import subprocess as sp, numpy as np
from faster_whisper import WhisperModel
import sys

model = WhisperModel("models/asr", device="cpu", compute_type="int8", cpu_threads=3)
for name in sys.argv[1:]:
    pcm = sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            name + "-V28.mp4",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    segments, _ = model.transcribe(
        np.frombuffer(pcm, np.float32).copy(),
        language="en",
        beam_size=3,
        condition_on_previous_text=False,
    )
    print(name, " ".join(s.text for s in segments), flush=True)
