from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,subprocess as sp,sys
from functools import lru_cache
cuts=[0,54,114,180,228,276,360]
def story(n):
    return {
        'Rain':[('Last train.','Send a 6¢ job in this storm?'),('Ten cents left.','Pip checks the cost before sending.'),('A second parcel.','Required review adds up to 5¢.'),('One cent over.','6¢ + 5¢ = 11¢ maximum.'),('Holdshort says stop.','The limit is 10¢.'),('The train leaves.','No dispatch. All 10¢ kept.')],
        'Watch':[('Would you stop it?','The job costs up to 6¢.'),('The dial reads six.','The spending limit is 10¢.'),('Watch the needle.','Required review adds up to 5¢.'),('Eleven.','6¢ + 5¢ is one cent over.'),('Holdshort locks it.','The job never starts.'),('Time stands still.','All 10¢ stay in the budget.')],
        'Islands':[('Too heavy to fly?','Pip has 10¢ for this delivery.'),('The job fits.','The work costs up to 6¢.'),('Then comes review.','One required check adds up to 5¢.'),('One cent over.','6¢ + 5¢ = 11¢ maximum.'),('Holdshort says stop.','The spending limit is 10¢.'),('The job stays put.','No dispatch. All 10¢ kept.')],
        'IslandsPlus':[('Too heavy to fly?','A 6¢ job. A 10¢ limit.'),('It looks light.','But the job needs a check.'),('One more cost.','The check adds up to 5¢.'),('Too much.','6¢ + 5¢ = 11¢ maximum.'),('Holdshort stops it.','The limit is 10¢. No dispatch.'),('Still afloat.','Pip keeps all 10¢.')]
    }[n]
@lru_cache(None)
def font(size,face):
    return ImageFont.truetype('fonts/'+('Fraunces' if face else 'SpaceGrotesk')+'_700Bold.ttf',size)
def line(d,txt,y,size,color,face=False,width=886):
    while d.textlength(txt,font(size,face))>width:size-=1
    d.text((522,y),txt,font=font(size,face),fill=color,anchor='mm',stroke_width=1,stroke_fill=color)
@lru_cache(None)
def card(n,j):
    q=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(q)
    for i in range(1920):
        a=np.interp(i,[0,220,380,585,1320,1510,1670,1920],[222,205,156,0,0,182,229,238])
        if a:d.line((0,i,1080,i),fill=(5,13,25,int(a)))
    title,desc=story(n)[j]
    gold={'Rain':'#93eee8','Watch':'#ffcb7a'}.get(n,'#ffe298');cream='#fff4df'
    line(d,'H O L D S H O R T     /     S I M U L A T I O N',164,29,gold)
    line(d,title,287,97,cream,True)
    line(d,desc,1527,59,cream)
    for x in range(6):
        d.rounded_rectangle((317+x*70,1612,376+x*70,1619),3,fill=gold if x<=j else '#53616c')
    return q
def process(im,n,i):
    j=sum(i>=x for x in cuts)-1
    c=card(n,j)
    im.paste(c,(0,0),c.getchannel('A'))
    return im
def stamp(i):
    ms=round(i*1000/24)
    return f'00:00:{ms//1000:02},{ms%1000:03}'
def film(n,clean=False):
    name='Clean' if clean else 'Final' if n.endswith('Plus') else n
    base=Path('work')/n
    if not clean:
        Path(name+'-V18.srt').write_text(''.join(f'{j+1}\n{stamp(cuts[j])} --> {stamp(cuts[j+1])}\n{a}\n{b}\n\n' for j,(a,b) in enumerate(story(n))))
    args=f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {base}/mix.wav -vf scale=out_color_matrix=bt709,format=yuv420p -c:v libx264 -preset veryfast -threads 4 -crf 16 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -af loudnorm=I=-16:TP=-2:LRA=9 -ar 48000 -c:a aac -b:a 192k -movflags +faststart {name}-V18.mp4'
    p=sp.Popen(args.split(),stdin=sp.PIPE)
    for i in range(360):
        im=Image.open(base/'plates'/f'{i:03}.jpg')
        if not clean:im=process(im,n,i)
        p.stdin.write(im.tobytes())
    p.stdin.close();assert not p.wait()
if __name__=='__main__':film(sys.argv[1],len(sys.argv)>2)
