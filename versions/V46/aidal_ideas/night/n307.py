"""3:07. A man awake, his list on the dark above him, and answers."""
import sys,os; sys.path.insert(0,'/home/claude/x/ideas/t1'); sys.path.insert(0,'/home/claude/x/ideas'); os.chdir('/home/claude/x/ideas/t1')
import cv2,numpy as np,math,film as F,caps,ink
W,H,S,FPS=F.W,F.H,F.S,24; END=28.2; ss,cl=F.ss,F.cl; HAND="CaveatVS"; PEN=(236,226,214); AMB=(150,214,255)
EYE=(379,597,78,24)       # where his eyes are in the painting (768 wide): set after looking
# text, x, y (768 wide), size, tilt, from, how long the pen takes, answer, when it comes
Q=[("Did I order the clay?",430,72,66,2,.95,1.35,"It comes Thursday.",17.45),("Is rent the first, or the fifth?",418,176,60,-2,3.35,1.7,"The fifth. It's paid.",18.6),
   ("Did I answer Daniel?",360,284,66,2,5.15,1.15,"You said yes.",19.75),("Who opens Saturday?",430,392,66,-2,6.4,1.1,"Maya.",20.8)]
R=np.random.default_rng(7); SMALL=[("Call the bank",110,40),("Boxes!",690,118),("Glaze: 2 left",660,232),("Mrs. Levi's bowl",120,128),("VAT?",706,330),("The review...",110,232),("Fix the lamp",668,440),("Kiln man, 9:00",130,340),("Raise the price?",380,122),("Photos",70,86),("New cups",694,28),("Insurance",655,284),("Reply to Tom",130,440),("Rent!",70,290),("Tax",560,122),("Hire?",240,232),("Change for the till",420,336),("Boxes!!",560,28),("Order tape",112,392),("Milk",560,232)]
EX=[(t,x,y,int(R.uniform(30,44)),float(R.uniform(-7,7)),7.15+.095*i+float(R.uniform(0,.05)),.45) for i,(t,x,y) in enumerate(SMALL)]
C=[(9.3,12.25,["When you run a business,","you are its memory."],60,.70),(12.95,17.2,["We're building Aidal, an AI,","so it doesn't all live in your head."],56,.70),(17.5,21.72,["What we're building"],36,.70),
   (24.75,99,["Aidal"],168,.20),(25.6,99,["An AI to help you manage your business."],44,.262),(26.4,99,["In the making."],44,.29)]
_p={}
def pics():
    if not _p: _p['a']=F.Pic('n1','n2',far=2.25,box=EYE); _p['b']=F.Pic('n2',far=2.25)
    return _p['a'],_p['b']
def calm(a,b,k,shut):
    """His forehead and mouth let go a little with each answer; the eyes stay open until they close"""
    im=a.face(shut)
    if k<=0: return im
    y0,y1,x0,x1=[int(v*S) for v in(465,795,222,552)]; e=a.closed[1][y0:y1,x0:x1]; m=((1-e*(1-shut))*k)[...,None]; o=im.copy(); o[y0:y1,x0:x1]=(o[y0:y1,x0:x1]*(1-m)+b.im[y0:y1,x0:x1]*m).astype(np.uint8); return o
def life(t):
    calm=ss(t,17,22); r=1.25-.35*calm; A=2.2+1.4*calm
    def f(p,x,y):
        n=1.; b=math.sin(t*r*1.6); c=np.exp(-((x/S-384)/230)**2-((y/S-1130)/170)**2); return S*c*A*.35*b*(x/S-384)/230,-S*c*A*b
    return f
