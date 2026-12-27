"""17 seconds, 24 a second. The number on the screen is the count of lights really lit in that frame."""
import sys,os,ctypes as C,numpy as np,cv2,json
sys.path.insert(0,'/home/claude/x/walk2'); os.environ.setdefault('OMP_NUM_THREADS','2')
from shapes import N,NP,GC,NC
L=C.CDLL('./liblights.so'); p_=lambda a:a.ctypes.data_as(C.c_void_p); F=C.c_float; W,H=1080,1920; FPS=24; NTH=int(os.environ['OMP_NUM_THREADS'])
gP,gC,nP,nC=[np.load(f'{k}.npy',mmap_mode='r') for k in('gP','gC','nP','nC')]; sP,sC=np.load('sP.npy',mmap_mode='r'),np.load('sC.npy',mmap_mode='r'); NS=N-NP
SC=float(os.environ.get('SCALE','1')); W,H=int(W*SC),int(H*SC)
# --- the person: recorded walk, his body drawn with 760,000 of the lights
from geo import Geo,proj as gproj,raster
G=Geo('/home/claude/x/walk2/geo.npz',parts=('coat','suit','shoes','hair','body')); _r=np.random.default_rng(5); _V=G.V[40]; _a=np.linalg.norm(np.cross(_V[G.T[:,1]]-_V[G.T[:,0]],_V[G.T[:,2]]-_V[G.T[:,0]]),axis=1); TI=_r.choice(len(G.T),NP,p=_a/_a.sum()); u=_r.random((NP,2)).astype(np.float32); s_=u.sum(1)>1; u[s_]=1-u[s_]; TR=G.T[TI]; PART=G.part[TI]
ang=np.pi/2-np.arctan2(G.dir[1],G.dir[0]); RZ=np.array([[np.cos(ang),-np.sin(ang),0],[np.sin(ang),np.cos(ang),0],[0,0,1]],np.float32); hp=G.j('Hips')@RZ.T
VNOW=None
def person(f):
    global VNOW
    """f: frame of the walk. He walks away from us to the door."""
    f=float(np.clip(f,0,len(G.V)-1)); i=int(f); k=f-i; V=G.V[i]*(1-k)+G.V[min(i+1,len(G.V)-1)]*k; V=(V@RZ.T).astype(np.float32); V[:,0]+=.78-hp[-1,0]; V[:,1]+=-1.35-hp[-1,1]; VNOW=V
    a,b,c=V[TR[:,0]],V[TR[:,1]],V[TR[:,2]]; P=a+(b-a)*u[:,:1]+(c-a)*u[:,1:]; n=np.cross(b-a,c-a); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); return P,n
def persontone(P,n,shop,cam):
    """dark body, bright only where the shop's light grazes him, and a thin cold outline"""
    vd=cam-P; vd/=np.linalg.norm(vd,axis=1,keepdims=True); fc=(n*vd).sum(1); g=1-np.abs(fc); front=(fc>-.02)|np.isin(PART,(0,)); L_=np.float32([.35,-.1,1.35])-P; L_/=np.linalg.norm(L_,axis=1,keepdims=True); d=np.abs((n*L_).sum(1))*(n[:,1]*np.sign((n*vd).sum(1))>-9); c=np.float32([70,120,175])[None]*(.07+1.5*g[:,None]**3)*(1-.72*shop)+np.float32([255,150,60])[None]*(shop*2.6*np.clip(g[:,None]-.45,0,1)**1.6*2.0); c*=front[:,None]; return np.concatenate([c.clip(0,255),np.zeros((len(c),1))],1).astype(np.uint8)
E5=lambda x:(lambda x:x*x*x*(x*(x*6-15)+10))(np.clip(x,0,1)); ramp=lambda t,a,b:E5((t-a)/(b-a))
def look(pos,at,roll=0.):
    pos,at=np.array(pos,float),np.array(at,float); f=at-pos; f/=np.linalg.norm(f); up=np.array([0,0,1.]) if abs(f[2])<.985 else np.array([0,1.,0]); r=np.cross(f,up); r/=np.linalg.norm(r); u_=np.cross(r,f); c,s=np.cos(roll),np.sin(roll); return np.r_[r*c+u_*s,u_*c-r*s,-f,pos].astype(np.float32)
T1,T2,T3,T4,TE=2.5,6.3,9.0,13.3,17.4                     # one | all | they fall | the street | the name
def mixc(a,b,k): return np.array(a,float)*(1-k)+np.array(b,float)*k
def cut(O,cam,f,k):
    """his body stands in front of the street: what is behind him goes dark"""
    if k<=0: return
    R=cam.reshape(4,3); m=np.stack([R[0],R[1],R[2],R[3]],1).astype(float); w,h=W//2,H//2; z,i,a,b=raster(gproj(VNOW,m,f,w,h),G.T,w,h); M=cv2.resize(cv2.GaussianBlur((i>=0).astype(np.float32),(0,0),.8),(W,H)); O[0]=O.sum(0)*(1-.93*k*M[...,None]); O[1:]=0
