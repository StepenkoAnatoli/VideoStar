"""Independent measurements from saved rigs, decoded frames and stereo speech."""
import json,hashlib,sys,subprocess as sp
import numpy as np
from scipy.signal import correlate,correlation_lags
from scipy.io import wavfile
from pathlib import Path
from film import captions
def read(p):return json.loads(Path(p).read_text())
def require(ok,why):
    if not ok:raise ValueError(why)
def clock(source,decoded):
    x=source[::3];y=decoded[::3]
    require(min(np.linalg.norm(x),np.linalg.norm(y))>.001,'silence')
    r=correlate(y,x,method='fft')/(np.linalg.norm(x)*np.linalg.norm(y))
    j=int(r.argmax())
    return round(float(r[j]),3),round(float(correlation_lags(len(y),len(x))[j])/16,2)
def verify(name):
    d=Path('work')/name
    takes=read(d/'takes.json')
    rate,speech=wavfile.read(d/'speech.wav')
    require(rate==48000 and speech.shape==(720000,2),'speech stem')
    require(len(takes)==dict(Star=7,StarPlus=8,Tram=7,Scoop=0)[name],'line count')
    report={}
    names=['Final','Clean'] if name.endswith('Plus') else [name]
    for n in names:
        p=Path(n+'-V21.mp4')
        decoded=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',p,'-vn','-ac','1','-ar','48000','-f','f32le','-']),np.float32)
        m=read(p.stem+'.json')
        require(m['sha256']==hashlib.sha256(p.read_bytes()).hexdigest(),'file changed')
        require(m['frames']==360 and abs(float(m['audio'][2])-15)<.04,'duration')
        require(-18<=float(m['measured']['input_i'])<=-14 and float(m['measured']['input_tp'])<=-1,'mix')
        require(all(row['flags']['still_pairs']<=4 and not row['flags']['bright'] and not row['flags']['flat'] for row in m['shots']),'picture')
        sync=[]
        for j,take in enumerate(takes):
            sl=slice(round(take['start']*rate),round(take['end']*rate))
            x=speech[sl].astype(float)
            sim,lag=clock(x.mean(1)/32768,decoded[sl])
            require(sim>.64 and abs(lag)<20,'voice alignment')
            sync.append([sim,lag])
        report[n]=dict(similarity_and_lag_ms=sync,LUFS=m['measured']['input_i'],dBTP=m['measured']['input_tp'])
    for a,b in zip(takes,takes[1:]):require(b['start']>a['end']+.08,'overlap')
    if name=='StarPlus':
        metrics=read(name+'-contact.json')['count_min_max']
        for k in ['shared_grip_in_frame','gift_in_frame','speaker_in_frame']:require(metrics[k][1]==1,k)
    Path(name+'-sync.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    for n in sys.argv[1:]:verify(n)
