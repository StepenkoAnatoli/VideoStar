"""Run from V18 with the previous Complete-V17.pdf in the parent folder."""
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
c=Canvas('../Studio-V18.pdf',pagesize=(600,820));c.setTitle('VideoStar 18 | A cent too heavy')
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
    text(43,51,'V I D E O S T A R     /     1 8      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 09'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'HOLDSHORT     /     MINIATURES                                        PRODUCTION STUDY     +     V18',10,'G',mint)
def still(file,x,y,w,ratio=9/16):
    im=Image.open(file).convert('RGB')
    im.thumbnail((int(w*2.1),int(w/ratio*2.1)))
    buf=BytesIO();im.save(buf,format='JPEG',quality=88);buf.seek(0)
    c.drawImage(ImageReader(buf),x,820-y-w/ratio,w,w/ratio)
def plate(n,i):return 'work/'+n+'/plates/%03d.jpg'%i
def block(y,label,copy):
    text(43,y,label,16,'G',gold)
    return para(y+23,copy)
import subprocess
def shot(name,i):
    out=Path('work')/f'{name}-{i}.jpg'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ss',str(i/24),'-i',name+'-V18.mp4','-frames:v','1','-q:v','2',str(out)],check=True)
    return out
def strip(files):
    for j,f in enumerate(files):still(f,43+173*j,147,167)
def read(k):return json.loads(Path(k+'.json').read_text())
page(1,'Direction','A cent too heavy')
strip([plate('IslandsPlus',i) for i in [18,157,347]])
text(43,491,'A small fee moves an entire airship.',23,'F')
para(530,'Pip has ten cents. The job can cost six. A parcel turns around to reveal five more cents for a required check. The deck dips. Holdshort refuses the job before it starts.',sz=15)
block(656,'The directing decision','Let viewers feel the weight before reading the sum. The lever for the story is the movement of the whole ferry. The amounts are a simulated spending decision. No money changes hands.')
page(2,'Selection','Three ways to feel the cost')
for j,(n,title,score,i,copy) in enumerate([
('Rain','A   The Rainy Night Express',85,17,'The strongest surfaces. The lamps travel across wet paving and the train gives Pip a deadline. The missed departure is familiar from V17.'),
('Watch','B   The Watchmaker’s Workshop',75,202,'The clearest mechanism. A dial turns the cost into an angle. The press and pendulum stop together, although the mechanism has little emotional range.'),
('Islands','C   The Floating Islands',92,20,'The most expressive reaction. The whole ferry feels the new load. The draft gives away the review cost early and makes the price insert too small.')]):
    y=150+180*j;still(shot(n,i),43,y,92);text(154,y+28,title,17,'G',gold)
    para(y+56,copy,388,13,154);text(154,y+138,str(score)+' / 100    EDITORIAL',11,'G',mint)
para(722,'One director evaluated each draft separately. Story carries 30%, silent clarity 25%, acting 20%, craft 15% and novelty 10%. No audience results are available.',sz=11)
page(3,'Preproduction','The three storyboards')
for j,n in enumerate(['Rain','Watch','Islands']):
    y=147+183*j;text(43,y,['RAIN     /     THE DEPARTURE','BRASS     /     A NEEDLE PASSES TEN','SKY     /     THE DECK DROPS'][j],11,'G',gold)
    still(n+'.jpg',43,y+12,514,1296/384)
para(716,'Six beats begin at 0, 2.25, 4.75, 7.50, 9.50 and 11.50 seconds. The early previews exposed an obstructed dial and a parcel falling through the balloon. Both were corrected.',sz=12)
page(4,'Character','A blink before the drop')
strip([plate('IslandsPlus',i) for i in [57,85,207]])
block(485,'Read the expression','The pilot has 13 controls, including two domed eyelids. The pupils retreat as the lids descend. The scarf trails the turn. The bill moves separately. Two-link leg geometry follows the hip while the feet stay fixed to the moving floor.')
block(621,'Read the weight','The parcel falls 10.6 cm in a vertical guide. Friction, contact and restitution are evaluated 480 times a second. The ferry dips and rolls using a damped response. A pinned eight-section strip models the pennant. The miniature has no full flight or fabric simulation.')
page(5,'Repair','Make the cost legible')
for j,n in enumerate(['Islands','Final']):
    still(shot(n,157),43+261*j,145,249)
    text(43+261*j,615,['DRAFT    /    48.87%','REVISED    /    56.50%'][j],12,'G',gold)
