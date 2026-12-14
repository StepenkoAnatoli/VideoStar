import bpy as b,numpy as np,json
from pathlib import Path
d=Path(b.data.filepath).parent
a=np.load(d/'geo.npz');m=a['m'];s=b.context.scene
objs=[o for o in s.objects if o.type=='MESH']
worst=0
for i in (0,12,89,90,174,223,250,251,279,324,375,386,399,430,490,575):
    s.frame_set(i+1)
    worst=max(worst,float(np.abs(m[i]-np.array([np.asarray(o.matrix_world) for o in objs])).max()),float(np.abs(a['cam'][i,:16]-np.array(s.camera.matrix_world).flatten()).max()))
assert worst<.0002 and s.camera.data.type=='PERSP' and s.camera.data.dof.use_dof
assert all(o.data.materials[0].node_tree.nodes.get('Principled BSDF') for o in objs)
assert not any(i.filepath and not i.packed_file for i in b.data.images if i.source=='FILE')
r=dict(reopen_error=worst,meshes=len(objs),bones=sum(len(o.pose.bones) for o in s.objects if o.type=='ARMATURE'),lights=sum(o.type=='LIGHT' for o in s.objects),materials=len(set(o.data.materials[0].name for o in objs)),thick=sum(min(o.dimensions)>.00001 for o in objs))
(d.parent.parent/(d.name+'-scene.json')).write_text(json.dumps(r,indent=2))
