import sys; sys.path.insert(0,'/home/claude/videostar/versions/V45')
from director import voice as V
import numpy as np,soundfile as sf,librosa
from scipy.signal import lfilter
from kokoro_onnx.tokenizer import Tokenizer
sp=V.kokoro('/home/claude/x/tts'); tk=Tokenizer(); hear=V.whisper(); NAR={"am_michael":.5,"bm_george":.5}
AID="ˈaɪdˌɑːl"
def say(k,t,s,b=NAR,semi=-1,whisper=False):
    p=tk.phonemize(t.replace("Aidal","Bob"),"en-us"); q=tk.phonemize("Bob","en-us").strip(" .")
    if "Aidal" in t: p=p.replace(q,AID,1)
    x,sr=sp(p,{"blend":b,"speed":s,"phonemes":True,"say":p}); x=V.trim(np.asarray(x,np.float32))
    if semi: x=librosa.effects.pitch_shift(x,sr=sr,n_steps=semi)
    if whisper:                                   # the same mouth, breath instead of voice
        n,h=600,150; w=np.hanning(n); y=np.zeros(len(x)+n); g=np.random.default_rng(3); e=np.append(x[0],x[1:]-.86*x[:-1])
        for i in range(0,len(x)-n,h):
            f=e[i:i+n]*w; r=float(np.sqrt((f**2).mean()))
            if r<1e-4: continue
            a=librosa.lpc((f+1e-7*g.normal(size=n)).astype(np.float64),order=26); o=lfilter([1],a,g.normal(size=n)); o*=r/(np.sqrt((o**2).mean())+1e-9); y[i:i+n]+=o*w
        x=y[:len(x)].astype(np.float32); X=np.fft.rfft(x); F=np.fft.rfftfreq(len(x),1/sr); X*=1/(1+(250/np.maximum(F,1))**4); x=np.fft.irfft(X,len(x)).astype(np.float32)
    x=x/np.abs(x).max()*.8; sf.write(f'snd/{k}.wav',x,sr); a=np.interp(np.arange(-8000,len(x)*16000/sr+8000)*sr/16000,np.arange(len(x)),x,0,0).astype(np.float32); print(k,round(len(x)/sr,2),hear(a),flush=True)
L=[("j1","He opened a shop to make bowls.",.86),("j2","Nobody told him it came with a second job.",.9),("j3","The shop closes at six.",.88),("j4","The second job doesn't.",.84),("j5","We're building Aidal, an A I, for the second job.",.88),("j6","So he can get back to the first.",.84),("name","Aidal.",.72)]
for k,t,s in L: say(k,t,s)
ME={"am_michael":1}
for k,t,s in(("n1","Did I order the clay?",.86),("n2","Is rent the first, or the fifth?",.95),("n3","Did I answer Daniel?",.98),("n4","Who opens Saturday?",.98),("n9","Good night.",.8)): say(k,t,s,ME,0,True)
say("n5","When you run a business, you are its memory.",.86); say("n6","We're building Aidal, an A I, so it doesn't all live in your head.",.88)
say("m1","Can you do forty cups by Friday?",1.0,{"af_heart":1},0); say("m2","One moment. I'll ask.",.95,ME,0); say("m3","One moment. I'll ask.",.95,ME,-1); say("m4","I'll ask.",.9,ME,-1.5); say("m5","Yes. We have the clay, and Friday is free.",.9,{"af_heart":.6,"bf_emma":.4},0); say("m6","Yes. Friday.",.9,ME,0); say("m7","Soon, you'll have someone to ask.",.86)
