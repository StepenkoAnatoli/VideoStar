import numpy as np,ctypes as C,os,cv2,json
H_=os.path.dirname(os.path.abspath(__file__)); L=C.CDLL(H_+'/librast.so'); p_=lambda a:a.ctypes.data_as(C.c_void_p)
class Geo:
    def __init__(s,path=H_+'/geo.npz',collar=0,parts=('coat','suit','shoes','hair','body','eyes','eyebrows')):
        g=np.load(path); s.parts=parts; s.T=[];s.part=[];o=0; V=[]
        for i,n in enumerate(parts):
            v=g['v_'+n]; t=g['t_'+n]
            if n=='coat': zc=g['coat_z']; zw,zh,zm,zn=g['cz']; t=t[(zc[t].max(1)<zw+.012)|((zc[t].min(1)>zn+.004)&bool(collar))]
            if n=='coat':                                   # the skirt only: the sleeves are pieces of their own
                import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
                a=g['t_coat']; m=sp.coo_matrix((np.ones(len(a)*2),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,2]])),shape=(v.shape[1],)*2); _,lab=cc(m,directed=False); t=t[lab[t[:,0]]==np.bincount(lab).argmax()]
            if n=='coat':                                   # the waist lies on the jacket instead of standing off it
                v=v.copy(); nm=list(g['names']); ax0=g['J'][:,nm.index('Spine1')]; ax1=g['J'][:,nm.index('Hips')]; k=np.clip((zc-(zw-.17))/.17,0,1)**1.3; su=g['v_suit']; from scipy.spatial import cKDTree
                for q in range(len(v)):
                    u=ax0[q]-ax1[q]; u/=np.linalg.norm(u); rel=v[q]-ax1[q]; h_=rel@u; rad=rel-h_[:,None]*u; R=np.linalg.norm(rad,axis=1); m=(k>0)
                    sr=su[q]-ax1[q]; sh_=sr@u; srad=sr-sh_[:,None]*u; sR=np.linalg.norm(srad,axis=1); ok=(sR<.24)&(np.abs(sh_-.12)<.16); T_=cKDTree(np.c_[srad[ok]/sR[ok][:,None],sh_[ok]*3]); d_,ii=T_.query(np.c_[rad[m]/R[m][:,None],h_[m]*3],k=5); tgt=sR[ok][ii].max(1)+.007
                    new=R.copy(); new[m]=R[m]*(1-k[m])+np.minimum(R[m],tgt)*k[m]; v[q]=(ax1[q]+h_[:,None]*u+rad*(new/np.maximum(R,1e-6))[:,None]).astype(np.float32)
            V.append(v); s.T.append(t+o); s.part.append(np.full(len(t),i)); o+=v.shape[1]
        s.V=np.concatenate(V,1); s.T=np.concatenate(s.T).astype(np.int32); s.part=np.concatenate(s.part); s.head=g['head']; s.J=g['J']; s.names=list(g['names']); s.dir=g['dir']; s.N=len(s.V)
        s.first=np.cumsum([0]+[v.shape[1] for v in V])
    def j(s,n): return s.J[:,s.names.index(n)]
    def normals(s,f):
        V=s.V[f]; a,b,c=V[s.T[:,0]],V[s.T[:,1]],V[s.T[:,2]]; fn=np.cross(b-a,c-a); vn=np.zeros_like(V); [np.add.at(vn,s.T[:,k],fn) for k in range(3)]; return vn/np.maximum(np.linalg.norm(vn,axis=1),1e-12)[:,None],fn
def look(pos,at,roll=0.):
    f=np.array(at,float)-pos; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); c,s=np.cos(roll),np.sin(roll); r,u=r*c+u*s,u*c-r*s; return np.stack([r,u,-f,pos],1)
def proj(V,m,f,w,h): q=(V-m[:,3])@m[:,:3]; z=-q[:,2]; k=f*h/np.where(np.abs(z)<1e-4,1e-4,z); return np.stack([q[:,0]*k+w/2,-q[:,1]*k+h/2,z],1).astype(np.float32)
def raster(P,T,w,h):
    z=np.full((h,w),1e9,np.float32); i=np.full((h,w),-1,np.int32); a=np.zeros((h,w),np.float32); b=np.zeros((h,w),np.float32); P=np.ascontiguousarray(P); L.rast(p_(P),len(P),p_(T),len(T),w,h,p_(z),p_(i),p_(a),p_(b)); return z,i,a,b
def attr(A,T,i,a,b):
    t=T[np.maximum(i,0)]; return A[t[...,0]]*a[...,None]+A[t[...,1]]*b[...,None]+A[t[...,2]]*(1-a-b)[...,None]
