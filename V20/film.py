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
    return [(max(0,a['start']-.088),min(takes[j+1]['start']-.118 if j<7 else 14.98,max(a['end']+.275,a['start']+len(a['line'])/18,a['start']+.97)),a['who'],a['line']) for j,a in enumerate(takes)]
def overlay(w,who,line,title):
    h=w*16//9
    q=Image.new('RGBA',(w,h));d=ImageDraw.Draw(q)
    r=w/1080
    def text(x,y,t,size,col,display=False):
        while d.textlength(t,font(round(size*r),display))>w*.82:size-=1
        d.text((x*r,y*r),t,font=font(round(size*r),display),fill=col,anchor='mm')
    for j in range(round(411*r)):
        d.line((0,j,w,j),fill=(10,12,27,round(218*(1-j/(411*r))**1.27)))
    text(540,117,'H O L D S H O R T     /     S I M U L A T I O N',28,'#ffdf9c')
    text(540,226,title,73,'#fff5dc',True)
    if line:
        color='#ffce81' if who=='Pip' else '#8bf0eb'
        d.rounded_rectangle(tuple(a*r for a in (56,1440,1024,1634)),42*r,(10,19,34,228))
        text(540,1484,who.upper(),35,color)
        text(540,1564,line,63,'#fff8e8')
    return q
def encode(n,clean=False):
    base=Path('work')/n
    takes=json.loads((base/'takes.json').read_text())
    name=('Clean' if clean else 'Final' if n.endswith('Plus') else n)+'-V20'
    cues=captions(takes)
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
            titles=[{'Glow':'Lights out','GlowPlus':'Stay with me','Snow':'The last note','Fold':'Air mail'}[n],'10¢ limit','Up to 6¢','Review up to 5¢','11¢ maximum',('Holdshort blocks it' if n.endswith('Plus') else 'Order blocked'),'Nothing spent','10¢ kept']
            from acting import edit
            cuts=edit(n)
            title=titles[sum(i>=k for k in cuts)-1]
            key=who,line,title
            if key!=last:
                card=overlay(w,*key);alpha=card.getchannel('A');last=key
            im.paste(card,(0,0),alpha)
        p.stdin.write(im.tobytes())
    p.stdin.close();assert not p.wait()
if __name__=='__main__':encode(sys.argv[1],len(sys.argv)>2)
