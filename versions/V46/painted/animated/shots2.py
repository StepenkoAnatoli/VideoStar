"""The Gate Is Mine, version 2: drawings that change, bodies that move, mouths that follow the voice."""
from kit import *
F={}; at0={}
def puff(i,x,y,t,size=1.0,depth=-60,dur=1.1,rise=70,op=.9): return dict(id='dust'+str(i),file='layers/dust.png',x=x,y=y,depth=depth,scale=size,noOcclude=True,show=[[t,t+dur]],anim=dict(scale=K((t,.35),(t+.16,.95,'outExpo'),(t+dur,1.55,'outQuad')),y=K((t,40),(t+dur,-rise,'outQuad')),opacity=K((t,0),(t+.05,op),(t+dur*.4,op*.75),(t+dur,0))))
VT={'v01':1.25,'v02':1.05,'v03a':.10,'v03b':.98,'v04':.8,'v05':2.05,'v07':.10,'v08':2.0,'v09':.62,'v10a':.55,'v10b':2.85}     # each line inside its shot
lip=lambda v,w:windows(LIP.get(v,[]),VT[v],w)
blink=lambda *t:[[round(a,3),round(a+.125,3)] for a in t]
hair=[(.25,.12,.45,.2,.9),(.8,.1,.4,.2,.9)]
# 1 closed eyes open and burn; the head lifts
M=mesh(hair,20,1.0,bones=[bone((.5,.5,.75,.62),(.5,1.05),.6,rot=K((0,2.2),(.30,2.0),(.55,-.6,'outBack'),(3.25,.8,'inOutQuad')),y=K((0,55),(.30,50),(.62,0,'outBack'),(3.25,-6)),osc=[('y',3,3.1,0)])])
F['s01']=shot(1,3.25,dict(z=K((0,z(1.17)),(.9,z(1.2),'outCubic'),(3.25,z(1.02),'cine')),y=K((0,10),(.9,10),(3.25,0,'cine')),ox=K((0,-150),(3.25,170,'inOutQuad')),roll=K((0,-3),(3.25,1.2,'cine'))),
 [back('s01')]+rig('s01',M,relief=330,glow=K((0,0),(.36,0),(.44,4.4,'outExpo'),(1.1,1.8,'outCubic'),(3.25,2.4)),patches=[('s01_blink',[[0,.37]]+blink(2.55))]),
 [aura(K((0,.1),(.4,.1),(.55,.95,'outExpo'),(3.25,.7)),spread=.05),bloom(.6),embers(n=150,wind=(260,120,0))],shakes=[dict(t=.42,amp=12,decay=7,freq=13,roll=.02)])
# 2 the coat fights the wind from the gate
M=mesh([(.50,.79,.21,.10,1),(.40,.70,.07,.12,.6),(.62,.70,.07,.12,.6),(.51,.485,.08,.035,.7)],34,1.25,.22,bones=[bone((.5,.52,.14,.09),(.5,.56),rot=K((0,3),(1.2,2),(2.0,-2,'inOutCubic'),(3.5,-3)),y=K((0,4),(1.2,4),(2.0,-3,'inOutCubic'))),bone((.5,.66,.25,.2),(.5,.8),scale=K((0,1),),osc=[('scale',.008,2.6,0)])])
F['s02']=shot(2,3.5,dict(z=K((0,z(1.0)),(3.5,z(1.17),'inOutQuad')),y=K((0,-10),(3.5,-75,'inOutQuad')),ox=K((0,-210),(3.5,200,'inOutQuad'))),
 [layer('bg','place_full.png',1500,1.2,raysSource=1)]+rig('s02',M,relief=90),
 [aura(K((0,.25),(3.5,.45)),spread=.03,gain=.8),bloom(.45,1.0),dict(type='rays',light=dict(x=570,y=520,depth=1500),color='#c98cff',length=.8,decay=.93,strength=K((0,.25),(3.5,.5))),embers('#c9a08c','#ffffff',240,1.5,4,size=4.6,wind=(420,60,0)),embers(n=90,seed=8,wind=(420,90,0))])
