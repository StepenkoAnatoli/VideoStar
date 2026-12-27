"""The Gate Is Mine: ten shots for the engine. Times are seconds inside the shot; positions are pixels of a 1080x1920 frame."""
import json,sys
K=lambda *p:[dict(t=a,v=b,**({'ease':e[0]} if e else {})) for a,b,*e in p]
D=3582.8
z=lambda s:D*(1-1/s)          # camera distance that shows depth 0 at s times its size
S0=1080/1728
V=['#3a0a9c','#a63cff','#f7e6ff']; B=['#0a2a9c','#3c9cff','#e6f7ff']
def layer(i,file,depth=0,over=1.0,**k): return dict(id=i,file='layers/'+file,x=k.pop('x',540),y=k.pop('y',960),depth=depth,scale=S0*over,**k)
def mesh(soft=(),amp=12,speed=.8,wl=.35): return dict(cols=54,rows=96,soft=[list(b) for b in soft],falloff=.5,wind=dict(amp=amp,wavelength=wl,speed=speed,lean=.5,z=.3,turbulence=.35),shade=.05)
def panel(n,soft=(),amp=12,relief=260,bgdepth=700,glow=None,over=1.04,speed=.8,bg=None,bgover=None):
    L=[layer('bg',(bg or n+'_bg.png'),bgdepth,bgover or over*1.1,blur=.6), dict(layer('fig',n+'_fig.png',0,over,figure=True,mesh=mesh(soft,amp,speed)),depthFile=f'layers/{n}_figd.png',relief=relief)]
    if glow: L.append(dict(layer('glow',n+'_glow.png',-2,over,blend='add',noOcclude=True,emissive=0,anim=dict(emissive=glow),mesh=mesh(soft,amp,speed)),depthFile=f'layers/{n}_figd.png',relief=relief))
    return L
aura=lambda i,c=V,spread=.06,gain=1.5,**k:dict(type='aura',behind='fig',frontAfter='zzz',colors=c,gain=gain,frontGain=.05,scale=6,rise=.9,spread=spread,blur=1,resolution=.5,pulseHz=.9,intensity=i,**k)
bloom=lambda s=.55,th=.95:dict(type='bloom',threshold=th,knee=.35,strength=s)
def embers(c='#a63cff',h='#fbeaff',n=90,g=3.5,seed=2,at=(540,1300),area=(1300,1500,900),wind=(120,60,0),size=3.2): return dict(type='sparks',mode='stream',at=list(at),depth=-60,area=list(area),t=-5,count=n,life=[1.6,3.2],speed=[30,170],angle=60,spread=80,wind=list(wind),gravity=-40,drag=.5,size=size,turbulence=30,color=c,hot=h,gain=g,shutter=.6,seed=seed)
def burst(t,at,c='#a63cff',h='#ffffff',n=220,sp=(500,2800),seed=5,g=6,size=3.4,grav=900,area=(60,60,0),**k): return dict(type='sparks',mode='burst',at=list(at),depth=-80,t=t,burst=.07,count=n,life=[.4,1.3],speed=list(sp),angle=90,spread=360,gravity=grav,drag=2.4,size=size,turbulence=30,color=c,hot=h,gain=g,shutter=.75,seed=seed,area=list(area),**k)
def word(f,x,y,t,out,size=1.0,frm=2.4,depth=150,rot=0,behind=True): return dict(id='w'+f,file=f'layers/w_{f}.png',x=x,y=y,depth=depth,scale=size,show=[[t,out]],anim=dict(scale=K((t,frm),(t+.13,.94,'outExpo'),(t+.24,1.03,'inOutQuad'),(out,1.09)),rot=K((t,rot-7),(t+.13,rot,'outExpo'),(out,rot+1.5)),opacity=K((t,0),(t+.05,1),(out-.18,1),(out,0))))
grade=lambda **k:dict(dict(exposure=1,saturation=1.05,contrast=1.04,vignette=.3,grain=.022,chroma=.0016,barrel=.02,shadowTint=[.97,.97,1.05],highTint=[1.01,1,1]),**k)
def shot(n,dur,cam,layers,effects,hand=4,shakes=(),wind=1,gr=None): return dict(width=1080,height=1920,fps=24,duration=dur,camera=dict(fov=30,keys=cam,handheld=dict(pos=hand,rot=.1,freq=.5,seed=n+3),shakes=list(shakes)),wind=dict(dir=[1,-.12],gustiness=.4,gustFreq=.5,seed=n),light=dict(rimDir=[.5,-.8]),groups={},layers=layers,effects=effects,grade=gr or grade())
hit=lambda t,at=(540,960),flash=.25,**k:dict(dict(type='impact',t=t,at=list(at),hold=2,invertSecond=False,chroma=.012,chromaDecay=5,flash=flash,flashDecay=10,lines=dict(amount=.7,dur=.6,count=90),shock=dict(speed=1.5,amp=.03,decay=4),gust=2.2,gustDecay=2),**k)
F={}
hair=[(.25,.12,.45,.2,.8),(.8,.1,.4,.2,.8)]
# 1 the eyes light up, then the camera backs away from the smile
F['s01']=shot(1,3.25,dict(z=K((0,z(1.17)),(.9,z(1.2),'outCubic'),(3.25,z(1.02),'cine')),y=K((0,10),(.9,10),(3.25,0,'cine')),x=K((0,0),(3.25,0)),ox=K((0,-150),(3.25,170,'inOutQuad')),roll=K((0,-3),(3.25,1.2,'cine'))),
 panel('s01',hair,13,relief=330,glow=K((0,.5),(.22,.6),(.42,4.2,'outExpo'),(1.1,1.8,'outCubic'),(3.25,2.4))),[aura(K((0,.2),(.4,.95,'outExpo'),(3.25,.7)),spread=.05),bloom(.6),embers()],shakes=[dict(t=.38,amp=10,decay=7,freq=13,roll=.02)])
