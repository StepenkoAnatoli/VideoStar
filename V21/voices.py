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
scripts={
 'Tram':[
 (0.13,1,'Stop that tram!', 'stˈɑp ðæt tɹˈæm!'),
 (2.03,1,'Ten cents to cross.', 'tˈɛn sɛnts tə kɹˈɔs.'),
 (4.34,1,'The ticket costs seven.', 'ðə tˈɪkət kɔsts sˈɛvən.'),
 (6.49,1,'But the toll adds four.', 'bʌt ðə tˈOl ædz fˈɔɹ.'),
 (8.63,1,'One cent too much.', 'wˈʌn sɛnt tu mˈʌʧ.'),
 (11.14,1,'The gate stays shut.', 'ðə ɡˈAt stAz ʃˈʌt.'),
 (13.04,1,'Nothing spent.', 'nˈʌθɪŋ spˈɛnt.')],
 'Scoop':[],
 'Star':[
 (.10,0,'My star went out.', 'mI stˈɑɹ wɛnt ˈWt.'),
 (2.04,1,'A new one costs eight.', 'ə nˈu wʌn kɔsts ˈAt.'),
 (4.20,0,'We have ten!', 'wi hæv tˈɛn!'),
 (5.95,1,'Delivery adds three.', 'dəlˈɪvɚi ædz θɹˈi.'),
 (8.12,0,'So, no star?', 'sO, nˈO stˈɑɹ?'),
 (10.30,1,'You can have mine.', 'ju kæn hæv mˈIn.'),
 (13.18,0,'Thank you.', 'θˈæŋk ju.')]}
def build(name):
    base=Path('work')/name;base.mkdir(parents=True,exist_ok=True)
    lines=scripts[name.removesuffix('Plus')].copy()
    if name=='StarPlus':
        lines[-2:]=[(9.66,1,'Take mine.', 'tˈAk mˈIn.'),(11.31,0,"But you'll be dark.",'bʌt jul bi dˈɑɹk.'),(13.13,1,'Then sit closer.', 'ðɛn sɪt klˈOsɚ.')]
    takes=[];report=[]
    for j,(t,role,line,phon) in enumerate(lines):
        limit=lines[j+1][0] if j+1<len(lines) else 14.94
        variants=[]
        for k in range(2):
            a,b=('af_heart','af_bella') if role==0 else ('am_michael','am_fenrir')
            blend=[.18,.42][k]
            style=(1-blend)*bank[a]+blend*bank[b]
            rate=(1.02 if name=='Tram' else .93)+[.025,-.045][k]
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
            score=abs(duration-min(1.63,(limit-t)*(.68 if name=='Tram' else .78)))+.16*abs(rate-1)
            wavfile.write(base/f'line{j}-{k}.wav',48000,np.int16(w*32767))
            variants.append((score,k,w,spans,round(rate,3)))
        _,k,w,spans,_=min(variants)
        assert len(w)/48000<limit-t-.08
        print(name,j,k,round(t+len(w)/48000,2),flush=True)
        takes.append(dict(start=t,end=round(t+len(w)/48000,5),who='Narrator' if name=='Tram' else ['Pico','Vale'][role],line=line,phones=spans,pick=k))
        report.append(dict(line=line,chosen=k,rate=[x[-1] for x in variants],cost=[round(x[0],5) for x in variants]))
    (base/'takes.json').write_text(json.dumps(takes,indent=1))
    Path(name+'-readings.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    engine=model()
    for n in sys.argv[1:]:build(n)