# 3 she shouts: shut -> open, head thrown forward, ponytail whipping
j=lambda t,a:K((0,0),(t,0),(t+.10,a,'outExpo'),(t+.42,a*.25,'inOutQuad'),(3.1,0))
M=mesh([(.88,.17,.30,.20,1),(.93,.40,.2,.12,1),(.17,.33,.10,.14,.6)],46,1.7,.30,bones=[
 bone((.42,.25,.62,.36),(.56,.50),.5,rot=K((0,-5),(.08,-6),(.20,4,'outBack'),(.8,1.5,'inOutQuad'),(.96,-3),(1.10,5,'outBack'),(1.9,2.5),(2.02,-1),(2.16,5.5,'outBack'),(2.5,3),(2.62,0),(2.74,5,'outBack'),(3.1,3)),x=K((0,14),(.20,-20,'outBack'),(.96,4),(1.10,-26,'outBack'),(2.02,-6),(2.16,-32,'outBack'),(3.1,-24)),y=K((0,-8),(.2,8,'outBack'),(.96,-6),(1.1,12,'outBack'),(3.1,8))),
 bone((.88,.24,.36,.30),(.66,.10),.2,osc=[('rot',7,.62,0),('rot',3,.27,.3)]),bone((.5,.82,.8,.34),(.5,1.1),.4,osc=[('scale',.012,.7,0),('y',5,.7,.2)])])
F['s03']=shot(3,3.25,dict(z=K((0,z(1.35)),(.14,z(1.04),'outExpo'),(.82,z(1.07)),(.97,z(1.28),'outExpo'),(3.25,z(1.36))),x=K((.82,0),(.97,-60,'outExpo'),(3.25,-70)),y=K((0,-150),(.14,0,'outExpo'),(.82,0),(.97,-190,'outExpo'),(3.25,-200)),ox=K((0,200),(3.25,-160)),roll=K((0,4),(.14,-2,'outExpo'),(.82,-2),(.97,3,'outExpo'),(3.25,2))),
 [back('s03_shut')]+rig('s03_shut',M,relief=300,patches=[('s03_half',lip('v03a',1)+lip('v03b',1)),('s03_open',lip('v03a',2)+lip('v03b',2))]),
 [bloom(.5),embers('#c9a08c','#ffffff',260,1.6,6,wind=(1100,60,0),size=4.4),embers('#8cb8ff','#ffffff',70,2.2,31,wind=(900,-200,0),size=3.6),dict(type='speedlines',amount=K((0,.8),(.45,0),(.93,0),(.99,.6),(1.5,.12),(3.1,.1)))],hand=10,shakes=[dict(t=.02,amp=16,decay=6,freq=15,roll=.03),dict(t=.95,amp=16,decay=4,freq=15,roll=.03),dict(t=2.05,amp=12,decay=5,freq=15,roll=.02)])
# 4 he turns his head and answers
M=mesh([(.3,.08,.35,.12,1),(.85,.15,.25,.15,1),(.3,.72,.14,.12,.7),(.9,.5,.12,.06,.5)],24,1.1,bones=[bone((.48,.29,.62,.36),(.62,.56),.55,rot=K((0,-7),(.35,-7),(.80,1.5,'outBack'),(1.9,.5),(2.7,2.5,'inOutQuad')),x=K((0,26),(.35,26),(.80,-4,'outBack'),(2.7,-8)),y=K((0,16),(.35,16),(.8,0,'outBack'),(2.7,-4)),osc=[('y',2.5,1.1,0)]),bone((.55,.85,.8,.3),(.5,1.1),.4,osc=[('y',5,2.4,0)])])
F['s04']=shot(4,2.6,dict(z=K((0,z(1.06)),(2.6,z(1.25),'cine')),y=K((0,0),(2.6,-150,'cine')),x=K((0,0),(2.6,-50,'cine')),ox=K((0,220),(2.6,-240,'inOutQuad')),roll=K((0,1.5),(2.6,-1.5))),
 [back('s04')]+rig('s04',M,relief=340,glow=K((0,.1),(1.4,.3),(2.0,2.2,'outExpo'),(2.6,1.6)),patches=[('s04_talk',lip('v04',1)+lip('v04',2)),('s04_blink',[[0,.42]]+blink(2.05))]),
 [aura(K((0,.35),(1.5,.45),(2,.85,'outExpo'),(2.6,.75)),spread=.045),bloom(.5),embers(n=130,seed=11,wind=(300,90,0))])
