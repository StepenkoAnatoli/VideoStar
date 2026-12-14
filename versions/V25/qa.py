"""Decode the whole cut at phone scale. Catch blank or mostly empty frames."""
import json,sys,subprocess as sp
import numpy as np
from pathlib import Path
from PIL import Image
def inspect(path):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    video,audio=info['streams']
    assert (video['width'],video['height'],video['r_frame_rate'])==(1080,1920,'24/1')
    assert audio['codec_name']=='aac'
    raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-vf','scale=144:256','-f','rawvideo','-pix_fmt','rgb24','-'])
    frames=np.frombuffer(raw,np.uint8).reshape(-1,256,144,3)
    assert len(frames)==360
    core=frames[:,62:202,28:116].astype('float32')
    grey=core.mean(axis=-1)
    sd=grey.std(axis=(1,2))
    filled=((grey>30)&(grey<240)).mean(axis=(1,2))
    step=np.abs(np.diff(core,axis=0)).mean(axis=(1,2,3))
    assert sd.min()>15 and filled.min()>.45 and step.min()>0
    sound=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-vn','-f','f32le','-']),np.float32)
    assert .01<abs(sound).max()<1 and abs(len(sound)/96000-15)<.03
    sheet=np.vstack([np.hstack(row) for row in np.array_split(frames[11::24],3)])
    Image.fromarray(sheet).save(Path(path).with_suffix('.jpg'),quality=94)
    return dict(frames=len(frames),min_contrast=round(float(sd.min()),2),min_midtone_fraction=round(float(filled.min()),3),max_step=round(float(step.max()),2),audio_peak=round(float(abs(sound).max()),3))
if __name__=='__main__':
    print(json.dumps({p:inspect(p) for p in sys.argv[1:]},indent=2))
