from pathlib import Path
from raster import Stage
from acting import edit
import time,json,sys
from PIL import Image,ImageChops,ImageFilter
import numpy as np
for name in sys.argv[1:]:
    cuts=edit(name)
    s=Stage(name,1080 if name.endswith('Plus') else 540)
    d=s.path/'plates';d.mkdir(exist_ok=True)
    settings=json.loads((s.path/'grade.json').read_text())
    y,x=np.mgrid[-1:1:192j,-1:1:108j]
    mask=Image.fromarray(np.uint8(255*np.clip(1.07-.19*(x*x+y*y),.64,1))).resize(s.size,2).convert('RGB')
    t=time.time()
    frames=json.loads(Path("pickup.json").read_text())["rerender"] if name=="GlowPlus" and Path("pickup.json").exists() and (d/"335.jpg").exists() else range(336 if name.endswith("Plus") else 360)
    for i in frames:
        im=s.draw(i)
        gain=settings[sum(i>=a for a in cuts)-1]['rgb']
        lut=[min(255,max(0,round((x-90)*1.063*g+90*g))) for g in gain for x in range(256)]
        im=im.point(lut)
        bloom=im.resize((135,240),2).point(lambda x:(x-157)*.36).filter(ImageFilter.GaussianBlur(2.1)).resize(im.size,2)
        im=ImageChops.multiply(ImageChops.screen(im,bloom),mask)
        im.save(d/f'{i:03}.jpg',quality=96,subsampling=0)
        if i%45==0:print(name,i,time.time()-t,flush=True)