# 5 two drawn steps shake the street, then the king stands before us
step=lambda a,b:dict(show=[[a,b]])
Mk=lambda b=():mesh([(.24,.66,.10,.12,1),(.83,.62,.10,.14,1),(.35,.55,.05,.08,.4)],22,.9,.25,bones=list(b))
bob=[bone((.5,.35,.62,.42),(.5,.9),.6,y=K((0,-30),(.42,14,'inCubic'),(.62,0,'outQuad'),(1.0,-30,'inOutQuad'),(1.22,14,'inCubic'),(1.42,0,'outQuad'),(4.6,-6)),rot=K((0,1.8),(.42,-1.2,'inOutQuad'),(1.0,-1.8),(1.22,1.4,'inOutQuad'),(1.7,0,'outQuad'))),bone((.5,.18,.17,.11),(.5,.25),rot=K((0,-2),(1.7,2),(2.05,2),(2.35,-3,'outBack'),(4.6,-1)),osc=[('y',2.5,1.3,0)]),bone((.25,.42,.13,.18),(.30,.28),.3,rot=K((0,-5),(.8,4,'inOutQuad'),(1.6,-3,'inOutQuad'),(4.6,0))),bone((.78,.42,.13,.18),(.70,.28),.3,rot=K((0,5),(.8,-4,'inOutQuad'),(1.6,3,'inOutQuad'),(4.6,0)))]
F['s05']=shot(5,4.6,dict(z=K((0,z(1.75)),(.8,z(1.7),'inOutQuad'),(1.6,z(1.5),'inOutQuad'),(1.74,z(1.0),'outExpo'),(4.6,z(1.17),'inOutQuad')),y=K((0,560),(.8,520,'inOutQuad'),(1.6,380,'inOutQuad'),(1.74,0,'outExpo'),(4.6,-130,'inOutQuad')),ox=K((0,-200),(4.6,220,'inOutQuad')),roll=K((0,-2),(1.6,-1),(1.74,2,'outExpo'),(4.6,0))),
 [layer('bg','s05_a1_bg.png',1100,1.15,blur=.6)]+rig('s05_a1m',Mk(bob),relief=240,over=1.03,fig='_1',**step(0,.16))+rig('s05_bm',Mk(bob),relief=240,over=1.03,fig='_2',**step(.16,.40))+rig('s05_a1m',Mk(bob),relief=240,over=1.03,fig='_3',**step(.40,.80))+rig('s05_b',Mk(bob),relief=240,over=1.03,fig='_4',**step(.80,1.20))+rig('s05_a1',Mk(bob),relief=240,over=1.03,**step(1.20,9))+
 [word('rumble',925,1010,1.88,4.55,.70,1.8,depth=420),dict(layer('glow','s05_a1_glow.png',-2,1.03,blend='add',noOcclude=True,emissive=0,show=[[1.2,9]],anim=dict(emissive=K((1.2,.8),(1.7,.8),(1.88,3.4,'outExpo'),(4.6,1.6))),mesh=Mk(bob)),depthFile='layers/s05_a1_figd.png',relief=240)],
 [aura(K((0,.4),(1.7,.5),(1.85,1.05,'outExpo'),(4.6,.8)),spread=.06,gain=1.4),bloom(.55),embers('#c9a08c','#ffffff',190,1.4,9),embers(n=90,seed=12),burst(.42,(560,1690),'#c9a08c','#ffe8d0',170,(200,1500),g=1.4,area=(700,60,300)),burst(1.22,(480,1690),'#c9a08c','#ffe8d0',170,(200,1500),g=1.4,area=(700,60,300),seed=6),burst(1.72,(560,1000),n=240,sp=(400,2600),area=(500,1200,0),behind='bg',seed=7)],
 hand=6,shakes=[dict(t=.42,amp=30,decay=6,freq=12,roll=.03),dict(t=1.22,amp=34,decay=6,freq=12,roll=.03),dict(t=1.72,amp=30,decay=4.5,freq=12,roll=.04)])
