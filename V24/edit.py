"""Assemble authored or supplied local clips, padding instead of cropping the subject."""
import json,subprocess as sp,sys,tempfile
from pathlib import Path
def streams(path):
 if not Path(path).is_file():raise FileNotFoundError(path)
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(Path(path).resolve())]))['streams']
def cut(spec,out):
 w,h=spec['size']
 if any(type(i)!=int or i<=0 or i%2 for i in [w,h]):raise ValueError('Require positive even dimensions')
 if not spec['clips']:raise ValueError('Empty cut')
 with tempfile.TemporaryDirectory() as d:
    order=[];total=0
    for i,s in enumerate(spec['clips']):
        media=Path(s['file']).resolve()
        tracks=streams(media)
        if not any(x['codec_type']=='video' for x in tracks):raise ValueError('Visual track missing')
        audio=any(x['codec_type']=='audio' for x in tracks)
        frames=s['frames'];start=s.get('start',0)
        if type(frames)!=int or frames<1 or type(start)!=int or start<0:raise ValueError('Use integer frames at 24 fps')
        total+=frames
        cmd=['ffmpeg','-v','error','-ss',str(start/24),'-i',str(media)]
        if not audio:cmd+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
        item=Path(d)/f'{i}.mkv'
        sp.run(cmd+['-map','0:v:0','-map','0:a:0' if audio else '1:a:0','-t',str(frames/24),'-af','apad','-ar','48000','-ac','2','-c:a','pcm_s16le','-vf',f'fps=24,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x111522,setsar=1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','15',item],check=True)
        count=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0',item])
        if not count.strip().isdigit() or int(count)!=frames:raise ValueError(f'Clip {i} too short')
        order.append(f"file '{item.name}'")
    lst=Path(d)/'list.txt';lst.write_text('\n'.join(order))
    cmd=['ffmpeg','-y','-v','error','-f','concat','-safe','1','-i',str(lst)]
    if spec.get('audio'):
        audio=Path(spec['audio']).resolve()
        if not any(x['codec_type']=='audio' for x in streams(audio)):raise ValueError('Audio missing')
        cmd+=['-i',str(audio),'-map','0:v','-map','1:a:0','-af','apad']
    sp.run(cmd+['-t',str(total/24),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','faststart',out],check=True)
    assert int(next(x for x in streams(out) if x['codec_type']=='video')['nb_frames'])==total
if __name__=='__main__':cut(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
