from pathlib import Path
import sys,subprocess as sp
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'V12/src'))
from cut import txt,black,shade,face
from outer import plates
ice,amber,red,paper='#88f4f0','#ffbf74','#ff927d','#fff9ec'
def seconds(s):
    h,m,x=map(float,s.replace(',','.').split(':'))
    return 3600*h+60*m+x
cues=[]
for cue in (root/'Holdshort-V14.srt').read_text().strip().split('\n\n'):
    n,t,*lines=cue.splitlines()
    a,b=map(seconds,t.split(' --> '))
    cues.append((a,b,lines))
def label(d,y,name,amount,col):
    d.rounded_rectangle((67,y-117,347,y+117),24,'#06121c')
    d.line((72,y-82,72,y+82),fill=col,width=7)
    txt(d,211,y-60,name,44,paper)
    txt(d,211,y+27,amount,67,col)
def picture(i,style='Side',captions=True):
    rack=174<=i<387
    im=Image.open((root/'cache' if rack else plates)/f'{i}.bmp').convert('RGB')
    if not rack:im=Image.composite(black,im,shade(int(i>=490)))
    d=ImageDraw.Draw(im)
    if i<490:
        if rack:
            box=(0,0,1080,412)
            im.paste(Image.blend(im.crop(box),black.crop(box),.85),(0,0))
        txt(d,84,149,'HOLDSHORT',36,paper,1,'lm')
        txt(d,927,149,'S08   /   SIMULATION',32,paper,0,'rm')
    if i<90:
        txt(d,514,314,'Why stop a 6¢ job?',91)
        txt(d,516,1280,'10¢ available',78,ice)
    elif i<174:
        txt(d,512,314,'Review required',90,amber)
    elif i<490:
        if i<306:txt(d,514,292,'10¢ limit',84)
        else:txt(d,514,292,'11¢ max  /  10¢ limit',82,red)
        if rack:
            if style in ('Side','Draft'):
                label(d,659,'WORK','6¢ max',ice)
                if i>=250:label(d,982,'REVIEW','5¢ max',amber)
            elif style=='Strip':
                d.rectangle((0,411,1080,475),'#05111a')
                txt(d,510,442,'Work 6¢ max' if i<250 else 'Work 6¢ max    +    Review 5¢ max',49)
            else:
                label(d,659 if i<250 else 982,'WORK' if i<250 else 'REVIEW','6¢ max' if i<250 else '5¢ max',ice if i<250 else amber)
            if i>=306:
                d.rounded_rectangle((72,1246,459,1388),26,'#12141b')
                txt(d,266,1313,'1¢ over',78,red)
        else:
            d.rounded_rectangle((110,1210,912,1378),32,'#06121c')
            txt(d,511,1289,'Work never started',75,ice)
    else:
        txt(d,508,450,'Holdshort',124)
        txt(d,505,641,'LOCAL TESTS   /   b094c7a',48,ice)
        txt(d,506,776,'94 of 94 passed',86)
        txt(d,504,1055,'Find it on GitHub',55,amber)
        txt(d,505,1161,'StepenkoAnatoli/Holdshort',62)
    if captions:
        for a,b,lines in cues:
            if a<=i/24<b:
                if 250<=i<320 and style!='Draft':
                    d.rounded_rectangle((62,1460,536,1626),20,'#04101a')
                    for j,line in enumerate(lines):
                        assert d.textlength(line,font=face(54))<457
                        txt(d,299,1507+j*72,line,54)
                    continue
                y=1543-(len(lines)-1)*36
                d.rounded_rectangle((62,y-47,950,y+(len(lines)-1)*72+47),20,'#04101a')
                for j,line in enumerate(lines):txt(d,506,y+j*72,line,58)
    return im
def export(proof=False,cc=True):
    size=(540,960) if proof else (1080,1920)
    name='Studies-V14' if proof else ('Holdshort-V14' if cc else 'Clean-V14')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-s','%dx%d'%size,'-pix_fmt','rgb24','-r','24','-i','-']
    if not proof:cmd+=['-i',str(root.parent/'V12/case/mix.wav'),'-c:a','aac','-b:a','192k']
    cmd+='-vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -color_range tv -c:v libx264 -threads 5 -preset veryfast -crf 16 -movflags +faststart'.split()
    p=sp.Popen(cmd+[str(root/(name+'.mp4'))],stdin=sp.PIPE)
    for style in (['Swap','Strip','Draft','Side'] if proof else ['Side']):
        for i in (range(274,322) if proof else range(576)):
            im=picture(i,style,cc)
            if proof:
                im=im.resize(size)
                txt(ImageDraw.Draw(im),250,876,style,36)
            p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():raise RuntimeError(name)
if __name__=='__main__':
    assert sys.argv[1] in ('full','clean','proof')
    export(sys.argv[1]=='proof',sys.argv[1]!='clean')