F['s05']['effects'][0]['behind']='fig'
F['s05']['layers']+=[puff(1,330,1640,.40,1.1,depth=-120),puff(2,800,1640,1.20,1.2,depth=-120),puff(3,300,1660,1.72,1.3,depth=-120,op=.7),puff(4,860,1660,1.74,1.3,depth=-120,op=.7)]
# 6 the hand snaps shut
sq=[bone((.5,.5,.62,.40),(.5,.45),.5,scale=K((0,1.0),(.56,1.0),(.62,1.12,'outExpo'),(.80,.97,'inOutQuad'),(2,1.0)),osc=[('x',2.2,.09,0),('rot',.35,.11,0)])]
F['s06']=shot(6,2.0,dict(z=K((0,z(1.12)),(.5,z(1.2),'inOutQuad'),(.66,z(1.02),'outExpo'),(2.0,z(1.14))),ox=K((0,180),(2,-180)),roll=K((0,-5),(.5,-3),(.66,2,'outExpo'),(2,3))),
 [layer('bg','s06_bg.png',500,1.15,blur=.6)]+rig('s06_palm',mesh([],0,bones=[bone((.5,.62,.6,.4),(.5,.3),.3,rot=K((0,-3),(.5,3,'inOutQuad')),scale=K((0,1),(.40,1.0),(.56,.86,'inCubic')),osc=[('x',1.8,.13,0)])]),relief=260,over=1.0,fig='_p',show=[[0,.56]])+rig('s06',mesh([],0,bones=sq),relief=300,glow=None,show=[[.56,9]])+
 [word('spark',560,1560,.64,1.98,1.0,2.2,depth=-60,rot=-8)],
 [aura(K((0,.15),(.55,.3),(.66,1.15,'outExpo'),(2,.8)),spread=.05),bloom(.6),burst(.58,(540,900),n=280,sp=(500,2800),area=(500,500,0),behind='fig'),burst(1.0,(200,900),n=90,sp=(300,1600),seed=8,area=(100,500,0),behind='fig'),burst(1.45,(900,900),n=90,sp=(300,1600),seed=9,area=(100,500,0),behind='fig'),embers(n=120,seed=14)],shakes=[dict(t=.6,amp=30,decay=4,freq=16,roll=.03)])
# 7 raise - swing - the blade in the street
tremble=[bone((.5,.35,.75,.45),(.5,.75),.5,rot=K((0,-2),(.16,1,'outBack'),(1.55,3,'inOutQuad'),(1.82,-6,'inCubic')),y=K((0,0),(1.55,22,'inOutQuad'),(1.82,-20,'inCubic')),osc=[('x',2.6,.08,0)])]
Mc=mesh([(.15,.62,.2,.18,1),(.85,.62,.2,.18,1)],26,1.3,bones=tremble)
S1,S2=1.82,1.96
F['s07']=shot(7,3.1,dict(z=K((0,z(1.3)),(.14,z(1.0),'outExpo'),(1.55,z(1.08)),(1.82,z(1.02),'inOutQuad'),(1.96,z(1.12)),(1.97,z(1.22)),(3.1,z(1.03),'outCubic')),y=K((0,-200),(.14,0,'outExpo'),(1.82,-10),(1.96,0),(3.1,0)),ox=K((0,-190),(1.8,170),(1.96,0),(3.1,-120)),roll=K((0,3),(.14,-2,'outExpo'),(1.8,0),(1.96,-4),(1.97,3),(3.1,0,'outCubic'))),
 [back('s07',show=[[0,S1]])]+rig('s07',Mc,relief=300,glow=K((0,1.5),(1.4,1.2),(1.82,4,'inCubic')),show=[[0,S1]])+
 [layer('mid','s07_mid_full.png',300,1.14,show=[[S1,S2]],anim=dict(scale=K((S1,.95),(S2,1.12,'inCubic')))),layer('bg2','s07_down_full.png',60,1.04,show=[[S2,9]])]+
 rig('s07_down',mesh([(.12,.36,.12,.16,1),(.88,.36,.12,.16,1)],26,1.3,bones=[bone((.5,.36,.55,.34),(.5,.75),.5,y=K((S2,-60),(S2+.12,16,'outExpo'),(2.5,0,'inOutQuad'),(3.1,-5)),scale=K((S2,1.03),(S2+.16,1,'outExpo'),(3.1,1)))]),relief=120,fig='_d',show=[[S2,9]])+
 [word('boom',540,400,S2+.10,3.02,.74,2.2,depth=-40,rot=-6)],
 [aura(K((0,.8),(1.8,1.1),(2.0,.9),(3.1,.5)),spread=.06),bloom(.6),embers(n=170,seed=15,wind=(-300,200,0)),dict(type='speedlines',amount=K((0,.7),(.6,.12),(1.4,.1),(1.8,.9),(1.96,1),(2.4,.3),(3.1,0))),hit(S2,(540,1500),flash=.25,invertSecond=True),burst(S2+.07,(540,1480),'#a63cff',n=360,sp=(700,3600),seed=17,area=(200,60,0),spread_=1),burst(S2+.07,(540,1500),'#c9a08c','#ffe8d0',260,(300,2200),g=1.4,area=(800,60,200),seed=18,size=6)],hand=8,shakes=[dict(t=.04,amp=22,decay=5,freq=14,roll=.03),dict(t=S2,amp=60,decay=3.6,freq=13,roll=.05)])
