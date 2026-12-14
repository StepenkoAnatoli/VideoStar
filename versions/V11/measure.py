from pathlib import Path
import subprocess as sp,numpy as np,json
from PIL import Image
from hashlib import sha256
def run(file,cut):
 p=sp.Popen(['ffmpeg','-v','error','-i',file,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 hashes=set();loc={};i=0
 while True:
  b=p.stdout.read(6220800)
  if not b:break
  hashes.add(sha256(b).hexdigest())
  im=Image.frombytes('RGB',(1080,1920),b)
  if i in (40,120,212,280,302,303,304,321,322,333,334,345,346,365,396,399,405,461,510):
   im.resize((540,960)).save(f'{cut}-{i}.jpg',quality=91)
  if i in (303,304,cut-1,cut):
   a=np.asarray(im)[540:1240];y,x=np.where((a[:,:,0]>175)&(a[:,:,1]<80)&(a[:,:,2]<65));loc[i]=[len(x),round(float(x.mean()/1080),4) if len(x) else None]
  i+=1
 assert p.wait()==0 and i==576
 return dict(unique=len(hashes),red_pixels_and_x_fraction=loc,cut_shift_percent=round(100*abs(loc[cut][1]-loc[cut-1][1]),1))
if __name__=='__main__':
 import sys
 c=int(sys.argv[1]);file='Holdshort-V10.mp4' if c==322 else 'V11/case/Holdshort-V11.mp4'
 print(json.dumps(run(file,c),indent=2))
