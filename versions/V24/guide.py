from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit,ImageReader
import subprocess as sp,fitz
from PIL import Image
from pathlib import Path
from io import BytesIO
for n,f in [('F','Fraunces'),('G','SpaceGrotesk')]:pdfmetrics.registerFont(TTFont(n,'../V18/fonts/'+f+'_700Bold.ttf'))
c=Canvas('../Studio-V24.pdf',pagesize=(600,800));c.setTitle('VideoStar 24 | A change of medium')
ink='#17182a';red='#b53824';paper='#fff6e7'
def text(x,y,t,sz=13,font='Helvetica',color=ink):
 c.setFillColor(HexColor(color));c.setFont(font,sz);c.drawString(x,800-y,t)
def page(n,slug,title):
 if n>1:c.showPage()
 c.setFillColor(HexColor(paper));c.rect(0,0,600,800,fill=1,stroke=0)
 text(38,46,'VIDEOStar    /    STUDIO  24     +     '+slug.upper(),11,'G',red);text(510,46,'0%d / 06'%n,11,'G')
 text(37,103,title,33,'F')
 c.setStrokeColor(HexColor(ink));c.line(38,61,562,61)
def frame(k,t,x,y,w):
 data=sp.check_output(['ffmpeg','-loglevel','error','-ss',str(t),'-i',k+'-V24.mp4','-frames:v','1','-vf',f'scale={w*2}:-2','-c:v','mjpeg','-q:v','2','-threads','1','-f','image2pipe','-'])
 img=Image.open(BytesIO(data));h=w*img.height/img.width
 c.drawImage(ImageReader(img),x,800-y-h,w,h)
def para(y,title,msg):
 text(38,y,title,16,'G',red)
 for line in simpleSplit(msg,'Helvetica',13,515):
    y+=19;text(38,y,line)
 assert y<780,(title,y)
page(1,'direction','A change of medium')
frame('Clean',13.4,38,134,524)
para(472,'What if the customer wants a different studio?','Three separate productions test the same question. Could we recognize each film from its motion, marks and silhouettes if we removed the color? The camera, materials, timing and sound all change with the medium.')
para(608,'The editorial pick   /   The Last Train','Mio remembers her mother through a folded paper bird. The revised 30-second film brings a second bird back into her hand. A drawing made for the opening becomes the last shot, with one small change that carries the story.')
text(38,760,'ANIME     /     OPTICAL CGI     /     CLAY COMEDY     /     HEBREW TYPE',10,'G')
page(2,'anime     +     30 seconds','The Last Train')
for i,t in enumerate([1,5.5,13.6,17.33,25.8,29.8]):frame('Clean',t,38+266*(i%2),128+150*(i//2),258)
para(612,'The returned bird','First, catch the shape in silhouette. Then repeat it in the train window, with a red wing. Reverse the mother’s gaze toward Mio. Clear the music for the daughter’s question. Bring the red bird home. The last pose gives the audience time to connect the two hands.')
text(38,751,'1920 × 1080   /   24 FPS   /   NINE SHOTS   /   SYNTHETIC ENGLISH DIALOGUE',10,'G',red)
page(3,'optics     +     20 seconds','A Second in Eternity')
for i,t in enumerate([0,4,18.7]):frame('Watch',t,38+177*i,132,170)
para(480,'A reveal built from reflections','Pass a virtual ray through the drop. Intersect the gear planes and machined edges in depth. Let long reflected strips move across the grooves. Hold back the bracelet and crown until the final reveal so the loose discs resolve into a watch.')
para(626,'Where the illusion ends','The drop is a refracting sphere, with no fluid simulation. Gears follow timed curves and do not transfer torque. Bright highlights occasionally obscure the interior. A separate mechanical and materials study is needed for a faithful product replica.')
page(4,'miniature     +     30 seconds','The Uncooperative Moon')
for i,t in enumerate([.68,4,7.4,13.33,21.5,29.3]):frame('Clay',t,38+266*(i%2),128+150*(i//2),258)
para(610,'The moon solves the problem without getting up','A keeper asks for help. The moon says to use the lighthouse. Two failed flashes explain why he cannot. One small spark fixes the lamp. The final wide shot lets the moon fall asleep again as the boat passes. Each of the 360 Blender poses lasts two frames.')
text(38,758,'640 × 360   /   CYCLES   /   THREE SAMPLES PER EXPOSURE   /   DIGITAL MINIATURE',10,'G')
page(5,'evidence','Remove the color')
c.drawImage('work/mono.png',38,325,480,360)
text(38,498,'FROM TOP    /    V23     +     TRAIN     +     WATCH     +     MOON',10,'G',red)
para(537,'37 of 47 held-out samples','A brightness and edge classifier assigned second-by-second square crops to four films. Six moon samples landed in the watch group. Neighboring seconds share subjects, so this small test cannot establish audience recognition or generalization.')
para(667,'One editorial rubric','Anime 91, V23 draft 89, clay 86, watch 79. Acting accounts for 20 points and disadvantages the object study. These are draft judgments. The final revisions are unscored. No audience results were collected.')
page(6,'handoff','Start with a new brief')
frame('Hebrew',1,38,134,165);frame('Hebrew',3,216,134,165);frame('Hebrew',5,394,134,165)
para(339,'01   Choose what the viewer should take away','The Hebrew example asks about paying the same invoice twice. Three short cards make the point without a character or narration. Supply different copy, colors, duration, format and optional audio in a JSON brief.')
para(473,'02   Use a production method the brief can support','The planner has ten direction profiles. It compares nine fields against previous choices. Motion graphics can render new copy directly. The three narrative and product programs use authored artwork and motion. New scenes still require assets and direction.')
para(617,'03   Verify the result','Use the editor to combine supplied clips. Check their frame counts, framing, dialogue, ambient sound and ending. Read research.md for sources and qa.md for limitations, including one ambiguous automated transcription. The film files remain outside the repository.')
text(38,763,'VIDEOSTAR   /   PRODUCTION NOTES     +     VERSION 24',10,'G',red)
c.save()
doc=fitz.open('../Studio-V24.pdf');sheet=Image.new('RGB',(900,800))
for j,p in enumerate(doc):
 pix=p.get_pixmap(matrix=fitz.Matrix(.5,.5));sheet.paste(Image.frombytes('RGB',(300,400),pix.samples),(300*(j%3),400*(j//3)))
sheet.save('work/pages.png')
if Path('../Complete-V23.pdf').exists():
 old=fitz.open('../Complete-V23.pdf');old.insert_pdf(doc);old.set_toc(old.get_toc()+[[1,'V24 | A change of medium',len(old)-5]])
 old.save('../Complete-V24.pdf',garbage=3,deflate=True);print(len(old))