def camera(t):
    if t<T2:                                                  # from one light out to all of them
        k=ramp(t,T1-.25,T2-.3); d=.55*(33./.55)**k*(1-.05*np.sin(t*.6)*(1-k)); el=np.radians(8+46*k); az=np.radians(-60+34*ramp(t,0,T2+1)+t*1.6); pos=GC+d*np.array([np.cos(el)*np.sin(az),-np.cos(el)*np.cos(az),np.sin(el)]); return pos,GC+np.array([0,0,-.0])*k,np.radians(7*(1-k)),d
    p0,a0,r0,_=camera(T2-1e-6); st=lambda t:(np.array([1.25-1.05*ramp(t,8.6,13),-12.6+2.3*ramp(t,8.8,13.2),1.45+.35*ramp(t,9,13)]),np.array([.15,0,2.95-.45*ramp(t,9,13)]))
    if t<T4:
        k=ramp(t,T2-.0,T3); p1,a1=st(t); d0=(t-T2)*np.array([.22,.1,0]); pos=mixc(p0+d0,p1,k); at=mixc(a0,a1,ramp(t,T2-.1,T3-.25)); return pos,at,r0*(1-k),np.linalg.norm(pos-at)*1.0
    p1,a1=st(T4); k=ramp(t,T4+.15,15.3); p2=NC+np.array([0,-10.4+.7*ramp(t,14.4,TE+1.5),.15]); pos=mixc(p1,p2,k); at=mixc(a1,NC+np.array([0,0,-.05]),ramp(t,T4+.1,15.0)); return pos,at,0.,np.linalg.norm(pos-at)
