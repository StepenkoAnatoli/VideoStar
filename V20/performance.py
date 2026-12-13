"""Measure the animated bones in the reopened scene, independently of the pose function."""
import bpy,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene
d=Path(bpy.data.filepath).parent
tracks={}
for k in ['Pip','Moss']:
    a=s.objects[k];rig=a.pose.bones
    tracks[k]=[]
    for i in range(360):
        s.frame_set(i+1)
        def xy(bone):
            p=world_to_camera_view(s,s.camera,a.matrix_world@rig[bone].head)
            return [round(float(p.x),5),round(float(p.y),5)]
        tracks[k].append(dict(jaw=round(rig['Bill'].rotation_euler.x,5),yaw=round(rig['Head'].rotation_euler.z,5),blink=round(rig['Eye1'].scale.z,4),mouth=xy('Bill'),eye=xy('Eye1')))
(d/'performance.json').write_text(json.dumps(tracks))
