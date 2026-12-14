"""Authored miniature set. Blender 4.3, Z up. One exposure per pair."""
import bpy as b,random,sys,json,os
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=3;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100;s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=10
s.render.fps=24;s.frame_end=720
s.world=b.data.worlds.new('Night');s.world.color=(.13,.16,.28)
s.view_settings.look='AgX - Medium High Contrast'
root=Path('work/clay').resolve()
takes=json.loads((root/'takes.json').read_text())
random.seed(3)
cache={}
def mat(code):
 if code in cache:return cache[code]
 m=b.data.materials.new(code);m.use_nodes=True
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
 c=tuple((i/255)**2.2 for i in bytes.fromhex(code[:6]))+(1,)
 bs.inputs['Base Color'].default_value=c;bs.inputs['Roughness'].default_value=.73
 if len(code)>6:
    bs.inputs['Emission Color'].default_value=c;bs.inputs['Emission Strength'].default_value=float(code[6:])
    m.cycles.emission_sampling='NONE'
 else:
    n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=19;n.inputs['Detail'].default_value=3
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.33;bump.inputs['Distance'].default_value=.019
    nt.links.new(n.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
 cache[code]=m;return m
def group(x,y,z,parent=None):
 o=b.data.objects.new('pivot',None);s.collection.objects.link(o);o.parent=parent;o.location=x,y,z;return o
shapes={}
def ball(p,r,c,par=None,k='round'):
 if k not in shapes:
    if k=='round':b.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20)
    elif k=='disc':b.ops.mesh.primitive_cylinder_add(vertices=48,radius=1,depth=2)
    elif k=='hat':b.ops.mesh.primitive_cone_add(vertices=48,radius1=1,radius2=.12,depth=2)
    else:b.ops.mesh.primitive_cube_add()
    o=b.context.object;shapes[k]=o.data;o.data.materials.append(mat(c))
    if k=='round':
        for v in o.data.vertices:
            x,y,z=v.co;v.co*=1+.011*sin(6*x+4*y)*cos(8*z)+.005*sin(13*y+5*z)
        for f in o.data.polygons:f.use_smooth=True
 else:o=b.data.objects.new(k,shapes[k]);s.collection.objects.link(o)
 o.material_slots[0].link='OBJECT';o.material_slots[0].material=mat(c)
 o.parent=par;o.location=p;o.scale=(r,r,r) if type(r)!=tuple else r
 if k!='round':
    q=o.modifiers.new('Thumbed edge','BEVEL');q.width=.069;q.segments=3
 return o
def light(p,w,c,size=3,kind='AREA'):
 l=b.data.lights.new('softbox',kind);o=b.data.objects.new('light',l);s.collection.objects.link(o);o.location=p
 if kind=='AREA':l.shape='DISK';l.size=size;o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
 else:l.shadow_soft_size=size
 l.energy=w;l.color=c;return l
light((-4,-5,7),530,(1,.74,.52));light((4,-3,4),265,(.48,.66,1));light((0,2,6),670,(.63,.79,1))
lamp=light((-2.25,-.58,2.98),0,(1,.51,.07),.35,'POINT')
D='242138';R='d94132';Y='ffae18';F='f9e7ba';P='eb8761';B='73372b';W='fff6d9';A='265278'
ball((0,6,3),(16,.1,9),'303165',None,'box')
for i in range(113):
 x=random.uniform(-6,6);z=random.uniform(1,5.9);u=random.uniform(.012,.047)
 for l in [0,1]:ball((x,5,z),(u*(.22 if l else 1),.012,u*(1.4 if l else .24)),'ffd7972')
for j in range(9):
 for i in range(12):
    ball((i*.91-5.3+.18*(j%2),j*.62-1.2,-.09+.09*sin(i*2+j)),(.64,.49,.22),['306684','267588','204463'][j%3])
