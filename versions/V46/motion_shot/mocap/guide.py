"""3D guide: recorded human motion on a simple figure in a street, filmed by a moving camera. Colour, depth and foot checks."""
import sys,os,math,json,time
sys.path.insert(0,'/tmp/rv/engine/versions/V46-engine-test')
import bpy,numpy as np
from mathutils import Vector
from v46 import human,mocap
mocap.LIMBS=tuple(x for x in mocap.LIMBS if x!='Shoulder')
O='/home/claude/x/mocap/out/'; clip=sys.argv[1]; step=float(sys.argv[2]); first,last=int(sys.argv[3]),int(sys.argv[4]); size=tuple(map(int,sys.argv[5].split('x'))); only=[int(x) for x in sys.argv[6].split(',')] if len(sys.argv)>6 else None
TAG=os.environ.get('TAG',''); D=O+clip+TAG+'/'; os.makedirs(D,exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene
h=human.build_human({"rig":"cmu_mb","hair":"short03","skin":"young_asian_male","macro":{"gender":1.0,"age":.5,"muscle":float(os.environ.get("MUSCLE",".62")),"weight":float(os.environ.get("WEIGHT",".45")),"proportions":.8,"height":.62,"cupsize":.5,"firmness":.5,"race":{"asian":.8,"caucasian":.2,"african":0}}}); rig,body,P=h['rig'],h['body'],h['parts']
from bl_ext.user_default.mpfb.services.humanservice import HumanService
cl=os.listdir(human.ASSETS+'/sys/clothes'); suit=next(c for c in cl if c.startswith('male_elegantsuit')) if any(c.startswith('male_elegantsuit') for c in cl) else next(c for c in cl if c.startswith('male'))
P['clothes']=HumanService.add_mhclo_asset(human._asset('clothes',suit),body,asset_type='Clothes',subdiv_levels=0); P['shoes']=HumanService.add_mhclo_asset(human._asset('clothes','shoes04' if 'shoes04' in cl else 'shoes03'),body,asset_type='Clothes',subdiv_levels=0)
if os.environ.get('COAT','1')=='1':
    import coat_cmu
    coat,cz=coat_cmu.make_coat(body,rig,flare=.16,ease=float(os.environ.get("EASE",".034")),hang=float(os.environ.get("HANG",".94")),collar=float(os.environ.get('COLLAR','.035'))); print('coat',{k:round(v,2) for k,v in cz.items()},[b.name for b in rig.data.bones][:12],flush=True)
else: coat=None
src=mocap.load_bvh(clip+'.bvh'); fr=[int(round(first+i*step)) for i in range(int((last-first)/step)+1)]; info=mocap.retarget(src,rig,fr); src.hide_render=True; N=len(fr); print('clothes',suit,info,flush=True)
def mat(n,c,em=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); o=t.nodes.new('ShaderNodeOutputMaterial'); d=t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(*c,1); t.links.new(d.outputs[0],o.inputs[0]); return m
def put(o,m): o.data.materials.clear(); o.data.materials.append(m); [setattr(p,'material_index',0) for p in o.data.polygons]
put(body,mat('skin',(.72,.5,.42))); put(P['clothes'],mat('cloth',(.045,.045,.06))); put(P['shoes'],mat('shoe',(.02,.02,.025))); put(P['hair'],mat('hair',(.008,.008,.012)))
rng=np.random.default_rng(3); bm=mat('wall',(.16,.13,.24)); gm=mat('ground',(.2,.17,.28))
bpy.ops.mesh.primitive_plane_add(size=80); put(bpy.context.object,gm)
if os.environ.get('SWORD'):
    bpy.ops.mesh.primitive_cube_add(size=1); blade=bpy.context.object; blade.scale=(.05,1.25,.014); bpy.ops.object.transform_apply(scale=True); [setattr(v.co,'y',v.co.y+.62) for v in blade.data.vertices]; put(blade,mat('blade',(.25,.25,.32)))
    hb='RightHand'; con=blade.constraints.new('COPY_TRANSFORMS'); con.target=rig; con.subtarget=hb; con.mix_mode='BEFORE' if False else 'REPLACE'
    tilt=float(os.environ.get('TILT','75')); import mathutils
    blade.data.transform(mathutils.Matrix.Translation((0,.08,0))@mathutils.Matrix.Rotation(math.radians(tilt),4,'X'))
hips=rig.pose.bones['Hips']; W=lambda b,f=None:(rig.matrix_world@rig.pose.bones[b].head).copy()
path=[];feet=[]
names=[b.name for b in rig.pose.bones]; FL,FR=('LeftToeBase','RightToeBase') if 'LeftToeBase' in names else ('LeftFoot','RightFoot')
for f in range(1,N+1): sc.frame_set(f); path.append(W('Hips')); feet.append((W(FL),W(FR)))
low=min(min(a.z,b.z) for a,b in feet); rig.location.z-=low-.02
if coat:
    import struct
    put(coat,mat('coat',(.05,.05,.062))); root=rig.pose.bones[0]; PR=-70
    sc.frame_set(1)
    for b in rig.pose.bones: b.rotation_mode='QUATERNION'; b.keyframe_insert('rotation_quaternion',frame=PR)
    root.keyframe_insert('location',frame=PR); sc.frame_start=PR; sc.frame_end=N
    col=P['clothes'].copy(); col.data=P['clothes'].data.copy(); sc.collection.objects.link(col); col.hide_render=True; col.name='coat_collider'
    for m in list(col.modifiers):
        if m.type!='ARMATURE': col.modifiers.remove(m)
    import bmesh
    armg={v.index for v in col.vertex_groups if v.name.startswith(coat_cmu.ARM)}
    bad={v.index for v in col.data.vertices if sum(q.weight for q in v.groups if q.group in armg)>.25}
    bme=bmesh.new(); bme.from_mesh(col.data); bme.verts.ensure_lookup_table(); bmesh.ops.delete(bme,geom=[bme.verts[i] for i in bad],context='VERTS'); bme.to_mesh(col.data); bme.free(); print('collider',len(col.data.vertices),'arm verts removed',len(bad),[m.type for m in col.modifiers],flush=True)
    md=coat_cmu.add_cloth(coat,[col],quality=5); md.point_cache.frame_start=PR; md.point_cache.frame_end=N
    bpy.ops.object.effector_add(type='WIND',location=(0,0,1)); wd=bpy.context.object; wd.field.strength=float(os.environ.get('WIND','9')); wd.field.noise=3; wd.rotation_euler=(math.radians(-78),0,math.radians(35))
    t0=time.time(); shots=[]
    for f in range(PR,N+1):
        sc.frame_set(f)
        if f>=1:
            ev=coat.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.data; a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); a=a.reshape(-1,3); m=np.array(ev.matrix_world,np.float32); shots.append(a@m[:3,:3].T+m[:3,3])
    for m in list(coat.modifiers): coat.modifiers.remove(m)
    coat.parent=None; coat.matrix_world.identity(); nv=len(coat.data.vertices)
    with open(D+'coat.pc2','wb') as fh: fh.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,nv,1.0,1.0,len(shots))); [fh.write(x.astype('<f4').tobytes()) for x in shots]
    mc=coat.modifiers.new('Cache','MESH_CACHE'); mc.cache_format='PC2'; mc.filepath=D+'coat.pc2'; mc.frame_start=1; coat_cmu.finish_coat(coat); print('cloth',round(time.time()-t0),'s',flush=True)
