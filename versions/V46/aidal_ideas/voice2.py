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
say("j3","The shop, closes, at six.",.80)
say("n4","Who opens, Saturday?",.84,{"am_michael":1},0,True)
