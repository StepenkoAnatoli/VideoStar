import sys,glob; sys.path.insert(0,'/home/claude/x/mocap'); from bvh import *
A=[]
for p in sorted(glob.glob('/home/claude/x/mocap/cand/*.bvh')):
    try: n,P,G,ft=fk(p)
    except Exception as e: continue
    I=n.index; sh=np.linalg.norm(P[I('LeftLeg')]-P[I('LeftFoot')],axis=1).mean(); P=P/sh*.42; h=P[I('Hips')]; v=np.linalg.norm(np.diff(h[:,[0,2]],axis=0),axis=1)/ft; vs=np.convolve(v,np.ones(60)/60,'same'); good=vs>.5
    if good.sum()<130: continue
    e=np.diff(np.r_[0,good.astype(int),0]); st=np.where(e==1)[0]; en=np.where(e==-1)[0]; k=np.argmax(en-st); a,b=st[k],en[k]; sl=slice(a,b)
    def ang(u,w): return np.degrees(np.arccos(np.clip((u*w).sum(1)/np.linalg.norm(u,axis=1)/np.linalg.norm(w,axis=1),-1,1)))
    kn=[ang(P[I(S+'Leg')]-P[I(S+'UpLeg')],P[I(S+'Foot')]-P[I(S+'Leg')])[sl] for S in('Left','Right')]
    f=P[I('LeftUpLeg')]-P[I('RightUpLeg')]; g=P[I('LeftArm')]-P[I('RightArm')]; hy=np.unwrap(np.arctan2(f[:,2],f[:,0])); sy=np.unwrap(np.arctan2(g[:,2],g[:,0])); mid=(P[I('LeftArm')]+P[I('RightArm')])/2; t=mid-h
    d=np.zeros((len(h),2)); d[:-1]=np.diff(h[:,[0,2]],axis=0); w=61; d=np.stack([np.convolve(d[:,j],np.ones(w)/w,'same') for j in(0,1)],1); d/=np.maximum(np.linalg.norm(d,axis=1),1e-9)[:,None]
    lean=np.degrees(np.arctan2((t[:,[0,2]]*d).sum(1),t[:,1]))[sl].mean(); hp=lambda x:x-np.convolve(np.pad(x,120,'edge'),np.ones(241)/241,'valid'); am=lambda x:np.percentile(x[sl],95)-np.percentile(x[sl],5)
    sw=lambda S:np.degrees(np.arctan2(((P[I(S+'Hand')]-P[I(S+'Arm')])[:,[0,2]]*d).sum(1),-(P[I(S+'Hand')]-P[I(S+'Arm')])[:,1])); 
    A.append((p.split('/')[-1][:-4],round((b-a)*ft,1),round(v[sl].mean(),2),round(np.percentile(kn[0],8)),round(np.percentile(kn[1],8)),round(max(np.percentile(kn[0],97),np.percentile(kn[1],97))),round(lean),round(np.linalg.norm(t,axis=1).mean()/.42,2),round(am(sw('Left'))),round(am(sw('Right'))),round(np.degrees(am(hp(sy-hy)))),round(am(hp(h[:,1]))*100,1),round(np.degrees(hy[b-1]-hy[a]))))
print('clip secs speed kneeL kneeR swingknee lean torso/shin armL armR twist bob turn')
for r in sorted(A,key=lambda r:(max(r[3],r[4])>14,-min(r[8],r[9]))): print(*r)
