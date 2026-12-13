"""Render the same eight V20 lines using the previous synthesizer as a listening control."""
import json,sys,subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
sys.path.insert(0,str(Path('../V19').resolve()))
from speech import perform
d=Path('work/GlowPlus')
takes=json.loads((d/'takes.json').read_text())
x=np.zeros(720000);out=Path('work/Listening');out.mkdir(exist_ok=True)
for i,a in enumerate(takes):
    phones,w,sr=perform(i%2,a['line'],out/'scratch.wav')
    hi=phones[-2][1] if phones[-1][0]=='pau' else phones[-1][1]
    lo=phones[0][1] if phones[0][0]=='pau' else 0
    limit=takes[i+1]['start'] if i<7 else 14.98
    speed=max([1.10,.97][i%2],(hi-lo)/(limit-a['start']-.13))
    w=resample_poly(w,round(48000/sr/speed*1000),1000)
    w/=np.sqrt(np.mean(w[w!=0]**2))
    offset=round((a['start']-lo/speed)*48000)
    start=max(0,offset);end=min(len(x),offset+len(w))
    x[start:end]+=w[start-offset:end-offset]*.1
wavfile.write(out/'scratch.wav',48000,np.int16(np.clip(x,-.95,.95)*32767))
for n,src in [('A',out/'scratch.wav'),('B',d/'speech.wav')]:
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ac','1','-af','loudnorm=I=-18:TP=-2:LRA=8','-ar','48000',out/(n+'.wav')],check=True)
(out/'scratch.wav').unlink()
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',out/'A.wav','-i',out/'B.wav','-filter_complex','[0:a][1:a]concat=n=2:v=0:a=1','-c:a','aac','-b:a','160k','Voices-V20.m4a'],check=True)
