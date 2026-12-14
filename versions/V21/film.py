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
    takes=json.loads((base/'takes.json').read_text())
    name=('Clean' if clean else 'Final' if n.endswith('Plus') else n)+'-V21'
    cues=captions(takes)
    labels=cards(n)
    if n=="Scoop":cues=[(a,b,"Menu",t) for a,b,t in labels]
    if not clean:
        Path(name+'.srt').write_text(''.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{who}: {line}\n\n' for i,(a,b,who,line) in enumerate(cues)))
    w,h=Image.open(base/'plates/000.jpg').size
    args=f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s {w}x{h} -r 24 -i - -i {base}/mix.wav -vf scale=out_color_matrix=bt709,format=yuv420p -c:v libx264 -preset veryfast -threads 3 -crf 16 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -af loudnorm=I=-16:TP=-2:LRA=9 -ar 48000 -c:a aac -b:a 192k -movflags +faststart {name}.mp4'
    p=sp.Popen(args.split(),stdin=sp.PIPE)
    last=None
    for i in range(360):
        im=Image.open(base/'plates'/f'{i:03}.jpg')
        if not clean:
            who,line=next(((k,l) for a,b,k,l in cues if a<=i/24<b),('',''))
            title=next(label for start,end,label in labels if start<=i/24<end)
            key=who,line,title
            if key!=last:
                card=overlay(w,*key,n);alpha=card.getchannel('A');last=key
            im.paste(card,(0,0),alpha)
        p.stdin.write(im.tobytes())
    p.stdin.close();assert not p.wait()
def cards(n):
    seq={
      'Scoop':[(0,'$5 to spend'),(2.5,'One scoop • $3'),(4.75,'$2 left'),(6.62,'Another $3?'),(8.7,'$6 exceeds $5'),(9.9,'Second scoop blocked'),(11.24,'Free cherry!'),(13.07,'$3 paid • $2 left')],
      'Tram':[(0,'LAST CROSSING'),(1.8,'LIMIT   10¢'),(4.1,'FARE   7¢'),(6.46,'TOLL   +4¢'),(8.55,'11¢   >   10¢'),(10.63,'TRIP BLOCKED'),(12.7,'SPENT   0¢')],
      'Star':[(0,'Lights out'),(1.78,'A new star   8¢'),(3.7,'Limit   10¢'),(5.69,'Delivery   +3¢'),(7.51,'11¢ • Order blocked'),(9.46,'Nothing spent'),(11.23,''),(13.03,'')]}
    rows=seq[n.removesuffix('Plus')]+[(15,None)]
    return [(a,b,t) for (a,t),(b,_) in zip(rows,rows[1:])]
def overlay(w,who,line,title,n):
    h=w*16//9
    q=Image.new('RGBA',(w,h));d=ImageDraw.Draw(q);r=w/1080
    def text(x,y,t,size,col,display=False,anchor='mm'):
        while d.textlength(t,font(round(size*r),display))>w*.84:size-=1
        d.text((x*r,y*r),t,font=font(round(size*r),display),fill=col,anchor=anchor)
    def slab(v,c,rad=28):
        d.rounded_rectangle(tuple(round(a*r) for a in v),round(rad*r),fill=c)
    if n=='Scoop':
        slab((64,1408,1016,1636),'#922743',100)
        text(540,1463,'HOLDSHORT    /    SIMULATION',31,'#ffdf9b')
        text(540,1550,title,83,'#fff6e3',True)
        return q
    tram=n=='Tram'
    for j in range(round(363*r)):
        d.line((0,j,w,j),fill=(12,13,29,round(226*(1-j/(363*r))**1.14)))
    if tram:
        slab((68,86,83,252),'#ffbb50',0)
        text(111,115,'HOLDSHORT    /    SIMULATION',31,'#ffeabb',False,'lm')
        text(111,205,title,72,'#fff6e3',False,'lm')
    elif title:
        text(540,98,'H O L D S H O R T     /     S I M U L A T I O N',29,'#ffd091')
        text(540,195,title,72,'#fff1cd',True)
    if line:
        slab((56,1448,1024,1630),(10,19,34,222),8 if tram else 47)
        if not tram:text(540,1496,who.upper(),35,'#ffce81' if who=='Pico' else '#8bf0eb')
        text(540,1535 if tram else 1569,line,65,'#fff8e8',not tram)
    return q
if __name__=='__main__':encode(sys.argv[1],len(sys.argv)>2)
