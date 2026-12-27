import sys; sys.path[:0]=['/home/claude/videostar/versions/V45','/home/claude/videostar/versions/V38']
from director import score as Q,sound
import numpy as np,soundfile as sf,subprocess,math,film
SR=Q.SR; D=film.END; N=int(D*SR); T=np.arange(N)/SR; M=np.zeros((N,2)); X=np.zeros((N,2)); put=Q.put; g=np.random.default_rng(4)
pn=lambda n,t,v,p=0,d=3.2:put(M,Q.piano(n,d),t,pan=p,gain=v)
def pad(ns,a,b,v,cut=1500,s=1):
    for j,n in enumerate(ns.split()): put(M,Q.strings(n,b-a,s+j,cut),a,pan=(-.3,.3,-.1,.1,0)[j%5],gain=v)
# morning
pad("D3 A3 F#4",0,3.7,.10,1100); [pn(n,t,v,p) for n,t,v,p in(("D3",.15,.26,0),("A3",.55,.20,.2),("F#4",.95,.22,-.2),("E4",1.75,.18,.2),("D4",2.35,.18,0))]
# everything at once
i=0; t=3.4
while t<8.86:
    u=(t-3.4)/5.46; f=Q.hz(("D3","D3","A#2","C3","D3","D#3")[min(5,int(u*6))])*2**((0,0,7,0,12,0,7,3)[i%8]/12); put(M,Q.spiccato(round(f,3),1500+600*int(u*4),i%7),t,pan=-.35 if i%2 else .35,gain=(.22+1.15*u)*(1-.78*((6.75<t<8.75)))*(1.25 if i%4==0 else .8)); i+=1; t+=.172-.045*u
pad("D3 A#3 D4",3.4,6.4,.12,1300,11); pad("D3 A3 D#4 A4",6.2,8.95,.24,2600,21); put(M,Q.riser(3.0,3),5.95,gain=.85)
for k,t in enumerate(np.arange(5.6,8.8,.52)): put(M,Q.drum(k%5,52.),t,gain=.26+.13*k)
# stop
put(X,Q.impact(2,2.4,34.)*np.linspace(1,.0,int(2.4*SR))[:len(Q._t(2.4))],9.0,gain=.42); pad("A5",9.3,12.7,.035,3000,31); pn("D2",12.0,.16);
# help arrives
for k,n in enumerate("D3 A3 D4 F#4 A4 D5 F#5 A5".split()): pn(n,12.62+.085*k,.13+.014*k,-.4+.11*k,3.6)
def bar(a,b,low,ch,v,tune,s,c=.25):
    pn(low,a,.42); pad(ch,a,b+.25,v,2100,s); put(M,Q.choir(ch.split(),b-a+.4,s+5),a,gain=c); [pn(n,a+k*(b-a)/len(tune.split()),.30,.2*(-1)**k,2.6) for k,n in enumerate(tune.split())]
bar(13.4,15.0,"G2","G3 B3 D4",.20,"D5 B4 G4 B4",40,.32); bar(15.0,16.6,"A2","A3 C#4 E4",.24,"E5 C#5 A4 C#5",50,.42)
bar(16.6,18.6,"B2","F#3 B3 D4",.17,"F#4 B4 D5 B4 F#4",60,.18); bar(18.6,20.6,"G2","G3 B3 D4",.19,"B4 D5 G5 D5 A4",70,.22)
for k,t in enumerate(np.arange(16.6,20.5,.2)): put(M,Q.spiccato(round(Q.hz(("B2","G2")[int(t>=18.6)])*2**((0,12,7,12)[k%4]/12),3),1100,k%7),t,pan=.3*(-1)**k,gain=.15)
put(M,Q.impact(9,3.6,29.),20.6,gain=.34); pad("G2 D3 B3 D4",20.6,24.6,.18,2100,80); put(M,Q.choir("G3 B3 D4".split(),4.0,90),20.6,gain=.3); pad("D3 F#3 A3 D4",24.5,28.1,.22,2300,85); put(M,Q.choir("D3 A3 D4 F#4".split(),3.6,95),24.5,gain=.5); [pn(n,24.5+.05*k,.30,-.4+.16*k,4) for k,n in enumerate("D2 D3 A3 D4 F#4 A4".split())]
[pn(n,20.6+.05*k,.30,-.4+.16*k,4) for k,n in enumerate("G2 D3 G3 B3 D4".split())]; [pn(n,t,.26,.1) for n,t in(("B4",21.1),("D5",22.4),("G5",23.6),("F#5",25.4),("D5",26.4))]
# bells: the shop door, and the yes
def bell(f,d,v): t=Q._t(d); return v*sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*q) for r,a,q in((1,1,3),(2.76,.5,5),(5.4,.25,9)))*np.clip(t/.002,0,1)
put(X,bell(2093,1.6,.055),.62,pan=-.5); put(X,bell(2350,1.4,.045),.76,pan=-.5)
c=Q._t(.05); put(X,Q._noise(len(c),900,6000,5)*np.exp(-c*120),19.24,gain=.40,pan=.2); [put(X,bell(f,1.5,.075),19.27+.07*k,pan=.2) for k,f in enumerate((Q.hz("F#5"),Q.hz("A5"),Q.hz("D6")))]
# wind follows the storm of the picture; paper is heard where a sheet really passes, and taps where it lands
sp=np.gradient([film.turn(a) for a in np.arange(0,D,.02)],.02); w=np.interp(T,np.arange(0,D,.02),np.clip(sp,0,1.7)/1.7)*(T>3.1)*(T<9.7)
for k in(0,1):
    a,b,c=[Q._noise(N,l,h,20+k*3+j) for j,(l,h) in enumerate(((90,420),(350,1300),(1500,5200)))]; X[:,k]+=w*(1-.75*((T>6.75)&(T<8.75)))*(.42*a+.30*b*w*(.7+.3*np.sin(2*np.pi*.7*T+k))+.10*c*w*w)
