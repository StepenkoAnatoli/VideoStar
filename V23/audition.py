"""Equal-level repeated dialogue for private listening. Compare casting and delivery."""
from pathlib import Path
import json,numpy as np,subprocess as sp
from scipy.io import wavfile
base=Path('work/EncorePlus')
rows=json.loads((base/'takes.json').read_text())
report=json.loads(Path('EncorePlus-readings.json').read_text())
def program(use_selected):
    result=np.zeros(15*48000,dtype='f')
    for j,r in enumerate(rows):
        k=r['pick'] if use_selected else 0
        start=round(r['start']*48000)
        rate,x=wavfile.read(base/f'line{j}-{k}.wav')
        assert rate==48000
        result[start:start+len(x)]=x/32768
    path=base/('selected.wav' if use_selected else 'base.wav')
    proc=sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','1','-i','-','-af','loudnorm=I=-18:TP=-3:LRA=7','-ar','48000',path],input=result.tobytes(),check=True)
    return wavfile.read(path)[1]
a,b=program(False),program(True)
assert len(a)==len(b)==720000
for name,data in [('AB',[a,b]),('BA',[b,a])]:
    wavfile.write(base/(name+'.wav'),48000,np.concatenate(data))
sp.run(['ffmpeg','-v','error','-y','-i',base/'AB.wav','-c:a','aac','-b:a','160k','Voices-V23.m4a'],check=True)
def distance(k):
    return round(float(np.mean([abs(r['target_st']-r['span_st'][k if k is not None else r['chosen']]) for r in report])),3)
Path('audition.json').write_text(json.dumps(dict(A='first take',B='selected',changed_lines=[j+1 for j,r in enumerate(rows) if r['pick']],pitch_target_mae_semitones=[distance(0),distance(None)],audience_size=0),indent=2))
