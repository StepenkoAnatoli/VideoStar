"""The cut: drawings are held on twos and threes, a blow is a few frames of ink, and all changes lie on whole frames."""
import cv2,json,os,subprocess,numpy as np
from . import hand as H
def clip(path):
    c=cv2.VideoCapture(path); r=[]
    while True:
        ok,i=c.read()
        if not ok: break
        r.append(i)
    if not r: raise SystemExit(f'{path} cannot be read')
    return r
STREAK=4
def picks(n,L,step=2,a=0,b=None,ease=1.0,leave=None):
    """Which of L drawings stands in each of n frames; None where a streak hides the turn. The streak takes four frames,
    however much of the clip it hides, and what is left of the time goes to the drawings before and after it."""
    b=L-1 if b is None else b
    if leave and n>=STREAK+4:
        x,y=max(a,leave[0]-1),min(b,leave[1]+1); m=n-STREAK; p=min(m-2,max(2,round(m*.55))); return picks(p,L,step,a,x,ease)+[None]*STREAK+picks(m-p,L,step,y,b)
    return [int(round(a+(b-a)*min(1,(k//step*step)/max(1,(n-1)//step*step))**ease)) for k in range(n)]
def shot(film,s,D,run):
    """The frames of one shot."""
    W,Hh=film['size']; n=max(1,round(s['seconds']*film['fps'])); g=np.random.default_rng(run+7)
    if s.get('blow'):
        b=s['blow']; x=cv2.resize(cv2.imread(os.path.join(D,b['to']+'.first.png')),(W,Hh)); px,py=b.get('at',[.5,.5]); cx,cy=W*px,Hh*py; ink=tuple(b.get('ink',(40,10,200)))
        P=[lambda:H.blow(W,Hh,cx,cy,run)]*2+[lambda:H.blow(W,Hh,cx,cy,run+1,True)]*2+[lambda:H.ink(H.zoom(x,1.18),dark=(20,10,24),light=ink)]*2+[lambda:H.ink(H.zoom(x,1.22),dark=ink,light=(20,10,24))]*2
        if b.get('dark'): P=[lambda:H.blow(W,Hh,cx,cy,run,True)]+[lambda:H.ink(x,dark=(60,20,10))]*2
        return [P[min(k,len(P)-1)]() for k in range(n)]
    L=clip(os.path.join(D,s['id']+'.mp4')) if s.get('frames') else [cv2.imread(os.path.join(D,s['id']+'.first.png'))]; I=picks(n,len(L),s.get('step',2),s.get('from',0),s.get('to'),s.get('ease',1.0),s.get('leave')); out=[]; p0,p1,px,py=s.get('push',[1.0,1.0,.5,.5]); s0,s1=s.get('shake',[0,0])
    for k,i in enumerate(I):
        u=k/max(1,n-1)
        if i is None:                                                # the turn: two or three frames of streaks in the colours of the place
            j=s['leave'][0]-1; q=cv2.resize(L[max(0,j)],(W,Hh)); pal=[tuple(int(v) for v in q[int(y*Hh),int(x*W)]) for x,y in((.1,.2),(.5,.3),(.9,.2),(.5,.55),(.3,.9),(.7,.8))]; r=H.rush(W,Hh,run+k,pal,-4); out.append(cv2.addWeighted(r,.55,cv2.blur(q,(int(W*.16)|1,3)),.45,0)); continue
        f=cv2.resize(L[i],(W,Hh)) if L[i].shape[:2]!=(Hh,W) else L[i]; amp=s0*np.exp(-k/6)+s1*u*u; dx,dy=g.normal(0,1,2)*amp*W/1280; f=H.zoom(f,max(1.0,p0+(p1-p0)*u**2)+(.012 if amp>1 else 0),px,py,dx,dy)
        if s.get('lines') and (k%6<4 or u>.7): l=s['lines']; x,y=l.get('at',[.5,.5]); f=H.spikes(W,Hh,W*x,Hh*y,run+k//2,l.get('n',80),l.get('inner',.42),(14,8,16),base=f)
        out.append(f)
    return out+[out[-1]]*s.get('hold',0)
def make(film,D,out,tail=20):
    W,Hh=film['size']; F=film['fps']; p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{Hh}','-r',str(F),'-i','-','-c:v','libx264','-crf','14','-preset','medium','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',out],stdin=subprocess.PIPE); k=0; T={}
    for r,s in enumerate(film['shots']):
        T[s['id']]=k/F
        for f in shot(film,s,D,100+r*17): p.stdin.write(cv2.cvtColor(H.cel(f,k//2),cv2.COLOR_BGR2RGB).tobytes()); k+=1
    for _ in range(tail): p.stdin.write(bytes(W*Hh*3)); k+=1
    p.stdin.close()
    if p.wait(): raise SystemExit('ffmpeg failed')
    return dict(shots=T,end=(k-tail)/F,length=k/F)
