"""Original sound cues with fixed narration. The V12 source provides the voice."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
base=Path(__file__).resolve().parent
sr,v=wavfile.read(base.parent/'V12/case/voice.wav')
assert sr==48000 and v.shape==(24*sr,2)
v=v.astype(float)/32768
t=np.arange(len(v))/sr
duck=1-.56*uniform_filter1d((np.abs(v[:,0])>.028).astype(float),7201).clip(0,.45)/.45
def score(style,rev=False):
    rng=np.random.default_rng(15)
    m=np.zeros_like(v)
    def note(at,f,level=.05,d=.5,pan=0,fall=0,noise=0):
        n=round(at*sr)
        x=t[:min(round(d*sr),len(t)-n)]
        p=2*np.pi*f*x*(1+fall*x/(2*d))
        y=(np.sin(p)+.25*np.sin(2*p)+noise*rng.normal(size=len(x)))
        y*=np.minimum(1,x*500)*np.exp(-5*x/d)*level
        m[n:n+len(x)]+=y[:,None]*np.array([1-pan,1+pan])
    f=[110,146.83,196][style]
    for j,at in enumerate([0,3.75,7.25,10.46,13.5,16.625,20.5]):
        k=f*[1,.75,1,1.125,.667,.5,1][j]
        for r in [1,1.5,2.5 if j!=4 else 2.12]:
            note(at,k*r,.026,3.45,.12*(r-1))
    if style==0:
        for j in range(33):
            note(j*.5,1460 if j%2 else 880,.026,.053,.25*(-1)**j,-.5,.74)
        for j in range(11):
            note(7.25+j*.38 if j<6 else 10.46+(j-6)*.61,365+j*28,.041,.21,0,0,.2)
    elif style==1:
        for j in range(11):
            note(7.25+j*.4 if j<6 else 10.46+(j-6)*.59,220*2**(j/12),.059,.27,.08*j-.4,-.42,.32)
    else:
        for a in [.18,.37,3.75,7.25,10.46,13.55,20.5]:
            note(a,985 if a<12 else 780,.045,.26,-.18,.42 if a<12 else -.42)
        for j in range(7):note(4.3+j*.38,155,.051,.12,.19,-.21,.35)
    for a in [13.5,16.625]:
        note(a,99,.114,.57,0,-.46)
        note(a,760 if style==0 else 475,.064,.19,.07,-.32,.6)
    note(20.5,660,.057,1.35)
    note(20.64,990,.044,1.3)
    if rev:
        note(10.46,210,.07,.28,.22,-.5,.24)
        note(16.69,255,.055,.34,0,-.3,.17)
    m*=duck[:,None]
    mix=v+m
    assert np.abs(mix).max()<.98
    wavfile.write(base/'work'/('Final.wav' if rev else ['Gauge','Measure','Pip'][style]+'.wav'),sr,(mix*32767).astype('int16'))
if __name__=='__main__':
    for s in range(3):score(s)
    score(2,True)
