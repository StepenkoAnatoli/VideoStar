import bpy as b,sys,json
from pathlib import Path
from math import *
from mathutils import Vector,Matrix
import numpy as np
root=Path(__file__).resolve().parent
name=sys.argv[-1]
revised=name=='Final'
style='Pip' if revised else name
out=root/'work'/name
out.mkdir(exist_ok=True,parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=32;s.cycles.max_bounces=4;s.cycles.use_denoising=False
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
s.frame_end=576;s.render.fps=24;s.view_settings.view_transform='AgX'
s.world=b.data.worlds.new('Night');s.world.color=(.14,.18,.25)
C=.05
turn=(pi/2,0,0)
def loc(p):return Vector(p)*C
def ease(q):
    q=max(0,min(q,1));return q*q*(3-2*q)
palette=dict(amber='ffac29',gold='edac55',red='cd2328',orange='f06425',ivory='ffefd5',white='fffefd',black='131423',ink='102030',sea='18768a',teal='129498',walnut='703320',peach='e98a49',copper='b3602e',blue='202b72',lamp='ffdb93',room='103948',oak='89482d')
mats={};moving=[];bones=[]
for k,col in palette.items():
    m=mats[k]=b.data.materials.new(k);m.use_nodes=True
    rgb=tuple((v/255)**2.2 for v in bytes.fromhex(col))
    metal=.84 if k in ['gold','copper'] else .04
    rough=.23 if k in ['gold','black','copper'] else .37
    e=4 if k=='lamp' else 0
    m['data']=[*rgb,metal,rough,e]
    u=m.node_tree.nodes.get('Principled BSDF').inputs
    u['Base Color'].default_value=(*rgb,1);u['Metallic'].default_value=metal;u['Roughness'].default_value=rough
    u['Emission Color'].default_value=(*rgb,1);u['Emission Strength'].default_value=e
def end(k,rot,bevel=0,smooth=False):
    o=b.context.object;o.data.materials.append(mats[k]);o.rotation_euler=rot
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    if bevel:
        a=o.modifiers.new('Rounded','BEVEL');a.width=C*bevel;a.segments=3;a.harden_normals=True
    return o
def box(p,d,k,r=.025,rot=(0,0,0)):
    b.ops.mesh.primitive_cube_add(size=1,location=loc(p))
    b.context.object.data.transform(Matrix.Diagonal((*loc(d),1)))
    return end(k,rot,min(r,min(d)*.42))
def egg(p,d,k,rot=(0,0,0)):
    b.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=1,location=loc(p))
    b.context.object.data.transform(Matrix.Diagonal((*loc(d),1)))
    return end(k,rot,0,True)
def cyl(p,r,h,k,rot=(0,0,0),n=48):
    b.ops.mesh.primitive_cylinder_add(vertices=n,radius=C*r,depth=C*h,location=loc(p))
    return end(k,rot,min(.032,h*.23,r*.2))
def text(t,p,h,k):
    b.ops.object.text_add(location=loc(p))
    f=b.context.object.data;f.size=h*C;f.align_x='CENTER';f.align_y='CENTER';f.body=t
    f.extrude=.012*C;f.bevel_depth=.005*C;f.bevel_resolution=1;f.resolution_u=4
    b.ops.object.convert(target='MESH')
    return end(k,turn)
def pivot(p,k):
    o=b.data.objects.new(k,None);s.collection.objects.link(o);o.location=loc(p);moving.append(o);return o
def attach(p,o):
    o.parent=p;o.location-=p.location
b.ops.object.camera_add()
cam=b.context.object;s.camera=cam
cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=24;cam.data.clip_start=.006;cam.data.clip_end=12
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=7.1
def camera(target,az,el,d,f):
    cam.location=loc(target)+loc((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*d
    cam.rotation_euler=(loc(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f;cam.data.dof.focus_distance=C*d
for p,col,w in [((-5,-6,8),(1,.80,.64),6),((5,-3,6),(.56,.78,1),3),((2,4,8),(1,.61,.29),8)]:
    b.ops.object.light_add(type='AREA',location=loc(p));o=b.context.object;o.data.shape='RECTANGLE';o.data.size=.24;o.data.size_y=.16
    o.data.energy=w;o.data.color=col;o.rotation_euler=(loc((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
for j in range(-12,13):
    box((j*1.14,0,-.12),(1.135,17,.24),'oak' if j%3 else 'walnut')
box((0,6,4),(32,.3,24),'room')
for j in range(-10,11):
    x=j*1.47
    if style=='Pip':
        for h in range(7):
            z=h*1.14+.55
            box((x,5.52,z),(1.41,.52,1.08),'sea' if (h+j)%3 else 'room',.05)
            box((x,5.2,z),(.4,.09,.13),'gold')
    else:box((x,5.6,4),(.107,.26,12),'copper' if j%3==0 else 'ink')
for x in [-6,-3.9,3.9,6]:
    cyl((x,2.6,2.2),.059,4.4,'gold')
    for z,r,h,k in [(4.2,.29,.11,'gold'),(4.51,.213,.52,'lamp'),(4.84,.31,.17,'copper'),(5,.113,.16,'gold')]:cyl((x,2.6,z),r,h,k)
exec((root/(style+'.py')).read_text())
pose=create()
exec((root/'export.py').read_text())
