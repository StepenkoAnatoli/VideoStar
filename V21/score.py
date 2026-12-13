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
        put(speech,line['start'],w/32768,{'Narrator':0,'Pico':-.24,'Vale':.22}[line['who']])
    if name=='Tram':
        noise(0,15,60,189,.024,.3,lambda u:.23+np.sin(u*np.pi),air)
        noise(0,10.25,381,1523,.012,-.5,lambda u:1-u*u,air)
        # Wheel pairs hit transverse rail joints at distance intervals.
        for x in np.arange(.12,15.75,.64):
            event=10.25-(np.sqrt(x/.3) if x<2.7 else x/1.8+1.5)
            for dt in [0,.084]:
                noise(event+dt,.088,186,4110,.049,.27)
                tone(event+dt,116,.079,.058,-.13,78)
        for a in [.18,1.04,7.26,7.71,8.14]:
            tone(a,912,.044,.27,-.38);tone(a,1372,.022,.21,.35)
        for i in range(27):
            tone(i*.356,73.42*2**([0,3,7,10][i%4]/12),.054,.24,(-1)**i*.56,0,music)
        noise(7.23,3.23,1890,4650,.028,.25,lambda u:np.sin(u*np.pi)**2)
        for f in [108,212,325]:tone(8.55,f,.109,.21,-.12,-29)
        for j in range(3):tone(11.09+.45*j,[110,164.81,220][j],.069,1.17,.21*j-.21,0,music,.15)
    elif name=='Scoop':
        for j in range(39):
            if 21<=j<=25:continue
            note=[0,7,12,9,4,11,14,16][j%8]
            tone(.372*j,196*2**(note/12),.113,.138,(-1)**j*.37,0,music)
            if j%2==0:tone(.372*j,98*2**((note%7)/12),.12,.14,0,0,music)
            noise(.372*j+.182,.092,2220,6900,.018,.31)
        for a in [.38,2.45,5.17,7.02,9.18,10.93,12.32]:
            tone(a,379,.097,.119,-.32,418)
        for a in [3.26,12.35]:
            tone(a,194,.228,.184,.11,371)
            noise(a,.22,90,1030,.086,.31)
        for j in range(4):tone(8.17+j*.144,490-93*j,.14,.146,.25,-57)
        for j in range(6):tone(12.52+.17*j,659*2**(j/12),.065,.35,.09*j)
    else:
        noise(0,15,89,482,.003,-.5,lambda u:1+.42*np.sin(u*8),air)
        tone(.37,493,.059,.33,-.42,249)
        noise(.47,.16,2790,7150,.025,-.43)
        for j,n in enumerate([0,7,12,16,14,7,4,9,11,14,12,7,3,0]):
            tone(.538*j,164.81*2**(n/12),.052,.46,(-1)**j*.29,0,music,.029)
        for a in [9.02,10.53,12.59]:
            noise(a,.135,750,3900,.065,0)
            tone(a,1046,.052,.236,0,-178)
        for j,n in enumerate([-12,0,7,12,16,19,24,21,19,16]):
            tone(9.58+j*.518,220*2**(n/12),.062,.72,.31*np.sin(j),0,music,.073)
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
