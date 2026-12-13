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
        put(speech,line['start'],w/32768,{'Guide':0,'Iris':-.17,'Pip':.2}[line['who']])
    from timeline import brief
    b=brief(name);kind=b['sound']
    if kind=='porcelain':
        for i,a in enumerate([.34,.57,.94,1.34,3.37,4.12,5.04,6.68,7.09,7.71,8.32,8.81,9.25,10.02,11.84]):
            q=220*2**([0,3,7,10,12,15,19][i%7]/12)
            for j,v in enumerate([1,2.71,4.11]):
                tone(a,q*v,.095/(1+j),.48/(j+1),.5*np.sin(i),7,fx,.002)
            noise(a,.082,650,6600,.044,.44*np.cos(i))
        for i in range(8):
            tone(i*1.83,110*2**([0,7,3,10,5,12,7,15][i]/12),.093,1.61,-.5*(-1)**i,0,music,.22)
        noise(1.24,4.64,170,1160,.061,0,lambda x:np.sin(x*np.pi)**2,air)
    elif kind=='ocean':
        noise(0,15,56,449,.042,.17,lambda x:.85+.15*np.sin(x*17),air)
        for i in range(81):
            tone(.86+i*.166,201+rng.random()*662,.034,.06,np.sin(i)*.65,-180)
        for i,a in enumerate([.19,2.44,5.6,8.43,11.17,12.33]):
            x=np.arange(2*S)/S
            f=(118 if i%2 else 224)*(1+.32*np.sin(2.1*x)+.068*np.sin(11*x))
            phase=np.cumsum(f)*2*np.pi/S
            put(fx,a,.1*(np.sin(phase)+.27*np.sin(2*phase))*np.sin(np.pi*x*.5)**2,.42*(-1)**i)
        for i in range(10):
            tone(i*1.37,73.42*2**([0,7,14,16,12][i%5]/12),.091,2.1,.14,0,music,.66)
    else:
        noise(0,15,91,667,.008,-.14,lambda x:np.ones_like(x),air)
        for a in [.16,1.12,2.14,4.52,5.11,7.57]:
            tone(a,164.8*2**([0,7,12,15,19,10][[.16,1.12,2.14,4.52,5.11,7.57].index(a)]/12),.073,.92,-.24,0,music,.022)
        for a in ([6.99,7.35] if b.get("revision") else [7.94,8.39]):
            tone(a,1410,.078,.267,.39);noise(a,.11,680,5800,.048,.39)
        for i,v in enumerate([0,4,7,11,12,16,19,14,12,7,4,12]):
            a=10.11+i*.386
            tone(a,164.81*2**(v/12),.104,.52,.35*np.sin(i),0,music,.018)
            if i%2==0:tone(a,82.41*2**((v%7)/12),.098,.83,-.25,0,music,.08)
        if b.get('revision'):
            from timeline import melody
            for who,a,dur,hz in melody():
                x=np.arange(int(dur*S))/S
                f=hz*(1-.056*np.exp(-x/.033)+.008*np.sin(33*x))
                phi=2*np.pi*np.cumsum(f)/S
                env=(1-np.exp(-x/.019))*np.minimum(1,(dur-x)/.061)
                if who=='Pip':
                    y=.158*np.sin(phi)+.018*np.sin(2*phi)
                    noise(a,dur,2900,6000,.014,.4)
                else:
                    # Formant-weighted harmonics for an open vowel.
                    y=sum((.16/k+.081*np.exp(-((hz*k-802)/204)**2)+.044*np.exp(-((hz*k-1285)/186)**2))*np.sin(k*phi) for k in range(1,12))
                put(fx,a,y*env,.4 if who=='Pip' else -.28)
        for delay,level in [(.053,.086),(.121,.046),(.206,.031)]:
            n=int(S*delay);air[n:]+=level*speech[:-n,::-1]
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
