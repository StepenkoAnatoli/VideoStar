"""Measure the encoded Rack sequence after the stop. Use the original SDR master."""
import subprocess as sp,sys,numpy as np,json
from scipy.ndimage import label,find_objects
from pathlib import Path
from PIL import Image
p=Path(sys.argv[1])
cmd=['ffmpeg','-v','error','-i',str(p),'-an','-vf','scale=270:480:flags=area','-pix_fmt','rgb24','-f','rawvideo','-']
a=np.frombuffer(sp.check_output(cmd),dtype='uint8').reshape(-1,480,270,3)
assert len(a)==576
def boxes(mask):
 regions,n=label(mask)
 return [(x.start,y.start,x.stop,y.stop) for j,(y,x) in enumerate(find_objects(regions),1) if (regions[y,x]==j).sum()>260]
def count(i):
 r,g,b=a[i].astype(float).transpose(2,0,1)
 cyan=boxes((g>185)&(b>180)&(b-r>32)&(g-r>30))
 amber=boxes((r>208)&(g>128)&(b<163)&(g-b>55))
 return cyan,amber
checks=[]
for i in range(306,387):
 c,y=count(i)
 checks.append((i,len(c),len(y),min(b[1] for b in c),max(b[3] for b in y)))
report=dict(samples=len(a),distinct_phone_frames=len({x.tobytes() for x in a}),threshold_frames=len(checks),failures=[r for r in checks if r[1:3]!=(6,5) or r[3]<90 or r[4]>399],top=min(r[3] for r in checks),bottom=max(r[4] for r in checks),selected={i:count(i) for i in (247,290,304,326,335,349,360,386)})
print(json.dumps(report,indent=2))
if len(sys.argv)>2:
 for i in (0,60,121,174,220,248,280,296,301,303,304,306,312,326,349,386,399,448,540,575):Image.fromarray(a[i]).save(sys.argv[2]+'/'+str(i)+'.png')
if report['failures']:raise SystemExit('Inspect threshold frames')
