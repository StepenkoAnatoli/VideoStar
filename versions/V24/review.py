"""Decode each frame. Image metrics describe differences, never viewer preferences."""
import json,sys,subprocess as sp,hashlib
import numpy as np
from pathlib import Path
from PIL import Image
shots={'Train':[0,3.6,6.6,9.5,12.25,16,19,23,30],'Clay':[0,3,6,10,12,15,17.33,20,23.4,26.5,28.7,30],'Watch':[0,3,6.5,10,13,16,20],'Reference':[0,15]}
shots['Final']=shots['Clean']=[0,3.6,6.6,9.5,12.25,16,19,23,26.5,30]
def decode(k):
 path=Path('../V23/Final-V23.mp4' if k=='Reference' else k+'-V24.mp4')
 v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams'][:2]
 w,h=(144,256) if v['width']<v['height'] else (256,144)
 raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-vf',f'scale={w}:{h}','-pix_fmt','rgb24','-f','rawvideo','-'])
 frames=np.frombuffer(raw,'uint8').reshape(-1,h,w,3)
 assert len(frames)==shots[k][-1]*24 and v['r_frame_rate']=='24/1' and abs(float(a['duration'])-len(frames)/24)<.05 and a['channels']==2
 g=frames.mean(axis=3,dtype='f')
 step=np.abs(np.diff(g,axis=0)).mean((1,2))
 stats=[]
 cuts=np.ceil(np.array(shots[k])*24).astype(int)
 sheet=Image.new('RGB',(w*4,h*((len(cuts)+2)//4)))
 for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
    q=g[l:r];edge=np.abs(np.diff(q,axis=2)).mean((1,2))
    stats.append([int(l),int(r-1),int(l+edge.argmin()),round(float(q.std((1,2)).min()),2),round(float(step[l:r-1].max()),2)])
    sheet.paste(Image.fromarray(frames[(l+r)//2]),(w*(i%4),h*(i//4)))
 sheet.save('work/'+k+'board.jpg',quality=96)
 f=sp.run(['ffmpeg','-hide_banner','-i',path,'-af','loudnorm=print_format=json','-vn','-f','null','-'],capture_output=True,text=True,check=True).stderr
 m=json.loads(f[f.rindex('{'):f.rindex('}')+1])
 data=dict(size=[v['width'],v['height']],seconds=float(a['duration']),frames=len(g),LUFS=m['input_i'],true_peak=m['input_tp'],mean_absolute_step=round(float(step.mean()),2),low_steps=int((step<.35).sum()),median_luma=round(float(np.median(g)),2),edge=round(float(abs(np.diff(g,axis=2)).mean()),2),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 print(k,data,flush=True)
 data['shots_first_last_softest_minContrast_maxStep']=stats
 Path(k+'-stats.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':
 for k in sys.argv[1:]:decode(k)
