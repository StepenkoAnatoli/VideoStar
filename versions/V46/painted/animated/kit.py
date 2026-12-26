"""The Gate Is Mine: ten shots for the engine. Times are seconds inside the shot; positions are pixels of a 1080x1920 frame."""
import json,sys
K=lambda *p:[dict(t=a,v=b,**({'ease':e[0]} if e else {})) for a,b,*e in p]
D=3582.8
z=lambda s:D*(1-1/s)          # camera distance that shows depth 0 at s times its size
S0=1080/1728
V=['#3a0a9c','#a63cff','#f7e6ff']; B=['#0a2a9c','#3c9cff','#e6f7ff']
def layer(i,file,depth=0,over=1.0,**k): return dict(id=i,file='layers/'+file,x=k.pop('x',540),y=k.pop('y',960),depth=depth,scale=S0*over,**k)
def mesh(soft=(),amp=12,speed=.8,wl=.35,bones=()): return dict(bones=list(bones),cols=54,rows=96,soft=[list(b) for b in soft],falloff=.5,wind=dict(amp=amp,wavelength=wl,speed=speed,lean=.5,z=.3,turbulence=.35),shade=.05)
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

import json as _j
LIP=_j.load(open('lips.json')) if __import__('os').path.exists('lips.json') else {}
def bone(area,pivot,inner=.45,rot=None,x=None,y=None,scale=None,osc=()):
    a={k:v for k,v in dict(rot=rot,x=x,y=y,scale=scale).items() if v}; return dict(area=list(area),pivot=list(pivot),inner=inner,anim=a,osc=[dict(prop=p,amp=m,period=T,phase=f) for p,m,T,f in osc])
def windows(seq,at,want):
    """film frames where the mouth shape is the wanted one -> [from, to] inside the shot"""
    W=[];on=None
    for k,v in enumerate(list(seq)+[-1]):
        if v==want and on is None: on=k
        if v!=want and on is not None: W.append([round(at+on/24-.004,4),round(at+k/24-.004,4)]); on=None
    return W
def rig(n,M,depth=0,over=1.04,relief=260,glow=None,fig='_fig',patches=(),**k):
    """one painted figure and its replacement drawings, all bent by the same mesh"""
    L=[dict(layer('fig' if fig=='_fig' else 'fig'+fig,n+'_fig.png',depth,over,figure=True,mesh=M,**k),depthFile=f'layers/{n}_figd.png',relief=relief)]
    for f,w in patches:
        if w: L.append(dict(layer('p'+f,f+'.png',depth-1,over,noOcclude=True,mesh=M,show=w,**k),depthFile=f'layers/{n}_figd.png',relief=relief))
    if glow: L.append(dict(layer('glow'+n,n+'_glow.png',depth-2,over,blend='add',noOcclude=True,emissive=0,anim=dict(emissive=glow),mesh=M,**({kk:v for kk,v in k.items() if kk!='anim'})),depthFile=f'layers/{n}_figd.png',relief=relief))
    return L
back=lambda n,d=700,over=1.15,**k:layer(k.pop('id','bg'),n+'_bg.png',d,over,blur=.6,**k)
