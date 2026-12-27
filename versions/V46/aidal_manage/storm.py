import numpy as np,ctypes as C,cv2,math,papers
L=C.CDLL("/home/claude/x/biz/libsheets.so"); fp=C.POINTER(C.c_float); up=C.POINTER(C.c_ubyte)
TEX=[np.ascontiguousarray(p) for p in papers.allp()]; N=9; M=2.0      # N points a side, the man stands 2 metres away
g=np.linspace(-1,1,N,dtype=np.float32); U,V=np.meshgrid(g,g)
def rot(a,b,c):
    ca,sa,cb,sb,cc,sc=[f(q) for q in(a,b,c) for f in(math.cos,math.sin)]
    return np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])
class Paper:
    def __init__(s,i,rng):
        s.t=TEX[i%len(TEX)]; h,w=s.t.shape[:2]; s.k=i%4; s.w=w/420*.078; s.h=h/420*.078
        s.R=rng.uniform(.45,1.25); s.y=rng.uniform(-1.05,.75); s.a=rng.uniform(0,6.283); s.v=rng.uniform(.8,1.25)/s.R**.6; s.ph=rng.uniform(0,6.283,4); s.sp=rng.uniform(.6,1.5,3)*rng.choice([-1,1],3); s.b=rng.uniform(.25,.8)
    def storm(s,turn,cx=0):
        """turn = how far the wind has blown so far"""
        a=s.a+turn*s.v; R=s.R*(1+.12*math.sin(turn*.7+s.ph[0])); p=np.array([cx+R*math.sin(a),s.y+.13*math.sin(turn*.9+s.ph[1]),M-R*math.cos(a)*.95])
        face=np.array([.55*math.sin(turn*s.sp[0]*.8+s.ph[1]),-a*0+.75*math.sin(turn*s.sp[1]*.7+s.ph[2]),.6*math.sin(turn*s.sp[2]*.6+s.ph[3])])
        return p,face,s.b*(.6+.4*math.sin(turn*2.1+s.ph[2]))
def points(P,pos,ang,bend,cam):
    """cam: focal, centre x, centre y, warm light direction, light level"""
    x,y=U*P.w,V*P.h; q=(U*.8+V*.6); z=bend*.055*(q*q-.4)+bend*.012*np.sin(3*U+2*V)
    X=np.stack([x,y,z],-1)@rot(*ang).T; du=np.gradient(X,axis=1); dv=np.gradient(X,axis=0); n=np.cross(du,dv); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    X=X+pos; l=np.array(cam[3]); s=np.abs(n@l)*.55+.45; Z=X[...,2]
    return np.ascontiguousarray(np.stack([cam[1]+cam[0]*X[...,0]/Z,cam[2]+cam[0]*X[...,1]/Z,Z,s*cam[4],(U+1)/2,(V+1)/2],-1).astype(np.float32))
def layer(papers_,pose,times,w,h,cam,mid=M):
    """Four layers by distance, each premultiplied rgba: behind him, close in front, near the lens, at the lens"""
    acc=[np.zeros((h,w,4),np.float32) for _ in range(4)]; used=[0]*4
    J=[((j*.7549)%1-.5,(j*.5698)%1-.5) for j in range(len(times))]
    for (jx,jy),t in zip(J,times):
        cam_=(cam[0],cam[1]+jx,cam[2]+jy,cam[3],cam[4])
        im=[None]*4; zb=[None]*4
        for P in papers_:
            pos,ang,b=pose(P,t); z=pos[2]; k=0 if z>mid else 1 if z>1.35 else 2 if z>1.02 else 3
            if z<.7: continue
            if im[k] is None: im[k]=np.zeros((h,w,4),np.float32); zb[k]=np.full((h,w),1e9,np.float32)
            p=points(P,pos,ang,b,cam_); T=P.t; L.sheet(im[k].ctypes.data_as(fp),zb[k].ctypes.data_as(fp),w,h,p.ctypes.data_as(fp),N,T.ctypes.data_as(up),T.shape[1],T.shape[0])
        for k in range(4):
            if im[k] is not None: L.add(acc[k].ctypes.data_as(fp),im[k].ctypes.data_as(fp),w*h*4,C.c_float(1/len(times))); used[k]=1
    q=w/768
    for k,r in((0,.7),(1,.5),(2,2.6),(3,7)):
        if used[k]: acc[k]=cv2.GaussianBlur(acc[k],(0,0),r*q)
    return acc,used
def comp(bg,mask,lay,tint=(1,1,1)):
    acc,used=lay; o=bg.astype(np.float32); T=np.float32(tint)
    def over(o,a,m=None):
        al=a[...,3:]/255; c=a[...,:3]*T
        if m is not None: al=al*m; c=c*m
        return o*(1-al)+c
    if used[0]: o=over(o,acc[0],1-mask[...,None])
    if used[1]:                                     # soft shadow of the near sheets on him and the counter
        sh=cv2.GaussianBlur(np.roll(acc[1][...,3],(int(.03*bg.shape[0]),int(.02*bg.shape[1])),(0,1)),(0,0),14*bg.shape[1]/768)/255; o=o*(1-.45*sh[...,None])
    for k in(1,2,3):
        if used[k]: o=over(o,acc[k])
    return o
