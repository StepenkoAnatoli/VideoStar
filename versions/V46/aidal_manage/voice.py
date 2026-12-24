import sys; sys.path.insert(0,'/home/claude/videostar/versions/V45')
from director import voice as V
import numpy as np,json,soundfile as sf
from kokoro_onnx.tokenizer import Tokenizer
sp=V.kokoro('/home/claude/x/tts'); tk=Tokenizer(); hear=V.whisper(); B={"am_michael":.5,"bm_george":.5}
LN=[("run","You run a business.",.86),("list","Orders. Bills. Staff. Customers.",.80),("you","All on you.",.80),("imagine","Imagine, having help.",.80),("aidal","XX helps you manage it all.",.88),("see","You see what matters.",.88),("call","You make the call.",.88),("name","XX.",.8),("end","Helps you manage your business.",.86)]
out={}
for k,t,s in LN:
    p=tk.phonemize(t.replace("XX","Bob"),"en-us"); q=tk.phonemize("Bob","en-us").strip(" .")
    if "XX" in t: p=p.replace(q,"aɪdˈɑːl",1); print(k,p)
    x,sr=sp(p,{"blend":B,"speed":s,"phonemes":True,"say":p}); x=V.trim(np.asarray(x,np.float32)); sf.write(f"snd/{k}.wav",x,sr)
    e=np.sqrt(np.convolve(x*x,np.ones(480)/480,'same')); on=e>.03*e.max()*1.2; d=np.flatnonzero(np.diff(on.astype(int))==1)/sr; f=np.flatnonzero(np.diff(on.astype(int))==-1)/sr
    print(k,round(len(x)/sr,2),'on',d.round(2),'off',f.round(2)); 
    try: print('  heard',hear(np.interp(np.arange(0,len(x),sr/16000),np.arange(len(x)),x).astype(np.float32)))
    except Exception as E: print(E)
