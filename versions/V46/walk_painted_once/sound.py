"""Sound from the motion itself: a step where a foot really lands, cloth where the coat really swings, wind and a deep drone under it."""
import numpy as np,json,wave,sys
from scipy.signal import butter,sosfilt
SR=48000; FPS=24; NF=88; N=int(NF/FPS*SR)+SR//4; rng=np.random.default_rng(2); t=np.arange(N)/SR
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,'low',fs=SR,output='sos'),x)
g=np.load('geo.npz'); nm=list(g['names']); F=np.stack([g['J'][:,nm.index(n)] for n in('LeftFoot','RightFoot','LeftToeBase','RightToeBase')],1); hits=[]
for k in (0,1):
    p=F[:,2+k]; v=np.linalg.norm(np.diff(p,axis=0),axis=1)*FPS; on=v<.6
    for i in range(1,NF-1):
        if on[i] and not on[i-1] and (not hits or all(abs(i-h[0])>26 for h in hits if h[1]==k)): hits.append((i,k))
hits.sort(); print('steps at frames',hits)
L=np.zeros(N); R=np.zeros(N)
def add(s,at,g,pan=0):
    a=int(at*SR); 
    if a>=N: return
    s=s[:N-a]; L[a:a+len(s)]+=s*g*np.sqrt((1-pan)/2); R[a:a+len(s)]+=s*g*np.sqrt((1+pan)/2)
for i,k in hits:
    n=int(.5*SR); tt=np.arange(n)/SR; near=.65+.75*i/NF
    thud=np.sin(2*np.pi*(62*tt+18*(1-np.exp(-tt*30))/30))*np.exp(-tt*22); grit=bp(rng.normal(size=n),900,5200)*np.exp(-tt*38)*.55; heel=bp(rng.normal(size=n),180,900)*np.exp(-tt*55)*1.3
    s=thud*.9+grit+heel; add(s,i/FPS,.42*near,-.15 if k else .15)
    for d,g in ((.09,.22),(.19,.13),(.31,.07)): add(lp(s,1800),i/FPS+d,.42*near*g,.5 if d==.09 else -.5)      # walls of the street
wind=lp(rng.normal(size=N),420)*(.6+.4*np.sin(2*np.pi*.23*t+1)); w2=lp(rng.normal(size=N),420)*(.6+.4*np.sin(2*np.pi*.19*t)); L+=wind*.35; R+=w2*.35
dr=(np.sin(2*np.pi*41*t)+.6*np.sin(2*np.pi*61.5*t+.4)+.35*np.sin(2*np.pi*82.4*t))*np.clip(t/3.2,.25,1); dr=np.tanh(dr*1.2)*.16; L+=dr; R+=dr
for c,g in ((30,.09),(56,.13)):                                   # coat swings
    n=int(.7*SR); tt=np.arange(n)/SR; e=np.sin(np.pi*np.clip(tt/.55,0,1))**2; add(bp(rng.normal(size=n),250,1900)*e,(c-5)/FPS,g,-.4)
n=int(1.6*SR); tt=np.arange(n)/SR; add(np.sin(2*np.pi*(34*tt+26*(1-np.exp(-tt*6))/6))*np.exp(-tt*2.6),74/FPS,.55)
s=np.stack([L,R],1); f=np.ones(N); f[-int(.35*SR):]=np.linspace(1,0,int(.35*SR)); f[:2400]=np.linspace(0,1,2400); s*=f[:,None]; s=np.tanh(s*1.1); s*=.80/np.abs(s).max()
w=wave.open('sound.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s*32767).astype('<i2').tobytes()); w.close()
