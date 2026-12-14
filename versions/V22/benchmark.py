"""Measure a real Cycles frame in each set, with indirect paths and motion blur."""
import bpy,time,json,sys
from pathlib import Path
s=bpy.context.scene;d=Path(bpy.data.filepath).parent
s.render.resolution_percentage=50;s.cycles.samples=8
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.21
s.render.filepath=str(d/'reference.png')
s.frame_set(int(sys.argv[-1])+1)
start=time.perf_counter()
bpy.ops.render.render(write_still=True)
Path(d.name+'-benchmark.json').write_text(json.dumps(dict(frame=s.frame_current-1,engine=s.render.engine,samples=s.cycles.samples,width=540,height=960,wall_seconds=round(time.perf_counter()-start,3)),indent=2))
