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
if __name__=='__main__' and 'test' in sys.argv:
    engine=model()
    w,d=run('ɪlˈɛvən?',bank['af_heart'],1.)
    print(w.shape,d,len(w)/sum(d));quit()
# Dictionary spellings kept alongside the phonetic direction for repeatable reads.
book={
 'Glow':[("The lights went out!",'ðə lˈIts wɛnt ˈWt!'),('Rent a lantern?','ɹˈɛnt ə lˈæntɚn?'),('Now what?','nˈW wˈʌt?'),('Let them shine.','lˈɛt ðəm ʃˈIn.')],
 'Fold':[('My letter!', 'mI lˈɛɾɚ!'),('Send it by plane?', 'sˈɛnd ɪt bI plˈAn?'),('How will it fly?', 'hˈW wɪl ɪt flˈI?'),('Fold the wings.', 'fˈOld ðə wˈɪŋz.')],
 'Snow':[('The music stopped!', 'ðə mjˈuzɪk stˈɑpt!'),('Hire a band?', 'hˈIɚ ə bˈænd?'),('No more music?', 'nˈO mɔɹ mjˈuzɪk?'),('Try the bells.', 'tɹˈI ðə bˈɛlz.')],
 'GlowPlus':[("I'm scared of the dark.",'Im skˈɛɹd əv ðə dˈɑɹk.'),('Want a lantern?', 'wˈɑnt ə lˈæntɚn?'),("Stay with me?", 'stˈA wɪð mˈi?'),("I'm right here.", 'Im ɹˈIt hˈɪɹ.')]
}
core=[("Six cents. We've got ten.",'sˈɪks sˈɛnts, wiv ɡɑt tˈɛn.'),("Plus five for the check.",'plʌs fˈIv fɚ ðə ʧˈɛk.'),('Eleven?', 'ɪlˈɛvən?'),("Holdshort stopped it.", 'hˈOld ʃˌɔɹt stˈɑpt ɪt.')]
starts=[.13,1.94,3.43,5.65,7.76,8.98,11.12,12.82,14.97]
def build(n):
    base=Path('work')/n;base.mkdir(parents=True,exist_ok=True)
    lines=book[n][:2]+core+book[n][2:]
    starts=globals()['starts'].copy()
    if n.endswith('Plus'):
        lines[4]=('Eleven cents?', 'ɪlˈɛvən sˈɛnts?')
        lines[5]=("That's over our limit.", 'ðæts ˈOvɚ Wɚ lˈɪmɪt.')
        starts[5]=9.13
        starts[7]=12.53
    takes=[];report=[]
    for j,((line,phon),t,limit) in enumerate(zip(lines,starts,starts[1:])):
        variants=[]
        for k in range(2):
            primary,other=('af_heart','af_bella') if j%2==0 else ('am_michael','am_fenrir')
            mix=.16 if k==0 else .36
            style=(1-mix)*bank[primary]+mix*bank[other]
            rate=[.99,1.02,.96,.96,.88,.96,.95,.91][j]+.085*k
            if n.endswith('Plus'):
                rate=[.98,1.01,1.0,.98,1.,.93,.88,.85][j]+.06*k
            for attempt in range(4):
                w,d=run(phon,style,rate)
                assert len(d)==len(phon)+2 and len(w)==600*sum(d)
                # Retain the first and last consonants, trim only boundary silence.
                raw=w.copy()
                edges=np.cumsum(d)/40
                active=np.flatnonzero(abs(w)>.004)
                lo=max(0,min(int(edges[0]*24000),active[0])-410)
                hi=min(len(w),active[-1]+740)
                w=w[lo:hi];seconds=len(w)/24000
                if seconds<limit-t-.135:break
                rate*=1.06*seconds/(limit-t-.135)
            f=np.abs(np.fft.rfft(w*np.hanning(len(w))))**2
            hz=np.fft.rfftfreq(len(w),1/24000)
            hiss=float(f[hz>6500].sum()/f.sum())
            spans=[[x,round(t+edges[i]-lo/24000,5),round(t+edges[i+1]-lo/24000,5)] for i,x in enumerate(phon) if x not in ' ˈˌ!?,.']
            target=[1.24,1.04,1.59,1.51,.79,1.43,1.17,1.41][j]
            if n.endswith('Plus'):target=[1.43,1.15,1.44,1.35,.99,1.38,1.03,1.24][j]
            cost=abs(seconds-target)+.45*abs(rate-1)+max(0,hiss-.1)
            w=sosfilt(butter(2,75,fs=24000,btype='highpass',output='sos'),w)
            w=resample_poly(w,2,1)
            w*=.105/np.sqrt(np.mean(w**2)+1e-12)
            w=.84*np.tanh(w/.84)
            w[:144]*=np.linspace(0,1,144);w[-350:]*=np.linspace(1,0,350)
            wavfile.write(base/f'line{j}-{k}.wav',48000,np.int16(w*32767))
            variants.append((cost,k,w,spans,dict(rate=round(rate,3),seconds=round(seconds,3),penalty=round(cost,4),mix=mix)))
        _,pick,w,spans,_=min(variants)
        a=np.zeros(720000);i=round(t*48000)
        assert len(w)<(limit-t-.1)*48000
        a[i:i+len(w)]=w
        wavfile.write(base/f'{j}.wav',48000,np.int16(a*32767))
        takes.append(dict(who=['Pip','Moss'][j%2],line=line,start=t,end=round(t+len(w)/48000,5),phones=spans))
        report.append(dict(text=line,selected=pick,variants=[x[-1] for x in variants]))
        print(n,j,pick,round(t+len(w)/48000,2),flush=True)
    (base/'takes.json').write_text(json.dumps(takes,indent=1))
    Path(n+'-voices.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    engine=model()
    for n in sys.argv[1:]:build(n)