for e in F['s07']['effects']: e.pop('spread_',None)
F['s07']['layers']+=[puff(1,170,1560,S2+.08,1.5,depth=-140),puff(2,920,1560,S2+.08,1.5,depth=-140),puff(3,540,1760,S2+.12,1.6,depth=-160,op=.6)]
# 8 the king drops to one knee and bows; his shadow falls towards us
kb=[bone((.5,.24,.26,.22),(.5,.38),.35,y=K((0,-14),(1.55,-14),(2.05,34,'inOutCubic'),(4.6,38)),scale=K((0,1),(1.55,1),(2.05,.95,'inOutCubic')),rot=K((0,0),(1.55,0),(2.05,1.5,'inOutCubic'))),bone((.5,.42,.75,.42),(.5,.95),.5,y=K((0,-70),(.10,20,'inCubic'),(.32,0,'outBack'),(1.6,0),(2.1,14,'inOutCubic'),(4.6,16)),osc=[('y',3,2.7,0)])]
Mk8=mesh([(.12,.78,.18,.17,1),(.9,.78,.18,.17,1)],16,.8,bones=kb); kk=dict(x=650,y=1130)
F['s08']=shot(8,4.4,dict(z=K((0,z(1.0)),(4.4,z(1.13),'cine')),y=K((0,20),(4.4,90,'cine')),ox=K((0,280),(4.4,-240,'inOutQuad'))),
 [layer('bg','place_full.png',1500,1.2,blur=.8,raysSource=1,y=900),layer('shadow','k8_shadow.png',-5,.86,x=640,y=1700,noOcclude=True),dict(layer('fig','k8_fig.png',0,.86,tint='#d8c4f2',figure=True,emissive=1.9,mesh=Mk8,**kk),depthFile='layers/k8_figd.png',relief=200),
  dict(layer('kglow','k8_glow.png',-2,.86,blend='add',noOcclude=True,emissive=0,anim=dict(emissive=K((0,2.6),(1.6,1.6),(2.2,.5),(4.6,.4))),mesh=Mk8,**kk),depthFile='layers/k8_figd.png',relief=200),
  dict(layer('doha','d8_fig.png',-420,1.12,x=520,y=1090,mesh=mesh([(.25,.80,.3,.09,1),(.2,.38,.2,.05,.7)],28,1.1,.22,bones=[bone((.22,.41,.2,.08),(.22,.46),rot=K((0,0),(2.3,0),(2.9,-4,'inOutCubic')),y=K((0,0),(2.3,0),(2.9,5,'inOutCubic')))])),depthFile='layers/d8_figd.png',relief=120)],
 [aura(K((0,.6),(1.5,.3),(4.4,.15)),spread=.035,gain=.9),bloom(.5,.95),dict(type='rays',light=dict(x=570,y=440,depth=1500),color='#c98cff',length=.8,decay=.93,strength=K((0,.5),(4.4,.35))),embers('#c9a08c','#ffffff',240,1.4,19,wind=(90,30,0),size=4.6)],shakes=[dict(t=.10,amp=40,decay=4.5,freq=11,roll=.03)])
