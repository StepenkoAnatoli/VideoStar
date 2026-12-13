"""Caption the exact same lines that drove the actors."""
from pathlib import Path
import json,sys,subprocess as sp
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
@lru_cache(None)
def font(size,display=False):
    return ImageFont.truetype('../V18/fonts/'+('Fraunces' if display else 'SpaceGrotesk')+'_700Bold.ttf',size)
def stamp(t):
    ms=round(t*1000)
    return f'00:00:{ms//1000:02},{ms%1000:03}'
def captions(takes):
    return [(max(0,a['start']-.088),min(takes[j+1]['start']-.118 if j+1<len(takes) else 14.98,max(a['end']+.275,a['start']+len(a['line'])/18,a['start']+.97)),a['who'],a['line']) for j,a in enumerate(takes)]
def encode(n,clean=False):
    base=Path('work')/n
    plate='master' if n=='EncorePlus' else 'plates'
    takes=json.loads((base/'takes.json').read_text())
    name=('Clean' if clean else 'Final' if n=="EncorePlus" else n)+'-V23'
    cues=captions(takes)
    labels=cards(n)
    if not cues:cues=[(a,b,"Title",t) for a,b,t in labels if t]
    if not clean:
        if cues:Path(name+'.srt').write_text(''.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{who}: {line}\n\n' for i,(a,b,who,line) in enumerate(cues)))
    w,h=Image.open(base/plate/'000.jpg').size
    control='acompressor=threshold=0.065:ratio=5:attack=1:release=70,alimiter=limit=0.19:latency=1,' if brief(n)['sound']=='porcelain' else ''
    peak=-3.7 if control else -2
    args=f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s {w}x{h} -r 24 -i - -i {base}/mix.wav -vf scale=out_color_matrix=bt709,format=yuv420p -c:v libx264 -preset veryfast -threads 3 -crf 16 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -af {control}loudnorm=I=-16:TP={peak}:LRA=9 -ar 48000 -c:a aac -b:a 192k -movflags +faststart {name}.mp4'
    p=sp.Popen(args.split(),stdin=sp.PIPE)
    last=None
    for i in range(360):
        im=Image.open(base/plate/f'{i:03}.jpg')
        if n=="Deep":
            from ocean_grade import water
            im=water(im)
        if not clean:
            who,line=next(((k,l) for a,b,k,l in cues if a<=i/24<b),('',''))
            title=next(label for start,end,label in labels if start<=i/24<end)
            key=who,line,title
            if key!=last:
                card=overlay(w,*key,n);alpha=card.getchannel('A');last=key
            im.paste(card,(0,0),alpha)
        p.stdin.write(im.tobytes())
    p.stdin.close();assert not p.wait()
from timeline import brief
def cards(n):
    rows=[[0,'']]+brief(n)['labels']+[[15,'']]
    return [(a,b,t) for (a,t),(b,_) in zip(rows,rows[1:])]
def overlay(w,who,line,title,n):
    cfg=brief(n);h=w*16//9
    q=Image.new('RGBA',(w,h));d=ImageDraw.Draw(q);r=w/1080
    def text(y,t,size,col,display=False):
        while d.textlength(t,font(round(size*r),display))>w*.84:size-=1
        d.text((w/2,y*r),t,font=font(round(size*r),display),fill=col,anchor='mm',stroke_width=max(1,round(3*r)),stroke_fill='#081427')
    accent='#'+cfg['art']['accent']
    if title:
        if cfg['sound']=='porcelain':
            d.rounded_rectangle((w*.13,1440*r,w*.87,1600*r),radius=10*r,fill=(4,19,25,231))
            text(1521,title,67,accent,True)
        else:
            text(196,title,71,accent)
            text(292,'V I E W I N G   A N G L E   M O D E L',26,'#b7e1ef')
    if line and who!='Title':
        display=cfg['sound']=='stage'
        y=1565 if display else 1491
        d.rounded_rectangle((w*.052,(y-(127 if display else 78))*r,w*.948,(y+81)*r),radius=36*r,fill=(9,17,35,219))
        if display:text(y-78,who.upper(),32,accent)
        text(y,line,65,'#fff8ee',display)
    return q
if __name__=='__main__':encode(sys.argv[1],len(sys.argv)>2)