fps=120/step; sl=[]
for k in (0,1):
    z=np.array([f[k].z for f in feet]); xy=np.array([[f[k].x,f[k].y] for f in feet]); v=np.linalg.norm(np.diff(xy,axis=0),axis=1)*fps; on=(z[:-1]<z.min()+.035)&(z[1:]<z.min()+.035); sl.append(round(float(np.median(v[on]))if on.any() else -1,3))
hv=[(W('RightHand')) for f in range(1,N+1) if (sc.frame_set(f) or True)]; spd=[round((hv[i+1]-hv[i]).length*fps,1) for i in range(N-1)]; print('hand speed',spd,flush=True)
if os.environ.get('PROBE'): sys.exit()
print('foot speed while planted (m/s), left right',sl,'body speed',round(float(np.median([ (path[i+1]-path[i]).length for i in range(N-1)]))*fps,2),flush=True)
d0=(path[N//4]-path[0]); d0.z=0; d0.normalize(); side=Vector((0,0,1)).cross(d0)
for i in range(16):
    for s in(-1,1):
        q=path[0]+d0*(-18+i*3.2)+side*s*(5.5+rng.uniform(0,1.2)); hh=rng.uniform(5,14)
        if min((Vector((q.x,q.y,0))-Vector((p.x,p.y,0))).length for p in path)<float(os.environ.get('CLEAR','4.6')): continue
        bpy.ops.mesh.primitive_cube_add(location=(q.x,q.y,hh/2)); b=bpy.context.object; b.scale=(1.5,1.5,hh/2); b.rotation_euler.z=math.atan2(d0.y,d0.x)+rng.uniform(-.06,.06); put(b,bm)
for j in range(-3,4):
    q=path[0]-d0*21+side*j*4.2; hh=rng.uniform(7,13); bpy.ops.mesh.primitive_cube_add(location=(q.x,q.y,hh/2)); b=bpy.context.object; b.scale=(1.5,2.1,hh/2); b.rotation_euler.z=math.atan2(d0.y,d0.x); put(b,bm)
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.lens=32; cd.sensor_fit='VERTICAL'; cd.sensor_height=36
sm=np.array([[p.x,p.y,p.z] for p in path]); ker=np.hanning(21); ker/=ker.sum(); sm=np.stack([np.convolve(np.pad(sm[:,k],10,'edge'),ker,'valid') for k in range(3)],1)
for i in range(N):
    u=i/(N-1); e=u*u*(3-2*u); an=math.radians(float(os.environ.get('A0','-18'))+float(os.environ.get('AD','75'))*e); r=float(os.environ.get('NEAR','3.5'))-float(os.environ.get('PUSH','.75'))*e; dirv=d0*math.cos(an)+side*math.sin(an); p=Vector(sm[i]); cam.location=Vector((p.x,p.y,0))+dirv*r+Vector((0,0,float(os.environ.get('CAMZ','.5'))+.45*e)); aim=Vector((p.x,p.y,1.0+.12*e)); cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler(); cam.rotation_euler.rotate_axis('Z',math.radians(5-9*e)); cam.keyframe_insert('location',frame=i+1); cam.keyframe_insert('rotation_euler',frame=i+1)
def light(kind,loc,to,en,col,size=1):
    l=bpy.data.lights.new('l',kind); l.energy=en; l.color=col; ob=bpy.data.objects.new('l',l); sc.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA': l.size=size
mid=Vector(sm[N//2]); light('AREA',Vector(sm[0])+d0*4-side*2.5+Vector((0,0,4)),Vector(sm[N//2]),420,(.9,.85,1),2); light('AREA',mid-d0*9+Vector((0,0,6)),mid,2600,(.62,.3,1),3); light('SUN',mid+d0*5+side*4+Vector((0,0,7)),mid,2.2,(1,.93,1))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.03,.11,1)
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=4; c.use_denoising=True; c.max_bounces=2; c.use_adaptive_sampling=False; sc.render.resolution_x,sc.render.resolution_y=size; sc.render.resolution_percentage=100; sc.render.use_persistent_data=True; sc.render.threads_mode='FIXED'; sc.render.threads=2
sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='PNG'
bpy.ops.wm.save_as_mainfile(filepath=D+'scene.blend')
t=time.time(); L=only or range(1,N+1)
for f in ([] if os.environ.get('DEPTH')=='only' else L): sc.frame_set(f); sc.render.filepath=D+f'c_{f:04d}.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('DEPTH'):          # near is white: emission by distance to the camera, one sample
    dm=bpy.data.materials.new('depth'); dm.use_nodes=True; q=dm.node_tree; q.nodes.clear(); oo=q.nodes.new('ShaderNodeOutputMaterial'); em=q.nodes.new('ShaderNodeEmission'); cdn=q.nodes.new('ShaderNodeCameraData'); mr=q.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=1.5; mr.inputs['From Max'].default_value=14.0; mr.inputs['To Min'].default_value=0; mr.inputs['To Max'].default_value=1; cr=q.nodes.new('ShaderNodeValToRGB'); E=cr.color_ramp.elements; g=lambda v:(v,v,v,1); E[0].position=(2.1-1.5)/12.5; E[0].color=g(.98); E[1].position=1; E[1].color=g(.02); k_=E.new((4.3-1.5)/12.5); k_.color=g(.40)
    q.links.new(cdn.outputs['View Z Depth'],mr.inputs['Value']); q.links.new(mr.outputs[0],cr.inputs[0]); q.links.new(cr.outputs[0],em.inputs[0]); q.links.new(em.outputs[0],oo.inputs[0]); vl=sc.view_layers[0]; vl.material_override=dm; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1); c.samples=4; c.use_denoising=False; sc.view_settings.view_transform='Raw'
    for f in L: sc.frame_set(f); sc.render.filepath=D+f'd_{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('frames',N,'seconds a frame',round((time.time()-t)/len(L),2))
