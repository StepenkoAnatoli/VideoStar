import bpy as b,json,time
from pathlib import Path
s=b.context.scene
s.cycles.samples=4;s.cycles.use_denoising=False
s.render.resolution_percentage=100
s.render.motion_blur_shutter=.42
out=Path(b.data.filepath).parent
stats=[]
for i,blur in [(137,False),(137,True),(201,True)]:
    s.frame_set(i);s.render.use_motion_blur=blur
    s.render.filepath=str(out/f'motion{i}-{blur}.png')
    start=time.perf_counter()
    b.ops.render.render(write_still=True)
    stats.append([i,blur,time.perf_counter()-start])
    (out/'motion.json').write_text(json.dumps(stats))