def swish(at,v,pan,d=.34,lo=700,hi=5200):
    t=Q._t(d); e=np.sin(np.pi*np.clip(t/d,0,1))**2*(.62+.38*np.sin(2*np.pi*(24+14*g.random())*t+6*g.random())); put(X,Q._noise(len(t),lo*g.uniform(.7,1.3),hi*g.uniform(.7,1.1),int(g.integers(1e6)))*e,max(0,at-d/2),pan=float(np.clip(pan,-.9,.9)),gain=v)
prev={}; n=0
for t in np.arange(3.0,16.0,.05):
    for p in film.P:
        if not film.show(p,t): prev.pop(p.i,None); continue
        q,_,_=film.pose(p,t); x=q[0]/q[2]; v=(x-prev[p.i])/.05 if p.i in prev else 0
        if p.i in prev and q[2]<1.6 and prev[p.i]*x<0 and abs(v)>.12: swish(t,(.35 if 6.7<t<8.75 else 1)*min(.30,.055*(2/q[2])**2*min(2,abs(v)*2)),x*2); n+=1
        prev[p.i]=x
for p in film.P:
    k=p.i//4
    if k<5: swish(p.born+.2,.13,p.side*.7,.42)
    a=13.15+.13*p.k+.03*k+1.38; x=film.look.slot(p,p.i)[0][0]*3; tt=Q._t(.05); put(X,Q._noise(len(tt),1300,5200,p.i)*np.exp(-tt*130),a,pan=float(np.clip(x,-.8,.8)),gain=.05 if k<12 else .02); 
    if k<8: swish(a-.75,.05,x,.5)
for a in(5.55,9.0): swish(a,.75,0,.42,250,3800)
w2=np.clip((T-20.6)/.5,0,1)*np.clip((27.9-T)/1.5,0,1); wh=Q._noise(N,120,700,77)*(.6+.4*np.sin(2*np.pi*1.9*T))*.05*w2+Q._noise(N,1800,6000,78)*np.clip(np.sin(2*np.pi*.31*T+1),0,1)**3*.016*w2; X+=wh[:,None]
print('passes',n)
music=sound.hall(M,3.0,.26)[:N]; music[int(9.02*SR):int(9.3*SR)]*=np.linspace(1,.55,int(9.3*SR)-int(9.02*SR))[:,None]
vo=[]
for k,a in(("j1",.5),("j2",3.15),("j3",6.85),("j4",10.0),("j5",13.1),("j6",21.3),("name",24.7)):
    import librosa; x,sr=sf.read(f'../snd/{k}.wav'); vo.append((librosa.resample(x.astype(np.float32),orig_sr=sr,target_sr=SR)*(1.45 if k=='j3' else 1.0),a))
o=Q.mix(music,vo,sound.hall(X,1.2,.10)[:N]*.9,.62); sf.write('mix0.wav',o,SR)
subprocess.run("ffmpeg -y -v error -i mix0.wav -af loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:print_format=summary -ar 48000 mix.wav",shell=True)
