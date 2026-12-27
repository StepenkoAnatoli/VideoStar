import sys; sys.path[:0]=['/home/claude/videostar/versions/V45','/home/claude/videostar/versions/V38']
from director import score as Q,sound
import numpy as np,soundfile as sf,librosa,subprocess
SR=Q.SR; D=28.2; N=int(D*SR); T=np.arange(N)/SR; M=np.zeros((N,2)); X=np.zeros((N,2)); put=Q.put; g=np.random.default_rng(4)
pn=lambda n,t,v,p=0,d=3.4:put(M,Q.piano(n,d),t,pan=p,gain=v)
def pad(ns,a,b,v,cut=1500,s=1):
    for j,n in enumerate(ns.split()): put(M,Q.strings(n,b-a,s+j,cut),a,pan=(-.3,.3,-.1,.1)[j%4],gain=v)
# the room at night: fridge, rain far off, a clock
night=1-.55*np.clip((T-12.6)/3,0,1); hum=(np.sin(2*np.pi*50*T)*.35+np.sin(2*np.pi*100*T)+.4*np.sin(2*np.pi*200*T+1))*.010*(1+.1*np.sin(T*2))
for k in(0,1): X[:,k]+=night*(hum+Q._noise(N,900,5200,60+k)*.012*(1+.3*np.sin(T*.7+k)))
def tick(at,v): t=Q._t(.03); put(X,Q._noise(len(t),1800,5200,3)*np.exp(-t*260),at,gain=v,pan=.35)
t=.5
while t<12.4: tick(t,.10+.20*max(0,(t-3)/9)); t+=1.0 if t<6.4 else .5 if t<9.2 else .25
# the breath when he wakes
b=Q._t(.42); put(X,Q._noise(len(b),500,3400,9)*np.sin(np.pi*np.clip(b/.42,0,1))**1.5,.22,gain=.10)
# the pencil: heard while a line is written
def pencil(a,d,v,p):
    n=int(d*SR); t=np.arange(n)/SR; e=np.clip(np.sin(2*np.pi*(6.5+g.random())*t+g.random()*6)*.6+.55,0,1)*np.clip(t/.03,0,1)*np.clip((d-t)/.05,0,1); put(X,Q._noise(n,1500,7000,int(g.integers(1e6)))*e,a,pan=p,gain=v)
import n307 as F
for q in F.Q: pencil(q[5],q[6],.05,(q[1]-384)/500)
for q in F.EX: pencil(q[5],q[6],.06,(q[1]-384)/420)
# worry grows, then stops
pad("D3 D#3",3.2,9.4,.075,900,5); pad("D3 G#3 A3",6.6,12.6,.13,1500,15); pad("D4 D#4",7.2,12.55,.10,2300,25); put(M,Q.riser(3.4,5),9.1,gain=.40)
for k,t in enumerate(np.arange(7.2,12.4,.86)): put(M,Q.drum(k%5,46.),t,gain=.10+.05*k); put(M,Q.drum(k%5+1,46.),t+.20,gain=.06+.03*k)
# help: warm, slow, one note for each answer
pad("D3 A3 D4 F#4",12.75,17.6,.15,1700,40); [pn(n,12.75+.11*k,.20,-.3+.12*k) for k,n in enumerate("D2 D3 A3 D4 F#4 A4".split())]; pn("E4",14.7,.16,.1); pn("F#4",15.8,.18)
pad("G2 D3 B3",17.4,20.0,.13,1700,50); pad("A2 E3 C#4",19.7,22.2,.14,1800,55)
for at,ns in zip([q[8] for q in F.Q],("B4 D5","D5 F#5","C#5 E5","E5 A5")): [pn(n,at+.09*k,.34,.15*(-1)**k,2.6) for k,n in enumerate(ns.split())]; t=Q._t(1.2); put(X,.05*np.sin(2*np.pi*Q.hz(ns.split()[1])*2*t)*np.exp(-t*5)*np.clip(t/.003,0,1),at)
pad("D3 F#3 A3 D4",22.1,27.6,.12,1500,70); [pn(n,24.5+.06*k,.26,-.3+.14*k,4) for k,n in enumerate("D2 A2 D3 F#3 A3 D4".split())]; put(M,Q.choir("D3 A3 D4".split(),3.6,95),24.5,gain=.28); pn("A4",25.6,.20); pn("D5",26.4,.18)
music=sound.hall(M,3.2,.28)[:N]; music[int(12.45*SR):int(12.74*SR)]*=np.linspace(1,.05,int(12.74*SR)-int(12.45*SR))[:,None]
vo=[]
for k,a,v in(("n1",1.0,.85),("n2",3.45,1.1),("n3",5.2,1.5),("n4",6.6,1.5),("n5",9.3,1),("n6",12.95,1),("n9",23.0,.8),("name",24.85,1)):
    x,sr=sf.read(f'/home/claude/x/ideas/snd/{k}.wav'); vo.append((librosa.resample(x.astype(np.float32),orig_sr=sr,target_sr=SR)*v,a))
o=Q.mix(music,vo,sound.hall(X,1.0,.10)[:N]*.9,.66); sf.write('/home/claude/x/ideas/n307_0.wav',o,SR)
subprocess.run("ffmpeg -y -v error -i /home/claude/x/ideas/n307_0.wav -af loudnorm=I=-15:TP=-1.5:LRA=14:linear=true -ar 48000 /home/claude/x/ideas/n307.wav",shell=True)
print([round(20*np.log10(np.sqrt((o[int(t*SR):int((t+.5)*SR)]**2).mean())+1e-9)) for t in np.arange(0,28,.5)])
