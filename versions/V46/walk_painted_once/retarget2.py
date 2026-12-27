"""Recorded motion on the MPFB body, second version: real hand direction, relaxed fingers, shoulders that hang, exact in-between times."""
import bpy,math,os
from mathutils import Quaternion,Vector
LIMBS=("Arm","Leg","Spine","Neck","Head","Foot")
E=lambda k,d:float(os.environ.get(k,d))
def hinge(body,tgt):
    """The line the knuckles lie on, for each hand, from the hand's own shape (armature space)."""
    import numpy as np
    me=body.data; nm=[g.name for g in body.vertex_groups]; out={}; M=np.array(tgt.matrix_world.inverted()@body.matrix_world)
    real=body.vertex_groups['body'].index
    for S,fb in(('Left',('LeftHandFinger1','LeftFingerBase')),('Right',('RightHandFinger1','RightFingerBase'))):
        P=[];Th=[]
        for v in me.vertices:
            w={nm[g.group]:g.weight for g in v.groups}
            if w.get('body',0)<=0: continue
            p=(M@np.array([*v.co,1.]))[:3]
            if max(w.get(b,0) for b in fb)>.5: P.append(p)
            if w.get(S[0]+'Thumb',0)>.5: Th.append(p)
        P=np.array(P); c=P.mean(0); _,_,V=np.linalg.svd(P-c,full_matrices=False); b=tgt.data.bones[S+'Hand']; d=np.array((b.tail_local-b.head_local).normalized()); L=V[0] if V[0]@d>0 else -V[0]; wdt=V[1]; n=V[2]; t=np.array(Th).mean(0)-c; n=n if t@n>0 else -n      # palm side: where the thumb pads lie
        ax=np.cross(L,n); out[S]=Vector(ax/np.linalg.norm(ax)); print('hinge',S,np.round(ax,2),'spread',np.round(np.linalg.svd(P-c,full_matrices=False)[1],2))
    return out
def retarget(src,tgt,frames,start=1,body=None):
    sc=bpy.context.scene; names=[b.name for b in tgt.data.bones if b.name in src.data.bones]; sw,tw=src.matrix_world,tgt.matrix_world; tw_q=tw.to_quaternion(); rest={}
    dirw=lambda a,w,n:(w.to_3x3()@(a.data.bones[n].tail_local-a.data.bones[n].head_local)).normalized()
    for b in tgt.data.bones:
        r0=b.matrix_local.to_quaternion()
        if b.name in names:
            qs0=(sw@src.data.bones[b.name].matrix_local).to_quaternion(); qt0=tw_q@r0; al=qt0; dt=dirw(tgt,tw,b.name)
            if b.name in('LeftHand','RightHand'): ds=dirw(src,sw,b.name.replace('Hand','ForeArm')); al=dt.rotation_difference(ds)@qt0      # the clip's hand bone has no length: it lies along the forearm
            elif 'Shoulder' not in b.name and any(k in b.name for k in LIMBS): al=dt.rotation_difference(dirw(src,sw,b.name))@qt0
            elif b.name in('LeftShoulder','RightShoulder'): s=1 if b.name[0]=='L' else -1; al=Quaternion((0,1,0),math.radians(E('DROP',6))*s)@qt0     # collar bones hang when the arms do
            rest[b.name]=(r0,qs0,al)
        else: rest[b.name]=(r0,None,None)
    root=names[0]; h0=tw@tgt.data.bones[root].head_local; leg=lambda a,w:sum(((w@a.data.bones[x].head_local)-(w@a.data.bones[y].head_local)).length for x,y in(("LeftUpLeg","LeftLeg"),("LeftLeg","LeftFoot"))); scale=leg(tgt,tw)/leg(src,sw); first=None; prev={}
    HX=hinge(body,tgt) if body else {}
    curl={'FingerBase':E('CURL1',30),'HandFinger1':E('CURL2',45)}
    for i,f in enumerate(frames):
        sc.frame_set(int(math.floor(f)),subframe=f-math.floor(f)); cur={}
        for b in tgt.data.bones:
            r0,qs0,al=rest[b.name]; pn,pr=(Quaternion(),Quaternion()) if b.parent is None else (cur[b.parent.name],rest[b.parent.name][0]); car=pn@pr.inverted()@r0; pb=tgt.pose.bones[b.name]; pb.rotation_mode='QUATERNION'
            if qs0 is None or any(k in b.name for k in curl) or 'Thumb' in b.name:
                q=Quaternion()
                for k,a in curl.items():
                    if k in b.name:
                        S='Left' if 'Left' in b.name else 'Right'; q=Quaternion(r0.inverted()@HX[S],math.radians(a)*E('CS',1)) if HX else Quaternion((1,0,0),math.radians(a))
                pb.rotation_quaternion=q; cur[b.name]=car@q; pb.keyframe_insert('rotation_quaternion',frame=start+i); continue
            qs=(sw@src.pose.bones[b.name].matrix).to_quaternion()
            if b.name in('Neck','Neck1','Head'): lk={'Neck':.35,'Neck1':.7,'Head':1.}[b.name]; hq=(sw@src.pose.bones['Hips'].matrix).to_quaternion()@(sw@src.data.bones['Hips'].matrix_local).to_quaternion().inverted(); rt=hq@Vector((1,0,0)); qs=Quaternion(rt,math.radians(E('LOOK',-8))*lk)@qs      # chin up
            want=tw_q.inverted()@(qs@qs0.inverted()@al)
            if b.name in('LeftForeArm','RightForeArm','LeftHand','RightHand'):                    # turn the palm toward the thigh, along the forearm
                ax=(want@Vector((0,1,0))).normalized(); sg=1 if b.name[0]=='L' else -1; want=Quaternion(ax,math.radians(E('ROLL',0)*(.5 if 'Fore' in b.name else 1))*sg)@want
            q=car.inverted()@want
            if b.name in prev and prev[b.name].dot(q)<0: q=-q
            prev[b.name]=q.copy(); pb.rotation_quaternion=q; cur[b.name]=want; pb.keyframe_insert('rotation_quaternion',frame=start+i)
            if b.name==root:
                p=sw@src.pose.bones[root].head; first=first or p.copy(); d=Vector(((p.x-first.x)*scale,(p.y-first.y)*scale,p.z*scale-h0.z)); pb.location=r0.inverted()@(tw.to_3x3().inverted()@d); pb.keyframe_insert('location',frame=start+i)
    return {"bones":len(names),"frames":len(frames),"scale":scale}