# 2 from behind: alone in front of the gate
F['s02']=shot(2,3.5,dict(z=K((0,z(1.0)),(3.5,z(1.17),'inOutQuad')),y=K((0,-10),(3.5,-75,'inOutQuad')),ox=K((0,-210),(3.5,200,'inOutQuad'))),
 panel('s02',[(.5,.79,.2,.09,1),(.52,.45,.09,.03,.5)],16,relief=90,bg='place_full.png',bgdepth=1500,bgover=1.2),[aura(K((0,.25),(3.5,.42)),spread=.03,gain=.8),bloom(.45,1.0),dict(type='rays',light=dict(x=570,y=520,depth=1500),color='#c98cff',length=.8,decay=.93,strength=K((0,.25),(3.5,.5))),embers('#c9a08c','#ffffff',120,1.2,4,size=3.8),embers(n=60,seed=8)])
F['s02']['layers'][0]['raysSource']=1
# 3 the warning
F['s03']=shot(3,3.1,dict(z=K((0,z(1.35)),(.14,z(1.04),'outExpo'),(.75,z(1.07)),(.9,z(1.3),'outExpo'),(3.1,z(1.38))),x=K((.75,0),(.9,-60,'outExpo'),(3.1,-70)),y=K((0,-150),(.14,0,'outExpo'),(.75,0),(.9,-190,'outExpo'),(3.1,-200)),ox=K((0,200),(3.1,-160)),roll=K((0,4),(.14,-2,'outExpo'),(.75,-2),(.9,3,'outExpo'),(3.1,2))),
 panel('s03',[(.85,.2,.3,.25,1),(.9,.45,.2,.12,.8),(.25,.2,.12,.15,.5)],24,relief=300,speed=1.2),[bloom(.5),embers('#c9a08c','#ffffff',150,1.3,6,wind=(700,60,0)),dict(type='speedlines',amount=K((0,.8),(.45,0),(.86,0),(.92,.65),(1.5,.15),(3.1,.1)))],hand=9,shakes=[dict(t=.02,amp=16,decay=6,freq=15,roll=.03),dict(t=.88,amp=14,decay=5,freq=15,roll=.03)])
# 4 half a smile over the shoulder
F['s04']=shot(4,2.7,dict(z=K((0,z(1.06)),(2.7,z(1.28),'cine')),y=K((0,0),(2.7,-170,'cine')),x=K((0,0),(2.7,-60,'cine')),ox=K((0,220),(2.7,-240,'inOutQuad')),roll=K((0,1.5),(2.7,-1.5))),
 panel('s04',[(.3,.08,.35,.12,1),(.85,.15,.25,.15,1),(.3,.72,.15,.12,.4)],14,relief=340,glow=K((0,.2),(1.4,.4),(1.9,2.2,'outExpo'),(2.7,1.6))),[aura(K((0,.35),(1.5,.45),(2,.85,'outExpo'),(2.7,.75)),spread=.045),bloom(.5),embers(seed=11)])
