"""Original 48 kHz physical cues and music. Time in seconds."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from pathlib import Path
S=48000
def score(name):
    rng=np.random.default_rng(2020)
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
    import json
    speech=fx.copy()
    for i,line in enumerate(json.loads((d/'takes.json').read_text())):
        _,w=wavfile.read(d/f"line{i}-{line['pick']}.wav")
        put(speech,line['start'],w/32768,{'Guide':0,'Rue':-.17,'Pip':.2}[line['who']])
    from timeline import brief
    b=brief(name);kind=b['sound']
    if kind=='pulse':
        for i in range(60):
            a=i*.25
            noise(a,.031,2600,7600,.054,.3*(-1)**i)
            tone(a,1390+331*(i%2),.048,.019)
            if i%4==0:tone(a,67,.16,.186,0,70,music)
            if i%3==0:tone(a,164.8*2**([0,7,12,15,14,7][(i//3)%6]/12),.066,.48,.36*(-1)**i,0,music,.026)
        for a in [3.96,8.46,11.46]:
            noise(a-.39,.73,230,4850,.043,-.2,lambda x:np.sin(np.pi*x)**3)
            tone(a,740,.073,.46)
    elif kind=='drift':
        for i in range(12):
            for k in [0,7,12,16,23]:
                tone(i*1.26+.017*k,110*2**(([0,5,2,-2][i//3]+k)/12),.03,1.31,np.cos(i+k)*.7,0,music,.52)
        for a in [.13,2.97,5.09,10.45,12.92]:tone(a,877,.052,.44,-.23,413)
    else:
        noise(0,15,142,670,.012,.35,lambda x:.75+.25*np.cos(21*x),air)
        for i in range(22):
            a=.32+i*.628
            tone(a,2440,.015,.065,.63*np.cos(i),-330,air)
            tone(a+.09,2930,.012,.04,.63*np.cos(i),440,air)
        for i in range(6):
            a=4.5+(i+1)*.5
            noise(a,.19,120,1640,.094,(-1)**i*.28)
            tone(a,115,.119,.079,0,49)
        for i in range(28):
            tone(i*.53,196*2**([0,7,14,15,10,7,3,7,12,14,19,15,12,7][i%14]/12),.064,.59,.34*np.sin(i),0,music,.017)
        if b.get("revision"):
            for a,hz,pan in [(8.42,932,-.28),(9.08,1175,-.28),(9.99,932,.5),(10.53,1175,.5)]:
                tone(a,hz,.15,.22,pan,59)
                tone(a,hz*1.5,.051,.32,pan)
        for i in range(5 if b.get("revision") else 11):
            tone((11.51 if b.get("revision") else 9.21)+.29*i,659*2**([0,4,7,12,16,19][i%6]/12),.041,.34,.57*np.sin(i))
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    env=uniform_filter1d(maximum_filter1d(abs(speech).max(axis=1),7500),4600)
    music*=.68*np.clip(1-env[:,None]*1.6,.44,1)
    mix=music+fx+air+speech
    mix[1700:]+=.074*speech[:-1700,::-1]
    for k,v in [('music',music),('speech',speech),('effects',fx),('room',air),('mix',mix)]:
        v=v*np.minimum(1,np.minimum(t/.012,(15-t)/.36))[:,None]
        wavfile.write(d/(k+'.wav'),S,(v*.92/max(1,np.max(abs(v)))*32767).astype('int16'))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:score(n)
