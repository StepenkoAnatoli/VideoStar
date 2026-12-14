"""Generate original score and effects. Reuse the supplied voice stem or pass a local Piper model."""
from pathlib import Path
import sys, wave, numpy as np
from scipy.signal import resample_poly,butter,sosfilt
from math import pi
here=Path(__file__).resolve().parent
out=here.parent/'case';out.mkdir(exist_ok=True)
sr=48000;L=24*sr
cues=[
(.13,3.56,'Why stop a six cent job with ten cents to spend?','Why stop a 6¢ job\nwith 10¢ to spend?'),
(3.84,6.97,'Hold short checks the cost of verification, too.','Holdshort checks the cost\nof verification, too.'),
(7.25,10.18,'In this test, the work costs up to six cents.','In this test, the work\ncosts up to 6¢.'),
(10.45,13.18,'The review adds up to five more.','The review adds\nup to 5¢ more.'),
(13.57,16.28,'Eleven cents. One over budget.','11¢. One over budget.'),
(16.66,20.12,'So the route is blocked before work begins.','The route is blocked\nbefore work begins.'),
(20.52,23.7,'Try the same test in the Hold short repository.','Try the same test in the\nHoldshort repository.')]
def wav(name,y):
    with wave.open(str(out/(name+'.wav')),'wb')as f:
        f.setparams((2,2,sr,0,'NONE','raw'));f.writeframes((np.clip(y,-.99,.99)*32767).astype('<i2').tobytes())
def stamp(x):return '00:00:%02d,%03d'%(int(x),round(x*1000)%1000)
(out/'captions.srt').write_text('\n'.join(f'{j+1}\n{stamp(a)} --> {stamp(b)}\n{c}\n'for j,(a,b,w,c) in enumerate(cues)),encoding='utf8')
def voice(model):
    from piper_tts import PiperVoice,SynthesisConfig
    v=PiperVoice.load(model);y=np.zeros((L,2))
    import io
    for a,b,words,c in cues:
        buf=io.BytesIO()
        with wave.open(buf,'wb')as f:v.synthesize_wav(words,f,SynthesisConfig(length_scale=.95,noise_scale=.49,noise_w_scale=.56,sentence_silence=.11))
        buf.seek(0)
        with wave.open(buf,'rb')as f:
            x=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)/32768
            x=resample_poly(x,sr,f.getframerate())
        ix=np.flatnonzero(abs(x)>.003);x=x[max(0,ix[0]-1300):ix[-1]+3300]
        x=sosfilt(butter(2,76,'highpass',fs=sr,output='sos'),x)
        speed=max(1,len(x)/(sr*(b-a)))
        if speed>1:
            import subprocess
            x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-f','f32le','-ar','48000','-i','-','-af',f'atempo={speed+.016}','-f','f32le','-'],input=x.astype('f4').tobytes()),'<f4')
        print(words,round(speed,2),round(len(x)/sr,2))
        x=.42*np.tanh(x*.136/.42/np.sqrt(np.mean(x**2)))
        y[round(a*sr):round(a*sr)+len(x)]=x[:,None]
    wav('voice',y)
if len(sys.argv)>1:voice(sys.argv[1])
with wave.open(str(out/'voice.wav'),'rb') as f:v=np.frombuffer(f.readframes(L),'<i2').reshape(-1,2)/32768

# All new sounds are synthesized at their final sample rate.
from scipy.ndimage import uniform_filter1d
from scipy.signal import fftconvolve
rng=np.random.default_rng(10939)
music,fx=np.zeros((2,L,2))
time=np.arange(L)/sr
def grid(d):
    return np.arange(round(d*sr))/sr
def ramp(z):
    return np.sin(.5*pi*np.clip(z,0,1))**2
def env(z,a,r):
    return ramp(z/a)*ramp((z[-1]-z)/r)
def air(z,lo,hi):
    x=sosfilt(butter(2,[lo,hi],'bandpass',fs=sr,output='sos'),rng.normal(size=z.size))
    return x/x.std()