# 5 the king comes down the street
F['s05']=shot(5,4.5,dict(z=K((0,z(1.55)),(1.5,z(1.4),'inOutQuad'),(1.62,z(1.0),'outExpo'),(4.5,z(1.16),'inOutQuad')),y=K((0,560),(1.5,250,'inOutQuad'),(1.62,0,'outExpo'),(4.5,-110,'inOutQuad')),ox=K((0,-200),(4.5,220,'inOutQuad')),roll=K((0,-2),(1.5,-1),(1.62,2,'outExpo'),(4.5,0))),
 panel('s05',[(.33,.58,.08,.09,1),(.71,.58,.08,.09,1)],10,relief=260,bgdepth=1100,glow=K((0,.6),(1.55,.6),(1.75,3,'outExpo'),(4.5,1.6))),[aura(K((0,.4),(1.6,.5),(1.75,1.05,'outExpo'),(4.5,.8)),spread=.06,gain=1.5),bloom(.6),embers('#c9a08c','#ffffff',150,1.3,9),embers(n=80,seed=12),burst(.45,(560,1720),'#c9a08c','#ffe8d0',150,(200,1300),g=1.3,area=(700,60,300)),burst(1.6,(560,1000),'#a63cff',n=240,sp=(400,2600),area=(500,1200,0),behind='fig')],
 hand=6,shakes=[dict(t=.42,amp=22,decay=5,freq=12,roll=.03),dict(t=1.6,amp=30,decay=4.5,freq=12,roll=.04)])
F['s05']['layers'].insert(1,word('rumble',905,1010,1.75,4.45,.72,1.8,depth=420))
# 6 the fist
F['s06']=shot(6,2.0,dict(z=K((0,z(1.45)),(.5,z(1.3),'inOutQuad'),(.62,z(1.02),'outExpo'),(2.0,z(1.14))),ox=K((0,180),(2,-180)),roll=K((0,-5),(.5,-3),(.62,2,'outExpo'),(2,3))),
 panel('s06',[],0,relief=300,bgdepth=500,glow=K((0,.1),(.5,.2),(.62,3.4,'outExpo'),(.85,1.4),(1.0,2.6,'outExpo'),(1.3,1.2),(1.45,2.2,'outExpo'),(2,1.2))),[aura(K((0,.15),(.55,.25),(.66,1.1,'outExpo'),(2,.8)),spread=.05),bloom(.6),burst(.58,(540,900),n=260,sp=(500,2800),area=(500,500,0),behind='fig'),burst(1.0,(200,900),n=90,sp=(300,1600),seed=8,area=(100,500,0),behind='fig'),burst(1.45,(900,900),n=90,sp=(300,1600),seed=9,area=(100,500,0),behind='fig'),embers(seed=14)],shakes=[dict(t=.6,amp=26,decay=4,freq=16,roll=.03)])
F['s06']['layers'].append(word('spark',560,1560,.62,1.98,1.0,2.2,depth=-60,rot=-8))
# 7 KNEEL: the sword comes down; the blow itself is a drawn impact frame
F['s07']=shot(7,2.75,dict(z=K((0,z(1.3)),(.14,z(1.0),'outExpo'),(1.7,z(1.08)),(2.12,z(1.0),'inOutQuad'),(2.3,z(1.9),'inCubic'),(2.75,z(1.75))),y=K((0,-200),(.14,0,'outExpo'),(1.7,-20),(2.12,0),(2.3,-260,'inCubic'),(2.75,-240)),ox=K((0,-200),(2.1,170)),roll=K((0,3),(.14,-2,'outExpo'),(2.1,0),(2.3,5,'inCubic'),(2.75,4))),
 panel('s07',[(.15,.5,.2,.2,1),(.85,.5,.2,.2,1)],16,relief=300,speed=1.1,glow=K((0,1.5),(1.7,1.2),(2.25,4,'inCubic'),(2.75,2))),[aura(K((0,.8),(2.2,1.1),(2.75,.8)),spread=.06),bloom(.6),embers(n=140,seed=15,wind=(-300,200,0)),dict(type='speedlines',amount=K((0,.7),(.6,.12),(1.7,.1),(2.2,.9),(2.75,.5))),hit(2.3,(540,900),flash=.3,invertSecond=True),burst(2.36,(540,900),'#ff5a6e',n=320,sp=(600,3400),seed=17,area=(300,200,0),behind='fig')],hand=8,shakes=[dict(t=.04,amp=22,decay=5,freq=14,roll=.03),dict(t=2.3,amp=44,decay=4,freq=14,roll=.05)])
