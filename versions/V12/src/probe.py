"""Cycles material test. Run blender -b --factory-startup -t 4 -P src/probe.py"""
import bpy as b,time,json
from mathutils import Vector
from pathlib import Path
dest=Path(__file__).resolve().parents[1]/'probe'
dest.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=6;s.cycles.use_denoising=False;s.cycles.max_bounces=3
s.render.resolution_x=270;s.render.resolution_y=480;s.render.resolution_percentage=100
s.render.fps=24
def box(x,y,z,w,h,d,c,glow=0):
 b.ops.mesh.primitive_cube_add(location=(x,y,z),scale=(w,h,d))
 o=b.context.object;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new('Edge','BEVEL');mod.width=min(.055,d*.6);mod.segments=4
 m=b.data.materials.new('Enamel');m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF').inputs
 p['Base Color'].default_value=(*c,1);p['Metallic'].default_value=.76;p['Roughness'].default_value=.26
 p['Emission Color'].default_value=(*c,1);p['Emission Strength'].default_value=glow
 o.data.materials.append(m);return o
steel=(.13,.19,.24);gold=(.9,.33,.04)
box(0,0,-.3,6,9,.25,steel)
for j in range(10):
 x,y=((j%3-1)*1.6,3-j//3*1.7) if j<6 else ((j-7.5)*1.2,-.4)
 box(x,y,.15,.57,.77,.2,steel)
 box(x,y,.37,.4,.53,.04,(.02,.75,.9) if j<6 else gold,1.2)
box(0,-1.42,.2,2.7,.15,.22,steel)
for z,d,w,c,e in [(.2,.19,.55,gold,0),(.43,.05,.4,(1,.03,.01),2)]:
 o=box(0,0,z,w,.71 if not e else .48,d,c,e)
 for f,y in [(1,-5),(18,-2.29),(28,-2.85),(72,-2.85)]:
  o.location.y=y;o.keyframe_insert('location',frame=f)
def aim(o):o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
for loc,col in [((-4,3,5),(1,.85,.6)),((4,-2,3),(.4,.7,1))]:
 b.ops.object.light_add(type='AREA',location=loc);o=b.context.object;o.data.energy=720;o.data.color=col;o.data.shape='RECTANGLE';o.data.size=5;o.data.size_y=.65;aim(o)
b.ops.object.camera_add(location=(1,-6,14));s.camera=b.context.object;aim(s.camera)
b.ops.wm.save_as_mainfile(filepath=str(dest/'study.blend'))
log={}
for f in range(1,73):
 s.frame_set(f);s.render.filepath=str(dest/f'{f:03d}.png');start=time.monotonic()
 b.ops.render.render(write_still=True);log[f]=time.monotonic()-start
 (dest/'seconds.json').write_text(json.dumps(log))
