"""Where the 12,575,680 lights stand in each picture."""
import numpy as np,cv2,os
N=12_575_680; rng=np.random.default_rng(8)
GC=np.array([0,0,19.]); NC=np.array([0,0,19.])
def galaxy():
    n=N; u=rng.random(n).astype(np.float32); arm=rng.integers(0,8,n); bulge=rng.random(n)<.16; r=np.where(bulge,.62*np.sqrt(rng.chisquare(2,n)),.55+np.minimum(rng.gamma(2.3,1.75,n),13+3*u)); sw=1.55*np.log(r+.6); w=rng.normal(0,.12,n)*(1+rng.random(n)**6*5)
    a=arm*np.pi/4+sw+np.where(bulge,rng.random(n)*6.283,w); z=rng.normal(0,1,n)*np.where(bulge,.42*np.exp(-r/1.6),.10+.018*r); p=np.stack([r*np.cos(a),r*np.sin(a),z],1).astype(np.float32); p[0]=0
    o=np.argsort((p**2).sum(1)*rng.lognormal(0,.75,n)); o=np.r_[0,o[o!=0]]; p=p[o]; r=np.linalg.norm(p,axis=1); k=np.clip(r/7.5,0,1)[:,None]; c=np.float32([255,196,120])*(1-k)+np.float32([70,150,205])*k; pink=rng.random(n)<.05; c[pink]=[255,120,90]; c*=(.35+rng.random((n,1))**3*1.3); p+=GC.astype(np.float32)
    return p,np.concatenate([c.clip(0,255),np.zeros((n,1))],1).astype(np.uint8)
class Pen:
    def __init__(s): s.q=[]
    def rect(s,o,u,v,col,dens=1.,g=1,jit=.0): s.q.append((np.array(o,float),np.array(u,float),np.array(v,float),col,np.linalg.norm(np.cross(u,v))*dens,g,jit))
    def line(s,a,b,col,dens=1.,g=1,th=.012): a,b=np.array(a,float),np.array(b,float); s.q.append((a,b-a,None,col,np.linalg.norm(b-a)*dens,g,th))
    def frame(s,x0,x1,z0,z1,y,col,dens=1.,g=1,th=.012):
        for a,b in(((x0,y,z0),(x1,y,z0)),((x1,y,z0),(x1,y,z1)),((x1,y,z1),(x0,y,z1)),((x0,y,z1),(x0,y,z0))): s.line(a,b,col,dens,g,th)
    def box(s,x0,x1,y0,y1,z0,z1,col,edge,de=.35,dd=.35,g=1):
        s.rect((x0,y0,z0),(x1-x0,0,0),(0,0,z1-z0),col,dd,g); s.rect((x0,y0,z0),(0,y1-y0,0),(0,0,z1-z0),col,dd*.7,g); s.rect((x1,y0,z0),(0,y1-y0,0),(0,0,z1-z0),col,dd*.7,g); s.rect((x0,y0,z1),(x1-x0,0,0),(0,y1-y0,0),col,dd*.8,g); s.frame(x0,x1,z0,z1,y0,edge,de,g)
    def points(s,n):
        w=np.array([q[4] for q in s.q]); c=np.floor(w/w.sum()*n).astype(int); c[np.argmax(c)]+=n-c.sum(); P=np.empty((n,3),np.float32); C=np.empty((n,4),np.uint8); k=0
        for (o,u,v,col,_,g,j),m in zip(s.q,c):
            a=rng.random((m,1)); P[k:k+m]=o+u*a+(v*rng.random((m,1)) if v is not None else rng.normal(0,j,(m,3))); 
            if v is not None and j: P[k:k+m]+=rng.normal(0,j,(m,3))
            C[k:k+m,:3]=(np.array(col)*(.45+1.1*rng.random((m,1))**2)).clip(0,255); C[k:k+m,3]=g; k+=m
        return P,C
