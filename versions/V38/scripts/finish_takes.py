
import os
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from videostar import audio, finish, qc
from videostar.styles import get_style
M = os.environ.get("VIDEOSTAR_MEDIA", "/workspace/videostar-v38-media")
prod = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "productions", "first-light.json")))
takes = [
 ("grok-benchmark-raw", "00-grok-imagine-benchmark-text2video", "photoreal", 6.0),
 ("t1-photoreal-v1", "01-treatment-photoreal-v1", "photoreal", 6.5),
 ("t2-stylized3d-v1", "02-treatment-stylized3d-v1", "stylized3d", 6.0),
 ("t3-anime-v1", "03-treatment-anime-v1", "anime", 6.3),
 ("t1-photoreal-v2", "04-iter2-photoreal-contact", "photoreal", 6.5),
 ("t1-photoreal-v3-keyframed", "05-iter3a-photoreal-keyframed-720p-upscaled", "photoreal", 6.5),
 ("t1-photoreal-v3-push", "06-iter3b-photoreal-camera-push", "photoreal", 6.6),
 ("t1-photoreal-v4a", "07-iter4a-photoreal-identity-lock", "photoreal", 6.2),
 ("t1-photoreal-v4b", "08-iter4b-photoreal-identity-lock-alt", "photoreal", 6.3),
 ("t1-photoreal-v5", "09-FINAL-photoreal-v5", "photoreal", 6.3),
]
os.makedirs(M + "/takes", exist_ok=True)
for src, name, style, tko in takes:
    cues = [{"t": 2.0, "type": "breath", "pan": -0.25, "gain": 0.7}, {"t": tko, "type": "wing_flutter", "pan": 0.0, "pan_to": 0.85, "gain": 0.8}]
    music = dict(prod["music"]); music["motif"] = {"t": tko + 0.05, "notes": music["motif"]["notes"]}
    wav = f"{M}/audio/{name}.wav"
    audio.write_wav(wav, audio.design(cues, 8.0, "garden", music))
    out = f"{M}/takes/{name}.mp4"
    finish.run(finish.finish_cmd(f"{M}/raw/{src}.mp4", wav, out, 1920, 1080, 24, 8.0, get_style(style)["grade"], 3 if style == "photoreal" else 0))
    r = qc.check(out, duration=8.0)
    print(name, r["info"]["width"], r["info"]["height"], r["info"]["fps"], round(r["info"]["duration"], 3), "fails:", r["fails"], "cuts:", r["cuts"], "motion:", r["motion"])
