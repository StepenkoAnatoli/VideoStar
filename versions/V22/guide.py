"""Run from V22 with the previous Complete-V21.pdf in the parent folder."""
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
c=Canvas('../Studio-V22.pdf',pagesize=(600,820));c.setTitle('VideoStar 22 | Flash twice')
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
    text(43,51,'V I D E O S T A R     /     2 2      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'VIDEOSTAR     /     FIELD NOTES                                        PRODUCTION STUDY     +     V22',10,'G',mint)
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
    for j,i in enumerate(frames):still(plate('LumenPlus',i),43+173*j,145,167)
page(1,'Direction','Flash twice')
strip(18,208,346)
block(488,'A question only the family can answer','A rabbit meets a firefly who has lost his family. She asks how they say hello. He flashes twice and waits. Two flashes answer from the reeds. The first story ended by chance. In the finished version, Pip brings about his own reunion.')
block(619,'A studio for more than one story','One production system now handles a science lesson, a product commercial and a character short. A second lesson tests whether the same watch can work for a completely different viewer.')
text(43,745,'15 SECONDS     /     24 FPS     /     ORIGINAL 3D SETS',10,'G',mint)
page(2,'Editorial review','Three different jobs')
for j,(n,i,title,body) in enumerate([
 ('Moon',101,'The missing Moon   /   74','A child sees a crescent and asks who took a bite. A shift around the same sphere answers the question. The orbit needs a voice to explain it. We brightened the first 28 low-contrast frames with a gradual exposure change.'),
 ('Coral',78,'Coral No. 1   /   80','A collector follows the polished bezel to the back of a fictional watch. The gears carry the rhythm without a voice. The first tick mix peaked too high. Softer impacts and a new ceiling left more headroom.'),
 ('Lumen',148,'A light in the reeds   /   86','The most expressive draft wins this round. The glowing insect crosses the rabbit’s mouth and the family arrives by luck. The new cut changes the staging and the reason the family returns.')]):
    y=146+203*j;still(plate(n,i),43,y,102);text(167,y+24,title,16,'G',gold);para(y+55,body,382,13,167)
page(3,'Asset reuse','One watch, two audiences')
for j,(n,i) in enumerate([('Coral',112),('Seconds',123),('Seconds',320)]):still(plate(n,i),43+173*j,145,167)
block(485,'For the collector, reveal the back','The original spot follows a polished rim, finds the gearing and turns around the case. Its copper and gold accents use Wada combination 193 as a starting point. The teaching cut switches to 250 and a cooler metal finish.')
block(608,'For the learner, follow the hand','The second cut holds the face in view. A guide asks which hand moves fastest. The hand travels a quarter turn in fifteen seconds. The mesh, topology and object animation hashes match across both films. The camera and material hashes differ.')
page(4,'Anatomy','Start with the feet')
strip(111,125,149)
block(488,'Six steps in three seconds','Rue plants one foot, lifts the other and transfers her weight. The hip height rises during each step. The ears lag behind her head. A fixed-length geometric solve bends each elbow and knee toward its own target.')
block(610,'Measure after reopening the scene','Across 646 consecutive planted-foot samples the largest measured slide rounded to zero. All 1,440 knee and elbow pairs agreed within one millionth of a design unit. These are joint landmarks. The rigid toy anatomy has no soft muscle or toe deformation.')
page(5,'Voice and sound','Make room for an answer')
strip(165,218,253)
block(485,'Shape the question','Three local neural takes per line vary voice blend and pace. The initial timing rule kept selecting take one. A pitch-span term now rewards the intended inflection. Three of six final lines use a different take. Mouth movements follow the selected phoneme timings.')
block(613,'Let light and sound carry the reply','Pip signals at 8.42 and 9.08 seconds. The family answers at 9.99 and 10.53. Two high notes move across the stereo field. All 137 sampled speaking mouth centers stayed in frame. A listening test is still needed for emotional credibility.')
page(6,'Rendering','Keep the light consistent')
for j,n in enumerate(['Moon','Coral','LumenPlus']):still('work/'+n+'/reference.png',43+173*j,145,167)
block(484,'Separate Cycles studies','The three images above are independent eight-sample Cycles frames at 540 by 960. They took 3.22, 7.32 and 20.49 seconds respectively during concurrent work. Visible grain and differences in reflections remain.')
block(612,'One rendering approach throughout','Every master frame uses the animated geometry at full output size. Per-shot Cycles references guide the grade. A depth pass darkens contacts and adds a little nearby color. Hidden surfaces cannot contribute to that pass. The last second uses the same shader as the opening.')
page(7,'Comparison','What changed since V21?')
for x,t in [(43,'CUT'),(190,'SHOTS'),(303,'MOTION'),(437,'LUFS')]:text(x,166,t,11,'G',gold)
for j,k in enumerate(['Final-V21','Moon-V22','Coral-V22','Lumen-V22','Seconds-V22','Final-V22']):
    v=read('comparison')[k];y=198+30*j
    for x,t in [(43,k),(190,v['shots']),(303,v['within_shot_motion']),(437,v['LUFS'])]:text(x,y,str(t),14,'G',mint if j==5 else iv)
block(404,'Technical evidence','Motion measures average absolute change in a common central crop within shots. Noise and action both affect it. The V21 comparison uses the recorded final export. The two revised masters have no creative score.')
block(531,'One editorial judgment','V21 Star scored 90 and V22 Lumen scored 86. Story carries 30 points, silent readability 25, acting 20, craft 15 and novelty 10. This favors character stories. Seconds is a reuse demonstration outside the ranking.')
block(658,'Audience evidence','No viewers have been tested. Ask children what happened to the missing part of the Moon and what brought Pip’s family back.')
page(8,'Handoff','Direct the next version')
block(169,'01    Define the viewer','Copy the Seconds brief. Give it a unique name. Write the one thing the viewer should understand. Choose a stage, palette, score and actors. The set determines which actions are available.')
block(299,'02    Change the camera','For each shot give a starting and ending target, horizontal field width, yaw, elevation and lens. A new subject still requires geometry. Shorter or longer formats require a change to the current fifteen-second timeline.')
block(427,'03    Watch before finishing','Use the plan and preview commands in START-V22.md. Inspect the board, watch the moving preview and check the sound. When the timing works, finish from the same inputs. Keep the original so the two versions can be compared.')
block(561,'04    Test the actual goal','Let first-time viewers watch one version. Ask them to describe the proof before offering choices. Record both the wording and the uncertainty. Keep emotional response, technical faults and comprehension separate.')
text(43,730,'OPEN THE RESEARCH NOTES AND SOURCES',11,'G',mint)
c.linkURL('https://github.com/StepenkoAnatoli/VideoStar/blob/release/v22/V22/research.md',(43,80,365,103),relative=0)
c.save()
oldpath=Path('../Complete-V21.pdf')
if oldpath.exists():
    out=fitz.open('../Studio-V22.pdf');old=fitz.open(oldpath);out.insert_pdf(old)
    out.set_toc([[1,'V22   Flash twice',1]]+[[level,title,num+8] for level,title,num in old.get_toc()])
    out.save('../Complete-V22.pdf',garbage=3,deflate=True)
