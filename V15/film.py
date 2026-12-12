"""Three separate image systems. Render from project root with film.py NAME."""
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
for cue in (root/'Holdshort-V15.srt').read_text().strip().split('\n\n'):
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
def branding(d,c):
    tx(d,199,149,'HOLDSHORT',39,c)
    tx(d,765,149,'S08   /   SIMULATION',32,c)
def close(d,c,accent):
    tx(d,512,548,'Holdshort',140,c)
    tx(d,512,782,'94 / 94 passed',102,accent)
    tx(d,512,890,'Local tests   ·   b094c7a',52,c)
    tx(d,512,1170,'Find it on GitHub',51,accent)
    tx(d,512,1262,'StepenkoAnatoli/Holdshort',61,c)
grad=np.arange(1920)
mask=Image.fromarray(np.repeat((250*np.maximum(np.clip((575-grad)/265,0,1),np.clip((grad-1180)/280,0,1))).astype('uint8')[:,None],1080,1))
ink=Image.new('RGB',(1080,1920),'#071421')
def Gauge(i):
    im=Image.open(root/'work'/f'{i}.bmp')
    j=beat(i)
    im=Image.composite(ink,im,mask) if j<6 else Image.blend(im,ink,.86)
    d=ImageDraw.Draw(im)
    if j==6:close(d,cream,'#ffc372')
    else:
        branding(d,cream)
        title=['Stop a 6¢ job?','Review required','Work up to 6¢','Review adds 5¢ max','11¢ maximum','Blocked'][j]
        tx(d,513,307,title,95,cream)
        tx(d,513,1369,['10¢ available','Check both costs','10¢ limit','6¢ + 5¢','1¢ over the limit','Work never started'][j],71,'#ffbb76')
    return im
def Measure(i):
    t=i/24;j=beat(i)
    im=Image.new('RGB',(1080,1920),blue)
    d=ImageDraw.Draw(im)
    # Layered concentric rotary screenprint around a moving off-axis point.
    for k in range(19):
        r=260+39*k+16*sin(t+k*.32)
        x=930+86*sin(t*.54);y=1070+144*cos(t*.63)
        d.ellipse((x-r,y-r,x+r,y+r),outline='#393fc0',width=4)
    branding(d,cream)
    if j==6:close(d,cream,lime);return im
    title=['THE JOB','THE CATCH','WORK MAX','REVIEW MAX','TOTAL MAX','DECISION'][j]
    tx(d,508,369,title,62,lime)
    number=['6¢','+ ?','6¢','+5¢','11¢','STOP'][j]
    q=t-[0,3.75,7.25,251/24,13.5,16.625][j]
    tx(d,509,688+62*exp(-6*q)*sin(14*q),number,425,cream)
    if j==1:
        tx(d,510,1040,'Required review',86,lime)
        for z in [-1,1]:
            x=514+z*(180-140*ease(q/2))
            d.line((x,1170,x+z*182,1170),fill=cream,width=10)
            d.polygon([(x,1170),(x+z*42,1130),(x+z*42,1210)],fill=cream)
    else:
        v=6 if j==0 else 6*ease((t-7.25)/2.2)+5*ease((t-10.46)/3.04)
        d.rectangle((101,1050,861,1193),fill='#151977')
        d.rectangle((101,1050,101+76*min(6,v),1193),fill=lime)
        if v>6:d.rectangle((557,1050,101+76*v,1193),fill=cream)
        if v>10:d.rectangle((861,1050,101+76*v,1193),fill=orange)
        for k in range(11):
            x=101+k*76
            d.line((x,1194,x,1224 if k%5==0 else 1210),fill=cream,width=4)
        d.line((861,966,861,1230),fill=cream,width=9)
        tx(d,772,927,'10¢ LIMIT',45,cream)
        if j>=4:
            d.line((877,1098,922,1143),fill=dark,width=10)
            d.line((877,1143,922,1098),fill=dark,width=10)
        tx(d,505,1344,['Why stop here?','','6¢ of 10¢','6¢ + 5¢','1¢ over','Work never started'][j],74,lime)
    return im
def render(name,fn,cc=True):
    path=root/((name if cc else 'Clean')+'-V15.mp4')
    cmd='ffmpeg -v error -y -f rawvideo -s 1080x1920 -pix_fmt rgb24 -r 24 -i - -i'.split()+[str(root/'work'/(name+'.wav'))]
    cmd+='-vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -color_range tv -c:v libx264 -threads 4 -preset veryfast -crf 16 -c:a aac -b:a 192k -movflags +faststart'.split()
    p=sp.Popen(cmd+[str(path)],stdin=sp.PIPE)
    for i in range(576):
        im=fn(i)
        if cc:captions(ImageDraw.Draw(im),i/24)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():raise RuntimeError(path)
if __name__=='__main__':
    from pipbird import Pip
    name=sys.argv[1]
    render(name,dict(Gauge=Gauge,Measure=Measure,Pip=Pip)[name])
