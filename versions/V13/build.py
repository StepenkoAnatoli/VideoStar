"""Run from the repository root after preparing V12 inputs."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'V12/src'))
import machine, render
from cut import txt,ImageDraw,Image,black

import stage13 as stage
def picture(i,name):
 if not 174<=i<387:
  import time
  plate=render.plates/f'{i}.bmp'
  for attempt in range(240):
   if plate.exists() and plate.stat().st_size>=6220854:break
   time.sleep(1)
  return original(i,name)
 im=stage.draw(i/24,name)
 d=ImageDraw.Draw(im)
 for top,bottom in [(0,375),(1440,1920)]:
  box=(0,top,1080,bottom)
  im.paste(Image.blend(im.crop(box),black.crop(box),.88),(0,top))
 txt(d,99,151,'HOLDSHORT',34,'#fff9ea',1,'lm')
 txt(d,951,151,'S08   /   SIMULATION',32,'#fff9ea',0,'rm')
 txt(d,517,266,'10¢ limit' if i<306 else '10¢ limit  ·  1¢ over',79,'#fff9ea' if i<306 else '#ff9177')
 label,color=('Work up to 6¢','#8ef9fa') if i<250 else ('Review adds up to 5¢','#ffc181') if i<306 else ('6¢ + 5¢ = 11¢ max','#fff9ea')
 txt(d,515,1520,label,76,color)
 return im
original=render.layout
render.layout=picture
render.out=root
if __name__=='__main__':
 if sys.argv[1]=='proof':
  stage.setup(540)
  import subprocess
  p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -s 540x960 -pix_fmt rgb24 -r 24 -i - -pix_fmt yuv420p -preset veryfast -crf 17'.split()+[str(root/'Studies-V13.mp4')],stdin=subprocess.PIPE)
  for name in ['Pairs','Rows','Blocks']:
   for i in range(288,336):
    im=stage.draw(i/24,name)
    txt(ImageDraw.Draw(im),260,110,name,38)
    if i==320:im.save(root/(name+'.jpg'),quality=96)
    p.stdin.write(im.tobytes())
  p.stdin.close()
  if p.wait():raise SystemExit(1)
 elif sys.argv[1]=='check':
  stage.setup(1080)
  for i in (174,303,320,386):picture(i,'Blocks').resize((270,480)).save(str(i)+'.png')
 else:
  stage.setup(1080)
  # Reuse the V12 lossless soundtrack.
  (root/'mix.wav').symlink_to(machine.out/'mix.wav') if not (root/'mix.wav').exists() else None
  render.export('Blocks',False)
  (root/'Holdshort-V12.mp4').replace(root/'Holdshort-V13.mp4')
