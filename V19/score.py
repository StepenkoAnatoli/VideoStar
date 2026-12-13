"""Original 48 kHz physical cues and music. Time in seconds."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from pathlib import Path
S=48000
def score(name):
    rng=np.random.default_rng(1818)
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
    speech=fx.copy()
    for j in range(8):
        rate,w=wavfile.read(d/f'{j}.wav')
        assert rate==S
        put(speech,0,w.astype(float)/32768,.19 if j%2 else -.19)
    root={'Wish':293.665,'Reef':220,'Comet':246.94}[name.removesuffix('Plus')]
    for side in [-.8,.8]:
        noise(0,15,90,310,.003,side,lambda x:1+.46*np.sin(x*26),air)
    for a in [5.89,7.33,9.09,12.44]:
        noise(a,.1,1160,6130,.061,0)
        tone(a,186,.12,.046,bend=160)
        tone(a+.046,502,.047,.068)
    noise(11.53,.91,200,1720,.019,-.44,lambda u:np.sin(u*np.pi))
    if name.startswith('Wish'):
        for j in range(3):tone(.03+j*.085,root*2**([7,12,16][j]/12),.049,.32,-.25+j*.21)
        noise(12.36,1.57,530,2480,.012,.42,lambda u:np.sin(u*np.pi))
        tone(13.93,1418,.086,.17,-.1)
        tone(13.97,704,.065,.24,.1)
    elif name=='Reef':
        for j in range(51):tone(rng.uniform(0,14.6),rng.uniform(340,1280),.018,.069,rng.uniform(-.8,.8),-212)
        for a in (1.08,12.53,14.1):tone(a,980,.053,.21,.5)
    else:
        for j in range(24):tone(.042*j,root*2**(j/12),.018,.27,-.79+.065*j)
        noise(11,3.2,530,3700,.013,.29,lambda u:np.sin(u*np.pi))
    for j,n in enumerate([0,7,12,16,14,7,0,4,9,12,14,9,3,9,6,0,3,6]):
        a=.444*j
        tone(a,root*2**(n/12),.033,.221,(-1)**j*.36,0,music,.011)
        if j%4==0:tone(a,root*2**(n/12-1),.041,.64,0,0,music,.08)
    for j,n in enumerate([-12,0,7,11,12,16,19,24,19,16,12]):
        tone(12.03+j*.248,root*2**(n/12),.044,.53,j*.063-.32,0,music,.029)
    # Duck on voiced passages. Preserve the silent beat after the refusal.
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    env=uniform_filter1d(maximum_filter1d(abs(speech).max(axis=1),7500),4600)
    music*=np.clip(1-env[:,None]*1.6,.44,1)
    mix=music+fx+air+speech
    mix[1700:]+=.074*speech[:-1700,::-1]
    for k,v in [('music',music),('speech',speech),('effects',fx),('room',air),('mix',mix)]:
        v=v*np.minimum(1,np.minimum(t/.012,(15-t)/.36))[:,None]
        wavfile.write(d/(k+'.wav'),S,(v*.92/max(1,np.max(abs(v)))*32767).astype('int16'))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:score(n)
