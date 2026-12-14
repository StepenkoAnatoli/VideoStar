import bpy as b,sys,json
from pathlib import Path
from math import *
from mathutils import Vector,Matrix
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from dynamics import release, pendulum,ribbon
name=sys.argv[-1]
revised=name.endswith("Plus")
style=name.removesuffix("Plus")
out=root/'work'/name
out.mkdir(exist_ok=True,parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=32;s.cycles.max_bounces=4;s.cycles.use_denoising=False
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
s.frame_end=360;s.render.fps=24;s.view_settings.view_transform='AgX'
s.world=b.data.worlds.new('Night');s.world.color=(.04,.06,.12)
C=.05
turn=(pi/2,0,0)
def loc(p):return Vector(p)*C
def ease(q):
    q=max(0,min(q,1));return q*q*(3-2*q)
palette=dict(cloud='ffe0c0',moss='409483',slate='243754',brass='ab763a',linen='fbdf9f',wine='812737',sky='88c5d4',mist='4b6886',amber='ffac29',gold='edac55',red='cd2328',orange='f06425',ivory='ffefd5',white='fffefd',black='131423',ink='102030',sea='18768a',teal='129498',walnut='703320',peach='e98a49',copper='b3602e',blue='202b72',lamp='ffdb93',room='103948',oak='89482d')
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
for p,col,w in [((-5,-6,8),(1,.80,.64),4),((5,-3,6),(.56,.78,1),1.4),((2,4,8),(1,.61,.29),8)]:
    b.ops.object.light_add(type='AREA',location=loc(p));o=b.context.object;o.data.shape='RECTANGLE';o.data.size=.24;o.data.size_y=.16
    o.data.energy=w;o.data.color=col;o.rotation_euler=(loc((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
for k in ['oak','walnut','teal','sea','gold','copper']:
    m=mats[k];v=list(m['data']);v[4]=.55 if k in ('oak','walnut') else .71 if k in ('sea','teal') else .26;m['data']=v
    nodes=m.node_tree.nodes;u=nodes.get('Principled BSDF').inputs
    u['Roughness'].default_value=v[4]
    if v[4]>.6:u['Sheen Weight'].default_value=.29
    if v[3]>.5:u['Anisotropic'].default_value=.52
    n=nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=84
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.00022
    m.node_tree.links.new(n.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs[0],u['Normal'])
heights,hits=release(.106 if style=='Islands' else .44)
(out/'contacts.json').write_text(json.dumps(hits))
if style=='Rain':
    s.world.color=(.006,.013,.04)
    for j in range(-9,10):
        box((j*1.18,0,-.113),(1.174,14,.226),'slate',.012)
    mats['slate'].node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.128
if style=='Watch':
    for i in range(-11,12):box((i*.95,0,-.102),(.945,20,.204),'oak' if style=='Watch' else 'ink')
if style!='Islands':box((0,7,4),(42,.4,24),'walnut' if style=='Watch' else 'ink')
for i in (range(-7,8) if style!="Islands" else []):
    box((i*1.65,6.6,4),(.09,.19,19),'gold')
    for z in [1,4.2,7.4]:box((i*1.65,6.4,z),(.29,.1,.83),'lamp')
for i in ([-1,1] if style!="Islands" else []):
    x=i*3.35
    cyl((x,1.8,3),.12,6,'copper')
    for z,r,h,k in [(0.4,.27,.8,'ink'),(4,.39,.25,'gold'),(4.54,.28,.84,'lamp'),(5,.39,.17,'gold')]:cyl((x,1.8,z),r,h,k)
    b.ops.object.light_add(type='POINT',location=loc((x,1.3,4.5)))
    l=b.context.object.data;l.energy=.29;l.color=(1,.46,.16);l.shadow_soft_size=.024
def disc(x,y,z,r,h,k):return cyl((x,y,z),r,h,k,turn,n=64)
def clock(x,y,z,r):
    disc(x,y,z,r,.24,'gold');disc(x,y-.14,z,r*.925,.066,'ink')
    for i in range(60):
        a=i*pi/30;big=i%5==0
        box((x+r*.8*sin(a),y-.19,z+r*.8*cos(a)),(.055 if big else .022,.035,r*(.17 if big else .07)),'lamp' if big else 'gold',.008,(0,a,0))
    p=pivot((x,y-.25,z),'Departure')
    attach(p,box((x,y-.25,z+r*.326),(.075,.055,r*.83),'red'))
    disc(x,y-.31,z,.117,.08,'gold')
    return p
def fall(t,h):
    # constrained drop, two ballistic rebounds
    if t<0:return h*(1-min(1,max(0,1+t/.68))**2)
    for duration,amp in [(.20,.112),(.078,.017)]:
        if t<duration:return amp*4*(t/duration)*(1-t/duration)
        t-=duration
    return 0
def shot(t):
    return sum(t>=a for a in [2.25,4.75,7.5,9.5,11.5])
exec((root/(style+'.py')).read_text())
pose=create()
exec((root/'export.py').read_text())
