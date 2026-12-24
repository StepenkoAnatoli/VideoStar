import cv2,numpy as np,math,os,sys,storm,cut,look,papers,caps
W,H=1097,1920; S=W/768; FPS=24; END=28.4; F0=2160*S; CX,CY=380*S,560*S; MAN=2.0
cl=lambda x,a=0.,b=1.:max(a,min(b,x))
def ss(t,a,b): u=cl((t-a)/(b-a)); return u*u*(3-2*u)
CUT=dict(s1=0,own1=3.0,s2=5.55,s3=9.0,s5=16.6,s6=20.6)
_dep=None
def depth(im):
    global _dep
    if _dep is None:
        import onnxruntime as ort; _dep=ort.InferenceSession('/home/claude/x/up/depth_anything_v2_vits.onnx',providers=["CPUExecutionProvider"])
    x=(cv2.resize(im,(518,518),interpolation=cv2.INTER_AREA)[...,::-1]/255.-[.485,.456,.406])/[.229,.224,.225]
    return cv2.resize(_dep.run(None,{_dep.get_inputs()[0].name:x.transpose(2,0,1)[None].astype(np.float32)})[0].reshape(518,518),(W//4,H//4))
class Pic:
    """A painting with its distance map, cut-out and closed-eye version"""
    def __init__(s,n,closed=None,far=3.1,box=None):
        c=f'cache_{n}.npz'; im=cv2.imread(f'pic/{n}.png'); s.im=cv2.resize(cv2.bilateralFilter(im,5,9,2),(W,H),interpolation=cv2.INTER_CUBIC)
        if os.path.exists(c): z=np.load(c); s.m,d=z['m'],z['d']
        else: m=cut.cut(im); s.m=(cv2.resize(m,(W,H))*255).astype(np.uint8); d=depth(im); np.savez_compressed(c,m=s.m,d=d)
        mm=cv2.resize(s.m,(W//4,H//4))/255.; man=np.median(d[(mm>.9)&(np.arange(H//4)[:,None]<H//4*.7)]); lo=np.percentile(d,4)
        iz=1/far+(d-lo)/(man-lo)*(1/MAN-1/far); iz=np.clip(iz,1/6,1/1.05).astype(np.float32); y=np.arange(H//4,dtype=np.float32)[:,None]*4/S; iz=np.minimum(iz,1/MAN+.24*np.clip((y-1060)/284,0,1)**1.3); s.iz=cv2.GaussianBlur(cv2.dilate(iz,np.ones((5,5))),(0,0),4)
        s.near=cv2.GaussianBlur(cv2.dilate(mm.astype(np.float32),np.ones((9,9))),(0,0),5); s.closed=None
        if closed and os.path.exists(f'pic/{closed}.png'):
            q=cv2.resize(cv2.bilateralFilter(cv2.imread(f'pic/{closed}.png'),5,9,2),(W,H),interpolation=cv2.INTER_CUBIC); x,y,rx,ry=box; Y,X=np.mgrid[0:H,0:W].astype(np.float32)
            a=np.clip(1.6-1.6*((X/S-x)**2/rx**2+(Y/S-y)**2/ry**2),0,1); s.closed=(q,a)
    def face(s,k):
        if s.closed is None or k<=0: return s.im
        q,a=s.closed; a=(a*k)[...,None]; return (s.im*(1-a)+q*a).astype(np.uint8)
gy,gx=np.mgrid[0:H//4,0:W//4].astype(np.float32); gx=gx*4+1.5; gy=gy*4+1.5
def shoot(p,img,dz,dx,dy,life=None):
    """Move a real camera through the painting: near things move more than far ones"""
    sx,sy=gx.copy(),gy.copy(); fx,fy=F0*dx,F0*dy
    for _ in range(4):
        iz=cv2.remap(p.iz,sx/4-.375,sy/4-.375,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        k=1/(1-dz*iz); sx=CX+(gx-CX)/k+fx*(iz-1/MAN); sy=CY+(gy-CY)/k+fy*(iz-1/MAN)
    if life is not None: a,b=life(p,sx,sy); sx=sx-a; sy=sy-b
    mx,my=[cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR) for m in(sx,sy)]
    o=cv2.remap(np.dstack([img,p.m]),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); return o[...,:3],o[...,3].astype(np.float32)/255
def breathe(t,amp=1.6,sway=1.2,y0=1000,c=(380,760)):
    def f(p,x,y):
        n=cv2.remap(p.near,x/4-.375,y/4-.375,cv2.INTER_LINEAR); u=np.clip((y0-y/S)/600,0,1); b=math.sin(t*1.9)
        ch=np.exp(-((x/S-c[0])/170)**2-((y/S-c[1])/150)**2)
        return S*n*(sway*u*math.sin(t*.83+1)+ch*amp*.5*b*(x/S-c[0])/170),S*n*(-amp*b*np.exp(-((y/S-c[1]+60)/170)**2)-.5*amp*b*np.clip((c[1]-y/S)/300,0,1))
    return f
def shaken(t):
    q=breathe(t,2.6,0)
    def f(p,x,y):
        a,b=q(p,x,y); n=cv2.remap(p.near,x/4-.375,y/4-.375,cv2.INTER_LINEAR); u=np.clip((1000-y/S)/520,0,1); X,Y=x/S,y/S
        a+=S*n*u*(5*math.sin(t*2.6)+1.3*math.sin(t*9.1)); b+=S*n*u*(2.2*math.sin(t*3.3+1))
        hair=np.exp(-((X-375)/105)**2-((Y-385)/48)**2); a+=S*hair*4.5*np.sin(t*13+Y*.05+X*.03); b+=S*hair*3*np.sin(t*11+X*.06)
        sl=np.exp(-((X-560)/110)**2-((Y-700)/90)**2)+np.exp(-((X-180)/90)**2-((Y-700)/90)**2); a+=S*sl*2.6*np.sin(t*15+Y*.07); b+=S*sl*1.6*np.sin(t*12+X*.06); return a,b
    return f
def push(t):
    q=breathe(t,1.4,.8,c=(330,760)); g=-13*(1-ss(t,18.75,19.22))+3.5*math.exp(-((t-19.36)/.09)**2)-2.2*ss(t,19.45,19.9)
    def f(p,x,y):
        a,b=q(p,x,y); X,Y=x/S,y/S; r=np.clip((X-430)/170,0,1); r=r*r*(3-2*r); d=(Y-(735-(X-430)*.70))/75; e=r*np.exp(-np.clip(np.abs(d)-.75,0,None)**2*5); return a+S*g*e,b-S*g*.55*e
    return f
def wheel(t): return breathe(t,1.6,1.1)
_w=[]
def spin(im,t):
    """The wheel and the pot turn: faint streaks of wet clay that travel round, more on the disc's edge"""
    if not _w:
        r=np.random.default_rng(2); T=cv2.GaussianBlur(np.tile(r.normal(0,1,(64,512)).astype(np.float32),(1,3)),(0,0),24,sigmaY=.75)[:,512:1024]; T/=T.std(); Y,X=np.mgrid[780:1300,60:690].astype(np.float32)
        a,b=(X-370)/278,(Y-1112)/112; R=np.hypot(a,b); th=np.arctan2(b,a)/(2*math.pi)*512; disc=np.clip((1.0-R)/.06,0,1)*np.clip((Y-1078+60*(np.abs(X-375)>118))/16,0,1)
        w=88+40*np.clip(1-((Y-985)/95)**2,0,1); s=np.clip((X-375)/w,-1,1); ph=np.arcsin(s*.98)/(2*math.pi)*512; pot=np.clip((1-np.abs((X-375)/w))/.08,0,1)*np.clip((Y-872)/14,0,1)*np.clip((1072-Y)/14,0,1); pot*=1-np.clip((960-Y)/20,0,1)*np.clip((np.abs(X-375)-52)/12,0,1); disc*=1-pot
        _w.extend([T,th,R*60,ph,(Y-850)/4,disc,pot])
    T,th,rr,ph,py,disc,pot=_w; k=t*512*1.15; f=lambda u,v:cv2.remap(T,np.mod(u,511).astype(np.float32),np.mod(v,63).astype(np.float32),cv2.INTER_LINEAR)
    g=1+disc*.042*f(th-k,rr)+pot*.030*f(ph-k+py*2,py); g=cv2.resize(g,(int(630*S),int(520*S))); x,y=int(60*S),int(780*S); o=im.copy(); q=o[y:y+g.shape[0],x:x+g.shape[1]]; o[y:y+g.shape[0],x:x+g.shape[1]]=np.clip(q*g[...,None],0,255).astype(np.uint8); return o
# ---- the papers
rng=np.random.default_rng(5); P=[storm.Paper(i,rng) for i in range(120)]
WORD=[3.40,4.05,4.68,5.26]                                  # Orders, Bills, Staff, Customers
for i,p in enumerate(P):
    p.i=i; n=i//4; p.w0,p.h0=p.w,p.h; p.born=WORD[p.k]-.32+(0 if n<4 else .10*(n-3)+.02*(i%7)); p.side=rng.choice([-1,1])
def turn(t):
    """The wind: rises, blows, and stops dead"""
    if t<CUT['s3']: u=max(0,t-3); return 1.2+.70*u+.065*u*u
    T=t-CUT['s3']; D=.62; v=1.7; return 9.4-v*D/3*(1-min(T/D,1))**3+.012*max(0,T-D)
FACE=None
def frozen(p):
    q=p.storm(9.4)[0]; X,Y=380+2160*q[0]/q[2],560+2160*q[1]/q[2]; r=2160*max(p.w0,p.h0)/q[2]; return not(q[2]<=2 and 245-r<X<515+r and 330-r<Y<640+r)
OK={p.i for p in P if frozen(p)}; BIG=next(p.i for p in P if p.k==1 and p.i%24==5 and p.i in OK)
def low(p,q):
    lim=(955-560)/2160*q[2]-max(p.w,p.h)*.80; q=q.copy(); 
    if q[1]>lim-.12: q[1]=lim-.12*math.exp(-(q[1]-lim+.12)/.12)
    return q
def clear(q,p,k=1.):
    r=2160*max(p.w,p.h)/q[2]; X,Y=2160*q[0]/q[2],2160*q[1]/q[2]+80; d=math.hypot(X/(95+r*.8),Y/(125+r*.85))
    if d<1: g=1+(1/max(d,.05)-1)*k; return np.array([X*g/2160*q[2],(Y*g-80)/2160*q[2],q[2]])
    return q
def pose(p,t):
    p.w,p.h=p.w0,p.h0; T=turn(t); q,a,b=p.storm(T); q=low(p,q)
    if t<CUT['s3']:
        u=cl((t-p.born)/.95); e=1-(1-u)**3; q=q*np.array([1+(1-e)*3.2,1,1]); q[0]+=(1-e)*1.5*p.side; q[1]-=(1-e)*.35
        if q[2]<1.42: q[2]=1.42-(1.42-q[2])*.22
        if q[2]<2.3 and t>5.4: q=clear(q,p,.92*cl((2.3-q[2])/.3))
        if t<p.born: q=np.array([9,0,2.]); 
        return q,a*(1+(1-e)*1.5),b
    if p.i==BIG: q=np.array([(655-380)/2160*1.34,(770-560)/2160*1.34,1.34])+(q-p.storm(9.4)[0])*.6; a=np.array([.12,-.28,.10])+(a-p.storm(9.4)[1])*.6; b=.5
    elif p.i not in OK: q=np.array([p.side*1.6,q[1],2.1])
    n=p.i//4; s0=13.15+.13*(p.k*1.0)+.03*n; u=cl((t-s0)/1.5)
    if u>0:
        e=u*u*u*(u*(6*u-15)+10); q1,a1=look.slot(p,p.i); q1=np.asarray(q1,float); a1=np.asarray(a1,float); k=1+(look.SC[p.k]-1)*e; p.w=p.w0*k; p.h=p.h0*k
        bob=.0022*math.sin(t*1.3+p.k*1.7+(n%5))*e; q=q*(1-e)+q1*e+np.array([0,-.10*math.sin(math.pi*e)+bob,-.10*math.sin(math.pi*e)]); a=a*(1-e)+a1*e+np.array([.35*math.sin(math.pi*e)*p.side,0,0]); b=b*(1-e)+.08*e
        if q[2]<2.4:                                   # never across his face
            r=2160*max(p.w,p.h)/q[2]; X,Y=2160*q[0]/q[2],2160*q[1]/q[2]+80; d=math.hypot(X/(95+r*.85),Y/(125+r*.9))
            if d<1: g=1+(1/max(d,.05)-1)*cl((2.4-q[2])/.3); q=np.array([X*g/2160*q[2],(Y*g-80)/2160*q[2],q[2]])
    return q,a,b
def show(p,t):
    if p.i//4>=(16 if t<CUT['s3'] else 13): return False
    if t<CUT['s3']: return t>=p.born
    if t<13.1: return p.i in OK
    if t>15.9: return p.i//4<(3,2,2,5)[p.k] or p.k==1 and p.i//4<1
    return True
def lay(t,cam,n=8,shut=.5,L=None,ps=pose):
    dz,dx,dy=cam; L=L or [p for p in P if show(p,t)]
    def f(p,u):
        q,a,b=ps(p,u); return q+np.array([-dx,-dy,-dz])+np.array([dx/MAN*q[2],dy/MAN*q[2],0]),a,b
    return storm.layer(L,f,np.linspace(t,t+shut/FPS,n),W,H,(F0,CX,CY,(-.45,-.3,.84),1.0),MAN-dz)
# ---- light
def mix(a,b,k): return [x+(y-x)*k for x,y in zip(a,b)]
WARM=[.88,.99,1.08,1.02,1.05,1.04]; MORN=[.93,1,1.04,1.02,1.05,1.04]; COLD=[1.08,.98,.90,.82,.78,1.10]; STILL=[1.02,1,.97,.88,.85,1.05]
def gr(o,g): return look.grade(o,g[:3],g[3],g[4],g[5])
mot=np.random.default_rng(9).uniform(0,1,(130,6))
def dust(o,t,amt,sp=1.0):
    d=np.zeros((H//2,W//2),np.float32)
    for a,b,c,e,f,g in mot:
        x=(a+sp*.012*t*(c-.3)+.02*math.sin(t*.5+f*6))%1; y=(b-sp*.010*t*(e+.2)+.015*math.sin(t*.37+g*6))%1; r=1+2.6*c**3; cv2.circle(d,(int(x*W/2*8),int(y*H/2*8)),int(r*8),(.25+.75*e)*(.5+.5*math.sin(t*(1+f)+g*6))/(1+r*.5),-1,cv2.LINE_AA,3)
    d=cv2.resize(cv2.GaussianBlur(d,(0,0),1.1),(W,H)); l=cv2.resize(cv2.GaussianBlur(cv2.resize(look.lum(o),(W//8,H//8)),(0,0),14),(W,H)); return o+(d*np.clip(l-35,0,150)*amt/70*55)[...,None]*np.float32([.72,.92,1.0])
def sweep(t):
    """Aidal's light: comes from above, passes through the storm, leaves everything warm behind it"""
    d=np.sqrt(((gx/W-.52)*.62)**2+((gy/H+.05))**2); r=-.1+1.55*ss(t,12.55,14.9); on=np.clip((r-d)/.30,0,1); on=on*on*(3-2*on); band=np.exp(-((d-r+.10)/.12)**2)*ss(t,12.55,12.9)*(1-ss(t,14.2,15.1)); return cv2.resize(on,(W,H))[...,None],cv2.resize(band,(W,H))[...,None]
def cam(t):
    h=lambda a:math.sin(t*.71+a)*.6+math.sin(t*1.33+a*2)*.4
    for n,(a,b,z0,z1,x0,x1) in dict(s1=(0,3,.03,.12,-.007,.005),own1=(3,5.75,.05,.12,0,0),s2=(5.55,9,.04,.20,.012,-.012),s3=(9,16.6,.20,.05,-.006,.006),s5=(16.6,20.6,.05,.11,-.006,.002),s6=(20.6,28.5,.03,.15,-.006,.006)).items():
        if t<b or n=='s6':
            u=cl((t-a)/(b-a)); u=u if n in('s1','s2') else u*u*(3-2*u)*.6+u*.4; sh=.004+(.006*ss(t,6,8.5) if n=='s2' else 0); q=3.2 if n=='s2' else 1
            return z0+(z1-z0)*u,x0+(x1-x0)*u+sh*h(0)*(1 if q==1 else 1)+(.0035*math.sin(t*17)*ss(t,6.5,8.6) if n=='s2' else 0),sh*.7*h(2)+(.003*math.sin(t*21+1)*ss(t,6.5,8.6) if n=='s2' else 0)
def blink(t,*at): return max([0]+[1-ss(abs(t-a),.045,.13) for a in at])
_p={}
def pic(n):
    if n not in _p:
        _p.clear() if len(_p)>2 else 0
        _p[n]={'s1':lambda:Pic('s1_1','s1_c',box=(398,476,52,17),far=2.25),'own1':lambda:Pic('own1','own_c',box=(376,478,66,20)),'s2':lambda:Pic('s2_1'),'s3':lambda:Pic('s3_1'),'s4':lambda:Pic('s4_1'),'s5':lambda:Pic('s5_1',far=2.35),'c6':lambda:Pic('c6',far=2.6)}[n]()
    return _p[n]
_fl=None
def morph(k):
    """His face from the breath out (3) to the first smile (4), moved along, not faded"""
    global _fl; A,B=pic('s3'),pic('s4')
    if k<=0: return A.im
    if k>=1: return B.im
    if _fl is None:
        d=cv2.DISOpticalFlow_create(1); a,b=[cv2.cvtColor(cv2.resize(q.im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY) for q in(A,B)]
        _fl=[cv2.GaussianBlur(cv2.resize(d.calc(x,y,None),(W,H)),(0,0),5)*2 for x,y in((a,b),(b,a))]
    Y,X=np.mgrid[0:H,0:W].astype(np.float32); f,g=_fl; a=cv2.remap(A.im,X-f[...,0]*k,Y-f[...,1]*k,1,borderMode=1); b=cv2.remap(B.im,X-g[...,0]*(1-k),Y-g[...,1]*(1-k),1,borderMode=1); return cv2.addWeighted(a,1-k,b,k,0)
whip=storm.Paper(1,np.random.default_rng(1)); whip.w0,whip.h0=whip.w,whip.h=.20,.27
def wipe(o,t,at):
    """One sheet right past the lens hides the cut"""
    if abs(t-at)>.17: return o
    def ps(p,u): x=(u-at)/.13; return np.array([-.36*x,.05*x-.02,.80]),np.array([.2,.35*x,.5+.4*x]),.8
    l=storm.layer([whip],ps,np.linspace(t,t+.6/FPS,14),W,H,(F0,CX,CY,(-.45,-.3,.84),.55))
    return storm.comp(o,np.zeros((H,W),np.float32),l,(1.0,.95,.88))
CARD={}
def card(on):
    k=round(on*8)
    if k not in CARD: c=type('C',(),{})(); c.t=np.ascontiguousarray(papers.ask(k/8)); c.w=.150; c.h=.150*520/640; c.k=9; CARD[k]=c
    return CARD[k]
def frame(t):
    c=cam(t); T=None
    if t<3:
        p=pic('s1'); o,m=shoot(p,p.face(blink(t,1.55)),*c,breathe(t,1.8,1.4)); o=gr(o,MORN)*(1+.03*math.sin(t*1.7)); o=dust(o,t,1.1); o=look.glow(o,165,.55,34,(.7,.9,1.1)); o*=1.10*(.5+.5*ss(t,-.1,.8))
    elif t<5.55:
        p=pic('own1'); o,m=shoot(p,p.face(blink(t,3.75,4.95)),*c,breathe(t,1.9,1.2)); k=ss(t,3.5,5.6); o=gr(o,mix(MORN,COLD,k*.85)); o=storm.comp(o,m,lay(t,c),mix((.93,.98,1),(.96,.92,.84),k)); o=look.glow(o,172,.45-.15*k,30,(.9,.95,1))
    elif t<9:
        p=pic('s2'); o,m=shoot(p,p.im,*c,shaken(t)); o=gr(o,COLD)*(1-.12*ss(t,7.6,8.9)); o=storm.comp(o,m,lay(t,c,10,.5),(.96,.92,.84)); o=look.glow(o,175,.3)
    elif t<16.6:
        k=ss(t,12.72,13.35); p=pic('s3'); q=pic('s4'); im=morph(k); o,m=shoot(p if k<.5 else q,im,*c,breathe(t,1.3+1.2*ss(t,9.4,10),.6)); mv=9<=t<9.75 or 13<t<15.9; L=lay(t,c,8 if mv else 5)
        if t<12.5: o=storm.comp(gr(o,STILL),m,L,(.95,.96,.93)); o=look.glow(o,180,.3)
        else:
            on,band=sweep(t); a=storm.comp(gr(o,STILL),m,L,(.95,.96,.93)); b=storm.comp(gr(o,WARM),m,L,(.86,.96,1.02)); o=a*(1-on)+b*on; o=o*(1+.22*band)+band*np.float32([10,30,50]); o=dust(o,t,1.6*ss(t,12.7,13.4),2); o=look.glow(o,172,.35+.25*float(ss(t,12.7,14)),34,(.6,.85,1.1))
    elif t<20.6:
        p=pic('s5'); o,m=shoot(p,p.im,*c,push(t)); o=gr(o,WARM); sl={0:(110,190),1:(110,470),2:(330,130)}; Q=[x for x in P if x.k<3 and x.i<4]
        def ps(x,u): x.w=x.w0*look.SC[x.k]; x.h=x.h0*look.SC[x.k]; return np.array([(sl[x.k][0]-380)/2160*2.5,(sl[x.k][1]-560)/2160*2.5+.002*math.sin(u*1.3+x.k),2.5]),np.array([0,.2 if x.k<2 else 0,0.]),.1
        o=storm.comp(o,m,lay(t,c,5,.5,Q,ps),(.80,.90,.96)); on=ss(t,19.2,19.3)*(1-.6*ss(t,19.5,20.1)); pr=ss(t,19.2,19.32)-ss(t,19.42,19.7); K=card(on); e=1-(1-cl((t-16.75)/.55))**3; K.w=.150*(.86+.14*e)*(1-.02*pr); K.h=K.w*520/640
        l2=lay(t,c,6,.5,[K],lambda x,u:(np.array([(580-380)/2160*2.02,(452-560)/2160*2.02+.02*(1-e)+.0015*math.sin(u*1.2),2.02]),np.array([0,-.10,0.]),.05)); l2[0][0][...]*=e
        a=l2[0][0][...,3]; ha=cv2.resize(cv2.GaussianBlur(cv2.resize(a,(W//4,H//4)),(0,0),16),(W,H))/255; o=o*(1-.35*(ha*(1-m))[...,None]); o=storm.comp(o,m,l2,(.93,.99,1.02)); o=dust(o,t,.9)
        if t>19.2: r=(t-19.24)/.9; d=np.hypot(gx-S*705,gy-S*535)/W; g=np.exp(-((d-r*.9)/(.03+.10*max(r,0)))**2)*max(0,1-r)**1.5 if r>0 else gx*0; o=o+cv2.resize(g,(W,H))[...,None]*np.float32([12,42,80])
        o=look.glow(o,175,.45,34,(.6,.85,1.1))
    else:
        p=pic('c6'); o,m=shoot(p,spin(p.im,t),*c,wheel(t)); o=gr(o,[.90,1,1.06,1.03,1.06,1.03]); o=dust(o,t,1.1); o=look.glow(o,175,.4,34,(.7,.9,1.08)); o=o*(1+.5*(1-ss(t,20.6,21.05)))
    for a in(5.55,9.0): o=wipe(o,t,a)
    x=(W-1080)//2; o=look.vign(o[:,x:x+1080],.34)
    o=caps.draw(o,t)
    g=np.random.default_rng(int(t*FPS)).normal(0,1,(H//2,540)).astype(np.float32); o=o+cv2.resize(g,(1080,H),interpolation=cv2.INTER_CUBIC)[...,None]*2.2
    o=o*(1-ss(t,27.95,28.35)); return np.clip(o,0,255).astype(np.uint8)
if __name__=="__main__":
    if sys.argv[1]=='s':
        o=[cv2.resize(frame(float(a)),(540,960),interpolation=cv2.INTER_AREA) for a in sys.argv[2:]]; cv2.imwrite('/tmp/s.jpg',np.hstack(o))