para(650,'The smallest projected card width after the bounce drove a lens change from 77 mm to 89.02 mm. The settled price remains in frame. Measured support gaps and foot slip round to zero on the tested surfaces. These checks cannot rule out every mesh intersection.')
page(6,'Surfaces','Reflection and atmosphere')
strip([shot('Rain',30),shot('Watch',91),plate('IslandsPlus',336)])
block(487,'What the light reveals','A reflected camera supplies the wet platform. Ripples distort the moving reflection. Rain intensity varies near lamps. The watch uses wood grain and fine metallic marks. A low warm sun separates the pilot from distant islands.')
block(628,'What remains approximate','The motion shader uses distance haze, projected particles and environmental reflections. A low-resolution Cycles frame for each angle informs the color balance. It cannot transfer global illumination across the whole shot. The brake close-up uses path tracing throughout.')
page(7,'Render tests','The same frame, three paths')
strip(['work/probe/gl201.jpg','work/probe/BLENDER_EEVEE_NEXT201.png','work/probe/CYCLES201.png'])
for j,t in enumerate(['RASTER    /    0.69 s','EEVEE    /    50.93 s','CYCLES    /    5.78 s']):text(43+173*j,469,t,11,'G',mint)
block(513,'Initial native-size test on the V17 set','The raster and two-sample Cycles values are five-frame means. Eevee is a single cold frame at four samples. The 1080 × 1920 runs used a CPU and software graphics. No GPU was available. The timings are specific to the initial machine and workload.')
block(640,'Choose by shot','Keep the faster renderer for action. Spend the path-tracing budget where the camera is close to metal and lacquer. The final cut uses 336 rasterized frames plus 24 consecutive Cycles frames. Every shot moves.')
page(8,'A mechanical close-up','One second in Cycles')
strip([plate('IslandsPlus',i) for i in [230,237,249]])
block(488,'The swivel','A bevel catches light as the signal turns. The face settles with a small overshoot. The shutter spans 0.22 frame. A spatial filter softens noisy areas and a temporal pass rejects neighbors that disagree near the moving edge.')
a,b=read('temporal')['Signal']['adjacent_mae_raw_temporal']
block(618,'Noise and sound',f'Mean absolute frame change in one background patch falls from {a:.2f} to {b:.2f} on a 0–255 scale. Blur can reduce this number too. The click follows the closing movement. The music leaves room for it, then resolves as the camera widens. All audio was synthesized locally.')
page(9,'Evidence','Which cut should advance?')
r=read('gate')
for x,t in [(43,'FILM'),(237,'PRICE WIDTH'),(361,'LUFS'),(463,'dBTP')]:text(x,158,t,11,'G',gold)
for j,(k,n) in enumerate([('Watch','Workshop'),('Rain','Rainy Night'),('Islands','Islands draft'),('Final','Islands revised')]):
    a=r[k];y=192+32*j
    for x,t in [(43,n),(237,'%.2f%%'%(100*a['width'])),(361,a['lufs']),(463,a['peak'])]:text(x,y,t,14,'G')
block(345,'V17 versus V18','V17 had a stronger literal deadline. V18 makes the overrun tangible, adds moving eyelids and a wind response, and uses a full second of animated path tracing. The island draft scored 92 against the original V17 candidate’s 90. This difference is editorial judgment.')
block(484,'Test the audience separately','Randomly assign V17 or V18. Play the cut once muted. Ask which two costs matter, whether the work started and whether anyone paid. Record answers before revealing the solution. Check sound-on preference in a separate pass.')
block(619,'Carry forward','Keep the substep contact test, the price-width gate and the close-up budget. V19 should test whether viewers can follow two speakers through gaze and movement before adding dialogue. The research notebook links sources and describes limitations.')
c.save()
out=fitz.open('../Studio-V18.pdf');old=fitz.open('../Complete-V17.pdf');out.insert_pdf(old)
out.set_toc([[1,'V18   A cent too heavy',1],[1,'V17   The last train',10],[1,'V16 and earlier',18]])
out.save('../Complete-V18.pdf',garbage=3,deflate=True)
