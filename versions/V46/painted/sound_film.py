import sys,numpy as np,soundfile as sf
sys.path[:0]=['/tmp/rv/rules/versions/V45','/tmp/rv/rules/versions/V46']
from director import score as M, sound as Q
from comic import soundfx as X
from shots import T,at as END
SR=48000; n=int(END*SR); mus=np.zeros((n+SR*4,2)); fx=np.zeros_like(mus); vo=np.zeros_like(mus); duckkey=np.zeros(len(mus))
put=lambda b,x,t,g=1,pan=0:M.put(b,x,t,pan=pan,gain=g)
t_=lambda d:np.arange(int(d*SR))/SR
def fade(x,a=.05,b=.3): t=np.arange(len(x))/SR; return x*np.clip(t/a,0,1)*np.clip((t[-1]-t)/b,0,1)
def zap(d,seed,dens=60):
    g=np.random.default_rng(seed); x=np.zeros(int(d*SR))
    for a in g.uniform(0,d-.03,int(dens*d)): i=int(a*SR); k=int(g.uniform(80,900)); x[i:i+k]+=(g.standard_normal(k)*np.exp(-np.arange(k)/(k/4))*g.uniform(.2,1))[:len(x)-i]
    b=Q.band(x,900,11000); t=t_(d)[:len(b)]; h=np.sign(np.sin(2*np.pi*118*t))*.12*(1+np.sin(2*np.pi*31*t)); h=Q.band(h,200,6000); return b/np.abs(b).max()+h