for a in (puff(1,300,1560,.06,1.2,depth=-30),puff(2,900,1570,.09,1.3,depth=-40),puff(3,640,1600,.12,1.0,depth=-50,op=.6)): F['s08']['layers'].insert(-1,a)
# 9 she steps back, blinks, cannot believe it
M=mesh([(.12,.35,.14,.3,.7),(.93,.45,.14,.4,1)],20,1.0,bones=[bone((.5,.42,.8,.5),(.5,.95),.55,rot=K((0,3),(.18,-1.5,'outBack'),(1.6,-1),(2.6,-3,'inOutQuad')),scale=K((0,1.04),(.2,.985,'outBack'),(2.6,1.0)),x=K((0,0),(.2,8,'outBack'),(2.6,14)),osc=[('x',1.6,.10,0),('y',3,1.0,0)])])
F['s09']=shot(9,2.5,dict(z=K((0,z(1.02)),(.16,z(1.2),'outExpo'),(2.5,z(1.32),'inOutQuad')),y=K((0,0),(.16,-60,'outExpo'),(2.5,-90)),ox=K((0,-180),(2.5,180,'inOutQuad')),roll=K((0,0),(2.5,-2.5))),
 [back('s09_shut')]+rig('s09_shut',M,relief=300,patches=[('s09_wide',lip('v09',2)),('s09_blink',blink(.36,.55,1.95))]),[bloom(.45),embers('#c9a08c','#ffffff',150,1.3,21,wind=(300,40,0),size=4)],hand=7)
# 10 the smile, the line, the flames
M=mesh([(.4,.06,.4,.13,1),(.9,.14,.25,.15,1),(.15,.18,.2,.12,1),(.1,.74,.12,.1,.6),(.9,.66,.1,.1,.6)],30,1.25,bones=[bone((.5,.40,.72,.46),(.5,.80),.55,rot=K((0,-4),(.5,-4),(.8,1,'outBack'),(2.4,1.5),(2.75,1.5),(2.95,-3.5,'outBack'),(4.2,-2.5),(5.4,-1)),y=K((0,14),(.5,14),(.8,0,'outBack'),(2.6,0),(2.75,14,'inOutQuad'),(2.98,-8,'outBack'),(5.4,-4)),osc=[('y',3,1.3,0)]),bone((.5,.9,.8,.25),(.5,1.1),.4,osc=[('y',6,2.2,0)])])
F['s10']=shot(10,5.4,dict(z=K((0,z(1.0)),(2.6,z(1.07),'inOutQuad'),(2.8,z(1.0),'outExpo'),(4.1,z(1.08),'inOutQuad'),(5.4,z(1.38),'inOutCubic')),y=K((0,0),(4.1,0),(5.4,-55,'inOutCubic')),x=K((4.1,0),(5.4,20,'inOutCubic')),ox=K((0,240),(4.1,-220,'inOutQuad'),(5.4,-190)),roll=K((0,-1.5),(4.1,1.5),(5.4,-3,'inOutCubic'))),
 [back('s10',500)]+rig('s10',M,relief=340,glow=K((0,.3),(2.6,.5),(2.82,3.6,'outExpo'),(3.8,1.5),(5.4,2.6)),patches=[('s10_talk',lip('v10a',1)+lip('v10a',2)+lip('v10b',1)+lip('v10b',2)),('s10_blink',blink(.2,2.42,4.35))]),
 [aura(K((0,.4),(2.6,.45),(2.85,1.2,'outExpo'),(5.4,.9)),spread=.06,gain=1.7),bloom(.55),embers(n=190,seed=23,wind=(200,200,0)),burst(2.8,(540,900),n=300,sp=(500,3000),area=(900,900,0),behind='fig')],shakes=[dict(t=2.8,amp=28,decay=4.5,freq=12,roll=.03)])
pulse=lambda n,*t:F[n]['grade'].__setitem__('exposureTrack',[k for a in t for k in (dict(t=round(a-.05,3),v=1),dict(t=a,v=1.22,ease='outExpo'),dict(t=round(a+.30,3),v=1,ease='outQuad'))])
for n,e,c in(('s05',1.42,.97),('s07',1.2,1.0),('s08',1.36,.98),('s06',1.05,1.0)): F[n]['grade']=grade(exposure=e,contrast=c,vignette=.2)
pulse('s05',2.7,3.9); pulse('s07',.75,1.3)          # the lightning lights the scene
T,at={},0
for n in F: T[n]=round(at,4); at+=F[n]['duration']
if __name__=='__main__':
    for n,s in F.items(): json.dump(s,open(f'scene/{n}.json','w'))
    print(T,'total',round(at,3))
