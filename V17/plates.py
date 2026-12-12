from raster import Stage
from pathlib import Path
import sys,time
from PIL import Image
name=sys.argv[1];s=Stage(name);d=s.path/'plates';d.mkdir(exist_ok=True)
t=time.time()
for i in range(360):
    f=d/f'{i:03}.jpg'
    if f.exists():continue
    im=s.draw(i)
    if i in [132,133,134,135,136,137,236,237,238,239] and name!='Vault' or name=='Vault' and any(0<k-i<=5 for k in [138,147,156,165,174,250]):
        m=s.m[i].copy();s.m[i]=m*.75+s.m[i-1]*.25
        im=Image.blend(im,s.draw(i),.36);s.m[i]=m
    im.save(f,quality=96,subsampling=0)
    if i%30==0:print(name,i,time.time()-t,flush=True)