def place(bus,t,x,p=0):
    i=round(sr*t)
    a=(1+np.asarray(p))*pi/4
    bus[i:i+len(x)] += np.column_stack([x*np.cos(a), x*np.sin(a)])[:L-i]
def hz(m):
    return 440*2**((m-69)/12)
def osc(phase):
    return np.sin(2*pi*phase)

# A slow chord opens out in stereo. Low fundamentals stay centered.
def chord(t,d,notes,g,attack=.45,release=.65):
    z=grid(d)
    for j,m in enumerate(notes):
        f=hz(m)
        for side in [-1,1]:
            pan=side*(.14 if j==0 else .58+.10*np.sin(j))
            phase=z*f*(1+side*.0013)+.052*osc(z*.72+j*.21+side*.08)
            swell=env(z,attack*(1+j*.23),release)*(1+.12*osc(.39*z+j*.36))
            tone=osc(phase)+.26*osc(2*phase)+.14*osc(3*phase)+.045*osc(5*phase)
            place(music,t,tone*swell*g*[1,.58,.38,.31,.23][j],pan)
chord(0,4.45,[33,52,59,60,67],.029,.24,.92)
chord(3.55,4.2,[29,48,57,64,67],.028)
chord(6.83,4.1,[38,45,53,60,64],.023)
chord(10.05,3.86,[35,50,57,60,65],.020)
chord(13.13,3.42,[28,47,56,62,65],.032,.8,.085)
chord(20.13,3.87,[33,52,59,60,67],.033,.36,.91)
def strike(bus,t,f,g,p,d,hardness=.5):
    z=grid(d)
    x=np.zeros_like(z)
    for ratio,w,tau in [(1,1,1),(2.009,.29,.66),(2.73,.36*hardness,.24),(4.22,.2*hardness,.14)]:
        x+=w*osc(z*ratio*f+.076*hardness*(1-np.exp(-z*200)))*np.exp(-5.4*z/(d*tau))
    place(bus,t,x*g*env(z,.006/(1+4*hardness),.025),p)
for t,m,p in [(0,45,0),(.06,64,-.45),(.39,59,.28),(1.02,57,.14),
              (3.82,53,0),(4.28,60,.32),(5.15,64,-.43),(6.1,67,.19),
              (20.4,45,0),(20.46,57,-.44),(20.62,64,.34),(20.94,71,.52),(23.18,69,-.26)]:
    strike(music,t,hz(m),.074 if m<55 else .047,p,2.3,.22)

# Air rail, carrier motor, landing socket, then the spinning inspection head.
def pressure(t,d,g,lo,hi,p=0,attack=.02,release=.16):
    z=grid(d)
    place(fx,t,air(z,lo,hi)*env(z,attack,release)*g,p)
def latch(t,f,p,g):
    strike(fx,t,f,g,p,.31,1)
    strike(fx,t+.012,f*2.42,g*.48,p*.72,.14,1)
    pressure(t,.053,g*.44,1350,5990,p,.0007,.052)
    pressure(t+.009,.084,g*.53,310,1280,p,.001,.08)
def piston(t,f,g,d):
    z=grid(d)
    phase=f*z+3.1*(1-np.exp(-z*52))
    place(fx,t,(osc(phase)+.28*osc(phase*2))*g*np.exp(-5*z/d)*env(z,.003,.05))
for side in [-1,1]:
    pressure(0,16.56,.004,190,890,side*.91,.2,.15)
    pressure(16.58,7.42,.0019,210,1200,side*.91,.3,.62)