def frame(t):
    a,b=pics(); u=t/END; dz=.02+.10*u; h=lambda q:math.sin(t*.5+q)*.6+math.sin(t*.93+q*2)*.4
    shut=1-ss(t,.28,.42); bl=max([0]+[1-ss(abs(t-k),.05,.14) for k in(2.75,6.0,9.0,12.7,16.6,19.3)]); slow=ss(t,21.7,22.7)
    ease=sum(ss(t,q[8]+.1,q[8]+.9) for q in Q)*.17+.12*ss(t,12.8,14)
    im=calm(a,b,ease,max(shut,bl)) if slow<=0 else cv2.addWeighted(calm(a,b,ease,slow),1-ss(t,22.0,23.2),b.im,ss(t,22.0,23.2),0)
    o,_=F.shoot(a,im,dz,.003*h(0),.003*h(2),life(t)); warm=ss(t,12.6,15.5)*(1-.45*ss(t,23.2,25)); on=ss(t,.18,.5)
    o=F.look.grade(o,F.mix((1.08,.98,.90),(.93,1,1.05),warm*.75),.60+.38*on+.10*warm,.85+.15*warm,1.06,70)
    if warm>0:                                    # a warm light comes down over the bed
        g=np.exp(-(((F.gx/W-.62)/.55)**2+((F.gy/H-.05-.55*ss(t,12.6,16))/.42)**2)); o=o+cv2.resize(g.astype(np.float32),(W,H))[...,None]*np.float32([10,26,44])*warm
    near=t<3.12 or 21.75<t<24.45
    if near:                                      # the camera is right above his face
        z=(1.78+.05*t) if t<4 else 1.74+.06*(t-21.75); w,h=W/z,H/z; x0,y0=min(max(383*S-w/2,0),W-w),min(max((620 if t<4 else 628)*S-h*.56,0),H-h); M=np.float32([[z,0,-x0*z],[0,z,-y0*z]]); o=cv2.warpAffine(o.clip(0,255).astype(np.uint8),M,(W,H),flags=cv2.INTER_CUBIC); o=o.astype(np.float32); o+=.55*(o-cv2.GaussianBlur(o,(0,0),2.2))
    k=1/(1-dz/2.0); cx=lambda x:F.CX+(x*S-F.CX)*k*1.0; cy=lambda y:F.CY+(y*S-F.CY)*k
    clean=lambda i:1-ss(t,Q[i%4][8]+.02*i,Q[i%4][8]+.45+.02*i)
    for i,(s,x,y,z,r,t0,d) in enumerate([] if near else EX): o=ink.put(o,ink.ink(s,HAND,z*S,0,r),cx(x),cy(y+1.5*math.sin(t*.7+i)),PEN,.62*(1-.45*ss(t,9.2,10))*clean(i),cl((t-t0)/d))
    if t<3.12: s,x,y,z,r,t0,d,an,ta=Q[0]; o=ink.put(o,ink.ink(s,HAND,70*S,0,r),W/2,250*S,PEN,.95,cl((t-t0)/d),.25)
    for i,(s,x,y,z,r,t0,d,an,ta) in enumerate([] if near else Q):
        gone=ss(t,ta-.42,ta+.02); out=1-ss(t,21.9,22.6); yy=y+1.6*math.sin(t*.6+i*2)
        m=ink.ink(s,HAND,z*S,0,r); o=ink.put(o,m,cx(x),cy(yy),PEN,.95*(1-gone)*out,cl((t-t0)/d),.25)
        if t>ta: q=ss(t,ta,ta+.32); o=ink.put(o,ink.ink(an,"Poppins",50*S,1),cx(384),cy(yy+(8-6*q)),AMB,q*out,1,.55)
    if near: z=ss(t,.05,.3) if t<4 else ss(t,22.0,22.4); o=ink.put(o,ink.ink("3:07" if t<4 else "3:09","Poppins",(118 if t<4 else 80)*S,0),W/2,(150 if t<4 else 190)*S,(214,206,196),.9*z)
    o=F.look.glow(o,150,.35,26,(.8,.95,1.05)); x=(W-1080)//2; o=F.look.vign(o[:,x:x+1080],.42); o=caps.draw(o,t,C)
    g=np.random.default_rng(int(t*FPS)).normal(0,1,(H//2,540)).astype(np.float32); o=o+cv2.resize(g,(1080,H),interpolation=cv2.INTER_CUBIC)[...,None]*2.0
    return np.clip(o*(1-ss(t,27.75,28.15)),0,255).astype(np.uint8)
if __name__=="__main__" and sys.argv[1]!="r": cv2.imwrite('/tmp/s.jpg',np.hstack([cv2.resize(frame(float(a)),(540,960),interpolation=cv2.INTER_AREA) for a in sys.argv[1:]]))
