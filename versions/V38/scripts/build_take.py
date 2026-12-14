"""Finish one take with a licensed field-recording mix: python scripts/build_take.py <raw.mp4> <out-stem> <mixspec.json>
Writes <out-stem>.mp4 (-14 LUFS, social) and <out-stem>-youtube.mp4 (-16 LUFS)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from videostar import mix, audio, finish

raw, stem, specp = sys.argv[1:4]
spec = json.load(open(specp))
reg = json.load(open(os.path.join(HERE, "..", "audio-licenses.json")))
srcdir = os.environ.get("VIDEOSTAR_AUDIO_SOURCES", "/workspace/videostar-v38-media/audio/sources")
for L in spec["layers"]:
    L["file"] = os.path.join(srcdir, reg[L["source"]]["file"])
errs = mix.check_licenses(spec, reg)
if errs:
    sys.exit("licence check failed: " + "; ".join(errs))
pre = stem + "-premix.wav"
audio.write_wav(pre, mix.render(spec), peak_db=-6)
grade = spec.get("grade", "eq=contrast=1.04:saturation=0.97:gamma=0.98,colorbalance=rs=0.02:bs=-0.02:rh=0.01:bh=-0.03")
sharpen = spec.get("sharpen", "cas=strength=0.35")
for lufs, suffix in ((-14.0, ""), (-16.0, "-youtube")):
    wav = f"{stem}{suffix}.wav"
    res = mix.master(pre, wav, lufs, -1.0)
    cmd = finish.finish_cmd(raw, wav, f"{stem}{suffix}.mp4", 1920, 1080, 24, 8.0, grade + "," + sharpen, spec.get("grain", 5), lufs=lufs)
    # mastered already: replace loudnorm with plain copy-through resample
    i = cmd.index("-af"); cmd[i + 1] = "anull"
    subprocess.run(cmd, check=True)
    print(f"{stem}{suffix}.mp4", "integrated", res["input_i"], "LUFS", "true peak", res["input_tp"])
