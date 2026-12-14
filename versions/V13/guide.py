"""Run from versions/ (the project root before the reorganisation) after check.py writes frames to frames/."""
import fitz,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
for f,n in [('B','700Bold'),('R','400Regular')]:fm.registerFont(TTFont(f,'V12/src/font/SpaceGrotesk_'+n+'.ttf'))
c=Canvas('V13/Studio-V13.pdf',pagesize=(600,820))
c.setTitle('VideoStar 13 • One tile outside')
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
 text(44,48,'VIDEOSTAR    /    13                                 '+k.upper(),11,ice,'B')
 text(44,108,title,34,white,'B')
 c.setStrokeColor(HexColor('#395462'));c.line(44,54,556,54)
 text(44,790,'HOLDSHORT     /     S08      +      SIMULATION',10,soft,'B')
 text(515,790,f'0{i} / 05',10,ice,'B')
def strip(files,labels):
 for j,(f,l) in enumerate(zip(files,labels)):
  x=44+j*174
  c.drawImage(f,x,310,164,292)
  text(x,535,l,12,gold,'B')
def shots(ids,labels):strip(['frames/'+str(i)+'.png' for i in ids],labels)
def sub(y,t):text(44,y,t,19,ice,'B')
page(1,'Direction','One tile outside')
para(145,'A six-cent job looks affordable. The required review changes the decision. What should someone understand after seeing the film once, muted?')
shots([0,320,455],['01   The question','02   The maximum','03   The stop'])
sub(590,'Make the extra cent the event')
para(625,'Ten tiles fit inside the machine. The last one hits the stop and bounces back. It carries an X so its meaning survives without color. The equation labels 11¢ as the maximum. No work began.')
para(722,'24 seconds   /   1080 × 1920   /   24 fps   /   English synthetic narration',12)
page(2,'Motion studies','Where does six end?')
para(145,'Three versions use the same stop, impact and camera move. Follow the sixth cyan tile, then find the first amber tile.')
strip(['V13/'+s+'.jpg' for s in ('Pairs','Rows','Blocks')],['A   Five pairs','B   Two rows','C   Two blocks'])
sub(583,'Choose C for the gap')
para(616,'A keeps a clean vertical path, but the category change depends on color. B fills the width, but the sixth work tile sits among review tiles. C gives six and four their own shapes, separated by a wider gap.')
para(713,'The initial study left little room below the rebound. The final camera position raises the tray and clears space for the equation.',13)
page(3,'Research','What the studies suggest')
for y,title,body,doi in [
(165,'Group by meaning','Anobile and colleagues found that grouping can improve estimates of quantity. Here the groups represent work and review. A viewer can see where each cost comes from even before adding the amounts.','10.1038/s41598-020-68111-1'),
(350,'Offer a counting shortcut','Ciccione and Dehaene studied how people use arithmetic to enumerate groups. Two rows of three and two rows of two invite that shortcut. The equation also gives the answer to viewers who skip counting.','10.1162/opmi_a_00037'),
(535,'Time the cue to the action','Schneider and colleagues found benefits of cues in learning media. The X appears at contact, followed by the equation at frame 306. During the hold, the limit stays in view for comparison.','10.1016/j.edurev.2017.11.001')]:
 sub(y,title);para(y+30,body)
 text(44,y+123,doi,12,gold,'B');c.linkURL('https://doi.org/'+doi,(44,691-y,325,713-y))
para(723,'These studies motivate the edit. They cannot establish retention or comprehension for this film.',13)
page(4,'Encoded frames','Check the rebound')
shots([303,306,386],['12.63 s   Approach','12.75 s   Equation','16.08 s   Last hold'])
para(147,'The equation starts 20 frames earlier than in V12. Its center moves up 140 pixels, leaving more room for player controls.')
v=json.load(open('V13/visibility.json'))
sub(583,f"{81-len(v['failures'])} / 81 frames preserve the groups")
para(616,f"At 270 × 480, the scan checked rows of 3, 3, 2, 2 and 1 in grayscale and verified six cyan and five amber regions in color. The minimum gap from the detected amber face to the footer was {v['footer_clearance']} pixels.")
para(714,'This measures separation in the encoded image. The scan cannot tell whether a viewer read the numbers or understood the stop.',13)
page(5,'First viewing','Can viewers explain it?')
for y,t,b in [(165,'01    Show one cut once','Use fresh, consenting viewers. Randomize V12 or V13 within sound-on and muted groups. Start with five people per group for 20 first views. Record any obstruction from player controls.'),(315,'02    Ask before giving hints','Ask “What happened?” Then ask which numbers mattered and whether any work ran or money changed hands. Record the required review, 10¢ limit, 11¢ maximum, pre-launch stop and any mistaken charge inference.'),(480,'03    Decide what to change','Two matching errors in one group trigger a review of that explanation. Inspect any obstruction separately. Use the raw counts as a diagnostic. A later test can isolate geometry by holding copy and timing fixed.'),(635,'04    Keep the evidence straight','No viewer responses yet. The closing 94/94 result covers 57 historical fixture IDs at b094c7a. No fresh Holdshort run was made. Listening, real-device review, independent review and rights checks remain open.')]:
 sub(y,t);para(y+32,b)
c.save()
doc=fitz.open('V13/Studio-V13.pdf');doc.insert_pdf(fitz.open('V12/Complete-V12.pdf'));doc.save('V13/Complete-V13.pdf',garbage=3,deflate=True)