WALL,EDGE,WARM,HOT,COLD=(30,56,92),(84,140,190),(255,138,44),(255,178,92),(58,106,156)
def shop(p,x0,x1,h,g,door=.62,floors=2,main=False,y=0.):
    """one house: shop below, rooms above. Group g: everything that is lit when the shop opens."""
    W=x1-x0; p.box(x0,x1,y,y+5,0,h,WALL,EDGE,.9,.30)
    dx=x0+W*door; dw=.95 if main else .8; wx0,wx1=x0+.28,dx-.18; zt=2.55 if main else 2.35
    p.frame(wx0,wx1,.55,zt,y-.02,EDGE,1.1); p.frame(dx,dx+dw,.03,zt,y-.02,EDGE,1.2); p.line(((wx0+wx1)/2,y-.02,.55),((wx0+wx1)/2,y-.02,zt),EDGE,.9); p.line((dx+dw-.12,y-.05,1.05),(dx+dw-.12,y-.05,1.3),HOT,1.6)
    p.rect((wx0,y+.03,.55),(wx1-wx0,0,0),(0,0,zt-.55),WARM,8.5 if main else 3.2,g); p.rect((dx+.05,y+.03,.05),(dw-.1,0,0),(0,0,zt-.1),HOT,8.5 if main else 3.2,g)
    p.rect((wx0-.1,y-.04,.012),(wx1-wx0+.2,0,0),(0,-2.6 if main else -1.6,0),WARM,1.7,g,.01); p.rect((dx-.05,y-.04,.012),(dw+.1,0,0),(0,-3.6 if main else -1.8,0),HOT,2.0,g,.01)      # light on the ground
    for z in(.95,1.45,1.95): p.line((wx0+.08,y+.02,z),(wx1-.08,y+.02,z),(60,30,14),.0,g)
    for i in range(int((wx1-wx0)/.27)):                                  # things on the shelves, dark against the light
        for z in(.98,1.48,1.98):
            q=rng.random()
            if q<.75: X=wx0+.14+i*.27; H=.16+.2*rng.random(); p.frame(X,X+.16,z,z+H,y-.01,(255,96,30) if q<.4 else (70,200,180),1.0,g,.006)
    a=zt+.12; n=int(W/.32)                                                 # striped awning
    for i in range(n): X=x0+.12+i*(W-.24)/n; w=(W-.24)/n; p.rect((X,y,a+.55),(w,0,0),(0,-1.05,-.45),(226,120,70) if i%2 else (60,86,110),.9 if main else .55,1); p.rect((X,y-1.05,a+.10),(w,0,0),(0,0,-.16),(226,120,70) if i%2 else (60,86,110),.8,1)
    p.line((x0+.12,y-1.05,a+.1),(x1-.12,y-1.05,a+.1),EDGE,1.)
    p.frame(x0+.35,x1-.35,a+.68,a+1.14,y-.05,EDGE,.9); p.rect((x0+.4,y-.05,a+.72),(W-.8,0,0),(0,0,.38),HOT if main else WARM,3.0 if main else 1.2,g)
    z=a+1.55; k=0
    while z+1.3<h:
        for j in range(2 if W<3.4 else 3):
            m=2 if W<3.4 else 3; X=x0+W*(j+.5)/m-.38; p.frame(X,X+.76,z,z+1.15,y-.02,EDGE,.9); p.line((X+.38,y-.02,z),(X+.38,y-.02,z+1.15),EDGE,.6); p.rect((X+.03,y+.02,z+.03),(.70,0,0),(0,0,1.09),WARM,2.6,10+(j*7+k*5+int(abs(x0)*3))%6)
        z+=1.95; k+=1
    p.line((x0,y-.1,h),(x1,y-.1,h),EDGE,1.4,1,.03)
