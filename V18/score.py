"""Original 48 kHz physical cues and music. Time in seconds."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from pathlib import Path
S=48000
def score(name):
    rng=np.random.default_rng(1818)
    rain=name=='Rain'
    watch=name=='Watch'
    d=Path('work')/name;d.mkdir(exist_ok=True,parents=True)
    t=np.arange(15*S)/S
    fx=np.zeros((len(t),2));music=fx.copy();air=fx.copy()
    def put(dst,start,y,pan):
        i=round(start*S);n=min(len(y),len(t)-i)
        theta=(pan+1)*np.pi/4
        dst[i:i+n]+=y[:n,None]*[np.cos(theta),np.sin(theta)]
    def tone(start,f,a=.1,decay=.18,pan=0,bend=0,dst=fx,soft=.003,over=2.012):
        x=np.arange(int(S*decay*6))/S
        phase=2*np.pi*(f*x+bend*.048*(1-np.exp(-x/.048)))
        y=np.sin(phase)+.31*np.sin(phase*over)*np.exp(-x/decay*2)+.15*np.sin(phase*3.012)
        put(dst,start,y*a*np.exp(-x/decay)*(1-np.exp(-x/soft)),pan)
    def noise(start,dur,lo,hi,a,pan,env=None,dst=fx):
        x=np.arange(round(dur*S))/S
        y=sosfilt(butter(2,[lo,hi],btype='bandpass',fs=S,output='sos'),rng.standard_normal(len(x)))
        put(dst,start,y/np.std(y)*a*(env(x/dur) if env else np.exp(-7*x/dur)),pan)
    for p in [-.85,.85]:
        noise(0,15,62,290 if rain else 162,.009,p,lambda x:1+.42*np.sin(19*x+p),air)
        noise(0,15,550,2800,.0035,p,lambda x:1+.4*np.sin(16*x),air)
    if rain:
        for side in [-.89,.89]:
            noise(0,15,620,9400,.022,side,lambda u:.8+.19*np.cos(13*u),air)
        for a in rng.uniform(0,14.9,390):
            tone(a,rng.uniform(1240,3890),.017,.012,rng.uniform(-1,1),-390)
        for a in [1.12,10.78]:
            noise(a,3.57,42,156,.081,-.26,lambda u: np.sin(np.pi*u)**1.4)
            for f in (392,494,587):tone(a,f,.058,.51,.3,-55,soft=.1)
        for i in range(17):
            a=10.94+.251*i-.0025*i*i
            noise(a,.16,90,1220,.064,-.8+i*.096)
            tone(a,89,.117,.05,-.8+i*.096,48)
    elif watch:
        for i in range(22):
            a=.217+i*.44
            tone(a,811 if i%2 else 1187,.083,.024,(-1)**i*.24,390)
            noise(a,.114,650,8200,.1,(-1)**i*.25)
        for start,dur,n in [(.26,1.58,6),(5.67,1.52,5)]:
            for k in range(n):
                a=start+dur*(k+.5)/n
                tone(a,588+55*k,.114,.066,(k-2)*.133,114)
                noise(a,.116,925,2400,.043,.066*k)
    else:
        for side in [-.79,.79]:
            noise(0,15,110,670,.021,side,lambda u:.62+.27*np.sin(33*u+side),air)
            noise(0,15,1760,3910,.006,side,lambda u:.59+.3*np.sin(13*u+side),air)
        for i in range(46):
            a=i*.312+np.sin(i*.8)*.064
            noise(a,.186,218,1145,.034,.76)
        for a in [.82,2.88,4.37,7.68,8.14,12.76,13.01]:
            tone(a,638 if a<8 else 751,.043,.102,-.34,-210 if a<7 else 255,soft=.016)
        noise(5.48,.31,510,4800,.083,.31)
        tone(5.762,122,.122,.31,.2,110,over=1.59)
        if name.endswith('Plus'):
            noise(4.89,.66,481,2900,.052,.31,lambda u:np.sin(np.pi*u))
            noise(9.49,.727,470,2830,.076,0,lambda u:np.sin(np.pi*u))
            tone(10.19,342,.179,.136,0,104)
            tone(12.02,472,.061,.53,-.53,95)
    import json
    impacts=json.loads((d/'contacts.json').read_text())
    for start,impulse in impacts:
        volume=np.sqrt(impulse/impacts[0][1])
        noise(start,.25,160,3920,.131*volume,.29)
        tone(start,94,.29*volume,.084,.27,126)
        tone(start,1198 if watch else 305,.121*volume,.23,.26,32,over=2.71)
    noise(9.97,.312,174,3970,.124,.1)
    tone(10,78,.29,.154,.13,61)
    tone(10.03,610 if rain else 784,.164,.369,.16,0,over=2.58)
    # Suspended fourth becomes a major sixth after the refusal.
    root=146.832 if rain else 123.47 if watch else 196
    for i,n in enumerate([12,19,21,24,19,16,9,12,7,14,19,17,18,13,7,6,12,13]):
        a=i*.5;f=root*2**(n/12)
        tone(a,f,.084,.395,.23*(-1)**i,0,music,.006 if watch else .029)
        if not i%4:
            for interval in [-12,0,7]:tone(a,root*2**((interval+n%5)/12),.049,.94,0,0,music,.081)
        if i>=11:tone(a+.25,root*1.414,.052,.148,-.18,0,music)
    for i,n in enumerate([-12,0,7,12,16,21,24,28]):
        tone(11.42+i*.317,root*2**(n/12),.123,.74,i*.087-.31,0,music,.036)
    music*=np.interp(t,[0,5.57,5.74,6.14,8.8,9.4,10.6,11.6,15],[1,1,.28,.9,1,.07,.07,1,1])[:,None]
    from scipy.signal import fftconvolve
    mix=music+fx+air
    for channel in [0,1]:
        length=.82 if rain else .42 if watch else .24
        u=np.arange(int(length*S))/S
        ir=rng.normal(size=len(u))*np.exp(-7*u/length)*(u>.016)
        ir*=.152/np.linalg.norm(ir)
        ir[int(S*(.027+.014*channel))]+=.14
        mix[:,channel]+=fftconvolve(fx[:,1-channel],ir)[:len(t)]
    for k,v in [('music',music),('effects',fx),('room',air),('mix',mix)]:
        v=v*np.minimum(1,np.minimum(t/.012,(15-t)/.52))[:,None]
        wavfile.write(d/(k+'.wav'),S,(v*.86/max(1,np.max(abs(v)))*32767).astype('int16'))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:score(n)
