"""Run from versions/ (the project root before the reorganisation) after sample.py writes frames to V15/frames/."""
import fitz,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
for f,n in [('B','700Bold'),('R','400Regular')]:fm.registerFont(TTFont(f,'V12/src/font/SpaceGrotesk_'+n+'.ttf'))
c=Canvas('V15/Studio-V15.pdf',pagesize=(600,820))
c.setTitle('VideoStar 15 • The postmaster’s decision')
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
 text(44,48,'VIDEOSTAR    /    15                                 '+k.upper(),11,ice,'B')
 text(44,108,title,34,white,'B')
 c.setStrokeColor(HexColor('#395462'));c.line(44,54,556,54)
 text(44,790,'HOLDSHORT     /     S08      +      SIMULATION',10,soft,'B')
 text(515,790,f'0{i} / 08',10,ice,'B')
def strip(files,labels):
 for j,(f,l) in enumerate(zip(files,labels)):
  x=44+j*174
  c.drawImage(f,x,310,164,292)
  text(x,535,l,12,gold,'B')
def shots(ids,labels):strip(['V15/frames/'+str(i)+'.png' for i in ids],labels)
def sub(y,t):text(44,y,t,19,ice,'B')
page(1,'Creative direction','The postmaster’s decision')
para(147,'Why stop a 6¢ job with 10¢ available? Three 24-second cuts use the same words and three different ways to reveal the cost of review.')
shots(['Gauge226','Measure347','Pip399'],['01   Gauge   /   72','02   Measure   /   81','03   Pip   /   86'])
sub(580,'Pip carries the story. Measure carries the math.')
para(614,'A little bird has a parcel to send. Another packet lands on it. When the two estimates exceed the limit, the bird must decide what to do. We kept this story and borrowed the clear alignment of the second design.')
para(722,'Scores reflect editorial judgment on the first three cuts. No audience response or retention data has been collected.',12)
page(2,'Studio method','Change the central action')
para(147,'V12 through V14 explored a tray of tiles. Reusing the tray would have made the next question about layout. We changed the action before choosing a look.')
for y,h,s in [(244,'01    Lock the facts','The job can cost up to 6¢. Required review adds up to 5¢. The combined maximum of 11¢ exceeds the 10¢ limit. The job never starts. Keep the simulation label and the same voice throughout.'),(386,'02    Change the mechanism','Gauge measures an angle. Measure compares lengths. Pip must make a decision. The studio checks that each pair changes at least three of four supplied descriptors, covering subject, action, framing and sound.'),(532,'03    Rank only after rendering','Keep the weights fixed. Compare complete cuts, including their weakest frames. Check file hashes, reject blocked outputs and record the losing options. An editor supplies scores and evidence.'),(668,'04    Revisit a losing idea','The cleanest arithmetic came from Measure. Bring it into Pip as a single readable insert. Keep the rest of the frame quiet while it is on screen.')]:
 sub(y,h);para(y+29,s,13)
