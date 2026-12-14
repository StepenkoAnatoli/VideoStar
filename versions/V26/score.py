"""Event timing drives an original synthetic score and effects."""
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
from director import timing

def score(p,seconds,file):
    sr=48000
    t=np.arange(seconds*sr)/sr
    rng=np.random.default_rng(p['seed'])
    y=np.zeros((len(t),2))
    world=p['world']
    def cue(at,hz,vol=.12,decay=.4,pan=0,slide=0,attack=.013,noise=False):
        first=int(sr*at)
        u=t[first:first+int(decay*5*sr)]-at
        if len(u)<2:return
        a=2*np.pi*(hz*u+slide*decay*(u-decay*(1-np.exp(-u/decay))))
        if noise:
            wave=sosfilt(butter(2,hz,fs=sr,output='sos'),rng.normal(size=len(u)))*3
        else:
            wave=np.sin(a)+.28*np.sin(2.005*a)+.15*np.sin(3.99*a)*np.exp(-u*7)
        wave*=vol*np.exp(-u/decay)*np.clip(u/attack,0,1)
        y[first:first+len(u)]+=wave[:,None]*[1-pan,1+pan]
    for channel in range(2):
        air=sosfilt(butter(2,[85,[910,1250,420][world]],fs=sr,btype='bandpass',output='sos'),rng.normal(size=len(t)))
        y[:,channel]=.064*air*(1+.38*np.sin(t*1.6+channel))
    base=[146.83,196,110][world]
    for i,(a,start,length) in enumerate(timing(p)):
        at=start*seconds
        d=length*seconds
        def beat(f,*args,**kwargs):cue(at+d*f,*args,**kwargs)
        if a not in ('collapse','wait'):
            notes=[[0,7,12,16],[12,19,16,24,19,14],[0,12,7]][world]
            for k,n in enumerate(notes):
                if a in ('call','answer') and k>0:break
                hz=base*2**((n+[0,-3,2,0,5,0][i%6])/12)
                beat(k/len(notes),hz,.092,[.63,.16,1.15][world],.24*np.sin(k),attack=[.012,.006,.26][world])
        if a=='approach':
            for j in range(11):beat(.03+.068*j,713,.068,.04,-.4,noise=True)
        if a in ('give','revive','bloom'):
            for k in range(6):beat(.11+k*.09,base*2**((12+[0,4,7,12,16,19][k])/12),.087,.42,(k-3)*.14)
        if a=='collapse':beat(.12,353,.18,.42,-.2,-287)
        if a=='chase':
            for j in range(10):
                beat(np.arccos(1-2*(j+.4)/10)/np.pi,196,.17,.072,-.32,-117)
        if a=='trip':
            beat(.19,871,.107,.31,0,-670)
            beat(.49,2900,.23,.086,noise=True)
            beat(.5,130,.24,.19,0,-82)
        if a=='hatch':
            for k in [.29,.37,.46]:beat(k,4700,.15,.047,.34,noise=True)
            for k in [.63,.76,.81]:beat(k,1310,.122,.094,.35,880)
        if a in ('answer','call'):
            for j in range(3):
                beat(j*.2+.03,(320 if a=='call' else 490)+j*48,.162,.59,.38 if a=='answer' else -.39,-129,.084)
        if a=='reunite':
            for k in range(4):beat(k*.19,base*[2,3,4,5][k],.136,1,attack=.21)
    y[9000:]+=.23*y[:-9000,::-1]
    y*=np.minimum(1,(seconds-t)*1.8)[:,None]
    write(file,sr,(y*(24100/np.max(np.abs(y)))).astype(np.int16))
