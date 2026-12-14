"""Measure decoded picture and sound. Flags are prompts for review."""
import numpy as np,json,hashlib,sys,subprocess as sp,re
from pathlib import Path
from PIL import Image
def run(path):
    path=Path(path)
    stream=json.loads(sp.check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',path]))['streams']
    v,a=stream[:2]
    report=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),video=[v[k] for k in ['width','height','r_frame_rate','nb_frames','pix_fmt','color_space']],audio=[a[k] for k in ['sample_rate','channels','duration']])
    assert report['video'][:3]==[1080,1920,'24/1'] and report['audio'][:2]==['48000',2]
    raw=sp.check_output(['ffmpeg','-loglevel','error','-threads','2','-i',path,'-vf','scale=144:256','-pix_fmt','rgb24','-f','rawvideo','-'])
    images=np.frombuffer(raw,np.uint8).reshape(-1,256,144,3)
    assert len(images)==int(v['nb_frames'])
    out=Path('work')/path.stem;out.mkdir(exist_ok=True)
    is16='V16' in path.name
    cuts=[0,90,174,324,399,492,576] if is16 else [0,54,114,180,228,276,360]
    if path.stem=='Final-V17':cuts.insert(-1,303)
    if path.stem in ('Final-V18','Clean-V18'):cuts.insert(5,252)
    assert len(images)==cuts[-1]
    frames=images[:,62:190].mean(-1,dtype='f')
    report['frames']=len(images)
    report['shots']=[]
    samples=Image.new('RGB',((len(cuts)-1)*144,256))
    for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        x=frames[lo:hi]
        motion=np.abs(np.diff(x,axis=0)).mean((1,2))
        contrast=x.std((1,2))
        edge=np.abs(np.diff(x,axis=2)).mean((1,2))
        clip=(x>250).mean((1,2))
        worst=int(edge.argmin())+lo
        samples.paste(Image.fromarray(images[(lo+hi)//2]),(j*144,0))
        Image.fromarray(images[worst]).save(out/f'softest{j}.png')
        report['shots'].append(dict(range=[lo,hi-1],lowest_detail_frame=worst,min_contrast=round(float(contrast.min()),2),peak_clipped_percent=round(float(100*clip.max()),2),mean_motion=round(float(motion.mean()),2),largest_step_frame=lo+1+int(motion.argmax()),max_motion=round(float(motion.max()),2),flags=dict(flat=(lo+np.where(contrast<22)[0]).tolist(),jump=(lo+1+np.where(motion>33)[0]).tolist(),bright=(lo+np.where(clip>.1)[0]).tolist(),still_pairs=int((motion<.08).sum()))))
    samples.save(out/'samples.jpg',quality=95)
    result=sp.run(['ffmpeg','-hide_banner','-i',path,'-vn','-af','loudnorm=print_format=json','-f','null','-'],stderr=sp.PIPE,text=True,check=True).stderr
    result=json.loads(result[result.rfind('{'):result.rfind('}')+1])
    report['measured']={k:result[k] for k in ['input_i','input_tp','input_lra']}
    print(path,report['measured'],[(s['lowest_detail_frame'],s['max_motion'],{k:len(v) if type(v)==list else v for k,v in s['flags'].items() if v}) for s in report['shots']],flush=True)
    Path(path.stem+'.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    for f in sys.argv[1:]:run(f)
