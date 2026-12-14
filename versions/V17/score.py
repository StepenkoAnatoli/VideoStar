"""Original 48 kHz physical cues and music. Time in seconds."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from pathlib import Path
S=48000
def score(name):
    rng=np.random.default_rng(170)
    pip=name.startswith('Pip')
    vault=name=='Vault'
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
        noise(0,15,62,290 if pip else 162,.009,p,lambda x:1+.42*np.sin(19*x+p),air)
        noise(0,15,550,2800,.0035,p,lambda x:1+.4*np.sin(16*x),air)
    # A train whistle, a ratchet or a pair of counter-rotating gears
    if pip:
        for a in [.04,10.46]:
            for f in [392,494,587]:tone(a,f,.052,.44,-.34 if a<1 else .3,-44,soft=.083)
        for i in range(21):
            tone(i*.5,1040 if i%2 else 794,.052,.022,.36,170)
            noise(i*.5,.073,1100,6300,.046,.38)
        for a in (2.46,4.11,7.72,8.05,13.45):
            tone(a,824 if a<9 else 580,.052,.103,-.45,-288 if a<8 else 246,soft=.019)
        for i in range(19):
            a=(11.63+.196*i-.002*i*i if name=='PipPlus' else 10.45+.259*i-.0032*i*i)
            noise(a,.19,90,1180,.057,-.8+i*.089)
            tone(a,84,.087,.051,-.8+i*.089,61)
        for i in range(5):noise((11.56 if name=='PipPlus' else 10.6)+i*.55,1.46,110,1400,.024,i*.39-.78,lambda x:np.sin(np.pi*x)**2)
    else:
        for i in range(60 if not vault else 32):
            a=i*(.16 if not vault else .285)
            noise(a,.117,800,6400,.052,(-1)**i*.47)
            tone(a,176+(i%3)*32,.066,.037,(-1)**i*.4,153)
    for i in range(5 if vault else 1):
        a=5.75+i*.37
        p=.33 if pip else 0
        noise(a-.38,.38,330,2400,.035,p,lambda x:x*x)
        for dt,level in [(0,1),(.2,.28),(.278,.1)]:
            noise(a+dt,.193,148,5100,.126*level,p)
            tone(a+dt,98,.34*level,.069,p,129)
            tone(a+dt,1318+i*73 if vault else 349,.151*level,.18,p,0,over=2.71)
    if vault:
        for i in range(8):noise(9.47+.096*i,.31,90,2500,.092,np.sin(i*np.pi/4)*.7)
    stop=10.41 if vault else 10
    noise(9.43,.57,205,1550,.045,.38,lambda x:np.sin(np.pi*x)**2)
    noise(stop,.43,119,5300,.13,.23)
    tone(stop,61,.39,.17,.13,115)
    tone(stop,784 if pip else 221,.172,.34,.22,0,over=2.61)
    # The accumulating cost adds dissonance. Pull out the pulse for the decision.
    base=196 if pip else 130.81 if vault else 164.81
    for i,n in enumerate([0,7,12,16,14,7,0,7,12,19,16,14,13,7,13,12,6,1]):
        a=i*.5
        tone(a,base*2**(n/12),.094,.35,(-1)**i*.22,0,music,.012)
        if i%4==0:tone(a,base*.5,.09,.88,0,0,music,.08)
        if a>=5.75:tone(a+.25,base*2**(6/12),.048,.146,.42,0,music)
    for i,n in enumerate([-12,0,7,12,16,19,24]):
        tone(11.52+i*.323,base*2**(n/12),.12,.696,i*.087-.25,0,music,.039)
    music*=np.interp(t,[0,5.57,5.74,6.14,8.8,9.4,10.6,11.6,15],[1,1,.3,.95,1,.07,.07,1,1])[:,None]
    mix=music+fx+air
    for delay,amount in [(.037,.137),(.072,.086),(.119,.065),(.163,.033)]:
        i=int(S*delay);mix[i:]+=fx[:-i,::-1]*amount
    for k,v in [('music',music),('effects',fx),('room',air),('mix',mix)]:
        v=v*np.minimum(1,np.minimum(t/.012,(15-t)/.52))[:,None]
        wavfile.write(d/(k+'.wav'),S,(v*.86/max(1,np.max(abs(v)))*32767).astype('int16'))
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:score(n)
