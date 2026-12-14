from pathlib import Path
import subprocess as sp,json,numpy as np,hashlib
d={}
for f in sorted(Path(__file__).parent.glob('*-V16.mp4')):
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-of','json',str(f)]))['streams'][0]
    assert int(stream['sample_rate'])==48000 and stream['channels']==2 and float(stream['duration'])==24
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(f),'-vn','-f','f32le','-'])
    a=np.frombuffer(raw,'<f4')
    assert .1<abs(a).max()<1 and len(a)==2*48000*24
    d[f.stem.split('-')[0]]=dict(peak_dBFS=round(float(20*np.log10(abs(a).max())),2),pcm_sha256=hashlib.sha256(raw).hexdigest())
assert len(d)==5 and d['Final']==d['Clean']
print(json.dumps(d,indent=2))
