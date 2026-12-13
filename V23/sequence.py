"""Continuous path-traced lighting pass. One exact input per output frame."""
import bpy,sys
from pathlib import Path
d=Path(bpy.data.filepath).parent
sys.path.insert(0,str(d.parent.parent))
from timeline import cuts
s=bpy.context.scene
s.render.resolution_x=360;s.render.resolution_y=640
s.render.use_persistent_data=True
s.cycles.samples=1;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=False
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.2
if hasattr(s.render,'motion_blur_position'):s.render.motion_blur_position='START'
else:s.cycles.motion_blur_position='START'
# Stops the shutter from looking across the next edit.
boundaries=set(cuts(d.name)[1:])
for action in bpy.data.actions:
    for fc in action.fcurves:
        for k in fc.keyframe_points:
            if round(k.co[0]) in boundaries:k.interpolation='CONSTANT'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=12
s.render.filepath=str(d/'rays'/'light')
if "--line" in sys.argv:s.frame_start=277;s.frame_end=313
bpy.ops.render.render(animation=True)