for j in range(5):ball((-2.27,0,-.2+.39*j),(.85-.034*j,)*2+(.203,),[F,R][j%2],None,'disc')
ball((-2.03,0,1.53),(1.24,1.2,.109),D,None,'disc')
ball((-2.38,0,2.1),(.595,.595,.51),R,None,'disc')
for z in [2.6,3.36]:ball((-2.38,0,z),(.7,.7,.07),D,None,'disc')
for i in range(5):ball((-2.38+.52*cos(i*1.257),.52*sin(i*1.257),2.98),(.035,.035,.39),D,None,'disc')
ball((-2.38,0,3.62),(.82,.82,.25),R,None,'hat');ball((-2.38,0,3.93),.114,Y)
bulb=ball((-2.38,0,3),(.33,.33,.345),'ffc3420')
for i in range(7):
 x=-2.03+1.2*cos(pi*i/6);y=1.18*sin(pi*i/6)
 ball((x,y,1.89),(.025,.025,.28),D,None,'disc');ball((x,y,2.17),.047,Y)
man=group(-1.38,-.59,1.65)
for l in [-1,1]:
 ball((l*.115,-.046,.069),(.104,.155,.074),D,man)
ball((0,0,.333),(.261,.224,.31),Y,man)
for i in range(3):ball((.035,-.226,.229+i*.085),.026,D,man)
arms=[]
for l in [-1,1]:
 a=group(l*.21,0,.49,man);arms.append(a)
 ball((0,0,-.143),(.089,.097,.199),Y,a);ball((0,0,-.338),.096,A,a);ball((.05,-.066,-.29),.042,A,a)
head=group(0,0,.735,man)
ball((0,0,0),(.33,.31,.345),P,head)
for i in range(9):
 a=i*.39-1.56;ball((.266*sin(a),-.22*cos(a),-.105-.112*cos(a)),(.086,.117,.14),B,head)
ball((0,-.317,-.159),(.093,.032,.038),D,head)
mouth=b.context.object
for l in [-1,1]:
 ball((l*.105,-.327,-.092),(.132,.053,.045),'a34928',head).rotation_euler.y=l*.23
ball((0,-.367,.006),(.107,.12,.084),'f26b4e',head)
ball((0,0,.247),(.348,.332,.16),Y,head);ball((0,0,.185),(.391,.38,.069),Y,head)
for i in range(29):ball((.35*sin(i*.217),.337*cos(i*.217),.199),(.024,.027,.051),Y,head)
eyes=[]
for l in [-1,1]:
 e=group(l*.117,-.303,.065,head);eyes.append(e)
 ball((0,0,0),(.062,.03,.078),W,e);ball((.023,-.027,.011),(.029,.015,.042),D,e);ball((.03,-.04,.029),.009,W,e)
moon=group(1.54,.3,2.42)
ball((0,0,0),(.96,.8,.93),'ffda742.0',moon)
for i in range(12):
 a=i*.524;u=.75+.043*cos(i*5);q=.043+.048*(1+sin(i*3))*.5
 ball((u*sin(a),-.8*(1-(u/.96)**2)**.5,u*cos(a)),(q,.036,q*1.28),'e69e451.0',moon)
lids=[]
for l in [-1,1]:
 e=group(l*.297,-.76,.046,moon);lids.append(e)
 ball((0,0,0),(.092,.051,.139),D,e);ball((-.026,-.045,.057),.025,W,e)
 ball((l*.445,-.682,-.163),(.152,.039,.082),'ff826a',moon)
 ball((l*.30,-.70,.269),(.121,.042,.031),B,moon).rotation_euler.y=l*.14
lip=ball((0,-.798,-.258),(.1,.04,.06),D,moon)
ball((0,-.798,-.065),(.073,.081,.063),'ffaf52',moon)
cap=ball((.12,0,.78),(.86,.72,.4),'5981b6',moon);cap.rotation_euler.y=.22
ball((.85,-.14,.62),.208,F,moon)
for i in range(7):ball((.37*i-1.1,-.09,-.81+.08*sin(2*i)),(.45,.51,.265),'b5bddd',moon)
star=group(0,-.8,3)
for i in range(4):ball((0,0,0),(.04,.04,.209),'fff06b6',star).rotation_euler.y=pi*i/4
boat=group(0,0,.28)
ball((0,0,0),(.49,.176,.137),R,boat);ball((0,0,.152),(.212,.111,.112),F,boat,'box')
for l in [-1,1]:ball((l*.109,-.117,.16),(.056,.019,.052),A,boat)
ball((-.08,0,.325),(.053,.061,.136),D,boat,'disc')
cam=b.data.objects.new('Camera',b.data.cameras.new('Lens'));s.collection.objects.link(cam);s.camera=cam
cam.data.type='ORTHO'
def ease(x):
 x=max(0,min(1,x));return x*x*(3-2*x)
