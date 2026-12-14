import bpy as b,time,json
from pathlib import Path
s=b.context.scene;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.42
s.cycles.samples=4;s.cycles.max_bounces=4
s.render.resolution_percentage=100
out=Path(b.data.filepath).parent
a=[]
for i,d in [(196,False),(196,True),(138,True),(260,True)]:
    s.frame_set(i);s.cycles.use_denoising=d
    s.render.filepath=str(out/f'test{i}-{d}.png')
    t=time.perf_counter()
    try:b.ops.render.render(write_still=True)
    except RuntimeError as e:
        a.append([i,d,str(e)]);continue
    a.append([i,d,time.perf_counter()-t])
    (out/'bench.json').write_text(json.dumps(a))
(out/'bench.json').write_text(json.dumps(a))
