"""Find the camera a picture was really painted from: the painted sky outline and the foot of the walls must match the boxes."""
import sys; sys.path.insert(0,'/home/claude/x/street')
from street import *
from scipy.optimize import minimize
from scipy.ndimage import distance_transform_edt as edt
def rot(m,yaw,pit,rol,d,):
    R=m[:,:3].astype(float); cy,sy,cp,sp,cr,sr=np.cos(yaw),np.sin(yaw),np.cos(pit),np.sin(pit),np.cos(rol),np.sin(rol)
    Z=np.array([[cy,-sy,0],[sy,cy,0],[0,0,1]]); X=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]]); L=np.array([[cr,-sr,0],[sr,cr,0],[0,0,1]])
    return np.concatenate([Z@R@X@L,(m[:,3]+np.array(d))[:,None]],1)
def sky(p,g):
    q=cv2.resize(p,(256,256),interpolation=cv2.INTER_AREA); m=np.full((256,256),cv2.GC_PR_BGD,np.uint8); g=cv2.resize(g.astype(np.uint8),(256,256),interpolation=cv2.INTER_NEAREST); m[g>0]=cv2.GC_PR_FGD
    m[cv2.erode(g,np.ones((25,25)))>0]=cv2.GC_FGD; m[cv2.dilate(g,np.ones((41,41)))==0]=cv2.GC_BGD; a=np.zeros((1,65));b=np.zeros((1,65)); cv2.grabCut(q,m,None,a,b,6,cv2.GC_INIT_WITH_MASK); s=((m==1)|(m==3)).astype(np.uint8); s=cv2.morphologyEx(s,cv2.MORPH_CLOSE,np.ones((7,7))); return s
def fit(S,p,m,S0sky,foot=(),w=256):
    k=w/p.shape[0]; F=np.array(foot,float)*k; inn,out=edt(S0sky),edt(1-S0sky); sd=np.minimum(np.where(S0sky>0,inn,out),25)
    def loss(v,full=False):
        c=rot(m,v[0]*.1,v[1]*.1,v[2]*.1,v[3:6]*np.array([.6,.6,.4])); f=S.f*(1+.1*v[6]); a,z=S.ids(c,w,w,f); s=a==255; l=float((sd*(s!=(S0sky>0))).sum()/w)
        gr=(a==0); 
        for x,y in F:
            col=gr[:,int(x)]; y0=np.argmax(col) if col.any() else w; l+=.12*abs(y0-y)
        l+=.15*float((v[3:]**2).sum())
        return (l,c,f,a) if full else l
    best=None
    for r0 in (0,.4,.8,-.4):
        for p0 in (0,-.4,.4):
            r=minimize(loss,[0,p0,r0,0,0,0,0],method='Powell',options={'maxiter':12,'xtol':1e-3,'ftol':1e-4}); 
            if best is None or r.fun<best.fun: best=r
    return best.x,loss(best.x,True),loss(np.zeros(7))
