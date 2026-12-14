import importlib,subprocess as sp,sys,os
from pathlib import Path
from PIL import Image
name,mode=sys.argv[1:3]
W,H,length={'watch':(540,960,20),'train':(1280,720,30)}[name]
if mode=='opening':length=5
fps=6 if mode in ['opening','prev'] else 24
if fps==6:W//=2;H//=2
if mode=='plus':W,H=(1080,1920) if name=='watch' else (1920,1080)
factor=2 if name=='watch' and mode=='full' else 1
draw=importlib.import_module(name).camera(W*factor,H*factor)
Path('work').mkdir(exist_ok=True)
out=Path('work')/(name+mode+'.mp4')
p=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-threads','3','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',str(out)],stdin=sp.PIPE)
for i in range(length*fps):
 im=draw(i/fps)
 if factor>1:im=im.resize((W,H),1)
 p.stdin.write(im.tobytes())
 if i%fps==0:print(name,i//fps,flush=True)
p.stdin.close()
assert p.wait()==0
