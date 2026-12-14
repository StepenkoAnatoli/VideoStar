"""Run from V19 with the previous Complete-V18.pdf in the parent folder."""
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
c=Canvas('../Studio-V19.pdf',pagesize=(600,820));c.setTitle('VideoStar 19 | Half each')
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
    text(43,51,'V I D E O S T A R     /     1 9      +      '+tag.upper(),10,'G',mint)
    text(519,51,'%02d / 08'%i,10,'G',gold)
    text(41,113,title,36,'F')
    c.setStrokeColor(HexColor('#385060'));c.line(43,58,557,58)
    text(43,787,'HOLDSHORT     /     MINIATURES                                        PRODUCTION STUDY     +     V19',10,'G',mint)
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
    for j,i in enumerate(frames):still(plate('WishPlus',i),43+173*j,145,167)
r=read('WishPlus-performance')
page(1,'Direction','Half each')
strip(9,196,350)
text(43,489,'Who gets to save the birthday?',23,'F')
para(526,'Pip has ten cents. A cake order can cost six. A required check adds up to five. The order stops. For a moment Pip has no cake. Moss has an idea.',sz=15)
block(641,'The question for V19','Can the listener change the story? Moss notices the problem, hears the disappointment and sends a cake across the counter to share. The situation illustrates a hypothetical Holdshort budget decision. No order was placed.')
page(2,'The shortlist','Three tests of the same pair')
for j,(n,title,i,copy) in enumerate([
 ('Reef','The lost signal',347,'A little fish finds the pair even though their ping never went out. The reunion is warm, but the timing could suggest that the signal succeeded.'),
 ('Comet','One shot',8,'The moving light gives the pair a deadline. The comet moves outside the vertical crop. A viewer has to read the last line to understand the wish.'),
 ('Wish','A birthday wish',346,'Moss can offer a piece of cake without a new order. The physical answer makes sense in silence. The draft leaves the birthday person unclear.')]):
    y=146+181*j;still(plate(n,i),43,y,92)
    text(155,y+25,title,19,'G',gold);para(y+51,copy,392,13,155)
    text(155,y+145,str(read('selection')[n]['total'])+' / 100   EDITORIAL',11,'G',mint)
para(723,'V18 scored 92. The strongest V19 draft scored 90. One director used the same weights for story, silent clarity, acting, craft and originality. There were no viewer tests.',sz=11)
page(3,'The script','Eight turns in fifteen seconds')
for j,row in enumerate(read('work/WishPlus/takes')):
    y=171+j*48
    text(43,y,'%05.2f'%row['start']+' s',12,'G',soft)
    text(121,y,row['who'].upper(),12,'G',mint if j%2 else gold)
    text(203,y,row['line'],19,'F')
    c.setStrokeColor(HexColor('#263948'));c.line(43,820-y-14,557,820-y-14)
block(577,'Give the refusal time','The score falls away. Moss names the block. Pip looks down before asking the question. The listener turns to the side, giving the cake a place to come from.')
block(691,'Make the ending concrete','The final line gives the characters a choice. The last shot lets the audience see what they will share.')
page(4,'Performance','The listener has a job')
strip(57,98,277)
block(484,'Two rigs, one axis','Each actor has thirteen bones. The lids and gaze move separately from the head. Pip looks at the total first. Moss follows. The camera stays on one side of their shared axis. Light stereo placement follows the same left and right positions.')
block(628,'A glance before a gift','The bill stays quiet during the other character’s line. Moss breaks eye contact as Pip looks down. The outstretched wing and sliding plate are staged cues. There is no simulated grasp.')
page(5,'Synchronization','From speech to motion')
tracks=read('work/WishPlus/performance')
for j,k in enumerate(['Pip','Moss']):
    y=208+j*120
    color=gold if not j else mint
    text(43,y-43,k.upper()+'    /    BILL OPENING IN RADIANS',11,'G',color)
    c.setStrokeColor(HexColor('#334758'));c.line(43,820-y-23,557,820-y-23)
    c.setStrokeColor(HexColor(color));c.setLineWidth(1.35)
    for i in range(359):
        c.line(43+514*i/359,820-y-23+tracks[k][i]['jaw']*92,43+514*(i+1)/359,820-y-23+tracks[k][i+1]['jaw']*92)
for i in range(0,16,3):text(43+i*33.55,375,str(i)+'s',10,'G',soft)
block(426,'Match the motion to each take','Flite synthesized the voices locally. Each take supplies its own phone durations. The lower bill opens on vowels, narrows for rounding and closes for m, b and p. A 31 ms visual lead is a production choice.')
block(568,'Check the export',f"The saved animation contains {sum(t['closures'] for t in r['turns'])} sampled closure frames. Across eight turns, the lowest correlation between the speech stem and final mono mix is {min(x[0] for x in r['Final']['similarity_and_lag_ms']):.3f}. This measures audio alignment. A human listener still needs to judge delivery and articulation.")
para(722,'The traces above are sampled from the reopened Blender file at 24 frames per second.',sz=11)
page(6,'Revision','Show the arithmetic')
for j,(n,t) in enumerate([('Wish','DRAFT'),('WishPlus','REVISED')]):
    still(plate(n,193),43+261*j,144,249)
    text(43+261*j,614,t,12,'G',gold)
para(649,'The draft cuts across the eleven-cent figure. The revised shot holds both faces and the whole amount. The close-ups can crop the register when attention belongs on the speaker. The caption repeats the maximum for viewers watching without sound.')
page(7,'Rendering','One last close-up')
strip(315,337,358)
block(486,'Three-dimensional staging','The two-shot keeps the cake moving from right to left. A brief overshoot settles the plate. The last second cuts closer with a 71 mm lens and a short shutter. The camera moves while the candle flickers.')
block(625,'What the machine rendered','The final uses 336 full-size OpenGL frames from animated Blender geometry and 24 full-size CPU Cycles frames. The close-up uses two samples and a spatial and temporal cleanup. Inspect the flame and glasses for residual noise. All three first cuts are half-size.')
page(8,'Evidence','What passed?')
for j,(name,k) in enumerate([('Reef','Reef'),('Comet','Comet'),('Wish','Wish'),('WishPlus','Final'),('WishPlus','Clean')]):
    v=read(name+'-performance')[k];y=185+39*j
    for x,t in [(43,k),(181,v['LUFS']+' LUFS'),(322,v['dBTP']+' dBTP'),(462,'8 turns')]:text(x,y,t,13,'G',mint if k=='Final' else iv)
block(410,'Keep the checks','Read back the animated joints. Test each speaker against the opposite jaw, frame bounds and expected closures. Check stereo direction and the encoded soundtrack. Watch the result for actual occlusion, expression and clarity.')
block(542,'Keep the tradeoffs visible','The V18 ferry explains cost through weight. V19 lets the listener resolve the conflict. Dialogue is synthesized, the action is scripted and the checks cover selected failure modes. The strongest draft remains below the V18 editorial benchmark.')
block(685,'Next experiment','Randomize the two cuts. Ask whether money was spent, why the order stopped and how Pip got cake. Keep the answers separate from editorial ratings.')
c.save()
oldpath=Path('../Complete-V18.pdf')
if oldpath.exists():
    out=fitz.open('../Studio-V19.pdf');old=fitz.open(oldpath);out.insert_pdf(old)
    out.set_toc([[1,'V19   Half each',1]]+[[level,title,num+8] for level,title,num in old.get_toc()])
    out.save('../Complete-V19.pdf',garbage=3,deflate=True)
