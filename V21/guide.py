"""Run from V21 with the previous Complete-V20.pdf in the parent folder."""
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
c=Canvas('../Studio-V21.pdf',pagesize=(600,820));c.setTitle('VideoStar 21 | Then sit closer')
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
    text(43,51,'V I D E O S T A R     /     2 1      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'HOLDSHORT     /     MINIATURES                                        PRODUCTION STUDY     +     V21',10,'G',mint)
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
    for j,i in enumerate(frames):still(plate('StarPlus',i),43+173*j,145,167)
page(1,'Direction','Then sit closer')
strip(11,251,350)
block(490,'A light that costs someone something','Pico needs a new star. Eight cents seems affordable until delivery adds three. Vale hands over his own light. As the star clicks into place, Pico notices the empty socket opposite.')
block(615,'The experiment','Three short films explore one spending limit through different actions. This edition adds a local screening kit so future decisions can use viewer responses. The current selection is editorial.')
text(43,733,'15 SECONDS     /     24 FPS     /     CINEMATIC MINIATURES',11,'G',mint)
page(2,'Shortlist','Three ways to say stop')
for j,(n,i,title,body) in enumerate([
 ('Tram',183,'Last Crossing   /   78','A tram approaches a toll over a canyon. The seven-cent fare and four-cent toll exceed ten cents. A signal closes before the car arrives. The approach is strong, but once the gate drops the suspense ends.'),
 ('Scoop',179,'Second Scoop   /   87','One three-dollar scoop clears a five-dollar budget. Another would exceed it. The claw retreats. A free cherry lands. This wordless comedy is the easiest to follow on mute, though luck resolves the story.'),
 ('Star',254,'Star   /   90','An exchange between two robots gives the refusal a personal consequence. The light echoes the previous story. This time the solution is visible in both hands.')]):
    y=146+204*j;still(plate(n,i),43,y,102);text(167,y+24,title,17,'G',gold);para(y+55,body,382,13,167)
page(3,'Motion','Weight and consequence')
for j,(n,i) in enumerate([('Tram',96),('Tram',271),('Scoop',79)]):still(plate(n,i),43+173*j,145,167)
block(489,'Brake before the barrier','The wheels share a distance curve with the chassis and rail sounds. During the final three seconds of braking, remaining travel varies with time squared. The simplified bumper clears the barrier by 0.822 design units.')
block(620,'Make the next action possible','As the first scoop compresses, its width and depth expand to preserve volume. The second scoop leaves sideways before the cherry falls. The checks use approximate shapes. Sprinkles and trim are outside their scope.')
page(4,'Performance','Who owns the star?')
strip(219,254,299)
block(485,'Give the object a continuous path','Vale reaches first. Both palms meet the brass grips for eleven frames. Pico accepts the weight before Vale releases. The prop then follows the remaining hand to the empty socket. Both robots tilt inward for the reply.')
block(616,'Test the transition between shots','The first revised edit hid the start of the movement for five frames. Moving the cut from frame 224 to 219 and replacing frames 183 through 261 keeps the center visible in all 84 sampled transfer frames. Center tests cannot prove the entire object is unobstructed.')
page(5,'Speech','Let the reply change the scene')
strip(193,285,321)
block(486,'The change in the script','The draft ends with gratitude. In the revision Pico worries that Vale will be dark. Vale asks Pico to sit closer. A donor who can also receive comfort makes the exchange reciprocal.')
block(609,'The change in delivery','Two local neural readings per line compete on duration and speed. The second reading won seven of eight turns. Phoneme lengths drive mouth shapes. The small recognizer recovered the final words, but heard a plural gate in the tram film. A listener should still judge intention and warmth.')
page(6,'Render','A change of light')
strip(316,335,345)
block(486,'From a saved set to moving images','The final set contains 246 meshes. An animated perspective camera, articulated parts and lights live in Blender. OpenGL draws the first 336 frames from those transforms. Small Cycles references guide the grade.')
block(604,'A deliberate change in the last second','The last 24 frames use CPU Cycles at full size, two samples and short motion blur. Filtering reduced adjacent differences in one background patch from 5.96 to 2.81 levels. The cut still changes the color and texture. Review on a phone before release.')
page(7,'Evidence','What changed since V20?')
for x,t in [(43,'CUT'),(190,'SHOTS'),(303,'MOTION'),(437,'LUFS')]:text(x,166,t,11,'G',gold)
for j,k in enumerate(['Final-V20','Tram-V21','Scoop-V21','Star-V21','Final-V21']):
    v=read('comparison')[k];y=199+34*j
    for x,t in [(43,k),(190,v['shots']),(303,v['within_shot_motion']),(437,v['LUFS'])]:text(x,y,str(t),14,'G',mint if j==4 else iv)
block(389,'Technical comparison','Motion is mean absolute frame change within shots on a common central crop. Higher values can mean faster action or more noise. Both finished masters have nine shots and zero flagged still pairs. V21 peaks at -1.94 dBTP.')
block(526,'Editorial comparison','The V20 preview scored 83. Weights are story 30, silent readability 25, acting 20, craft 15 and novelty 10. One director used the same scale on the three new drafts. Neither revised master was rescored.')
block(665,'Audience evidence','No participants yet. The seven-point difference between Star and Glow cannot establish a viewer preference.')
page(8,'Pilot','What did the viewer see?')
block(168,'01    Assign one first viewing','Use the local screening kit. Shuffle six conditions in each block. Four show a single film, V20 or V21, with sound on or off. The other two compare the same voice script in opposite orders. Keep device and volume consistent.')
block(300,'02    Ask before explaining','What was the maximum cost? How much was actually spent? Why did the order stop? All three must be correct. Ask separately what the friend did. Record early exits and completion. Keep the two voice orders separate.')
block(435,'03    Account for missing answers','Report slots, responses and the range if every missing answer were right or wrong. With eight planned slots per condition, uncertainty will be large. Treat any difference as a reason to test again.')
block(569,'04    Decide what to change','If muted viewers miss the amounts, lengthen the cost reveal. If both groups miss the refusal, change its staging. If voice preference flips with order, retain both readings. Use fresh viewers after a recut.')
text(43,733,'RESEARCH NOTES AND SCREENING PROTOCOL',11,'G',mint)
c.linkURL('https://github.com/StepenkoAnatoli/VideoStar/blob/release/v21/V21/research.md',(43,80,365,102),relative=0)
c.save()
oldpath=Path('../Complete-V20.pdf')
if oldpath.exists():
    out=fitz.open('../Studio-V21.pdf');old=fitz.open(oldpath);out.insert_pdf(old)
    out.set_toc([[1,'V21   Then sit closer',1]]+[[level,title,num+8] for level,title,num in old.get_toc()])
    out.save('../Complete-V21.pdf',garbage=3,deflate=True)
