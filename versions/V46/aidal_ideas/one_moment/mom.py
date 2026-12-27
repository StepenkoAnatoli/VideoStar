"""One moment: he asks, and there is only himself to ask."""
import sys,os; sys.path.insert(0,'/home/claude/x/ideas/t1'); sys.path.insert(0,'/home/claude/x/ideas'); os.chdir('/home/claude/x/ideas/t1')
import cv2,numpy as np,math,film as F,caps,papers,cairocffi as c
W,H,S,FPS=F.W,F.H,F.S,24; END=25.8; ss,cl=F.ss,F.cl
C=[(.35,2.3,["“Can you do forty cups","by Friday?”"],62,.80),(2.55,4.3,["“One moment. I'll ask.”"],66,.80),(5.3,7.0,["“One moment. I'll ask.”"],66,.80),(7.6,8.85,["“I'll ask.”"],66,.80),
   (12.3,15.6,["“Yes. We have the clay,","and Friday is free.”"],62,.80),(15.75,16.4,["What we're building"],36,.80),(16.8,18.4,["“Yes. Friday.”"],66,.80),(18.95,21.4,["Soon, you'll have","someone to ask."],66,.80),
   (21.75,99,["Aidal"],168,.80),(22.6,99,["An AI to help you manage your business."],44,.866)]
_p={}
def P(n):
    if n not in _p: _p[n]=F.Pic(n,far=2.5)
    return _p[n]
def card():
    w,h=700,330; s,x=papers.sheet(w,h,(1,1,1),44); T,Wd=papers.T,papers.W
    T(x,"Forty cups by Friday",44,84,42,1)
    for i,(a,b) in enumerate((("Clay","enough"),("Friday","free"))):
        Y=170+i*88; x.new_path(); x.arc(70,Y-14,24,0,7); x.set_source_rgb(.18,.55,.36); x.fill(); x.set_source_rgb(1,1,1); x.set_line_width(6); x.new_path(); x.move_to(59,Y-14); x.line_to(67,Y-5); x.line_to(82,Y-23); x.stroke(); T(x,a+": "+b,116,Y,40)
    return papers.out(s,w,h).astype(np.float32)
_c=[]
def show_card(o,t):
    if not 12.35<t<16.4: return o
    if not _c: _c.append(card())
    e=1-(1-cl((t-12.35)/.5))**3; k=(1.05*(.92+.08*e)); q=cv2.resize(_c[0],None,fx=k,fy=k,interpolation=cv2.INTER_AREA); h,w=q.shape[:2]; x,y=(W-w)//2,int(118*S+18*(1-e)+3*math.sin(t*1.3)); a=q[...,3:]/255*e
    sh=cv2.GaussianBlur(cv2.copyMakeBorder(q[...,3],70,70,70,70,0),(0,0),26)[...,None]/255*e; r=o[y-50:y-50+h+140,x-70:x-70+w+140]; r*=1-.38*sh; o[y:y+h,x:x+w]=o[y:y+h,x:x+w]*(1-a)+q[...,:3]*e*np.float32([.93,.985,1.0]); return o
def cam(o,cx,cy,z):
    w,h=W/z,H/z; x0=min(max(cx*S-w/2,0),W-w); y0=min(max(cy*S-h/2,0),H-h); return cv2.warpAffine(o,np.float32([[z,0,-x0*z],[0,z,-y0*z]]),(W,H),flags=cv2.INTER_CUBIC)
