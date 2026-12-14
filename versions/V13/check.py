"""Measure the encoded Blocks sequence after the stop. Use the original SDR master."""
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
 return [(x.start,y.start,x.stop,y.stop) for j,(y,x) in enumerate(find_objects(regions),1) if (regions[y,x]==j).sum()>170]
def count(i):
 r,g,b=a[i].astype(float).transpose(2,0,1)
 cyan=boxes((g>185)&(b>180)&(b-r>32)&(g-r>30))
 amber=boxes((r>208)&(g>128)&(b<163)&(g-b>55))
 return cyan,amber
# Independently verify the geometry, including on a luminance-only copy.
def rows(boxes):
 levels=[]
 for x,y,u,v in sorted(boxes,key=lambda b:b[1]):
  if not levels or y-levels[-1][0]>7:levels.append([y,0])
  levels[-1][1]+=1
 return [n for _,n in levels]
fail=[];bottom=[];top=[]
for i in range(306,387):
 c,y=count(i)
 gray=np.asarray(Image.fromarray(a[i]).convert('L'))
 mono=boxes((gray>182)&(np.indices(gray.shape)[1]>65)&(np.indices(gray.shape)[1]<205)&(np.indices(gray.shape)[0]>105)&(np.indices(gray.shape)[0]<360))
 if rows(c)!=[3,3] or rows(y)!=[2,2,1] or rows(mono)!=[3,3,2,2,1]:
  fail.append([i,rows(c),rows(y),rows(mono)])
 if y:bottom.append(max(b[3] for b in y))
 if c:top.append(min(b[1] for b in c))
report=dict(frames=len(a),distinct=len({x.tobytes() for x in a}),hold_frames=81,failures=fail,footer_clearance=360-max(bottom),header_clearance=min(top)-94)
print(json.dumps(report,indent=1))
if len(sys.argv)>2:
 for i in (0,96,174,245,294,303,304,306,320,350,386,387,455,540,575):Image.fromarray(a[i]).save(sys.argv[2]+'/'+str(i)+'.png')
if fail or min(report['footer_clearance'],report['header_clearance'])<5:raise SystemExit(1)
