"""Decode delivered exports at phone size. Run from the project root."""
import subprocess as sp,json
from pathlib import Path
from scipy.ndimage import label,find_objects
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
out=root/'frames'
out.mkdir(exist_ok=True)
def decode(name,n):
    p=root/(name+'-V14.mp4')
    cmd=['ffmpeg','-v','error','-xerror','-i',str(p),'-an','-vf','scale=270:480:flags=area','-pix_fmt','rgb24','-f','rawvideo','-']
    return np.frombuffer(sp.check_output(cmd),dtype='uint8').reshape(n,480,270,3)
def boxes(mask):
    regions,n=label(mask)
    return [(x.start,y.start,x.stop,y.stop) for j,(y,x) in enumerate(find_objects(regions),1) if (regions[y,x]==j).sum()>170]
def rows(boxes):
    levels=[]
    for x,y,u,v in sorted(boxes,key=lambda b:b[1]):
        if not levels or y-levels[-1][0]>7:levels.append([y,0])
        levels[-1][1]+=1
    return [n for _,n in levels]
def test(im):
    r,g,b=im.astype(float).transpose(2,0,1)
    cyan=boxes((g>185)&(b>180)&(b-r>32)&(g-r>30))
    amber=boxes((r>208)&(g>128)&(b<163)&(g-b>55))
    mono=boxes(np.asarray(Image.fromarray(im).convert('L'))>182)
    return rows(cyan)==[3,3] and rows(amber)==[2,2,1] and rows(mono)==[3,3,2,2,1]
def tile(im):
    r,g,b=im[296:,140:190].astype(float).transpose(2,0,1)
    return ((r>208)&(g>128)&(b<163)&(g-b>55)).sum()
def header(im):
    return np.asarray(Image.fromarray(im[55:91,24:235]).convert('L'))>140
def agree(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
a=decode('Holdshort',576)
b=decode('Clean',576)
s=decode('Studies',192)
for i in [0,12,100,174,236,266,293,296,298,303,306,314,330,386,387,401,455,540,575]:
    Image.fromarray(a[i]).save(out/f'{i}.png')
for k in range(4):
    Image.fromarray(s[48*k+22]).save(out/f's{k}.png')
failures=[(v,i) for v,film in [('open',a),('clean',b)] for i in range(306,387) if not test(film[i,106:358,100:225])]
approach=[(i,int(tile(a[i])),int(tile(b[i]))) for i in range(292,305)]
ratio=min(x/y for _,x,y in approach if y)
draft=[i for i in range(292,305) if tile(s[96+i-274])<.9*tile(s[144+i-274])]
similarity=agree(header(a[386]),header(a[387]))
broken=a[330].copy()
broken[302:359,139:192]=0
assert not test(broken[106:358,100:225])
assert agree(header(a[386]),header(np.zeros_like(a[387])))==0
results=dict(hold_failures=failures,hold_per_export=81,approach_frame_captioned_clean=approach,min_face_area_ratio=ratio,draft_loss_frames=draft,header_mask_iou=similarity,unique=[len({x.tobytes() for x in m}) for m in (a,b,s)])
print(json.dumps(results,indent=2))
assert not failures and ratio>.9 and min(y for _,_,y in approach)>170 and similarity>.94 and draft
