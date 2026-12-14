"""Run from V17 with the previous Complete-V16.pdf in the parent folder."""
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
for k,f in [('F','Fraunces'),('G','SpaceGrotesk')]:pdfmetrics.registerFont(TTFont(k,'fonts/'+f+'_700Bold.ttf'))
c=Canvas('../Studio-V17.pdf',pagesize=(600,820));c.setTitle('VideoStar 17 | Last train')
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
    text(43,51,'V I D E O S T A R     /     1 7      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'HOLDSHORT     /     MINIATURES                                        PRODUCTION STUDY     +     V17',10,'G',mint)
def still(file,x,y,w,ratio=9/16):
    im=Image.open(file).convert('RGB')
    im.thumbnail((int(w*2.1),int(w/ratio*2.1)))
    buf=BytesIO();im.save(buf,format='JPEG',quality=88);buf.seek(0)
    c.drawImage(ImageReader(buf),x,820-y-w/ratio,w,w/ratio)
def plate(n,i):return 'work/'+n+'/plates/%03d.jpg'%i
def block(y,label,copy):
    text(43,y,label,16,'G',gold)
    return para(y+23,copy)
page(1,'Direction','The last train')
for j,i in enumerate([71,154,211]):still(plate('PipPlus',i),43+j*173,150,167)
text(43,489,'A courier can make the train or keep the limit.',21,'F')
para(530,'A job can cost up to six cents. Pip has ten. The last train is waiting when a second parcel arrives. Required verification can add five cents. Holdshort blocks dispatch, and the train pulls away without the job.',sz=15)
block(669,'Why this version','The deadline gives the refusal a consequence. The proof is still physical. Both prices remain in view after impact, and the final wave lets the audience feel what the stop costs.')
page(2,'Selection','Three ways to stop')
for j,(n,title,score,i,copy) in enumerate([
('Factory','A   The Clockwork Factory',77,251,'A belt brings the job to the press. The brake lands directly on the costs. The cut to turning gears briefly loses the job. Strongest mechanical explanation.'),
('Pip','B   Pip’s Impossible Delivery',90,198,'Pip flinches, looks back and signals. The approaching deadline gives the decision a motive. The first cut needs a clearer train and better foot contact.'),
('Vault','C   The Vault',74,180,'The red eleventh coin clears both markers. It makes the overrun tangible, but counting falling units takes effort. The lock covers the center of the stack.')]):
    y=150+180*j;still(plate(n,i),43,y,92)
    text(154,y+28,title,18,'G',gold)
    para(y+56,copy,389,13,154);text(154,y+138,str(score)+' / 100    EDITORIAL',11,'G',mint)
para(724,'The V16 rubric weights story 30%, silent clarity 25%, acting 20%, craft 15% and novelty 10%. These are self-assessments. No audience results are available.',sz=11)
page(3,'Preproduction','Six beats before polish')
for j,n in enumerate(['Factory','Pip','Vault']):
    y=147+183*j;text(43,y,['CONVEYOR    /    BRAKE','STATION    /    SIGNAL','COINS    /    LOCK'][j],11,'G',gold)
    still(n+'.jpg',43,y+12,514,1296/384)
para(716,'Read left to right. The six beats start at 0, 2.25, 4.75, 7.50, 9.50 and 11.50 seconds. Each set was previewed at eight frames per second before the full motion pass.',sz=12)
page(4,'Performance','The price of waiting')
for j,i in enumerate([62,100,212,224]):still(plate('PipPlus',i),43+130*j,145,124)
block(405,'Eyes before head','The gaze rises first. A bill opening and a delayed scarf turn a body pose into a reaction. The eyelike black shapes squash for blinks. They are rigid toy parts. The rig does not simulate skin or full eyelid closure.')
block(526,'A decision at 9.2 seconds','Pip crouches, reaches and raises the signal. The train has a separate insert at 11.50. The last wide begins at 12.625. Focus comes back to Pip as the other wing waves goodbye.')
block(651,'Two clocks','The animated pointer reaches its deadline as the whistle sounds. The music thins under the signal and a rising chord takes over as the train leaves. Original synthesis supplies the whistle, clock, paper thumps and carriage rattle.')
page(5,'Physical checks','Contact before polish')
for j,n in enumerate(['Pip','PipPlus']):
    still(plate(n,154),43+261*j,145,249)
    text(43+261*j,615,['FIRST   /   44.75%','REVISED   /   56.01%'][j],12,'G',gold)
para(650,'The labels show minimum projected card width during the settled insert. The automated revision changed the lens, lowered the feet by 1.9 mm and closed a 0.1 mm ribbon gap. Both gaps now measure zero to the reported precision. Contact checks cover selected support pairs. They cannot rule out every collision.')
page(6,'Rendering','How much blur is useful?')
for j,n in enumerate(['137-False','137-True','201-True']):
    still('work/PipPlus/motion'+n+'.png',43+173*j,146,167)
    text(43+173*j,465,['SHUTTER OFF','0.42 FRAME','REACTION'][j],11,'G',gold)
block(511,'Cycles at full size','A 1080 × 1920 frame at four samples took 12.23 seconds on the first setup. Three revised tests with three threads under concurrent load took 33.5 to 45.2 seconds each. The two setups cannot isolate the cost of motion blur.')
block(636,'Keep the landing sharp','The blur obscures the moving price. The settled view restores it. OpenImageDenoise was unavailable. A bilateral pass reduced horizontal difference deviation in a background patch from 16.55 to 6.86. It can also erase detail. The movies use a separate raster pass.')
page(7,'Studio practice','What carries forward')
for j,i in enumerate([245,281,333]):still(plate('PipPlus',i),43+j*173,148,167)
block(486,'Keep the action in space','Build thick meshes, animate a perspective camera and reopen the saved scene. Check a real support surface, a projected label and a reaction. Lighting combines shadow maps, procedural reflections, lamp falloff and a cool atmospheric tint.')
block(611,'Know the boundary','Only the Cycles studies use multibounce lighting. The movies use approximations for indirect light and depth blur. Contact and recoil are authored. The studio can adjust measured gaps and insert scale. It cannot independently direct an arbitrary new story.')
page(8,'Evidence','What changed from V16')
block(163,'A shorter ending that keeps moving','V16 ran 24 seconds with a held closing portrait for 84 frames. V17 runs 15 seconds. The final cut uses seven shots, with a moving farewell instead of a closing card. Removing narration gives the score more room and asks viewers to read faster.')
block(306,'What the comparison supports','The V16 winner scored 92 on its original editorial review. The V17 Pip candidate scored 90 before revision. The new story adds a consequence, but the numbers do not establish a preference for the revision. The vault makes the extra unit easiest to see. The factory makes the two costs easiest to read without a character.')
block(466,'Next test','Randomize one cut per viewer. Play it once muted. Ask what stopped, which amounts mattered and whether any money was spent. Keep responses separate from watch time. Check small-screen reading and stereo playback before release.')
block(607,'Where to look','See research.md for linked references across eight disciplines, selection.json for marks, the geometry reports for contact and the film reports for decoded shot measurements. The media package adds scenes, previews, sound stems and Cycles comparisons.')
c.save()
out=fitz.open('../Studio-V17.pdf');old=fitz.open('../Complete-V16.pdf');out.insert_pdf(old)
out.set_toc([[1,'V17   The last train',1],[1,'V16 and earlier studies',9]])
out.save('../Complete-V17.pdf',garbage=3,deflate=True)
