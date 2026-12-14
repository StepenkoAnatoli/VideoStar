
import os
import sys, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from videostar import finish
M = os.environ.get("VIDEOSTAR_MEDIA", "/workspace/videostar-v38-media")
T = M + "/takes/"
subprocess.run(["cp", M + "/raw/v37-firstlight.mp4", T + "10-V37-baseline-FirstLight.mp4"], check=True)
import os; os.makedirs(M + "/compare", exist_ok=True)
jobs = [
 ([T+"10-V37-baseline-FirstLight.mp4", T+"09-FINAL-photoreal-v5.mp4"], ["V37 custom rasterizer", "V38 final (v5)"], M+"/compare/sbs-V37-vs-V38-final.mp4", 2),
 ([T+"10-V37-baseline-FirstLight.mp4", T+"01-treatment-photoreal-v1.mp4", T+"06-iter3b-photoreal-camera-push.mp4", T+"09-FINAL-photoreal-v5.mp4"], ["V37", "V38 original (v1)", "V38 revised (v3b)", "V38 final (v5)"], M+"/compare/sbs-V37-original-revised-final.mp4", 2),
 ([T+"10-V37-baseline-FirstLight.mp4", T+"00-grok-imagine-benchmark-text2video.mp4", T+"01-treatment-photoreal-v1.mp4", T+"02-treatment-stylized3d-v1.mp4", T+"03-treatment-anime-v1.mp4", T+"09-FINAL-photoreal-v5.mp4"], ["V37", "Grok Imagine text-to-video", "T1 photoreal", "T2 stylized 3D", "T3 anime", "Final"], M+"/compare/grid-all-treatments.mp4", 3),
]
for ins, labs, out, cols in jobs:
    cmd = finish.side_by_side_cmd(ins, labs, out + ".v.mp4", cols=cols)
    subprocess.run(cmd, check=True)
    # final take's sound on every comparison
    subprocess.run(["ffmpeg","-v","error","-y","-i",out+".v.mp4","-i",T+"09-FINAL-photoreal-v5.mp4","-map","0:v","-map","1:a","-c","copy","-shortest",out], check=True)
    os.remove(out + ".v.mp4")
    print(out)
