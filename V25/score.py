import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt

def score(p,seconds,file):
    sr=48000
    t=np.arange(seconds*sr)/sr
    rng=np.random.default_rng(p['seed'])
    y=np.zeros((len(t),2))
    place=p['place']
    def bell(start,note,amp,decay,pan=0):
        f=440*2**((note-69)/12)
        u=t[int(start*sr):int((start+decay*5)*sr)]-start
        a=2*np.pi*f*u
        wave=(np.sin(a)+.34*np.sin(2.005*a)+.12*np.sin(3.99*a)*np.exp(-u*5))
        wave*=amp*np.exp(-u/decay)*np.minimum(1,u*120)
        y[int(start*sr):int(start*sr)+len(u)]+=wave[:,None]*[1-pan,1+pan]
    base=[57,53,62,60][place]
    for k,n in enumerate([0,7,12,16,14,7,12,19,16,14,7,4,9,16,12,7,5,12,16,19,14,12,7,4,0]):
        at=k*seconds/26
        bell(at,base+n,.12,.49+place*.08,.24*np.sin(k))
        if k%4==0: bell(at,base+n%12-12,.15,1)
    for j in range(2):
        air=sosfilt(butter(2,[130,1400],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(t)))
        y[:,j]+=.055*air*(1+.65*np.sin(t*2+j*.36))
    # Location cues and two accents at the visitor's landing.
    scale=seconds/15
    moment=t/scale
    if p['acting']==2:
        moment=moment+.66*np.sin(2*np.pi*t/seconds)
    if place==0:
        rumble=sosfilt(butter(2,[60,280],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(t)))
        pan=np.tanh((moment-8)*.9)
        rail=rumble*.42*(1+.42*np.sin(19*moment))*np.exp(-((moment-8)/2.25)**2)
        y+=rail[:,None]*np.stack([1-pan,1+pan],axis=1)
        for start in (7.25,7.6):
            bell(start*scale,83,.068,.65,-.38)
    elif place==1:
        for start in (0.6,5.55,10.4):
            wave=np.exp(-((moment-start)/1.66)**2)
            sea=sosfilt(butter(2,[90,850],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(t)))
            y+=.16*(sea*wave)[:,None]
        bell(5.45*scale,77,.115,.65)
    else:
        for start in (1.1,1.43,7.6,10):
            u=moment-start
            chirp=.033*np.sin(6.283*(1640*u+1320*u*u))*np.exp(-(u/.062)**2)
            y+=chirp[:,None]*[1,.5]
    for start in ([14.25] if p['acting']==3 else [2.7,7.3,13.4] if p['acting']==2 else [3.5,13.65]):
        cue=np.searchsorted(moment,start)/sr
        bell(cue,base+24,.139,.22)
        bell(cue+.12*scale,base+28,.084,.38)
    y[8000:]+=.21*y[:-8000,::-1]
    y*=np.minimum(1,(seconds-t)*2)[:,None]
    write(file,sr,(np.clip(y,-1,1)*26000).astype(np.int16))
