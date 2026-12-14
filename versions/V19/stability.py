"""Low-resolution, within-shot temporal and texture diagnostics.

Each 12x12 block searches the previous frame +/- 3 pixels in luminance.
Only stationary, low-change blocks contribute to the flicker proxy. A high
residual is an inspection cue and can be caused by a practical, wind or rain.
"""
from pathlib import Path
import json,sys,subprocess as sp,numpy as np
from PIL import Image,ImageFilter
def scan(path):
    p=Path(path)
    r=json.loads(Path(p.stem+'.json').read_text())
    data=sp.check_output(['ffmpeg','-loglevel','error','-threads','2','-i',path,'-vf','scale=108:192','-pix_fmt','gray','-f','rawvideo','-'])
    lum=np.frombuffer(data,np.uint8).reshape(-1,192,108)[:,36:156,:].astype(np.int16)
    assert len(lum)==360
    def blocks(x):
        return x.reshape(len(x),10,12,9,12).mean((2,4))
    prev=np.pad(lum[:-1],((0,0),(3,3),(3,3)),mode='edge')
    costs=np.stack([blocks(np.abs(lum[1:]-prev[:,y:y+120,x:x+108])) for x in range(0,7) for y in range(0,7)])
    err=costs.min(0)
    still=(costs.argmin(0)==24)&(err<9)
    result=[]
    for shot in r['shots']:
        l,h=shot['range']
        x=lum[l:h+1]
        e=err[l:h]
        residual=e[still[l:h]]
        frame_error=e.mean((1,2))
        strongest=int(l+1+frame_error.argmax())
        detail=np.abs(np.diff(x,n=2,axis=2)).mean((1,2))
        levels=np.percentile(x,(2,98),axis=(1,2))
        result.append(dict(frames=[l,h],fixed_samples=len(residual),static_mae=round(float(residual.mean()),3) if len(residual) else None,worst_motion_frame=strongest,highest_compensated_mae=round(float(frame_error.max()),2),low_detail=int(l+detail.argmin()),detail_median=round(float(np.median(detail)),3),range_p02_p98=round(float(np.median(levels[1]-levels[0])),2)))
    out=Path(p.stem+'-stability.json')
    out.write_text(json.dumps(result,indent=2))
    print(p.stem, [x['worst_motion_frame'] for x in result],flush=True)
if __name__=='__main__':
    for path in sys.argv[1:]:scan(path)
