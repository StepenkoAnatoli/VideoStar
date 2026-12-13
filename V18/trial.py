import bpy as b,time,json,sys
from pathlib import Path
out=Path('work/probe');out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
engine=sys.argv[-1];s.render.engine=engine
s.cycles.samples=2;s.cycles.use_denoising=False
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.24
s.render.resolution_percentage=100
s.eevee.taa_render_samples=4
d=b.context.preferences.addons['cycles'].preferences
d.refresh_devices()
data=dict(devices=[[x.name,x.type] for x in d.devices],times=[])
for frame in ([199,200,201,202,203] if engine=='CYCLES' else [201]):
    s.frame_set(frame);s.render.filepath=str((out/f'{engine}{frame}.png').resolve())
    t=time.perf_counter();b.ops.render.render(write_still=True)
    data['times'].append(time.perf_counter()-t)
    (out/(engine+'.json')).write_text(json.dumps(data))
