"""Neural line readings with model-native phoneme durations, no remote inference."""
import numpy as np,onnx,onnxruntime as ort,json,sys,os,hashlib
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import resample_poly,butter,sosfilt
root=Path(os.environ.get('VOICE_DIR','models'))
def model():
    a=onnx.load(root/'kokoro-v1.0.int8.onnx')
    # This specific export accumulates 600-sample frame counts before its decoder.
    a.graph.output.append(onnx.helper.make_tensor_value_info('/encoder/Gather_output_0',onnx.TensorProto.INT64,[None]))
    opts=ort.SessionOptions();opts.intra_op_num_threads=3
    return ort.InferenceSession(a.SerializeToString(),opts,providers=['CPUExecutionProvider'])
vocab=json.loads((root/'config.json').read_text())['vocab']
bank=np.load(root/'voices-v1.0.bin')
def run(phon,style,speed):
    tokens=[0]+[vocab[x] for x in phon]+[0]
    w,d=engine.run(None,{'tokens':np.array([tokens],np.int64),'style':style[len(phon)],'speed':np.array([speed],'f')})
    return w,d
def brief(name):return json.loads(Path(name+".json").read_text())
def build(name):
    base=Path('work')/name;base.mkdir(parents=True,exist_ok=True)
    b=brief(name);lines=b['lines']
    takes=[];report=[]
    for j,(t,actor,line,phon,target) in enumerate(lines):
        limit=lines[j+1][0] if j+1<len(lines) else 29.94
        variants=[]
        for k,delta in enumerate([0,-.07,.062]):
            a,b2=b['voices'][actor]
            blend=[.14,.36,.61][k]
            style=(1-blend)*bank[a]+blend*bank[b2]
            rate=target+delta
            for _ in range(4):
                w,d=run(phon,style,rate)
                assert len(w)==600*sum(d) and len(d)==len(phon)+2
                edges=np.cumsum(d)/40
                sound=np.flatnonzero(abs(w)>.004)
                lo=max(0,min(int(edges[0]*24000),sound[0])-380)
                w=w[lo:sound[-1]+810];duration=len(w)/24000
                if duration<limit-t-.13:break
                rate*=1.06*duration/(limit-t-.13)
            spans=[[p,round(t+edges[i]-lo/24000,5),round(t+edges[i+1]-lo/24000,5)] for i,p in enumerate(phon) if p not in ' ˈˌ!?,.']
            w=resample_poly(sosfilt(butter(2,77,fs=24000,btype='highpass',output='sos'),w),2,1)
            w=.82*np.tanh(w*.116/np.sqrt(np.mean(w*w)+1e-10)/.82)
            w[:120]*=np.linspace(0,1,120);w[-326:]*=np.linspace(1,0,326)
            # Prefer authored delivery speed, leave room for the next reaction.
            # Estimate melodic range over voiced 40 ms windows, in semitones.
            f0=[]
            for start in range(0,len(w)-1920,480):
                x=w[start:start+1920:4];x=(x-x.mean())*np.hanning(len(x))
                c=np.correlate(x,x,'full')[len(x)-1:]
                peaks=[u for u in range(30,150) if c[u-1]<c[u]>=c[u+1]]
                if peaks and c[0]>.08:
                    ix=max(peaks,key=lambda u:c[u])
                    if c[ix]>.5*c[0]:f0.append(12000/ix)
            spread=12*np.log2(np.percentile(f0,90)/np.percentile(f0,10)) if f0 else 0.
            intent=b['intent'][j]
            goal={'tired':3.5,'hushed':3.,'empty':3.,'warm':5.8,'surprise':9.,'eager':9.,'proud':7.5,'relief':6.5}[intent]
            score=.053*abs(min(14,spread)-goal)+.34*abs(rate-target)+.5*max(0,duration-(limit-t)*.79)+.12*abs(duration-min(1.9,(limit-t)*.71))
            wavfile.write(base/f'line{j}-{k}.wav',48000,np.int16(w*32767))
            variants.append((score,k,w,spans,round(rate,3),round(float(spread),2)))
        _,k,w,spans,_,_=min(variants)
        assert len(w)/48000<limit-t-.08
        print(name,j,k,round(t+len(w)/48000,2),flush=True)
        takes.append(dict(start=t,end=round(t+len(w)/48000,5),who=actor,line=line,phones=spans,pick=k))
        report.append(dict(intent=intent,target_st=goal,line=line,chosen=k,span_st=[x[-1] for x in variants],rate=[x[-2] for x in variants],cost=[round(x[0],5) for x in variants]))
    (base/'takes.json').write_text(json.dumps(takes,indent=1))
    Path(name+'-readings.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    engine=model()
    for n in sys.argv[1:]:build(n)