page(3,'Cinematic miniature','Gauge   /   A mechanical limit')
para(144,'A red mark sets the limit. A brass pointer climbs through the scale. Two clamps hit the bezel when the route closes.')
shots(['Gauge26','Gauge119','Gauge347'],['Raking view','Gear insert','Over the mark'])
sub(582,'Let the camera settle for the decision')
para(615,'A low opening pass catches the edge of the glassy metal. The next shot follows the gears. A near-overhead view reduces perspective distortion during the sweep. The sound of the escapement cuts out at the stop.')
para(715,'The dial has no numerals. Reflections at frame 226 make fine divisions harder to read. For an instrument-led film, engrave the limit before adding another light.',12)
page(4,'Kinetic typography','Measure   /   One unit too far')
para(144,'A single vertical rule marks 10¢. Work fills six units. Review adds five more. The extra unit crosses the rule and receives an X.')
shots(['Measure226','Measure322','Measure347'],['Six units','The crossing','The extra unit'])
sub(582,'The length is the explanation')
para(615,'At delivery size each cent occupies 76 pixels. The printed rule is at x = 861. The projected bar ends at x = 937. Large numerals settle quickly while the background rings keep moving.')
para(717,'This is the strongest quantitative treatment. It gives the viewer less reason to care about the stop. Use it when accurate comparison is the primary goal.',12)
page(5,'Character animation','Pip   /   A job on hold')
para(145,'The postmaster looks up. The review lands on the first parcel. Pip crouches, raises the signal and leaves the package on the counter.')
shots(['Pip26','Pip274','Pip392'],['The invitation','Two estimates','A costly overlap'])
sub(583,'The gesture hides its own cause')
para(616,'The first paddle swings across the parcels. At frame 392 it obscures the review label. The performance reads as a refusal, but a viewer looking back at the price has lost a key piece of information.')
para(714,'Keep the anticipation and the sound of contact. Put the paddle behind both labels and place the estimates together before the decision.',12)
page(6,'Revision','The repair in three frames')
para(146,'The insert holds still while the background slides by. The equation returns to the town. The raised sign clears both labels.')
shots(['Final290','Final392','Final410'],['Compare','Lift','Hold'])
sub(582,'Check all 116 frames of the gesture')
para(616,'Against the same unobstructed reference, the review region triggered 59 change flags in Pip and zero in the revision. The job region went from 10 to zero. A flag measures pixel change. It cannot establish comprehension.')
para(717,'The first revision produced five cadence warnings. A fixed receipt and steady background travel removed all five. Quiet holds remain intentional.',12)
page(7,'Evaluation','What the scores mean')
para(146,'Each column uses a five-point editorial scale. The last column weights the five ratings and converts the sum to a score out of 100.')
for i,row in enumerate([['Cut','Cause','Silent','Feeling','Craft','New','Total'],['Weight','30%','25%','20%','15%','10%',''],['Gauge','4','3','3','5','3','72'],['Measure','5','5','2','4','3','81'],['Pip','4','4','5','4','5','86']]):
 for x,s in zip([44,145,220,291,378,449,512],row):text(x,229+i*40,s,13,ice if i==4 else gold if i==0 else white,'B')
sub(458,'How much did the brief matter?')
para(490,'Shift ten percentage points from emotion to silent readability and Measure leads 87 to 84. For a tutorial, choose that cut. For this story, Pip’s hesitation and decision carry more weight.',13)
sub(598,'Checks and open questions')
para(631,'All five exports decoded to 576 frames at 1080 × 1920 and 24 fps. The two revised masters reproduced byte for byte. Gauge holds at the end. The historical 94/94 result belongs to b094c7a. No fresh Holdshort run occurred.',13)
para(736,'Human listening, rights review and first-view testing remain open.',12)
page(8,'Reading and fieldwork','Research behind the cuts')
para(143,'Select a title to open the source. The production choices belong to this study. The cited research does not validate the finished film.')
links=[
('Jansson and Smith   /   Design fixation','https://www.sciencedirect.com/science/article/pii/0142694X9190003F'),
('Dow et al.   /   Parallel prototyping','https://hci.stanford.edu/publications/2010/parallel-prototyping/ParallelPrototyping2010-final.pdf'),
('ARRI   /   Lighting Handbook','https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf'),
('Cleveland and McGill   /   Graphical perception','https://doi.org/10.2307/2981473'),
('Kuraitytė et al.   /   Kinetic typography','https://journals.uc.edu/index.php/vl/article/view/4632'),
('Cameron, Russ and Woodbury   /   Acting with contact','https://graphics.pixar.com/library/CartoonCollision/paper.pdf'),
('Perception   /   Audiovisual synchrony and attention','https://pmc.ncbi.nlm.nih.gov/articles/PMC10798022/'),
('W3C   /   Minimum contrast','https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html'),
('OpenAI   /   Evaluation best practices','https://developers.openai.com/api/docs/guides/evaluation-best-practices/')]
for j,(title,url) in enumerate(links):
 y=224+j*38;text(45,y,title,14,gold,'B');c.linkURL(url,(45,816-y,545,836-y))
sub(597,'What did Pip decide, and why?')
para(634,'Randomize fresh viewers to the original or revised Pip, with sound on or muted. After one viewing, ask what happened, which numbers mattered and whether anything ran or was charged. Start with five per group. Treat repeated mistakes as a reason to investigate.',13)
c.save()
doc=fitz.open('V15/Studio-V15.pdf')
doc.insert_pdf(fitz.open('V14/Complete-V14.pdf'))
doc.save('V15/Complete-V15.pdf',garbage=3,deflate=True)
