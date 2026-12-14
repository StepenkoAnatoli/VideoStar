"""A separate edge-preserving spatial test for hosts without OIDN."""
from PIL import Image
import numpy as np,time,json
from pathlib import Path
d=Path('work/Pip')
p=d/'test196-False.png'
a=np.asarray(Image.open(p).convert('RGB'),dtype='f')
start=time.perf_counter()
b=a.copy();w=np.ones_like(a[:,:,:1])
for i,j in [(1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
    u=np.roll(a,(i,j),axis=(0,1))
    z=np.exp(-np.mean((u-a)**2,axis=2,keepdims=True)/(2*38**2))
    if i:z[0 if i>0 else -1]=0
    if j:z[:,0 if j>0 else -1]=0
    b+=z*u;w+=z
b/=w
elapsed=time.perf_counter()-start
Image.fromarray(b.round().astype('uint8')).save(d/'spatial.png')
def texture(im):
    return round(float(np.std(np.diff(im[110:226,101:223].mean(-1),axis=1))),3)
Path('benchmark.json').write_text(json.dumps(dict(cycles=json.loads((d/'bench.json').read_text()),spatial_seconds=elapsed,patch_horizontal_difference_sd=[texture(a),texture(b)],patch=[101,110,223,226]),indent=2))
