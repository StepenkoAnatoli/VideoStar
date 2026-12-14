"""Run from V23 with the previous Complete-V22.pdf in the parent folder."""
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
c=Canvas('../Studio-V23.pdf',pagesize=(600,820));c.setTitle('VideoStar 23 | The button duet')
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
    text(43,51,'V I D E O S T A R     /     2 3      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'VIDEOSTAR     /     FIELD NOTES                                        PRODUCTION STUDY     +     V23',10,'G',mint)
def still(file,x,y,w,ratio=9/16):
    im=Image.open(file).convert('RGB')
    im.thumbnail((int(w*2.1),int(w/ratio*2.1)))
    buf=BytesIO();im.save(buf,format='JPEG',quality=88);buf.seek(0)
    c.drawImage(ImageReader(buf),x,820-y-w/ratio,w,w/ratio)
def plate(n,i):return 'work/'+n+'/%s/%03d.jpg'%(("master" if n=="EncorePlus" else "plates"),i)
def block(y,label,copy):
    text(43,y,label,16,'G',gold)
    return para(y+23,copy)
def read(name):return json.loads(Path(name+'.json').read_text())
def strip(*frames):
    for j,i in enumerate(frames):still(plate('EncorePlus',i),43+173*j,145,167)
page(1,'Theatre','The button duet')
strip(14,185,337)
block(486,'What does a ticket cost?','Iris is about to play her last show to an empty house. Her only customer offers his best button. When she asks whether he can whistle, he answers in three notes. A solo becomes a duet.')
block(614,'The performance test','Could a glance, a change of posture and a musical reply tell the story before the captions do? The stage, the ocean and a ceramic vessel gave the studio three different ways to test movement.')
text(43,739,'ORIGINAL 3D SHORTS     /     15 SECONDS     /     24 FPS',10,'G',mint)
page(2,'Editorial comparison','Three kinds of movement')
for j,(n,i,title,body) in enumerate([
 ('Deep',94,'A breath apart   /   82','A calf hesitates before following its mother. The scale works, but the first grade lost the calf against the water. Lower final angles and a midtone adjustment separate the silhouettes.'),
 ('Glaze',147,'The golden fault   /   83','Eight ceramic sections separate, then reassemble along raised gold seams. A floating flower gives the bowl a use. The wordless reveal reads clearly. The acting score is limited by the object format.'),
 ('Encore',120,'One ticket   /   89','The empty theatre and a tiny payment create a reversal. The instrumental ending falls short of the promised song. The new version gives the customer a part in the music.')]):
    y=146+201*j;still(plate(n,i),43,y,102);text(167,y+24,title,17,'G',gold);para(y+54,body,382,13,167)
page(3,'Character','The eyes move first')
strip(36,158,293)
block(483,'A shift in attention','Iris looks towards the voice before her head turns. The earrings lag behind. The brows lift at the offer. The corners of the mouth rise and the cheeks follow when she understands the value of the button.')
block(608,'Keep the expression in the export','The studio evaluates local vertex positions and normals for three facial meshes on all 360 frames. Reopening the Blender scene and sampling 91 poses per mesh yielded 273 matching position checks. Projection alone cannot identify every occlusion.')
page(4,'Sets','Motion beyond rigid pieces')
for j,(n,i) in enumerate([('Deep',30),('Deep',255),('Glaze',319)]):still(plate(n,i),43+173*j,145,167)
block(486,'Follow the tail','Four flexible meshes carry the swimming motion. The calf accelerates as it dives. A separate fluke follows the deformation. The initial ocean grade triggered 266 low-contrast flags. The corrected grade cleared them all.')
block(607,'Let the break remain visible','Every fragment uses the same uneven boundary as its neighbor. Gold runs along the seams as each piece returns. Wada combination 328 informed the warm wood and turquoise. The break is choreographed and deliberately reverses gravity.')
page(5,'Sound','An answer in three notes')
strip(225,262,329)
block(485,'Direct the line before selecting a take','Three neural readings vary pace and voice blend. The selector changed three of seven lines. Pitch-span error against the chosen targets fell from 2.80 to 1.69 semitones. The comparison file plays initial takes and then selected takes. No listener preference has been measured.')
block(620,'Give each voice a physical cue','Thirteen note events control the musical response and the mouth poses. Pip whistles first. Iris replies with a synthesized open vowel. The final four attacks are shared. The room returns short echoes from the stage.')
page(6,'Rendering','One frame, three passes')
for j,(p,label) in enumerate([('work/EncorePlus/plates/012.jpg','NATIVE DETAIL'),('work/EncorePlus/rays/light0013.png','RAW CYCLES'),(plate('EncorePlus',12),'COMPOSITE')]):
    still(p,43+173*j,145,167);text(43+173*j,463,label,10,'G',mint)
block(507,'A lighting exposure for every frame','Each 1080 by 1920 raster frame has a matching 360 by 640 Cycles frame. The noisy path-traced pass supplies broad lighting. The native render supplies the fine detail. Motion blur uses a forward shutter that stops at each edit.')
block(640,'Separate noise from movement','The compositor weights nearby corrections by image similarity within a shot. A local mask protects edges. The final look is stylized. Fine shadow patterns, rigid costume parts and synthetic vocal texture remain visible or audible.')
page(7,'Evidence','What changed since V22?')
for x,t in [(43,'CUT'),(190,'SHOTS'),(303,'MOTION'),(437,'LUFS')]:text(x,164,t,11,'G',gold)
for j,k in enumerate(['Final-V22','Deep-V23','Glaze-V23','Encore-V23','Final-V23']):
    v=read('comparison')[k];y=197+33*j
    for x,t in [(43,k),(190,v['shots']),(303,v['within_shot_motion']),(437,v['LUFS'])]:text(x,y,str(t),14,'G',mint if j==4 else iv)
block(383,'The measurable difference','Motion is mean absolute change in a central crop, excluding cuts. The V22 baseline is its finished export. Every frame in V23’s revised cut combines two matching render passes. More motion need not mean better acting.')
block(516,'The editorial difference','V22 Lumen scored 86. V23 One ticket scored 89. Weights are story 30, silent readability 25, acting 20, craft 15 and novelty 10. One director scored the drafts. The finished masters remain unscored.')
block(652,'The audience question','Ask a first-time viewer what the mouse bought, then ask what changed for Iris. No viewer data has been collected.')
page(8,'Production','Rebuild or review')
block(169,'01    Start with the source kit','Use the compact source archive or the GitHub branch. The production kit already contains finished previews and scene files. START-V23.md lists the environment, build steps and brief names.')
block(300,'02    Test a moving pose','Check each board and six-frame-per-second animatic before rendering. Verify the lid closures, wrist positions and look direction. Review the whale silhouettes on a phone. Inspect the gold joins above and below the rim.')
block(433,'03    Check the actual film','Watch the captioned and clean versions once each. The auditorium reverse holds for 38 dialogue samples while Iris is off screen. All 142 on-camera dialogue samples include the speaking mouth center.')
block(569,'04    Ask a listener','Play both orders of the voice comparison to different listeners. Ask about clarity and the moment the performer changes her mind. Keep ties and missing answers. The score used to choose a take cannot establish emotional truth.')
text(43,731,'RESEARCH NOTES AND REFERENCES',11,'G',mint)
c.linkURL('https://github.com/StepenkoAnatoli/VideoStar/blob/release/v23/V23/research.md',(43,79,359,104),relative=0)
c.save()
oldpath=Path('../Complete-V22.pdf')
if oldpath.exists():
    out=fitz.open('../Studio-V23.pdf');old=fitz.open(oldpath);out.insert_pdf(old)
    out.set_toc([[1,'V23   The button duet',1]]+[[level,title,num+8] for level,title,num in old.get_toc()])
    out.save('../Complete-V23.pdf',garbage=3,deflate=True)
