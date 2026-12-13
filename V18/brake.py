"""Separate path-traced mechanical insert. The red stop paddle swivels face on."""
import bpy as b,sys
from pathlib import Path
root=Path(__file__).resolve().parent
src=(root/'stage.py').read_text().split('heights,hits=')[0]
sys.argv[-1]='Signal'
exec(src)
s.frame_end=24;s.cycles.samples=2;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.render.use_persistent_data=True;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.22
s.world.color=(.29,.46,.65)
cam.data.dof.aperture_fstop=8.6
box((0,5,2),(32,.1,30),'sky')
for j in [-1,1]:
    egg((j*2.4,2.44,2.61+j*.8),(1.53,.73,.62),'cloud')
    cyl((j*1.43,.24,2),.089,6,'gold')
    cyl((j*1.43,.24,1.53),.139,.36,'copper')
box((0,0,.35),(4,1.84,.53),'oak',.116)
for r,z,h,k in [(.58,.7,.21,'gold'),(.426,.922,.28,'ink'),(.157,1.213,.56,'gold')]:
    cyl((0,0,z),r,h,k)
p=pivot((0,0,2.27),'Brake indicator')
for r,y,h,k in [(1.16,0,.26,'copper'),(1.109,-.085,.211,'gold'),(.976,-.19,.123,'red')]:
    attach(p,cyl((0,y,2.27),r,h,k,turn,n=96))
for j in range(12):
    a=j*pi/6
    attach(p,egg((1.041*sin(a),-.201,2.27+1.041*cos(a)),(.036,.038,.036),'black'))
attach(p,box((0,-.284,2.27),(1.49,.116,.303),'ivory',.052))
for i in range(24):
    s.frame_set(i+1)
    u=i/23
    p.rotation_euler.z=-1.42*(1-ease(u/.71))+.077*sin(18*u)*exp(-7*max(0,u-.66))*ease(u/.55)
    p.keyframe_insert('rotation_euler')
    camera((0,0,2.182),.26-.29*ease(u),.039,9.61-.86*ease(u),62)
    cam.keyframe_insert('location');cam.keyframe_insert('rotation_euler')
    cam.data.dof.keyframe_insert('focus_distance')
s.frame_set(1)
s.render.filepath=str(out/'frame')
b.ops.wm.save_as_mainfile(filepath=str(out/'Signal.blend'),compress=True)
b.ops.render.render(animation=True)
