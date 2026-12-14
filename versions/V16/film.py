"""Composite captions over Blender-derived frames."""
import sys,subprocess as sp
from pathlib import Path
from math import *
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import numpy as np
root=Path(__file__).resolve().parent
fonts=root.parent/'V12/src/font'
@lru_cache(256)
def font(sz,b):
    return ImageFont.truetype(str(fonts/('SpaceGrotesk_700Bold.ttf' if b else 'SpaceGrotesk_400Regular.ttf')),sz)
def tx(d,x,y,s,sz,c,w=860,b=True):
    while d.textlength(s,font=font(sz,b))>w:sz-=1
    d.text((x,y),s,fill=c,font=font(sz,b),anchor='mm')
def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def seconds(s):
    h,m,x=map(float,s.replace(',','.').split(':'))
    return 3600*h+60*m+x
cues=[]
for cue in (root/'Holdshort-V16.srt').read_text().strip().split('\n\n'):
    _,t,*lines=cue.splitlines()
    a,b=map(seconds,t.split(' --> '))
    cues.append((a,b,lines))
def beat(i):return sum(i>=n for n in [90,174,251,324,399,492])
cream='#fff4d8';dark='#101925';lime='#dcfa5f';blue='#2229af';orange='#ff7352'
def captions(d,t):
    for a,b,lines in cues:
        if a<=t<b:
            y=1540-37*(len(lines)-1)
            d.rounded_rectangle((65,y-49,951,y+74*(len(lines)-1)+49),22,'#09121f')
            for j,line in enumerate(lines):tx(d,508,y+j*74,line,59,'#fffefa')
from raster import Stage
from PIL import ImageFilter
h=np.arange(1920)
fade=Image.fromarray(np.repeat((246*np.maximum(np.clip((542-h)/230,0,1),np.clip((h-1340)/163,0,1))).astype('uint8')[:,None],1080,axis=1))
ink=Image.new('RGB',(1080,1920),'#07131c')
def overlay(im,i,name,cc=True):
    b=beat(i)
    if i<492:
        im=Image.composite(ink,im,fade)
        d=ImageDraw.Draw(im)
        tx(d,204,154,'HOLDSHORT',36,cream)
        tx(d,779,154,'3D   /   SIMULATION',32,cream)
        title=['Stop a 6¢ job?','Review required','Work up to 6¢','Review up to 5¢','6¢ + 5¢ = 11¢','Blocked before launch'][b]
        tx(d,513,271,title,85,cream)
        tx(d,511,375,['10¢ available','Check both costs','10¢ limit','6¢ + 5¢ maximum','1¢ over the limit','Work never started'][b],54,'#ffcd83')
    else:
        im=Image.blend(im,ink,.56)
        d=ImageDraw.Draw(im)
        tx(d,508,289,'Holdshort',124,cream)
        tx(d,508,423,'94 / 94 local tests passed',59,'#ffcc7e')
        tx(d,508,1198,'GitHub   /   b094c7a',50,'#ffcf91')
        tx(d,507,1309,'StepenkoAnatoli/Holdshort',63,cream)
    if cc:captions(d,i/24)
    return im
def writer(name,audio):
    path=root/(name+'-V16.mp4')
    cmd='ffmpeg -v error -y -f rawvideo -s 1080x1920 -pix_fmt rgb24 -r 24 -i - -i'.split()+[str(root/'work'/(audio+'.wav'))]
    cmd+='-vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -color_range tv -c:v libx264 -threads 4 -preset veryfast -crf 16 -c:a aac -b:a 192k -movflags +faststart'.split()
    return sp.Popen(cmd+[str(path)],stdin=sp.PIPE)
def render(name):
    stage=Stage(name)
    portrait=Image.open(stage.path/'portrait.png').convert('RGB').filter(ImageFilter.MedianFilter(3))
    jobs=[writer(name,name)]
    if name=='Final':jobs.append(writer('Clean',name))
    for i in range(576):
        im=stage.draw(i) if i<492 else portrait
        for k,p in enumerate(jobs):p.stdin.write(overlay(im,i,name,k==0).tobytes())
        if i%48==0:print(i,flush=True)
    for p in jobs:
        p.stdin.close()
        if p.wait():raise RuntimeError(name)
if __name__=='__main__':render(sys.argv[1])