F['s07']['layers'].append(word('boom',540,955,2.38,2.8,.46,2.2,depth=-40,rot=-6))
# 8 he kneels (composited: the street sheet, the king, Doha's back)
F['s08']=shot(8,4.6,dict(z=K((0,z(1.0)),(4.6,z(1.13),'cine')),y=K((0,20),(4.6,90,'cine')),ox=K((0,280),(4.6,-240,'inOutQuad'))),
 [layer('bg','place_full.png',1500,1.2,blur=.8,raysSource=1,y=900),dict(layer('fig','k8_fig.png',0,.86,x=650,y=1130,tint='#d8c4f2',figure=True,emissive=1.9,mesh=mesh([(.12,.8,.18,.15,1),(.9,.8,.18,.15,1)],9)),depthFile='layers/k8_figd.png',relief=200),
  dict(layer('kglow','k8_glow.png',-2,.86,x=650,y=1130,blend='add',noOcclude=True,emissive=0,anim=dict(emissive=K((0,2),(1.2,.7),(4.6,.5))),mesh=mesh([(.12,.8,.18,.15,1),(.9,.8,.18,.15,1)],9)),depthFile='layers/k8_figd.png',relief=200),
  dict(layer('doha','d8_fig.png',-420,1.12,x=520,y=1090,figure=False,mesh=mesh([(.5,.93,.5,.12,1),(.5,.08,.4,.06,.5)],13)),depthFile='layers/d8_figd.png',relief=120)],
 [aura(K((0,.45),(1.5,.2),(4.6,.15)),spread=.035,gain=.9),bloom(.55,.9),dict(type='rays',light=dict(x=570,y=440,depth=1500),color='#c98cff',length=.8,decay=.93,strength=K((0,.5),(4.6,.35))),embers('#c9a08c','#ffffff',170,1.2,19,wind=(40,20,0),size=3.8)],shakes=[dict(t=.08,amp=26,decay=4,freq=11,roll=.02)])
# 9 her eyes
F['s09']=shot(9,2.6,dict(z=K((0,z(1.02)),(.16,z(1.2),'outExpo'),(2.6,z(1.34),'inOutQuad')),y=K((0,0),(.16,-60,'outExpo'),(2.6,-90)),ox=K((0,-180),(2.6,180,'inOutQuad')),roll=K((0,0),(2.6,-2.5))),
 panel('s09',[(.15,.15,.25,.2,.8),(.9,.2,.25,.3,.8)],9,relief=300),[bloom(.45),embers('#8cc8ff','#ffffff',60,2.5,21)],hand=6)
# 10 the gate is mine, and back into the eyes where the film began
F['s10']=shot(10,5.6,dict(z=K((0,z(1.0)),(2.1,z(1.07),'inOutQuad'),(2.3,z(1.0),'outExpo'),(3.9,z(1.08),'inOutQuad'),(5.6,z(1.42),'inOutCubic')),y=K((0,0),(3.9,0),(5.6,-60,'inOutCubic')),x=K((3.9,0),(5.6,20,'inOutCubic')),ox=K((0,240),(3.9,-220,'inOutQuad'),(5.6,-190)),roll=K((0,-1.5),(3.9,1.5),(5.6,-3,'inOutCubic'))),
 panel('s10',[(.4,.06,.4,.13,1),(.9,.14,.25,.15,1),(.15,.18,.2,.12,1)],15,relief=340,bgdepth=500,glow=K((0,.4),(2.1,.5),(2.32,3.6,'outExpo'),(3.4,1.5),(5.6,2.4))),[aura(K((0,.4),(2.1,.45),(2.35,1.15,'outExpo'),(5.6,.85)),spread=.06,gain=1.7),bloom(.55),embers(n=120,seed=23),burst(2.3,(540,900),n=260,sp=(500,3000),area=(900,900,0),behind='fig')],shakes=[dict(t=2.3,amp=24,decay=4.5,freq=12,roll=.03)])
for n,e,c in(('s05',1.35,.98),('s07',1.3,1.0),('s08',1.1,1.0),('s06',1.05,1.0)): F[n]['grade']=grade(exposure=e,contrast=c,vignette=.2)
T,at={},0
for n in F: T[n]=round(at,4); at+=F[n]['duration']
if __name__=='__main__':
    for n,s in F.items(): json.dump(s,open(f'scene/{n}.json','w'))
    print(T,'total',round(at,3))
