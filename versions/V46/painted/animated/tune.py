"""Voice settings, tried side by side. Score = words understood first, then how much pitch and loudness move."""
import sys,time,itertools,json,re,torch,numpy as np,soundfile as sf,librosa
torch.set_num_threads(2)
from pathlib import Path
from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_local(Path('/home/claude/x/cb/m'),'cpu'); R='/home/claude/x/gate/v2/ref/'
def life(w,sr):
    f,v,_=librosa.pyin(w.astype(np.float32),fmin=60,fmax=600,sr=sr,frame_length=2048); f=f[v&np.isfinite(f)]; e=librosa.feature.rms(y=w)[0]; e=e[e>e.max()*.05]
    return (round(float(np.std(12*np.log2(f/np.median(f)))),2) if len(f)>5 else 0, round(float(np.std(20*np.log10(e))),1))
def run(jobs,out):
    T=[]
    for tag,text,ref,e,c,t,seed,extra in jobs:
        a=time.time(); torch.manual_seed(seed); w=m.generate(text,audio_prompt_path=ref and R+ref+'.wav',exaggeration=e,cfg_weight=c,temperature=t,**extra).squeeze().numpy(); n=f'{out}/{tag}_e{e}_c{c}_t{t}_s{seed}.wav'; sf.write(n,w,m.sr); p,l=life(w,m.sr); T.append(dict(file=n,text=text,e=e,c=c,t=t,seed=seed,sec=round(len(w)/m.sr,2),pitch=p,loud=l)); print(T[-1],round(time.time()-a),flush=True); json.dump(T,open(out+'/log.json','w'))
if __name__=='__main__':
    J=[]
    S=lambda *a:J.append(a)
    for k in range(5):
        r=('sera_nova','sera_emma')[k%2]; S('v03',"Doha, no! You have no power! Get back! Get back!",r,1.1,(.5,.6)[k%2],.6,10+k,{})
    for k in range(4): S('v09',"Wait. What are you? What... are you?",('sera_nova','sera_emma')[k%2],.8,.5,.6,20+k,{})
    for k in range(3): S('v05',"Who dares to stand before my gate? Who dares?",'king',1.0,.5,.6,30+k,{})
    for k in range(3): S('v07',"You will kneel! Kneel! Kneel before me!",'king',1.2,.6,.6,40+k,{})
    for k in range(3): S('v08',"Forgive me, my lord. My lord.",'king',.7,.5,.6,50+k,{})
    for k in range(2): S('v0102',"Everyone else ran. I was tired of running.",'doha',.6,.5,.6,60+k,{})
    for k in range(2): S('v04',"Yes. That's what I told them. That's what I told them.",'doha',.7,.5,.6,70+k,{})
    for k in range(3): S('v10',"Oh, I forgot to mention. The gate is mine.",'doha',.7,.5,.6,80+k,{})
    run(J,'takes')
