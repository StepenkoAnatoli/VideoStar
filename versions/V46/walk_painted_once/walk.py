"""One walk, all geometry: body, trousers, shoes, hair and a cloth-simulated coat, every frame at 24 a second, saved as plain points."""
import sys,os,math,json,time
sys.path[:0]=['/tmp/rv/engine/versions/V46-engine-test','/home/claude/x/mocap']
import bpy,bmesh,numpy as np
from mathutils import Vector
from v46 import human,mocap
import retarget2,coat_cmu
clip,a0,a1,b1,D=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]+'/'; os.makedirs(D,exist_ok=True); step=5.0      # simulate a0..b1, keep a1..b1
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene; sc.render.fps=24
h=human.build_human({"rig":"cmu_mb","hair":"short03","skin":"young_asian_male","macro":{"gender":1.0,"age":.5,"muscle":float(os.environ.get('MUSCLE','.55')),"weight":float(os.environ.get('WEIGHT','.42')),"proportions":.85,"height":.66,"cupsize":.4,"firmness":.5,"race":{"asian":.8,"caucasian":.2,"african":0}}}); rig,body,P=h['rig'],h['body'],h['parts']
from bl_ext.user_default.mpfb.services.humanservice import HumanService
P['clothes']=HumanService.add_mhclo_asset(human._asset('clothes','male_elegantsuit01'),body,asset_type='Clothes',subdiv_levels=0); P['shoes']=HumanService.add_mhclo_asset(human._asset('clothes','shoes04'),body,asset_type='Clothes',subdiv_levels=0)
coat,cz=coat_cmu.make_coat(body,rig,flare=float(os.environ.get('FLARE','.15')),ease=float(os.environ.get('EASE','.022')),hang=float(os.environ.get('HANG','.90')),collar=float(os.environ.get('COLLAR','.05')))
at=coat.data.attributes.new('zr','FLOAT','POINT'); at.data.foreach_set('value',[v.co.z for v in coat.data.vertices])
src=mocap.load_bvh(clip+'.bvh'); fr=np.arange(a0,b1+.01,step); info=retarget2.retarget(src,rig,list(fr),body=body); src.hide_render=True; N=len(fr); K0=int(round((a1-a0)/step))+1; print('frames',N,'kept from',K0,info,flush=True)
for S in('Left','Right'):                                                   # collar bones a little shorter: shoulders of a slim man
    rig.pose.bones[S+'Shoulder'].scale=(1,float(os.environ.get('CLAV','.82')),1); rig.data.bones[S+'Arm'].inherit_scale='NONE'
names=[b.name for b in rig.pose.bones]; W=lambda b:(rig.matrix_world@rig.pose.bones[b].head).copy(); low=1e9
for f in range(1,N+1): sc.frame_set(f); low=min(low,W('LeftToeBase').z,W('RightToeBase').z)
rig.location.z-=low-.02
PR=-40; sc.frame_set(1); root=rig.pose.bones[0]
for b in rig.pose.bones: b.keyframe_insert('rotation_quaternion',frame=PR)
root.keyframe_insert('location',frame=PR); sc.frame_start=PR; sc.frame_end=N
col=P['clothes'].copy(); col.data=P['clothes'].data.copy(); sc.collection.objects.link(col); col.name='collider'
for m in list(col.modifiers):
    if m.type!='ARMATURE': col.modifiers.remove(m)
armg={v.index for v in col.vertex_groups if v.name.startswith(coat_cmu.ARM)}; bad=[v.index for v in col.data.vertices if sum(q.weight for q in v.groups if q.group in armg)>.25]
bm=bmesh.new(); bm.from_mesh(col.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in bad],context='VERTS'); bm.to_mesh(col.data); bm.free()
md=coat_cmu.add_cloth(coat,[col],quality=8); md.point_cache.frame_start=PR; md.point_cache.frame_end=N
bpy.ops.object.effector_add(type='WIND',location=(0,0,1)); wd=bpy.context.object; wd.field.strength=float(os.environ.get('WIND','1.5')); wd.field.noise=2
sc.frame_set(1); p0=W('Hips'); sc.frame_set(N); p1=W('Hips'); dr=(p1-p0); dr.z=0; dr.normalize(); wd.rotation_euler=((-dr+Vector((0,0,.12))).to_track_quat('Z','Y')).to_euler()
sub=coat.modifiers.new('Smooth','SUBSURF'); sub.levels=sub.render_levels=1
vis=[('coat',coat),('suit',P['clothes']),('shoes',P['shoes']),('hair',P['hair']),('body',body)]+[(k,o) for k,o in P.items() if o and o.type=='MESH' and k not in('clothes','shoes','hair')]
out={n:[] for n,_ in vis}; hd=[]; J=[]; t0=time.time(); topo={}
for f in range(PR,N+1):
    sc.frame_set(f)
    if f<K0: continue
    dg=bpy.context.evaluated_depsgraph_get()
    for n,o in vis:
        ev=o.evaluated_get(dg); me=ev.data; c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); m=np.array(ev.matrix_world,np.float32); out[n].append(c.reshape(-1,3)@m[:3,:3].T+m[:3,3])
        if n=='coat' and 'zr' not in out: z=np.empty(len(me.vertices),np.float32); me.attributes['zr'].data.foreach_get('value',z); out['zr']=z
        if n not in topo: me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); topo[n]=t.reshape(-1,3)
    pb=rig.pose.bones['Head']; hd.append(np.array(rig.matrix_world@pb.matrix)); J.append([list(W(b)) for b in names])
print('simulated',round(time.time()-t0),'s',{n:(v[0].shape[0],len(topo[n])) for n,v in out.items() if n!='zr'},flush=True)
np.savez(D+'geo.npz',coat_z=out['zr'],cz=np.array([cz['z_waist'],cz['z_hip'],cz['z_hem'],cz['z_neck']]),**{'v_'+n:np.stack(v) for n,v in out.items() if n!='zr'},**{'t_'+n:t for n,t in topo.items()},head=np.stack(hd),J=np.array(J),names=np.array(names),dir=np.array(dr[:]))