def street():
    p=Pen(); shop(p,-2.45,2.15,6.6,2,main=True); shop(p,-6.2,-2.55,7.9,3,y=.12); shop(p,2.25,5.7,5.9,4,y=.08); shop(p,-10.2,-6.3,6.4,5); shop(p,5.8,9.8,7.4,6,y=.1)
    for i in range(-14,15): p.line((i*.9,-.0,.004),(i*.9*1.0,-3.0,.004),COLD,.28)
    for y in(-.75,-1.5,-2.25): p.line((-12,y,.004),(12,y,.004),COLD,.26)
    p.line((-12,-3.02,.0),(12,-3.02,.0),EDGE,1.0,1,.02); p.line((-12,-3.05,-.12),(12,-3.05,-.12),EDGE,.7,1,.02); p.rect((-12,-3.05,-.12),(24,0,0),(0,-13,0),(30,46,66),.11,1,.012)
    for x in(-3.6,3.7):                                                 # street lamps
        p.line((x,-2.7,0),(x,-2.7,3.5),EDGE,1.6,1,.025); p.line((x,-2.7,3.5),(x+.0,-3.2,3.65),EDGE,1.4,1,.02); a=rng.random(1); p.q.append((np.array([x,-3.25,3.55]),np.zeros(3),None,HOT,.9,7,.07)); p.q.append((np.array([x,-3.25,.0]),np.zeros(3),None,WARM,.8,8,0))
    for y0,z0,sag,xa,xb in((-1.9,4.6,.55,-9,9),(-4.6,5.3,.8,-9,9)):       # strings of bulbs over the street
        X=np.linspace(xa,xb,61); Zc=z0-sag*np.sin((X-xa)/(xb-xa)*np.pi*3)**2*1.0
        for i in range(60): p.line((X[i],y0+.25*np.sin(X[i]*.4),Zc[i]),(X[i+1],y0+.25*np.sin(X[i+1]*.4),Zc[i+1]),EDGE,.35,1,.006)
        for i in range(0,61,2): p.q.append((np.array([X[i],y0+.25*np.sin(X[i]*.4),Zc[i]-.07]),np.zeros(3),None,HOT,.20,20+(i//2)%8,.030))
    def branch(o,d,l,k):                                                 # a small tree by the kerb
        e=o+d*l; p.line(o,e,(150,120,96),1.0,1,.012*k+.006)
        if k==0: p.q.append((e,np.zeros(3),None,(110,200,150),.42,1,.17)); return
        for _ in range(3): q=d+rng.normal(0,.42,3); q[2]=abs(q[2])+.15; branch(e,q/np.linalg.norm(q),l*.74,k-1)
    branch(np.array([-2.75,-2.3,0.]),np.array([.02,0,1.]),1.15,4)
    for x,y in((4.35,-2.4),): branch(np.array([x,y,0.]),np.array([-.02,0,1.]),1.0,4)
    ns=70; S=np.stack([rng.uniform(-22,22,420),rng.uniform(8,30,420),rng.uniform(7,30,420)],1)
    for q in S: p.q.append((q,np.zeros(3),None,(170,205,240),.05*rng.random()**3+.012,9,.012))
    for x in(-2.0,1.95): p.box(x-.2,x+.2,-.62,-.25,0,.42,(110,60,36),(200,120,70),.8,.8); [p.line((x,-.43,.42),(x+rng.normal(0,.22),-.43+rng.normal(0,.2),.75+.35*rng.random()),(90,190,120),.7,1,.012) for _ in range(16)]
    P,C=p.points(N-NP); m=C[:,3]==8; k=m.sum(); r=np.abs(rng.normal(0,1.15,k)); a=rng.random(k)*6.283; P[m]=np.stack([np.where(P[m][:,0]<0,-3.6,3.7)+r*np.cos(a),-3.25+r*np.sin(a),np.full(k,.006)],1); return P,C
NP=760_000                                                                   # lights that are the person
def name(font='/home/claude/x/aidal/Poppins-Bold.ttf'):
    from PIL import Image,ImageDraw,ImageFont
    f=ImageFont.truetype(font,600); im=Image.new('L',(2600,900),0); d=ImageDraw.Draw(im); x=100
    for ch in 'AIDAL': d.text((x,120),ch,font=f,fill=255); x+=d.textlength(ch,font=f)+58
    a=np.array(im); ys,xs=np.where(a>128); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); S=3.75/(x1-x0); ed=cv2.dilate(a,np.ones((9,9)))-cv2.erode(a,np.ones((9,9))); ey,ex=np.where(ed>128); n=N; m1=int(n*.44); m2=int(n*.30); m3=n-m1-m2
    i=rng.integers(0,len(xs),m1); j=rng.integers(0,len(ex),m2); X=np.r_[xs[i]+rng.random(m1),ex[j]+rng.random(m2)]; Y=np.r_[ys[i]+rng.random(m1),ey[j]+rng.random(m2)]; P=np.stack([(X-(x0+x1)/2)*S,rng.normal(0,.05,m1+m2),-(Y-(y0+y1)/2)*S],1)
    r=2.2+9*rng.random(m3)**.8; th=rng.random(m3)*6.283; Q=np.stack([r*np.cos(th)*1.0,2.5+rng.random(m3)*9,r*np.sin(th)*1.15],1); s=rng.random(m3)<.5; Q[s]=np.stack([rng.normal(0,2.6,s.sum()),rng.normal(.4,.8,s.sum()),-1.2+rng.normal(0,.34,s.sum())*(1+rng.random(s.sum())**4*3)],1)
    P=np.r_[P,Q].astype(np.float32); C=np.empty((n,4),np.uint8); C[:,3]=1; k=(X-(x0))/(x1-x0); c=np.float32([255,158,78])[None]*(1-k[:,None])+np.float32([255,202,150])[None]*k[:,None]; C[:m1+m2,:3]=(c*(.4+rng.random((m1+m2,1)))).clip(0,255); C[m1:m1+m2,3]=2; C[m1+m2:,:3]=(np.float32([84,140,190])*(.3+rng.random((m3,1)))).clip(0,255); C[m1+m2:,3]=3
    o=rng.permutation(n); P,C=P[o],C[o]; return P+NC.astype(np.float32),C
if __name__=='__main__':
    P,C=galaxy(); np.save('gP.npy',P); np.save('gC.npy',C); P,C=street(); o=rng.permutation(len(P)); np.save('sP.npy',P[o]); np.save('sC.npy',C[o]); P,C=name(); np.save('nP.npy',P); np.save('nC.npy',C); print('shapes ready')
