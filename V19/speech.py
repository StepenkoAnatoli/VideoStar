"""Two local Flite performances. Use each utterance's own Segment relation."""
import ctypes as c
from pathlib import Path
import json,sys
from scipy.io import wavfile
from scipy.signal import resample_poly
import numpy as np
P,S=c.c_void_p,c.c_char_p
lib=c.CDLL('libflite.so.1',mode=c.RTLD_GLOBAL)
def call(name,res,*args,source=lib):
    f=getattr(source,name);f.argtypes=args;f.restype=res;return f
lib.flite_init()
def voice(k):
    v=c.CDLL('libflite_cmu_us_'+k+'.so.1')
    return call('register_cmu_us_'+k,P,S,source=v)(None)
voices=[voice('slt'),voice('rms')]
def perform(k,line,path):
    u=call('flite_synth_text',P,S,P)(line.encode(),voices[k])
    a=call('relation_head',P,P)(call('utt_relation',P,P,S)(u,b'Segment'))
    spans=[]
    while a:
        spans.append([call('item_feat_string',S,P,S)(a,b'name').decode(),call('item_feat_float',c.c_float,P,S)(a,b'end')])
        a=call('item_next',P,P)(a)
    call('cst_wave_save_riff',c.c_int,P,S)(call('utt_wave',P,P)(u),bytes(path))
    call('delete_utterance',None,P)(u)
    rate,w=wavfile.read(path)
    return spans,w.astype(float)/32768,rate
scripts={
 'Reef':['Send the ping!','Wait. What does it cost?','Six cents. We have ten.','The check adds five.','Eleven?','Holdshort stopped it.','Did they hear us?','Look! They found us.'],
 'Wish':['Make a wish!','Can we send the cake?','Six cents. We have ten.','The check adds five.','Eleven?','Holdshort stopped it.','No birthday cake?','Share mine.'],
 'Comet':['Catch that comet!','Can we afford a photo?','Six cents. We have ten.','The check adds five.','Eleven?','Holdshort stopped it.','We missed it?','Make a wish instead.']}
starts=[.19,1.63,3.55,5.78,7.68,8.92,11.06,12.94]
def build(name):
    base=Path('work')/name;base.mkdir(exist_ok=True,parents=True)
    script=scripts[name.removesuffix('Plus')].copy()
    if name=='WishPlus':
        script=["It's my birthday!",'Shall we order cake?','Six cents. We have ten.','The check adds five.','Eleven?','Holdshort blocked it.','No birthday cake?','Here. Half each.']
    data=[]
    for j,(t,line,end) in enumerate(zip(starts,script,starts[1:]+[14.96])):
        phones,w,sr=perform(j%2,line,base/f'{j}.wav')
        lo=phones[0][1] if phones[0][0]=='pau' else 0
        hi=phones[-2][1] if phones[-1][0]=='pau' else phones[-1][1]
        speed=max([1.10,.97][j%2],(hi-lo)/(end-t-.13))
        ratio=round(48000/sr/speed*1000)
        take=resample_poly(w,ratio,1000)
        offset=int((t-lo/speed)*48000)
        dst=np.zeros(720000);i=max(0,offset);h=min(len(dst),offset+len(take))
        dst[i:h]=take[i-offset:h-offset]
        dst/=max(.008,np.sqrt(np.mean(dst[dst!=0]**2)))
        wavfile.write(base/f'{j}.wav',48000,np.int16(np.clip(dst,-7,7)*4500))
        stamp=lambda a:round(t+(a-lo)*ratio*sr/48000000,5)
        data.append(dict(who=['Pip','Moss'][j%2],line=line,start=t,end=stamp(hi),phones=[[ph,stamp(a),stamp(b)] for (ph,b),a in zip(phones,[0]+[x[1] for x in phones]) if ph!='pau']))
        print(j,line,round(speed,2),stamp(hi))
    (base/'takes.json').write_text(json.dumps(data,indent=1))
if __name__=='__main__':
    for n in sys.argv[1:]:build(n)
