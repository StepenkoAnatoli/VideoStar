"""Native Cycles coda from the animated winner."""
import bpy
from pathlib import Path
s=bpy.context.scene
s.frame_start=337;s.frame_end=360
s.cycles.samples=2;s.cycles.max_bounces=2
s.render.use_persistent_data=True
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.17
if hasattr(s.render,'motion_blur_position'):s.render.motion_blur_position='START'
elif hasattr(s.cycles,'motion_blur_position'):s.cycles.motion_blur_position='START'
s.camera.data.dof.aperture_fstop=12
s.world.color=(.042,.104,.207)
s.render.filepath=str(Path(bpy.data.filepath).parent/'light')
bpy.ops.render.render(animation=True)
