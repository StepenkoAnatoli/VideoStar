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
def performance(takes,tracks):
    turns=[]
    require(len(takes)==8,'line count')
    ts=np.arange(360)/24
    for j,a in enumerate(takes):
        k=a['who'];other='Pip' if k=='Moss' else 'Moss'
        require(k==['Pip','Moss'][j%2] and a['start']<a['end']<=15,'cast')
        gap=round(a['start']-takes[j-1]['end'],3) if j else None
        require(gap==None or gap>.08,'overlap')
        ix=np.flatnonzero((ts>=a['start']-.03)&(ts<=a['end']))
        jaw=max(tracks[k][i]['jaw'] for i in ix)
        leak=max(tracks[other][i]['jaw'] for i in ix)
        require(jaw>.19 and leak<.01,'wrong speaker')
        unseen=sum(int(not all(.025<p<.975 for p in tracks[k][i]['mouth'])) for i in ix)
        require(unseen==0,'jaw out of frame')
        quiet=[i for i in ix if any(ph in ['p','m','b'] and lo<=ts[i]+.031<hi for ph,lo,hi in a['phones'])]
        require(all(tracks[k][i]['jaw']<.01 for i in quiet),'closure')
        turns.append(dict(speaker=k,prior_gap=gap,jaw_peak=jaw,listener_jaw=leak,outside=unseen,closures=len(quiet)))
    return turns
def verify(name):
    d=Path('work')/name
    takes=read(d/'takes.json');tracks=read(d/'performance.json')
    turns=performance(takes,tracks)
    scene=read(name+'-scene.json')
    require(scene['bones']==26 and scene['thick']>=.9*scene['meshes'] and scene['reopen_error']<.0002,'3D')
    a=np.load(d/'geo.npz');view=a['cam']
    require(view[:,7].max()<0 and np.ptp(view[:,3])>.06,'camera side or travel')
    require(all(len(tracks[k])==360 for k in ('Pip','Moss')),'duration')
    report={'turns':turns,'min_camera_distance_to_axis_m':round(float(-view[:,7].max()),4),'blink_frames':{k:sum(row['blink']<.4 for row in tr) for k,tr in tracks.items()}}
    rate,speech=wavfile.read(d/'speech.wav')
    require(rate==48000 and speech.shape==(720000,2),'speech stem')
    names=['Final','Clean'] if name.endswith('Plus') else [name]
    for n in names:
        p=Path(n+'-V20.mp4')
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
            require(np.argmax(np.linalg.norm(x,axis=0))==j%2,'speaker position')
            sim,lag=clock(x.mean(1)/32768,decoded[sl])
            require(sim>.64 and abs(lag)<20,'voice alignment')
            sync.append([sim,lag])
        report[n]=dict(similarity_and_lag_ms=sync,LUFS=m['measured']['input_i'],dBTP=m['measured']['input_tp'])
    caps=captions(takes)
    cps=max(len(line)/(end-start) for start,end,_,line in caps)
    require(cps<20 and all(l[1]<=r[0] for l,r in zip(caps,caps[1:])),'caption timing')
    report['max_dialogue_cps_excluding_speaker']=round(cps,2)
    Path(name+'-performance.json').write_text(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    for name in sys.argv[1:]:
        print(name,verify(name)['blink_frames'])
