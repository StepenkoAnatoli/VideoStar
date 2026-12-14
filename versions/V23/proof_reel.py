"""Side-by-side finishing evidence. All three panels show the same source frame."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess as sp
base=Path('work/EncorePlus')
p=sp.Popen('ffmpeg -loglevel error -y -f rawvideo -s 1080x720 -pix_fmt rgb24 -r 24 -i - -c:v libx264 -threads 3 -crf 18 -preset veryfast -pix_fmt yuv420p -movflags faststart Passes-V23.mp4'.split(),stdin=sp.PIPE)
font=ImageFont.truetype('../V18/fonts/SpaceGrotesk_700Bold.ttf',22)
for i in range(360):
    sheet=Image.new('RGB',(1080,720),'#0b1523');d=ImageDraw.Draw(sheet)
    for j,(name,path) in enumerate([('Mesh detail',base/f'plates/{i:03}.jpg'),('Cycles • raw light',base/f'rays/light{i+1:04}.png'),('Final composite',base/f'master/{i:03}.jpg')]):
        im=Image.open(path);im.draft('RGB',(360,640));sheet.paste(im.resize((360,640),2),(360*j,0))
        d.text((j*360+180,678),name,anchor='mm',font=font,fill='#ffdda4')
    p.stdin.write(sheet.tobytes())
p.stdin.close();assert p.wait()==0
