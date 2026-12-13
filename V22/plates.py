from pathlib import Path
from raster import Stage
from timeline import cuts as edit
import time,json,sys
from PIL import Image,ImageChops,ImageFilter
import numpy as np
for name in sys.argv[1:]:
    from timeline import brief
    space=brief(name)["look"]=="space"
    cuts=edit(name)
    s=Stage(name,1080 if name=="LumenPlus" else 540)
    d=s.path/'plates';d.mkdir(exist_ok=True)
    settings=json.loads((s.path/'grade.json').read_text())
    y,x=np.mgrid[-1:1:192j,-1:1:108j]
    mask=Image.fromarray(np.uint8(255*np.clip(1.07-.19*(x*x+y*y),.64,1))).resize(s.size,2).convert('RGB')
    t=time.time()
    frames=range(360)
    for i in frames:
        im=s.draw(i)
        gain=settings[sum(i>=a for a in cuts)-1]['rgb']
        from timeline import brief
        if i<cuts[1] and space:gain=[g*(1.46-.46*i/cuts[1]) for g in gain]
        lut=[min(255,max(0,round((x-90)*1.063*g+90*g))) for g in gain for x in range(256)]
        im=im.point(lut)
        bloom=im.resize((135,240),2).point(lambda x:(x-157)*.36).filter(ImageFilter.GaussianBlur(2.1)).resize(im.size,2)
        im=ImageChops.multiply(ImageChops.screen(im,bloom),mask)
        im.save(d/f'{i:03}.jpg',quality=96,subsampling=0)
        if i%45==0:print(name,i,time.time()-t,flush=True)