def speak(t,who):
 for a in takes:
    if a['who']==who:
        for p,start,stop in a['phones']:
            if start<=t<stop:return .18 if p in 'bmpfv' else .58 if p in 'stðɹʃz' else 1.4+.38*sin(28*t)
 return .24
def pose(t):
 man.rotation_euler.z=.32+.23*sin(t*1.3)-.96*(ease(t-12)-ease(t-15))
 head.rotation_euler=(.13*sin(4*t)+.16,.082*sin(6*t),.13*cos(2*t))
 for j,a in enumerate(arms):
    a.rotation_euler.y=(1-2*j)*(.29+(1.69+.5*sin(t*10))*(t<2.5 or 6<t<9 or 24.9<t<26.6)+2.1*(12<t<15 and j==0))
 for e in eyes:e.scale.z=.09 if t%2.71<.13 else 1
 mouth.scale.z=.041*speak(t,'Keeper')
 moon.location.z=2.42+.053*sin(t*1.65)+.32*(ease(t-17)-ease(t-26))
 moon.rotation_euler.y=.17*sin(t*.86)+.26*(ease(t-26))
 moon.rotation_euler.z=-.28-.085*sin(2*t)
 for i,e in enumerate(lids):e.scale.z=.115+.885*(ease((t-9.9)*5)*(1-ease((t-11.56)*5))*(1-i)+ease((t-17.1-i*.38)*4)*(1-ease((t-26.8)*3)))
 lip.scale.z=.08*speak(t,'Moon')
 f=ease((t-20)/3.3);star.location=(1.28-3.66*f,-.78+.71*f,2.47+.53*f+1.04*sin(pi*f))
 star.rotation_euler.y=t*4;star.scale=(.0001+ease((t-19.92)*3)*(1-ease((t-23.1)*4)),)*3
 v=ease((t-23.05)*5)+.64*(13.25<t<13.42 or 14.1<t<14.25)
 lamp.energy=v*79;mat('ffc3420').node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=v*6
 boat.location=(2.6-t*.097,1,.256+.035*sin(4*t));boat.rotation_euler.y=.14*sin(3*t)
 cuts=[(0,-1.35,2.32,2.18),(3,1.54,2.55,4.72),(6,-.18,2.04,8.18),(10,1.48,2.45,3.36),(12,-2,2.62,3.55),(15,-1.38,2.36,1.93),(17.3,1.53,2.82,4.77),(20,-.21,2.25,8.04),(23.4,-2,2.63,3.75),(26.5,1.54,2.55,4.77),(28.7,-.17,2.,7.92)]
 start,x,z,width=[k for k in cuts if t>=k[0]][-1]
 cam.data.ortho_scale=width*(1-.016*(t-start))
 cam.location=(x+.12,-10,z+1.35);cam.rotation_euler=(Vector((x,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
mode=sys.argv[-1]
if mode=='check':frames=[6,49,93,130,159,222,261,301,337]
elif mode=='preview':frames=range(0,360,6);s.render.resolution_percentage=33;s.cycles.samples=1
else:frames=range(360)
for i in frames:
 s.frame_set(2*i+1);pose(i/12)
 if mode=='save':
    for o in [man,head,*arms,*eyes,mouth,moon,*lids,lip,star,boat,cam]:
        for a in ('location','rotation_euler','scale'):o.keyframe_insert(a)
    lamp.keyframe_insert('energy');cam.data.keyframe_insert('ortho_scale')
    mat('ffc3420').node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].keyframe_insert('default_value')
 else:
    s.render.filepath=str(root/f'{mode}{i:03d}.png');b.ops.render.render(write_still=True)
if mode=='save':
 for a in b.data.actions:
    for f in a.fcurves:
        for p in f.keyframe_points:p.interpolation='CONSTANT'
 s.frame_set(1);b.ops.wm.save_as_mainfile(filepath=str(root/'Moon.blend'),compress=True)
