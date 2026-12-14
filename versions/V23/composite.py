"""Fuse ray lighting with the matching native detail. No retiming or frame repetition."""
from PIL import Image,ImageFilter,ImageChops
import numpy as np,json,sys,time
from pathlib import Path
from timeline import cuts
from functools import lru_cache
root=Path('work/EncorePlus')
out=root/'master';out.mkdir(exist_ok=True)
edits=cuts('EncorePlus')
def load(i,light=False):
    path=root/('rays/light%04d.png'%(i+1) if light else 'plates/%03d.jpg'%i)
    since=time.monotonic()
    while True:
        try:
            with Image.open(path) as im:
                assert im.size==((360,640) if light else (1080,1920))
                return im.convert('RGB')
        except OSError:
            if '--stream' not in sys.argv or time.monotonic()-since>180:raise
            time.sleep(.7)
@lru_cache(5)
def flux(i):
    def low(im):
        return np.asarray(im.resize((90,160),Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(1.18)),dtype=np.float32)
    light=load(i,True);base=load(i)
    r=low(light);x=low(base)
    noise=np.abs(np.diff(np.array(light.convert('L'),dtype=float),axis=1)).mean()
    return x,r-x,float(noise)
def finish(i):
    guide,correction,raw=flux(i)
    total=correction.copy();den=1
    for j in [i-1,i+1]:
        if max(i,j) in edits:continue
        other,d,_=flux(j)
        weight=.73*np.exp(-np.mean(abs(guide-other),axis=2,keepdims=True)/6)
        total+=weight*d;den=den+weight
    field=total/den
    # Apply broad light transport at low frequency. Protect detailed material edges.
    adjustment=np.rint(128+np.clip(field*.39,-24,27)).astype('uint8')
    im=load(i)
    # Reduce fine patterned shadow noise only on smooth patches.
    little=im.resize((540,960),2)
    smooth=little.filter(ImageFilter.BoxBlur(3.5))
    delta=ImageChops.difference(smooth,little).convert('L')
    mask=delta.filter(ImageFilter.MaxFilter(3)).point(lambda x: max(0,179-13*x))
    clean=Image.composite(smooth.resize(im.size,2),im,mask.resize(im.size,2))
    fused=ImageChops.add(clean,Image.fromarray(adjustment).resize(im.size,2),offset=-128)
    if edits[1]<=i<edits[2]:
        fused=fused.point(lambda x: max(0,min(255,(x-54)*1.38+57)))
    fused.save(out/f'{i:03}.jpg',quality=97,subsampling=0)
    return [i,round(raw,3),round(float(abs(adjustment.astype(float)-128).mean()),3)]
if __name__=='__main__':
    logs=[]
    for i in range(360):
        logs.append(finish(i))
        if i%30==0:print('Composited',i,logs[-1],flush=True)
    assert all(x[2]>.1 for x in logs)
    Path('fusion.json').write_text(json.dumps(dict(columns=['frame','raw_ray_horizontal_delta','mean_abs_light_correction'],frames=logs),indent=1))
