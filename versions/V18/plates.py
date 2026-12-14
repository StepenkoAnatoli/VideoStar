from raster import Stage
from pathlib import Path
import sys,time
from PIL import Image, ImageChops,ImageFilter
import json,numpy as np
name=sys.argv[1];s=Stage(name);d=s.path/'plates';d.mkdir(exist_ok=True)
settings=json.loads((s.path/'grade.json').read_text())
y,x=np.mgrid[-1:1:192j,-1:1:108j]
vignette=Image.fromarray(np.uint8(255*np.clip(1.08-.19*(x*x+y*y),.64,1))).resize(s.size,2).convert('RGB')
def finish(im,i):
    gain=settings[sum(i>=a for a in [54,114,180,228,276])]['rgb']
    lut=[min(255,max(0,round((x-90)*1.086*g+90*g))) for g in gain for x in range(256)]
    im=im.point(lut)
    bloom=im.resize((135,240),2).point(lambda x:(x-157)*.37).filter(ImageFilter.GaussianBlur(2.1)).resize(im.size,2)
    return ImageChops.multiply(ImageChops.screen(im,bloom),vignette)
t=time.time()
for i in range(int(sys.argv[2]) if len(sys.argv)>2 else 0,360):
    f=d/f'{i:03}.jpg'
    if f.exists():continue
    if name=='IslandsPlus' and 228<=i<252:continue
    im=s.draw(i)
    if i in [133,134,135,136,137,236,237,238,239]:
        m=s.m[i].copy();s.m[i]=m*.8+s.m[i-1]*.2
        im=Image.blend(im,s.draw(i),.28);s.m[i]=m
    im=finish(im,i)
    im.save(f,quality=96,subsampling=0)
    if i%30==0:print(name,i,time.time()-t,flush=True)
