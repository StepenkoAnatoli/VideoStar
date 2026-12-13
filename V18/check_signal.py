import bpy as b,json
from pathlib import Path
s=b.context.scene;d=Path(b.data.filepath).parent
assert s.render.engine=='CYCLES' and s.frame_end==24 and s.render.use_motion_blur
angles=[]
for i in range(1,25):
    s.frame_set(i)
    angles.append(s.objects['Brake indicator'].rotation_euler.z)
assert max(angles)-min(angles)>1 and s.camera.data.type=='PERSP'
Path('Signal-scene.json').write_text(json.dumps(dict(engine=s.render.engine,frames=24,rotation_range=max(angles)-min(angles),meshes=sum(o.type=='MESH' for o in s.objects)),indent=2))
