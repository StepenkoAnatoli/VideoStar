"""The shot: the walker in the painted street and a camera that backs away more slowly than he comes."""
import sys; sys.path[:0]=['/home/claude/x/walk2','/home/claude/x/street']
from geo import *
import build as B
from frames import load as load_,frame
def load(big):
    q=os.getcwd(); os.chdir('/home/claude/x/street'); v=load_(big); os.chdir(q); return v
from street import Street
G=Geo(); NF=len(G.V); P,s,r=B.P,B.s,B.r; FL=1.22
a=np.arctan2(-s[1],-s[0])-np.arctan2(G.dir[1],G.dir[0]); Rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
hp=G.j('Hips')@Rz.T; X0=P+s*4.1+r*.05; T0=np.array([X0[0]-hp[0,0],X0[1]-hp[0,1],0.]); G.V=(G.V@Rz.T.astype(np.float32)+T0.astype(np.float32)); G.J=G.J@Rz.T+T0; HP=G.j('Hips'); HD=G.j('Head')
def smooth(v,k):
    q=np.hanning(k);q/=q.sum(); return np.stack([np.convolve(np.pad(v[:,j],k//2,'edge'),q,'valid') for j in range(v.shape[1])],1)
S1=smooth(HP,49); rng=np.random.default_rng(5); sh=smooth(rng.normal(size=(NF+60,3)),31)[30:30+NF]; sh/=sh.std(0)
CAMS=[]
for i in range(NF):
    u=i/(NF-1); e=u*u*(3-2*u); dist=3.55-1.75*e; pos=S1[i]*[1,1,0]-s*dist*np.cos(np.radians(-7+15*e))+r*dist*np.sin(np.radians(-7+15*e))+np.array([0,0,.62+.55*e]); at=S1[i]*[1,1,0]+np.array([0,0,1.02+.30*e])+r*.02
    CAMS.append(look(pos+sh[i]*.004,at+sh[i]*.004,np.radians(2.2-3*e)))
def fig(i,m,w,h,f=FL,pal=None):
    P_=proj(G.V[i],m,f,w,h); z,k,a,b=raster(P_,G.T,w,h); return P_,z,k,a,b
PAL=np.array([[60,54,56],[60,54,56],[26,24,28],[14,13,16],[165,180,215],[225,220,220],[14,13,16]],np.float32)
def grey(i,m,w,h,f=FL,ss=2):
    P_,z,k,a,b=fig(i,m,w*ss,h*ss,f); n,_=G.normals(i); nn=attr(n,G.T,k,a,b); nn/=np.maximum(np.linalg.norm(nn,axis=2,keepdims=True),1e-6); nn*=np.where((nn@m[:,2])<0,-1,1)[...,None]; l=m[:,2]*.75+np.array([0,0,.5])+m[:,0]*.35; l/=np.linalg.norm(l); im=PAL[G.part[np.maximum(k,0)]]*(.55+.75*np.clip(nn@l,0,1))[...,None]; al=(k>=0).astype(np.float32); im*=al[...,None]; r_=lambda q:cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA); return r_(im),r_(al)
if __name__=='__main__':
    ST=load(False); ST.cams=CAMS; ST.f=FL; R=[]
    for i in map(int,sys.argv[1].split(',')):
        bg,hole=frame(ST,i+1,432,768); im,al=grey(i,CAMS[i],432,768); R.append((bg*(1-al[...,None])+im).clip(0,255).astype('uint8')); print(i,'hole',round(hole,3))
    cv2.imwrite('/tmp/g.jpg',np.hstack(R))
