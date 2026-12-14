"""Full decode, contact sheets and both sides of each editorial cut."""
import json,sys,subprocess as sp
import numpy as np
from pathlib import Path
from PIL import Image
from director import plan,timing,BRIEFS

def inspect(path):
    name=Path(path).stem.split('-')[0]
    width,height,seconds=(1280,720,9) if name=='Nest' else (1920,1080,18)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    video,audio=info['streams']
    assert (video['width'],video['height'],video['r_frame_rate'])==(width,height,'24/1')
    assert (audio['codec_name'],audio['sample_rate'],audio['channels'])==('aac','48000',2)
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-vf','scale=256:144','-f','rawvideo','-pix_fmt','rgb24','-'])
    frames=np.frombuffer(raw,np.uint8).reshape(-1,144,256,3)
    assert len(frames)==seconds*24
    core=frames[:,10:134,14:242].astype('float32')
    grey=core.mean(axis=-1)
    sd=grey.std(axis=(1,2))
    filled=((grey>22)&(grey<240)).mean(axis=(1,2))
    step=np.abs(np.diff(core,axis=0)).mean(axis=(1,2,3))
    assert sd.min()>10 and filled.min()>.34 and step.min()>0,(sd.min(),filled.min(),step.min())
    sound=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-vn','-f','f32le','-']),np.float32)
    assert .01<abs(sound).max()<1 and abs(len(sound)/96000-seconds)<.03
    cuts=[int(np.ceil(s*(seconds*24))) for a,s,d in timing(plan(BRIEFS[name])) if s>0]
    sheet=np.vstack([np.hstack(row) for row in np.array_split(frames[11::24],seconds//3)])
    Image.fromarray(sheet).save(name+'-view.jpg',quality=94)
    edges=np.vstack([np.hstack([frames[i-1],frames[i]]) for i in cuts]+[np.hstack([frames[0],frames[-1]])])
    Image.fromarray(edges).save(name+'-edges.jpg',quality=94)
    return dict(frames=len(frames),min_contrast=round(float(sd.min()),2),min_midtone_fraction=round(float(filled.min()),3),
                max_step=round(float(step.max()),2),audio_peak=round(float(abs(sound).max()),3),
                cut_frames=cuts,cut_rgb_change=[round(float(step[i-1]),2) for i in cuts])
if __name__=='__main__':
    print(json.dumps({p:inspect(p) for p in sys.argv[1:]},indent=2))
