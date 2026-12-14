"""Quantitative cues for reviewing performances. Zero meaning is inferred from timbre."""
import json,re
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate,resample_poly
def read(p):return json.loads(Path(p).read_text())
def words(t):return re.findall("[a-z0-9']+",t.lower().replace("’","'"))
def pitches(w):
    x=resample_poly(w,1,4)
    hz=[]
    for k in range(0,len(x)-600,120):
        q=x[k:k+600];q=q-q.mean()
        if np.sqrt(np.mean(q*q))<.012:continue
        q=q*np.hanning(len(q))
        r=correlate(q,q,mode='full')[599:]
        peaks=[i for i in range(30,161) if r[i]>=r[i-1] and r[i]>r[i+1]]
        if not peaks:continue
        pos=max(peaks,key=lambda i:r[i])
        if r[pos]>.48*r[0]:hz.append(12000/pos)
    if len(hz)<4:return None
    return np.round(np.percentile(hz,[10,50,90]),1).tolist()
def analyse():
    takes=read('work/GlowPlus/takes.json')
    result={}
    expected=words(' '.join(a['line'] for a in takes))
    for k in ('A','B'):
        rate,w=wavfile.read('work/Listening/'+k+'.wav')
        assert rate==48000
        w=w/32768
        lines=[]
        for j,take in enumerate(takes):
            end=takes[j+1]['start'] if j<7 else 15
            x=w[round(rate*take['start']):round(rate*end)]
            lines.append({'line':take['line'],'f0_p10_p50_p90_hz':pitches(x),'peak_db':round(20*np.log10(max(abs(x))),2)})
        result[k]={'script_match':words(read(k+'-recognition.json')['heard'])==expected,'turns':lines}
    for n in ('Glow','GlowPlus'):
        tracks=read('work/'+n+'/performance.json')
        result[n]={}
        for role in ('Pip','Moss'):
            x=np.array([row['yaw'] for row in tracks[role]])
            result[n][role]={'opening_yaw_range_deg':round(float(np.degrees(np.ptp(x[:24]))),2),'ending_yaw_deg':round(float(np.degrees(x[-1])),2)}
    Path('delivery.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':analyse()