def one(n,t,dz,ph=0,c0=(300,780)): p=P(n); h=lambda a:math.sin(t*.7+a)*.6+math.sin(t*1.3+2*a)*.4; return F.shoot(p,p.im,dz,.003*h(0),.002*h(2),F.breathe(t+ph,1.9,1.3,c=c0))
rng=np.random.default_rng(3); NO=cv2.GaussianBlur(rng.normal(0,1,(H//4,W//4)).astype(np.float32),(0,0),5); NO=(NO-NO.min())/(NO.max()-NO.min()); NO=cv2.resize(.62*NO+.38*(1-np.linspace(0,1,H//4,dtype=np.float32))[:,None],(W,H))
def group(t,dz,k2=0.,k4=0.):
    """All of him in one room; k: how far one of them has gone"""
    o,_=one('c1',t,dz,0,(215,740)); o=o.astype(np.float32); spark=np.zeros((H,W),np.float32)
    for n,k,ph,c0 in(('c2s',k2,1.3,(640,760)),('c4s',k4,2.6,(380,800))):
        if k>=1: continue
        q,m=one(n,t,dz,ph,c0)
        if k>0: m=m*(1-k)                                # like breath leaving a window: no fire, no sparks
        m=m[...,None]; o=o*(1-m)+q*m
    return o,spark
def frame(t):
    sp=None; warm=0
    if t<4.4: o,_=one('c1',t,.04+.05*t/4.4,0,(215,740)); o=cam(o,250,560,1.27+.016*t)
    elif t<4.8:                                    # the same room, turned round fast: and there he is again
        u=ss(t,4.36,4.84); o,_=group(t,.09,0,1); acc=0
        for d in np.linspace(-.5,.5,28): v=cl(u+d*.22); acc=acc+cam(o.clip(0,255).astype(np.uint8),250+300*v,560,1.34).astype(np.float32)/28
        o=acc
    elif t<7.1: o,_=group(t,.09,0,1); o=cam(o.clip(0,255).astype(np.uint8),550,560,1.34+.02*(t-4.8))
    elif t<8.95: o,_=one('c4',t,.05,2.6,(400,800)); o=cam(o,400,640,1.22+.02*(t-7.1))
    elif t<16.4:
        warm=ss(t,12.0,13.2); o,sp=group(t,.02+.07*(t-8.95)/7.5,ss(t,13.7,14.9),ss(t,14.5,15.75))
    elif t<18.6: warm=1; o,_=one('c1',t,.06,0,(215,740)); o=cam(o,250,560,1.30+.02*(t-16.4))
    else: warm=1; o,_=one('c1',t,.12-.06*ss(t,18.6,25.5),0,(215,740))
    o=o.astype(np.float32); still=ss(t,9.0,9.4)*(1-warm)*(t<13.3)
    o=F.look.grade(o,F.mix(F.mix(F.MORN[:3],(1.01,1,.98),still),F.WARM[:3],.8*warm),1.0-.07*still+.02*warm,1.0-.18*still+.05*warm,1.05)
    if 12<t<14.2: g=np.exp(-((F.gx/W-.5)**2/.18+((F.gy/H-(-.1+1.2*ss(t,12,14.2)))/.16)**2))*(1-ss(t,13.3,14.2)); o=o+cv2.resize(g.astype(np.float32),(W,H))[...,None]*np.float32([18,46,72])
    if sp is not None and sp.max()>0: o=o+(sp+1.4*cv2.resize(cv2.GaussianBlur(cv2.resize(sp,(W//4,H//4)),(0,0),4),(W,H)))[...,None]*np.float32([60,140,215])*.8
    o=F.dust(o,t,.9); o=show_card(o,t); o=F.look.glow(o,172,.40,32,(.75,.92,1.06)); x=(W-1080)//2; o=F.look.vign(o[:,x:x+1080],.32); o=caps.draw(o,t,C)
    g=np.random.default_rng(int(t*FPS)).normal(0,1,(H//2,540)).astype(np.float32); o=o+cv2.resize(g,(1080,H),interpolation=cv2.INTER_CUBIC)[...,None]*2.2
    return np.clip(o*(1-ss(t,25.35,25.75)),0,255).astype(np.uint8)
if __name__=="__main__" and sys.argv[1]!="r": cv2.imwrite('/tmp/s.jpg',np.hstack([cv2.resize(frame(float(a)),(540,960),interpolation=cv2.INTER_AREA) for a in sys.argv[1:]]))
