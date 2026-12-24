import sys; sys.path[:0]=['/home/claude/videostar/versions/V45','/home/claude/videostar/versions/V38']
from director import score as Q,sound
import numpy as np,soundfile as sf,librosa,subprocess
from scipy.signal import butter,sosfilt
SR=Q.SR; D=25.8; N=int(D*SR); T=np.arange(N)/SR; M=np.zeros((N,2)); X=np.zeros((N,2)); put=Q.put
pn=lambda n,t,v,p=0,d=2.6:put(M,Q.piano(n,d),t,pan=p,gain=v)
def pad(ns,a,b,v,cut=1700,s=1):
    for j,n in enumerate(ns.split()): put(M,Q.strings(n,b-a,s+j,cut),a,pan=(-.3,.3,-.1,.1)[j%4],gain=v)
# a small walk on plucked strings: it goes round like the question, and stops
B=.31; seq="D3 A3 F#3 A3 D3 B3 G3 B3 E3 B3 G3 B3 A2 E3 C#3 E3".split(); t=.15; i=0
while t<8.7:
    put(M,Q.spiccato(round(Q.hz(seq[i%16]),3),1500,i%7),t,pan=.3*(-1)**i,gain=.42 if i%4==0 else .27); i+=1; t+=B
for a,n,v in((.15,"D4",.2),(2.35,"F#4",.18),(4.45,"G4",.24),(7.1,"A4",.2)): pn(n,a,v)
def bell(f,d,v): t=Q._t(d); return v*sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*q) for r,a,q in((1,1,3),(2.76,.5,5),(5.4,.25,9)))*np.clip(t/.002,0,1)
w=Q._t(.42); put(X,Q._noise(len(w),300,3800,8)*np.sin(np.pi*np.clip(w/.42,0,1))**2,4.39,gain=.55)                 # the fast turn
def tape(at): t=Q._t(.5); put(X,Q._noise(len(t),1400,7500,4)*np.clip(t/.05,0,1)*np.exp(-((t-.25)/.16)**2)*(.6+.4*np.sin(2*np.pi*33*t)),at,gain=.16,pan=.1)
tape(7.12)
# nobody answers: a phone line, a clock, dust
L=((T>8.95)&(T<12.25)); hum=.016*np.sin(2*np.pi*425*T)*(np.sin(2*np.pi*.5*T)>.2); X+=(hum*L*np.clip((T-9)/.3,0,1)*np.clip((12.2-T)/.2,0,1))[:,None]; X+=(Q._noise(N,200,2400,71)*.004)[:,None]
for k,at in enumerate((9.4,10.4,11.4)): t=Q._t(.05); put(X,(Q._noise(len(t),1600,5200,3)+.6*np.sin(2*np.pi*1900*t))*np.exp(-t*170),at,gain=.17,pan=.4)
# somebody answers
[pn(n,12.02+.08*k,.16+.012*k,-.35+.1*k,3.6) for k,n in enumerate("D3 A3 D4 F#4 A4 D5 F#5 A5".split())]; pad("D3 A3 D4 F#4",12.05,16.0,.20,2000,40); put(M,Q.choir("D3 A3 D4 F#4".split(),4,45),12.05,gain=.30)
for at,f in((13.25,"A5"),(14.1,"D6")): put(X,bell(Q.hz(f),1.2,.07),at)
for a,k in((13.9,1),(14.4,2)): t=Q._t(1.6); put(X,.45*Q._noise(len(t),2500,7000,80+k)*np.exp(-((t-.7)/.38)**2)*(.6+.4*np.sin(2*np.pi*11*t)),a,gain=.10,pan=.5 if k==1 else 0)
pad("G2 D3 B3",16.0,18.8,.18,1900,50); [pn(n,t,.26) for n,t in(("B4",16.1),("D5",17.9))]
t=18.6; i=0
while t<24.4: put(M,Q.spiccato(round(Q.hz("D3 A3 F#3 A3 G2 D3 B3 D3 A2 E3 C#4 E3 D3 A3 F#3 A3".split()[i%16]),3),1300,i%7),t,pan=.3*(-1)**i,gain=.26 if i%4==0 else .17); i+=1; t+=B
pad("D3 F#3 A3 D4",18.6,25.2,.17,2100,70); [pn(n,21.6+.05*k,.27,-.3+.14*k,4) for k,n in enumerate("D2 A2 D3 F#3 A3 D4".split())]; pn("A4",22.7,.24); pn("F#5",23.6,.24); pn("D5",24.5,.24)
music=sound.hall(M,1.9,.17)[:N]; music[int(8.93*SR):int(9.25*SR)]*=np.linspace(1,0,int(9.25*SR)-int(8.93*SR))[:,None]; music[int(9.25*SR):int(12.0*SR)]=0
vo=[]
for k,a,v in(("m1",.4,.95),("m2",2.6,1),("m3",5.35,1),("m4",7.65,1),("m5",12.45,1),("m6",16.9,1),("m7",19.0,1),("name",21.75,1)):
    x,sr=sf.read(f'/home/claude/x/ideas/snd/{k}.wav'); x=librosa.resample(x.astype(np.float32),orig_sr=sr,target_sr=SR)
    if k=="m1": x=sosfilt(butter(4,[420,3200],'band',fs=SR,output='sos'),x); x=np.tanh(x*3.2)*.55
    vo.append((x.astype(np.float32)*v,a))
o=Q.mix(music,vo,sound.hall(X,.8,.08)[:N]*.95,.55); sf.write('/home/claude/x/ideas/mom_0.wav',o,SR)
subprocess.run("ffmpeg -y -v error -i /home/claude/x/ideas/mom_0.wav -af loudnorm=I=-14.5:TP=-1.5:LRA=11 -ar 48000 /home/claude/x/ideas/mom.wav",shell=True)
print([round(20*np.log10(np.sqrt((o[int(t*SR):int((t+.5)*SR)]**2).mean())+1e-9)) for t in np.arange(0,25.5,.5)])