WALKF=lambda t:(t-9.35)*24                                    # real speed
def draw(t):
    pos,at,roll,foc=camera(t); cam=look(pos,at,roll); O=np.zeros((NTH,H,W,3),np.float32); g=lambda **k:np.array([k.get(f'g{i}',k.get('d',0.)) for i in range(256)],np.float32); f=1.25; one=1.; px=(W*H)/(1080*1920)
    def go(n0,n1,A,B,CA,CB,GA,GB,k,spread,swirl,ap,mr,pw):
        GA,GB=np.ascontiguousarray(GA,dtype=np.float32),np.ascontiguousarray(GB,dtype=np.float32)
        L.lights(C.c_long(n0),C.c_long(n1),p_(A),p_(B),p_(CA),p_(CB),p_(GA),p_(GB),F(k),F(spread),F(swirl),F(t),p_(cam),F(f),W,H,F(foc),F(ap),F(mr*SC),F(pw*px),p_(O))
    shop=ramp(t,11.75,12.35); gs=np.full(256,.0,np.float32); gs[1]=.62; gs[7]=.9; gs[8]=.42; gs[2]=.006+4.6*shop; gs[9]=1.
    for j,q in((3,12.35),(4,12.55),(5,12.75),(6,12.85)): gs[j]=.005+3.0*ramp(t,q,q+.35)
    for j in range(6): gs[10+j]=.008+(2.6 if j%3 else .4)*ramp(t,12.3+j*.14,12.7+j*.14)
    for j in range(8): gs[20+j]=.10+1.9*ramp(t,12.05+j*.05,12.4+j*.05)
    gs[7]=.5+.9*ramp(t,12.2,12.6); gs[8]=.25+.5*ramp(t,12.2,12.6)
    lit=N; zero=np.zeros(256,np.float32); ones=np.ones(256,np.float32)
    if t<T2+.0:
        k=ramp(t,T1-.05,5.55); lit=1 if t<T1 else int(min(N,round(np.exp(np.log(N)*k**.62)))); pw=3.0e-2*np.clip((26/foc)**1.15,1,60); go(1,lit,gP,gP,gC,gC,ones,ones,0.,.5,0.,.0045*(1-.6*k),26,pw)
    elif t<T4:
        k=(t-T2)/(T3+.5-T2); go(0,NS,gP,sP,gC,sC,ones,gs,min(k,1.),.55,1.9 if k<1 else 0,.0028,14,3.0e-2*(1-ramp(t,T2,T3))+.10*ramp(t,T2,T3))
        if t<9.2: go(NS,N,gP,gP,gC,gC,ones*(1-ramp(t,8.0,9.0)),ones,0.,.5,0.,.003,14,3.0e-2)
        kf=WALKF(t); P,n=person(kf); vis=ramp(t,8.7,9.7); c=persontone(P,n,shop,pos.astype(np.float32)); P=np.ascontiguousarray(P.astype(np.float32)); cut(O,cam,f,vis); go(0,NP,P,P,c,c,ones*vis,ones,0.,.5,0.,.0028,14,.10)
    else:
        k=(t-T4)/(15.5-T4); gn=np.zeros(256,np.float32); gn[1]=.55; gn[2]=1.; gn[3]=.8; go(0,NS,sP,nP,sC,nC,gs,gn,min(k,1.),.60,.42 if k<1 else 0,.0022,10,(.10*(1-ramp(t,13.6,15.4))+.036*ramp(t,13.6,15.4))*(1+2.2*ramp(t,13.5,14.0)*(1-ramp(t,14.3,15.3))))
        if t<14.6:
            P,n=person(WALKF(t)); c=persontone(P,n,1.,pos.astype(np.float32)); P=np.ascontiguousarray(P.astype(np.float32)); cut(O,cam,f,1-ramp(t,13.5,13.9)); go(0,NP,P,P,c,c,ones*(1-ramp(t,13.6,14.5)),ones,0.,.5,0.,.0024,14,.10)
    I=O.sum(0); del O
    # the first light is one light: big, warm, breathing
    if t<5.2:
        d=GC-pos; R=cam.reshape(4,3); Z=-(d@R[2]); x=W/2+(d@R[0])*f*H/Z; y=H/2-(d@R[1])*f*H/Z; b=(.55+.45*ramp(t,.15,1.0))*(1+.10*np.sin(t*5.2)+.05*np.sin(t*13))*ramp(t,.05,.7)*(1-ramp(t,3.3,4.9)); s=np.clip(.62/Z,0.02,1)
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); q=np.sqrt((xx-x)**2+(yy-y)**2)/H; for_=np.exp(-(q/(.0062*s))**2)*3.2+.11*np.exp(-q/(.030*s))+.022*np.exp(-q/(.13*s)); ray=np.exp(-np.abs(yy-y)/H/(.0011))*np.exp(-np.abs(xx-x)/H/(.075*s))*.20; I+=(for_+ray)[...,None]*np.float32([1.,.70,.40])*b
    # film: glow, soft shoulder, grain
    sm=cv2.resize(I,(W//4,H//4),interpolation=cv2.INTER_AREA); hi=np.clip(sm-.35,0,None); gl=cv2.GaussianBlur(hi,(0,0),3*SC)*.35+cv2.GaussianBlur(np.minimum(hi,3),(0,0),14*SC)*.34+cv2.GaussianBlur(np.minimum(hi,3),(0,0),42*SC)*.26+cv2.resize(cv2.GaussianBlur(cv2.resize(sm,(W//16,H//16),interpolation=cv2.INTER_AREA),(0,0),9*SC),(W//4,H//4))*.16; I=I+cv2.resize(gl,(W,H),interpolation=cv2.INTER_LINEAR)
    I=1-np.exp(-I*1.35); m=I.mean(2,keepdims=True); I=m+(I-m)*1.42; I=np.clip(I,0,1)**(1/2.05); yy=np.linspace(-1,1,H)[:,None,None]; xx=np.linspace(-1,1,W)[None,:,None]; I*=1-.22*np.clip(xx*xx*.5+yy*yy*.6-.2,0,1); base=np.float32([.010,.016,.026]); I=base+(1-base)*I
    return (I[...,::-1]*255).clip(0,255).astype(np.uint8),lit
if __name__=='__main__' and sys.argv[1]!='render':
    import time; R=[]
    for t in map(float,sys.argv[1].split(',')): t0=time.time(); o,n=draw(t); print(t,n,round(time.time()-t0,1),'s'); R.append(cv2.resize(o,(360,640),interpolation=cv2.INTER_AREA))
    cv2.imwrite('/tmp/g.jpg',np.hstack(R))
if __name__=='__main__' and sys.argv[1]=='render':
    import subprocess; sys.path.insert(0,'/home/claude/videostar/versions/V45'); from director import picture as VP
    a,b=int(sys.argv[2]),int(sys.argv[3]); pr=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','9','-pix_fmt','yuv420p',sys.argv[4]],stdin=subprocess.PIPE)
    dig={}                                                       # each digit in a cell of its own, so the number does not dance
    def cell(ch):
        if ch not in dig: e=VP.lettering(ch,W,H,.058,'#ffe2b8',0.); c=W//2; r=int(.034*W); dig[ch]=e[:,c-2*r:c+2*r]
        return dig[ch]
    for i in range(a,b):
        o,n=draw(i/24); t=i/24; al=float(ramp(t,2.75,3.1)*(1-ramp(t,6.55,7.0)))
        dk=float(ramp(t,9.8,10.3)*(1-ramp(t,12.7,13.1)))
        if dk>0: y_=np.linspace(0,1,H)[:,None,None]; o=(o*(1-.80*dk*np.clip((.205-y_)/.07,0,1))).astype(np.uint8)      # quiet sky behind the words
        if al>0:
            s=f'{n:,}'; cw=[.0330 if c==',' else .0690 for c in s]; x=.5-sum(cw)/2; yc=int(.795*H)
            for c,w_ in zip(s,cw):
                e=cell(c); cx=int((x+w_/2)*W); h_,ww=e.shape[:2]; x0=cx-ww//2; y0=yc-h_//2; q=o[y0:y0+h_,x0:x0+ww].astype(np.float32); m=e[...,3:].astype(np.float32)/255*al; o[y0:y0+h_,x0:x0+ww]=(q*(1-m)+e[...,:3]*m).astype(np.uint8); x+=w_
        pr.stdin.write(o.tobytes())
    pr.stdin.close(); pr.wait()