latch(.018,316,-.31,.102)
z=grid(3.71)
rail=osc(273*z-23*z*z)+.29*osc(550*z-46*z*z)+.40*air(z,700,1850)
place(fx,0,.017*rail*env(z,.07,.18)*(.74+.26*osc(4*z+.41*z*z)),.53*np.cos(pi*z/3.71))
pressure(3.02,.72,.041,145,800,-.12,.62,.08)
latch(3.69,163,-.17,.16)
piston(3.70,64,.177,1.04)
latch(3.75,572,.27,.092)
z=grid(12.8)
turn=.68*z+.66*z*z/(z+1.4)+.28*np.maximum(z-9.7,0)**2
rotor=(osc(108*turn)+.28*osc(216*turn)+.64*air(z,450,1320))
place(fx,3.75,.017*rotor*(.70+.30*osc(turn*3))*env(z,.34,.07),.76*osc(turn))
pressure(3.75,.67,.018,1200,3550,.48,.092,.49)
# Six ceramic contacts followed by five heavier brass contacts.
for i,m in enumerate([62,65,69,72,76,81,59,62,65,69,68]):
    j=i if i<6 else i-6
    t=7.3+.4*j if i<6 else 10.55+.52*j
    p=(-.58+.18*j) if i<6 else (.54-.23*j)
    latch(t,420+19*j if i<6 else 248+17*j,p,.088 if i<10 else .154)
    strike(fx,t+.006,hz(m),.091 if i<10 else .126,p,.64 if i<6 else .79,.44)
    piston(t+.008,93 if i<6 else 72,.064,.23)
latch(12.708,182,.08,.084)
latch(12.88,133,0,.095)
piston(12.64,64,.13,.36)
for bus in (fx,music):bus*= (1-.83*ramp((time-12.17)/.16)*ramp((12.63-time)/.055))[:,None]
# Rotor strain winds up in two detuned layers, cut by the brake.
z=grid(2.63)
for s in [-1,1]:
    phase=(92+s*1.5)*z+22*z*z
    strain=osc(phase)+.32*osc(phase*2)+.2*air(z,460,1290)
    place(fx,13.92,.045*strain*(.36+.64*z/2.63)*env(z,.36,.038),s*.57)
piston(13.92,55,.153,.94)
pressure(15.74,.81,.034,425,2330,0,.74,.045)
latch(16.55,148,-.28,.196)
latch(16.61,219,.28,.144)
piston(16.55,59,.22,.64)
pressure(16.604,.4,.024,870,3740,.3,.005,.38)
# Hold on near silence. Release the lock and recall the first chord.
pressure(19.68,.74,.024,310,1460,-.17,.63,.1)
piston(20.4,55,.15,1.08)
latch(20.4,380,.11,.094)
strike(fx,20.406,659,.064,-.28,1.68,.38)

# Short room for metal, longer diffuse return for the pitched bed.
for bus,d,level in [(music,1.43,.23),(fx,.39,.17)]:
    z=grid(d)
    mid=bus.mean(axis=1)
    for ch in range(2):
        ir=air(z,210,4200)*np.exp(-6*z/d)*ramp((z-.014)/.023)
        ir*=level/np.linalg.norm(ir)
        bus[:,ch]+=fftconvolve(mid,ir)[:L]
# Centered speech detector, smooth gain at word boundaries. Preserve the original dialogue stem.
energy=np.sqrt(np.maximum(0,uniform_filter1d(v[:,0]**2,round(.14*sr))))
talk=uniform_filter1d(ramp(energy/.089),round(.13*sr))
music*=((1-.39*talk)*ramp((24-time)/.45))[:,None]
fx*=((1-.22*talk)*ramp((24-time)/.36))[:,None]
mix=v+music+fx
def db(x):
    return 20*np.log10(max(1e-8,np.sqrt(np.mean(x*x))))
for k,x in zip(['music','effects','mix'],[music,fx,mix]):
    assert abs(x).max()<.98
    print(k,'peak dBFS',round(20*np.log10(abs(x).max()),1),'rms',round(db(x),1))
    wav(k,x)
for a,b,_,_ in cues:
    active=(time>=a)&(time<b)&(energy>.04)
    print(a,'speech / bed dB',round(db(v[active])-db((music+fx)[active]),1))
