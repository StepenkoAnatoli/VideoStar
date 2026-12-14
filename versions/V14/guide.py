"""Run from versions/ (the project root before the reorganisation) after verify.py writes frames to V14/frames/."""
import fitz,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
for f,n in [('B','700Bold'),('R','400Regular')]:fm.registerFont(TTFont(f,'V12/src/font/SpaceGrotesk_'+n+'.ttf'))
c=Canvas('V14/Studio-V14.pdf',pagesize=(600,820))
c.setTitle('VideoStar 14 • Keep the track clear')
ice='#80ece6';gold='#ffbc78';white='#f5f3e9';soft='#bdd0d6'
def text(x,y,t,size=13,col=white,font='R'):
 c.setFont(font,size);c.setFillColor(HexColor(col));c.drawString(x,820-y,t)
def para(y,s,size=14):
 lines=simpleSplit(s,'R',size,510)
 for j,l in enumerate(lines):text(44,y+j*(size+6),l,size,soft)
 assert y+(len(lines)-1)*(size+6)<760
def page(i,k,title):
 if i>1:c.showPage()
 c.setFillColor(HexColor('#071621'));c.rect(0,0,600,820,fill=1,stroke=0)
 text(44,48,'VIDEOSTAR    /    14                                 '+k.upper(),11,ice,'B')
 text(44,108,title,34,white,'B')
 c.setStrokeColor(HexColor('#395462'));c.line(44,54,556,54)
 text(44,790,'HOLDSHORT     /     S08      +      SIMULATION',10,soft,'B')
 text(515,790,f'0{i} / 05',10,ice,'B')
def strip(files,labels):
 for j,(f,l) in enumerate(zip(files,labels)):
  x=44+j*174
  c.drawImage(f,x,310,164,292)
  text(x,535,l,12,gold,'B')
def shots(ids,labels):strip(['V14/frames/'+str(i)+'.png' for i in ids],labels)
def sub(y,t):text(44,y,t,19,ice,'B')
v=json.load(open('V14/visibility.json'))
page(1,'Direction','Keep the track clear')
para(145,'A job can cost up to 6¢. A required review adds up to 5¢. Can viewers follow the decision without losing sight of the tile that tips the total over 10¢?')
shots([12,266,401],['01   The question','02   Both estimates','03   The brake'])
sub(586,'Let the picture carry the arithmetic')
para(620,'The camera now leaves room on the left for two estimates. Each stays beside its own group. The last tile travels up the right side, hits the barrier and falls back. The comparison stays in place when the camera cuts away.')
para(737,'Holdshort   /   24 seconds   /   1080 × 1920   /   24 fps   /   Synthetic narration',12)
page(2,'Evidence','Three decisions to test')
for y,title,body,name,url in [
(165,'Place the label by its object','A meta-analysis of spatial contiguity in learning materials motivated a test of persistent labels. Compare the compact top strip with the two side labels. Can someone identify both costs after a single viewing?','Schroeder and Cenkci  /  2018  /  Educational Psychology Review','https://eric.ed.gov/?id=EJ1186641'),
(352,'Give the cut a fixed reference','Smith’s theory of cinematic continuity describes how expectations can carry across a cut. Leave the 11¢ maximum and 10¢ limit at the same coordinates while the tray gives way to the brake.','Tim Smith  /  2012  /  The Attentional Theory of Cinematic Continuity','https://ualresearchonline.arts.ac.uk/id/eprint/21187/'),
(539,'Reserve the moving path','W3C guidance calls for captions that leave relevant action visible. Check the full trajectory with subtitles turned on. Even when the impact frame is clear, the approach can be hidden.','W3C  /  WCAG 2.2  /  Captions','https://www.w3.org/TR/WCAG22/#dfn-captions')]:
 sub(y,title);para(y+30,body);text(44,y+124,name,12,gold,'B')
 c.linkURL(url,(44,690-y,550,710-y))
para(735,'Select the gold source titles to open the research. Viewer testing remains pending.',12)
page(3,'Motion studies','The hidden approach')
para(145,'Watch frame 296 at the same scale. The fifth review tile is still moving. The cue at the bottom can hide it before it reaches the stop.')
shots(['s1','s2','s3'],['Strip   /   small type','Draft   /   obstruction','Side   /   clear path'])
sub(585,'Move one cue, keep its timing')
para(619,'The first study, Swap, dropped the work estimate. Strip kept both in a narrow line. Draft placed both next to their groups, but the centered caption crossed the track. Side moves that caption to the left.')
para(716,'The draft lost over 10% of detected amber area on frames '+', '.join(map(str,v['draft_loss_frames']))+'. The final cue keeps the moving tile visible.',13)
page(4,'Encoded frames','Follow the last cent')
para(145,'The X marks the rejected tile. At the next cut the machine changes, but the viewer can still compare the same two numbers in the same place.')
shots([330,386,387],['The extra cent','Last tray frame','First brake frame'])
sub(583,'Check the movie after encoding')
para(614,f"The captioned cut retained at least {v['min_face_area_ratio']:.1%} of the clean cut’s detected amber face area across 13 approach frames. The bright text masks above the cut overlap by {v['header_mask_iou']:.1%} using intersection over union.")
para(710,'Both exports preserved all five rows in 81 of 81 hold frames at 270 × 480, including in grayscale. These tests measure pixels. They cannot tell where a viewer looked.',13)
page(5,'First viewing','What did the viewer see?')
for y,t,b in [(166,'01    Pick the right cut','Use the open-caption edition for controlled placement. The clean edition allows a separate subtitle track. A player may place that track over the tile, so check the real device before release.'),(318,'02    Compare like with like','Randomize clean V13 or clean V14 within sound-on and muted groups. Start with five fresh viewers per group. Ask what happened, what the amounts were and whether any work ran or anyone paid.'),(477,'03    Test captions separately','Show the captioned version once to fresh viewers on phones. Ask what happened to the final tile. Record crop or player interference. Two similar mistakes in a group warrant review. Keep responses private.'),(631,'04    Keep the claims bounded','No human results yet. The 94 passing checks refer to 57 historical cases at b094c7a. No new Holdshort run occurred. Independent playback, rights review and phone listening remain open.')]:
 sub(y,t);para(y+30,b)
c.save()
doc=fitz.open('V14/Studio-V14.pdf')
doc.insert_pdf(fitz.open('V13/Complete-V13.pdf'))
doc.save('V14/Complete-V14.pdf',garbage=3,deflate=True)
