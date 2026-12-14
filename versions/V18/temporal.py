"""Cut-local denoising with content rejection. Never propagate over an edit."""
import numpy as np,json
from PIL import Image,ImageFilter,ImageChops
from pathlib import Path
from functools import lru_cache
def smooth(seq,dest):
    dest.mkdir(exist_ok=True)
    @lru_cache(4)
    def frame(i):
        a=Image.open(seq[i]).convert('RGB')
        # Preserve contrasts at edges. Smooth low-contrast variations.
        means=a.filter(ImageFilter.BoxBlur(2))
        fine=a.filter(ImageFilter.BoxBlur(.69))
        residual=ImageChops.difference(means,fine).convert('L')
        return a,Image.composite(fine,means,residual.point(lambda x: (x-4)*21))
    def patch(a):return np.asarray(a.crop((52,88,257,289)).convert('L'),dtype=float)
    def amount(a):return float(np.std(np.diff(patch(a),axis=1)))
    data=[];last=None;delta=[]
    for i in range(len(seq)):
        raw,x=frame(i)
        out=x
        for j in [i-1,i+1]:
            if 0<=j<len(seq):
                other=frame(j)[1]
                mask=ImageChops.difference(x,other).convert('L').filter(ImageFilter.MaxFilter(3)).point(lambda v: 86-max(0,v-5)*6)
                out=Image.composite(other,out,mask)
        if last:delta.append([float(np.mean(abs(patch(u)-patch(v)))) for u,v in zip(last,[raw,out])])
        data.append([amount(raw),amount(x),amount(out)])
        out.save(dest/f'{i:03}.jpg',quality=97,subsampling=0)
        last=(raw,out)
    return {'frames':len(seq),'horizontal_sd_raw_spatial_temporal':np.mean(data,axis=0).tolist(),'adjacent_mae_raw_temporal':np.mean(delta,axis=0).tolist(),'patch_xyxy':[52,88,257,289]}
if __name__=='__main__':
    record={}
    for name,pat,expected in [('probe','CYCLES*.png',5),('Signal','frame*.png',24)]:
        d=Path('work')/name
        frames=sorted(d.glob(pat))
        assert len(frames)==expected
        record[name]=smooth(frames,d/'filtered')
        print(name,record[name])
    Path('temporal.json').write_text(json.dumps(record,indent=2))
