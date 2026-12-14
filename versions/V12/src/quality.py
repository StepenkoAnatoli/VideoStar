"""V9 SDR delivery triage. Use alongside review_cut.py. Exit 2 blocks delivery."""
import argparse,json,hashlib,subprocess as sp,sys
from pathlib import Path
from fractions import Fraction
import numpy as np
def scan(path,source,profile):
 video=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
 v=next(x for x in video if x['codec_type']=='video')
 rate=float(Fraction(v['avg_frame_rate']));size=v['width'],v['height']
 blocked=[];notes=[]
 if profile!='preview':
  if min(size)<1080 or max(size)<1920:blocked.append('below Full HD')
  if rate<23.97:blocked.append('low frame rate')
  if any(v.get(k)!='bt709' for k in ('color_space','color_transfer','color_primaries')):blocked.append('missing SDR BT.709 tags')
  if not source:blocked.append('missing source declaration')
  else:
   for name in ('width','height','fps'):
    if type(source.get(name)) not in [int,float] or not np.isfinite(source[name]) or source[name]<=0:raise ValueError(name)
   if source['width']<size[0] or source['height']<size[1]:blocked.append('enlarged main picture')
   if source['fps']+.001<rate:blocked.append('source cadence below delivery')
  if not any(x['codec_type']=='audio' for x in video) and source.get('silent') is not True:blocked.append('missing expected audio')
 w,h=(180,320) if size[0]<size[1] else (320,180)
 cmd=['ffmpeg','-v','error','-xerror','-i',str(path),'-an','-vf',f'scale={w}:{h}:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-']
 proc=sp.Popen(cmd,stdout=sp.PIPE);prev=None;diff=[];lum=[];detail=[];noise=[]
 while True:
  raw=proc.stdout.read(w*h)
  if not raw:break
  a=np.frombuffer(raw,dtype='uint8').reshape(h,w).astype('float32')[h//5:4*h//5]
  if prev is not None:diff.append(float(np.abs(a-prev).mean()))
  lum.append(float(a.mean()));detail.append(float(np.abs(np.diff(a,axis=1)).mean()))
  noise.append(float(np.median(abs(np.diff(a,n=2,axis=1)))))
  prev=a
 if proc.wait() or len(diff)<3:raise ValueError('decode failed or clip too short')
 if v.get('nb_frames') and len(lum)!=int(v['nb_frames']):blocked.append('frame count mismatch')
 d=np.array(diff);steady=d<.16;dupes=[]
 for i in range(0,len(d)-11,6):
  g=d[i:i+12];low,high=sorted([np.median(g[::2]),np.median(g[1::2])])
  if low<.16 and high>max(.38,low*5):dupes.append(i)
 if len(dupes)>=2:blocked.append('repeated alternate frames in motion')
 flick=[i for i in range(1,len(lum)-1) if abs(lum[i]-lum[i-1])>6 and abs(lum[i]-lum[i+1])>6 and abs(lum[i+1]-lum[i-1])<2]
 if flick:notes.append('inspect exposure pulses')
 if steady.mean()>.2:notes.append('inspect holds, stutter and intended static shots')
 if min(detail)<.6:notes.append('inspect low-detail frames against the native reference')
 if max(noise)>5:notes.append('inspect fine texture and grain')
 return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),profile=profile,declared_source=source,size=size,fps=rate,frames=len(lum),blockers=blocked,notes=notes,near_static_fraction=round(float(steady.mean()),3),alternating_windows=dupes,possible_flashes=flick,weakest_detail_frame=int(np.argmin(detail)),highest_texture_frame=int(np.argmax(noise)),biggest_changes=(np.argsort(d)[-8:][::-1]+1).tolist(),status='BLOCK' if blocked else 'REVIEW REQUIRED')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('movie',type=Path);p.add_argument('--source',type=Path);p.add_argument('--profile',choices=['preview','production','premium'],default='production')
 a=p.parse_args();r=scan(a.movie,json.loads(a.source.read_text()) if a.source else {},a.profile);print(json.dumps(r,indent=2));sys.exit(2 if r['blockers'] else 0)
