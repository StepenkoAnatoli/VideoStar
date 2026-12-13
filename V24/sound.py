"""Original procedural score and Foley, with dialogue envelopes."""
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
import numpy as np,sys,json,subprocess as sp
from pathlib import Path
name=sys.argv[1];plus=name=='final';scene='train' if plus else name
rate=48000;N=(20 if scene=='watch' else 30)*rate
D=Path('work')/name
rng=np.random.default_rng(324)
score,fx,speech=np.zeros((3,N,2))
clock=np.arange(N)/rate
def add(track,start,w,p=0):
 i=int(start*rate);n=min(len(w),N-i)
 if n>0:track[i:i+n]+=np.outer(w[:n],np.sqrt([1-p,1+p]))
def note(t,n,d,v,kind='key',p=0):
 x=np.arange(round(d*rate))/rate
 a=2*np.pi*440*2**((n-69)/12)*x
 if kind=='bow':
    a+=.044*np.sin(35*x)
    w=(np.sin(a)+.26*np.sin(2*a)+.14*np.sin(3*a)+.088*np.sin(4.007*a))*np.sin(np.pi*x/d)**1.24
 else:
    w=(np.sin(a)+.37*np.sin(2.001*a)+.182*np.sin((3.006 if kind=='key' else 4.19)*a)+.09*np.sin(5.02*a))
    w*=np.exp(-x*(9 if kind=='pluck' else 5)/d)*(1-np.exp(-x*212))*np.minimum(1,(d-x)*80)
 add(score,t,w*v,p)
def noise(t,d,v,lo,hi,p=0,rise=False):
 x=np.arange(round(d*rate))/rate
 w=sosfilt(butter(2,[lo,hi],fs=rate,btype='bandpass',output='sos'),rng.normal(size=len(x)))
 env=np.sin(x*np.pi/d)**1.3 if rise else (1-np.exp(-x*1400))*np.exp(-7*x/d)
 add(fx,t,w/w.std()*v*env,p)
def drop(t,f,vol):
 x=np.arange(18400)/rate
 add(fx,t,vol*np.sin(2*np.pi*f*x*(1+1.47*x))*np.exp(-15*x)*(1-np.exp(-600*x)))
if scene=='train':
 for j,chord in enumerate([[50,57,62,65,69],[46,53,60,62,65],[41,48,57,60,64],[48,55,58,62,67],[46,53,57,62,65],[45,52,57,61,64],[50,57,62,65,69],[46,53,60,62,65],[41,48,57,60,67],[48,55,60,64,67]]):
    for k,n in enumerate(chord):
        note(3*j+.042*k,n,4,.017,'bow',.24*(k-2))
        note(3*j+.5*k,n+12,2.88,.047,'key',.23*(k-2))
 for k,n in enumerate([81,79,77,72,74,69]):
    note([0,1,2,3,4,5][k]*.57+10,n,3,.042)
    note(23.37+k*.65,n,3,.053)
 for pan in [-.85,.85]:
    noise(0,27,.008,830,9700,pan,True)
    noise(6,7,.027,48,210,pan,True);noise(18,6,.025,45,325,pan,True)
 for i in range(95):
    t=rng.uniform(0,21);noise(t,.037,.014,3200,6630,rng.uniform(-1,1))
 for i in range(17):
    for t in [7+i*.26,18.6+i*.29]:
        noise(t,.17,.041,98,900,.65-i*.081);noise(t+.094,.13,.022,124,1650)
 for t in [3.6,6.62,19,19.49,20.13,21.1,23.61,24.3,25,26.4,27.8]:
    noise(t,.39,.022,650,5400,.24,True)
 if plus:
    for t,n in [(13,76),(14,79),(15,81),(25.8,76),(26.8,79),(27.8,81),(28.7,84)]:note(t,n,2.5,.052,'bell')
    drop(18.36,950,.05)
elif scene=='watch':
 for i,n in enumerate([26,29,22,24,26]):
    note(i*4,n,5,.11,'bow')
    for j in range(8):note(i*4+j*.5,n+[24,31,36,38,39,43,38,36][j],1.34,.039,'key',(-1)**j*.41)
 for j in range(40):
    noise(j*.5,.071,.108,1420,7800,(-1)**j*.47)
    noise(j*.5+.058,.09,.041,640,1870)
 for t in [0,2.96,4.9,6.5,8.8,10.91,12.7,14,16.85]:
    noise(t,.56,.13,43,216);drop(t,396 if t<12 else 792,.119)
    noise(max(0,t-.64),.73,.03,318,2361,-.14,True)
 for i in range(12):note(16.86+i*.038,50+i*3,3,.031,'bell')
else:
 for j,n in enumerate([48,55,53,48,50,55,48,53,55,48]):
    for k,v in enumerate([0,12,16,19,7,12]):
        note(j*3+k*.5,n+v,.47,.076 if k==0 else .047,'pluck',.33*(-1)**k)
 for j in range(5):noise(j*6,6.4,.008,150,1230,.4,True)
 for t in [.2,.52,1.38,2.2,6.74,7.3,8.1,13.25,14.1,17.4,17.81,25.3]:
    noise(t,.14,.075,215,2540);drop(t,156,.085)
 for j,n in enumerate([67,72,76,79,84,88,91,96]):note(20+j*.44,n,2.1,.078,'bell',.69-.17*j)
 for n in [48,55,64,72]:note(23.23,n,3,.064,'bow')
 for t in [2.25,5.4,9,26.5,28.88]:drop(t,218,.041)
def stamp(t):
 ms=round(t*1000);return f'00:00:{ms//1000:02d},{ms%1000:03d}'
duck=np.ones(N);titles=[]
if scene!='watch':
 for j,a in enumerate(json.loads((D/'takes.json').read_text())):
    start,end=a['start'],a['end']
    titles.append(f"{j+1}\n{stamp(start)} --> {stamp(end)}\n{a['who']}: {a['line']}\n")
    _,w=wavfile.read(D/f"line{j}-{a['pick']}.wav");w=w.astype(float)/32768
    pan={'Moon':.24,'Keeper':-.19,'Mother':.14,'Mio':-.1}[a['who']]
    add(speech,start,w,pan)
    for k in range(1,5):add(speech,start+.078*k,w*(.35 if a['who']=='Mother' else .155)**k,-pan)
    duck=np.minimum(duck,np.interp(clock,[start-.31,start,end,end+.39],[1,.41,.41,1]))
 Path(name.title()+'-V24.srt').write_text('\n'.join(titles))
if plus:duck*=np.interp(clock,[14.4,15,18.4,19.3],[1,0,0,1])
mix=np.tanh(speech+(score+fx)*duck[:,None])
mix*=np.clip((N/rate-clock)/.6,0,1)[:,None]
for k,w in [('mix',mix),('score',score),('effects',fx),('dialogue',speech)]:
 if np.any(w):wavfile.write('work/'+name+k+'.wav',rate,np.int16(np.clip(w,-1,1)*32766))