def heart(): t=t_(.9); f=lambda s,q:np.sin(2*np.pi*np.cumsum(52*(1+1.3*np.exp(-(t-s).clip(0)*40)))/SR)*(t>s)*np.exp(-(t-s).clip(0)*13)*q; k=X._noise(.9,180,700,3); return f(0,1)+f(.22,.7)+.35*k*np.exp(-t*60)
def hum(d,f=55): t=t_(d); return fade(sum(np.sin(2*np.pi*f*k*t+.6*np.sin(2*np.pi*(.13*k)*t))/k**1.2 for k in(1,2,3,4.02,6,8.03)),.8,.8)*.3
def rev(x,rt=2.2,wet=.4): return Q.hall(np.stack([x,x],1) if x.ndim==1 else x,rt,wet)
s=T; HIT=s['s07']+2.3
# music
M.dark(mus,0,s['s03']-.1,1000); put(mus,M.choir(('D3','A3','D4'),s['s03']-s['s02'],3),s['s02'],.38); put(mus,M.strings('D5',3.4,5,2600),s['s02'],.10)
put(mus,M.riser(1.5,4),s['s03']-1.5,.35)
M._drums(mus,s['s03'],s['s04']-.1,.5,.62); M._ostinato(mus,s['s03'],s['s04']-.1,('D3','F3'),.6,.85,40,.125); put(mus,M.brass(('D2','A2','D3'),1.6,6,2600),s['s03'],.55)
put(mus,M.strings('D3',3.0,8,1300),s['s04'],.22); put(mus,M.strings('F4',2.7,9,1800),s['s04'],.10); put(mus,M.piano('A4'),s['s04']+.1,.2); put(mus,M.piano('D5'),s['s04']+1.9,.22)
put(mus,M.riser(1.6,12),s['s05'],.45); put(mus,M._tone(M.hz('D1'),M._t(1.7),220,(-.1,0,.1),.7,0,3,14),s['s05'],.4)
r=s['s05']+1.6; put(mus,M.impact(20,3.6),r,.7); put(mus,M.brass(('D1','D2','A2','D3','F3'),2.9,21,3200),r,.6); put(mus,M.choir(('D3','F3','A3','D4'),3.2,22),r,.6); put(mus,M.brass(('A#1','A#2','F3'),1.6,23,2200),r+1.45,.55)
M._ostinato(mus,s['s06'],HIT-.42,('D3','F3','G3','A3'),.55,1.0,60,.125); M._drums(mus,s['s06'],HIT-.42,.4,.85); put(mus,M.riser(HIT-.3-s['s06'],14),s['s06'],.85)
put(mus,M.brass(('D2','G#2','D3'),1.3,31,3000),s['s07'],.8)
put(mus,M.impact(33,4.2),HIT,1.8); put(mus,M.brass(('D1','D2','A2','D3'),2.2,34,3400),HIT,.8)
put(mus,M.choir(('D3','A3'),4.0,41),s['s08']+1.6,.28); put(mus,M.strings('A4',4.0,42,1500),s['s08']+1.6,.08); put(mus,M.piano('D3'),s['s08']+3.2,.35); put(mus,M.piano('F4'),s['s08']+3.35,.28)
put(mus,M.strings('C#6',2.5,43,5000),s['s09'],.10); put(mus,M.strings('D5',2.5,44,4000),s['s09'],.09)
put(mus,M.strings('D3',2.4,45,1200),s['s10'],.22); put(mus,M.riser(1.3,46),s['s10']+1.0,.4)
r=s['s10']+2.3; put(mus,M.impact(50,3.6),r,1.1); M._ostinato(mus,r,END-.35,('D3','A#2'),.6,.85,70,.125); M._drums(mus,r,END-.35,.42,.6)
for i,c in enumerate(M.MINOR[:2]): M._bar(mus,r+i*1.5,1.5,c,80+30*i,.8,.42,.55,1.0)
mus=rev(mus,2.8,.24)
# silence before the blow, and a hole after it
def hole(b,a,e,g=.03,r=.05): i,j=int(a*SR),int(e*SR); k=np.ones(len(b)); k[i:j]=g; q=int(r*SR); k[i-q:i]=np.linspace(1,g,q); b*=k[:,None]
hole(mus,HIT-.36,HIT); q=int((HIT+1.9)*SR); 
# effects
bed=X.weather(END+4,np.zeros(int((END+4)*20)+2),11)*2.0; fx[:len(bed)]+=bed[:len(fx)]
put(fx,hum(s['s03'],55),0,.35); put(fx,hum(3.7,73.4),s['s02'],.4); put(fx,X.fwoom(3),.33,.8); put(fx,zap(.5,2),.36,.25)
for k,g,pan in(('s03',.7,-.3),('s05',.6,.3),('s10',.4,0)): put(fx,X.whoosh(5),max(0,s[k]-.12),g,pan)
put(fx,X.whoosh(8),s['s03']+.72,.6,.3)
for a in (.5,1.55): put(fx,heart(),s['s04']+a,.55)
put(fx,X.thoom(6),s['s05']+.42,1.0); put(fx,X.krrk(4),s['s05']+.45,.35); put(fx,X.thunder(3),s['s05']+1.6,.55); put(fx,X.fwoom(9),s['s05']+1.62,.6)
put(fx,X.fwoom(5),s['s06']+.55,.8); put(fx,zap(1.45,7,90),s['s06']+.58,.75); put(fx,X.krrk(11)[:int(.5*SR)],s['s06']+.05,.35)
put(fx,X.whoosh(12),HIT-.62,.9); 
put(fx,X.thunder(7),HIT,1.7); put(fx,X.clang(4),HIT,.75); put(fx,X.thoom(9),HIT,1.0)
put(fx,X.thoom(12),s['s08']+.1,1.0); put(fx,X.krrk(17),s['s08']+.15,.4); put(fx,X.clang(9)*np.exp(-t_(2.2)*2),s['s08']+.18,.18)
for a in (.1,1.05,1.9): put(fx,heart(),s['s09']+a,.8)
put(fx,X.fwoom(21),s['s10']+2.28,1.0); put(fx,zap(.8,31),s['s10']+2.3,.3); put(fx,X.whoosh(33),END-1.3,.35)
hole(fx,HIT-.34,HIT,.02); fx=rev(fx,1.8,.18)
# voices
VO=[('v01',1.15,1,.12),('v02',s['s02']+1.0,1,.14),('v03a',s['s03']+.06,1,.2),('v03b',s['s03']+.9,1,.2),('v04',s['s04']+.75,1,.1),('v05',s['s05']+1.95,1.1,.34),('v07',s['s07']+.06,1.2,.36),('v08',s['s08']+1.9,1.05,.32),('v09',s['s09']+.5,.95,.12),('v10a',s['s10']+.5,1,.1),('v10b',s['s10']+2.75,1.05,.16)]
if __name__=='__main__':
    times={}
    for f,t,g,w in VO:
        x,_=sf.read(f'../voice/{f}.wav'); rms=np.sqrt((x[np.abs(x)>.02]**2).mean()); x=x*(.16/rms)*g; x=np.tanh(x*1.6)/1.6; i=int(t*SR); duckkey[i:i+len(x)]=1; times[f]=(round(t,2),round(t+len(x)/SR,2))
        pad=np.concatenate([x,np.zeros(SR*2)]); y=rev(pad,2.4 if f in('v05','v07','v08') else 1.0,w); e=min(len(vo),i+len(y)); vo[i:e]+=y[:e-i]*2.3
    k=int(.12*SR); d=np.convolve(duckkey,np.hanning(2*k)/k,'same'); d=1-.5*np.clip(d,0,1)
    out=(mus*.62*d[:len(mus),None]+fx*.62*(1-(1-d)*.55)[:,None]+vo)[:n]
    e=int(.06*SR); out[-e:]*=np.linspace(1,0,e)[:,None]; sf.write('mix_raw.wav',out/np.abs(out).max()*.95,SR,subtype='PCM_24'); print(times); print('raw peak',round(float(np.abs(out).max()),2))
