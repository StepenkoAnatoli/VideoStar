"""Run from V20 with the previous Complete-V19.pdf in the parent folder."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from PIL import Image
from io import BytesIO
from reportlab.lib.utils import ImageReader
import fitz,json
for k,f in [('F','Fraunces'),('G','SpaceGrotesk')]:pdfmetrics.registerFont(TTFont(k,'../V18/fonts/'+f+'_700Bold.ttf'))
c=Canvas('../Studio-V20.pdf',pagesize=(600,820));c.setTitle('VideoStar 20 | Stay with me')
iv='#fff5dc';gold='#ffd080';mint='#8ad8cb';soft='#c5d3df'
def text(x,y,t,sz=12,font='Helvetica',color=iv):
    c.setFillColor(HexColor(color));c.setFont(font,sz);c.drawString(x,820-y,t)
def para(y,t,w=505,sz=13,x=43):
    for line in simpleSplit(t,'Helvetica',sz,w):
        text(x,y,line,sz,'Helvetica',soft);y+=sz*1.42
    return y
def page(i,tag,title):
    if i>1:c.showPage()
    c.setFillColor(HexColor('#091624'));c.rect(0,0,600,820,fill=1,stroke=0)
    text(43,51,'V I D E O S T A R     /     2 0      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'HOLDSHORT     /     MINIATURES                                        PRODUCTION STUDY     +     V20',10,'G',mint)
def still(file,x,y,w,ratio=9/16):
    im=Image.open(file).convert('RGB')
    im.thumbnail((int(w*2.1),int(w/ratio*2.1)))
    buf=BytesIO();im.save(buf,format='JPEG',quality=88);buf.seek(0)
    c.drawImage(ImageReader(buf),x,820-y-w/ratio,w,w/ratio)
def plate(n,i):return 'work/'+n+'/plates/%03d.jpg'%i
def block(y,label,copy):
    text(43,y,label,16,'G',gold)
    return para(y+23,copy)
def read(name):return json.loads(Path(name+'.json').read_text())
def strip(*frames):
    for j,i in enumerate(frames):still(plate('GlowPlus',i),43+173*j,145,167)
page(1,'Direction','Stay with me')
strip(12,188,350)
text(43,488,'What does Pip really need?',24,'F')
para(527,'Pip wants a lantern. The order could cost eleven cents against a ten-cent limit. When it stops, Pip makes a smaller request. Moss stays.',sz=15)
block(648,'The directing choice','Let the light come from the forest. A nervous glance in the opening gives way to a shared look. The purchase never happens. This is a fictional Holdshort budget example.')
page(2,'Selection','Three miniature worlds')
for j,(n,title,i,copy) in enumerate([
 ('Fold','Air mail',20,'A pale paper plane moves above a wooden dock. Folding the wings would be a better payoff if the plane had started as a flat letter.'),
 ('Snow','The last note',328,'Three brass bells answer the missing music. The chimes help the ending, though their meaning is less obvious on mute.'),
 ('Glow','Lights out',345,'The fireflies shift the light from blue to gold. The draft gives Pip a practical need. A fear of the dark gives Moss a reason to stay.')]):
    y=146+181*j;still(plate(n,i),43,y,92)
    text(155,y+25,title,19,'G',gold);para(y+51,copy,392,13,155)
    text(155,y+143,str(read('selection')[n]['total'])+' / 100   EDITORIAL',11,'G',mint)
para(721,'V19 scored 90. One director judged the previews separately using the same five weights. The rewritten winner has no new score. No audience test has taken place.',sz=11)
page(3,'Shot planning','Choosing the camera')
strip(59,113,270)
block(484,'Four views of every beat','The planner checks the actor’s eyes and bill at three moments on each camera path. Rays test for intervening objects. Other checks protect the price panel and leave room around the two characters.')
block(620,'Choose a sequence','A wider view may be the better choice if the next shot repeats a close-up. Dynamic programming combines framing costs with a penalty for similar neighboring shots. The final one-second move is directed separately.')
page(4,'Repair','A cropped price')
for j,n in enumerate(['before','board']):
    with Image.open('work/GlowPlus/'+n+'.jpg') as board:
        shot=Path('work/GlowPlus')/(n+'-price.jpg')
        board.crop((432,0,648,384)).save(shot,quality=95)
    still(shot,43+261*j,144,249)
    text(43+261*j,614,['FIRST PASS','RENDERED AGAIN'][j],12,'G',gold)
para(650,'The first board kept Pip visible while cutting off the price. The right edge fell outside the safe area on 43 frames. The planner added the sign to the shot requirements, chose a wider camera and rendered again. Both test points now fit on all 43 frames.')
page(5,'Performance','Two ways to hear a line')
data=read('delivery')
for j,k in enumerate(['A','B']):
    y=177+97*j
    lo,mid,hi=data[k]['turns'][0]['f0_p10_p50_p90_hz']
    text(43,y,['A    FLITE','B    KOKORO'][j],12,'G',mint if j else gold)
    text(397,y,f'{lo:.0f} to {hi:.0f} Hz',13,'G')
    c.setFillColor(HexColor('#263948'));c.rect(43,820-y-35,509,12,fill=1,stroke=0)
    c.setFillColor(HexColor(mint if j else gold));c.rect(43+(lo-100)*2.5,820-y-35,(hi-lo)*2.5,12,fill=1,stroke=0)
    c.setFillColor(HexColor(iv));c.circle(43+(mid-100)*2.5,820-y-29,8,fill=1,stroke=0)
para(344,'Opening line, estimated pitch from the 10th to 90th percentile. The dot marks the median. Pitch estimates may contain octave errors.',sz=11)
block(427,'Listen before deciding','The comparison plays the same eight lines twice. Flite begins at zero and Kokoro at 15 seconds. Both received the same mono loudness target. An unprompted recognizer recovered the words in both. Naturalness still needs a listener.')
block(578,'Two takes per line','Different speeds and voice blends were compared against a timing target. The selector preferred the first take throughout. That pattern is a reason to revisit the alternatives and scoring bias before treating the choice as creative judgment.')
page(6,'Timing','Catch the reply')
strip(295,301,320)
block(484,'The first three frames','Moss began replying while the camera still showed Pip. The joint test caught the first three frames of the reply outside the image. The camera move now starts at frame 300, 125 milliseconds earlier. The system rendered those three frames again.')
block(623,'Speak plainly','The first refusal confused the speech recognizer. The revised line says “That’s over our limit.” The title carries the brand and the action. Pip asks “Stay with me?” The answer is “I’m right here.”')
page(7,'Rendering','A light in the forest')
strip(316,337,357)
block(485,'The shape of the answer','Fifty-eight small meshes rise from the stage. Their paths settle into a heart above the actors. The moon moves out of the way in the revised set. The shift from cool shadows to warm light starts before the final cut.')
block(624,'The last second','The first 336 frames use full-size OpenGL images of animated Blender geometry. The final 24 frames use CPU Cycles at 1080 × 1920. Two samples and a short shutter preserve the movement. Noise cleanup can soften the smallest lights.')
page(8,'Comparison','What changed since V19?')
for x,t in [(43,'CUT'),(190,'SHOTS'),(303,'MOTION'),(437,'LUFS')]:text(x,166,t,11,'G',gold)
for j,k in enumerate(['Final-V19','Fold-V20','Snow-V20','Glow-V20','Final-V20']):
    v=read('comparison')[k];y=199+34*j
    for x,t in [(43,k),(190,v['shots']),(303,v['within_shot_motion']),(437,v['LUFS'])]:text(x,y,str(t),14,'G',mint if j==4 else iv)
para(389,'Motion is the average absolute change in the central band of adjacent frames within shots, on a 0–255 scale. Drafts are 540 × 960. Both masters are 1080 × 1920.',sz=11)
block(478,'What the figures can establish','All five V20 exports have 360 frames with stereo sound. Reopened scenes confirm the joints move on the correct lines. Neither motion nor loudness can tell us whether a viewer felt reassured.')
block(617,'The next test','Randomize which version plays first. Ask what the order could have cost, whether money was spent and why Moss stayed. For voice preference, play the same scene with the engines in balanced order and record the reasons for each choice.')
text(43,744,'READ THE RESEARCH AND SOURCES',10,'G',gold)
c.linkURL('https://github.com/StepenkoAnatoli/VideoStar/blob/094a6f0f441896d9641e2e58dbcd6e9b65bc1685/V20/research.md',(43,68,273,92),relative=0)
c.save()
oldpath=Path('../Complete-V19.pdf')
if oldpath.exists():
    out=fitz.open('../Studio-V20.pdf');old=fitz.open(oldpath);out.insert_pdf(old)
    out.set_toc([[1,'V20   Stay with me',1]]+[[level,title,num+8] for level,title,num in old.get_toc()])
    out.save('../Complete-V20.pdf',garbage=3,deflate=True)
