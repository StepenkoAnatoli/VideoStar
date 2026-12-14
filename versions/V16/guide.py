"""Run from versions/ (the project root before the reorganisation) after sample.py writes frames to V16/frames/."""
import fitz,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
for f,n in [('B','700Bold'),('R','400Regular')]:fm.registerFont(TTFont(f,'V12/src/font/SpaceGrotesk_'+n+'.ttf'))
c=Canvas('V16/Studio-V16.pdf',pagesize=(600,820))
c.setTitle('VideoStar 16 • The post office')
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
 text(44,48,'VIDEOSTAR    /    16                                 '+k.upper(),11,ice,'B')
 text(44,108,title,34,white,'B')
 c.setStrokeColor(HexColor('#395462'));c.line(44,54,556,54)
 text(44,790,'HOLDSHORT     /     S08      +      SIMULATION',10,soft,'B')
 text(515,790,f'0{i} / 08',10,ice,'B')
def strip(files,labels):
 for j,(f,l) in enumerate(zip(files,labels)):
  x=44+j*174
  c.drawImage(jpg(f),x,310,164,292)
  text(x,535,l,12,gold,'B')
def shots(ids,labels):strip(['V16/frames/'+str(i)+'.png' for i in ids],labels)
def sub(y,t):text(44,y,t,19,ice,'B')
from PIL import Image
from io import BytesIO
from reportlab.lib.utils import ImageReader
def jpg(f):
 buf=BytesIO()
 Image.open(f).convert('RGB').save(buf,'JPEG',quality=84)
 buf.seek(0)
 return ImageReader(buf)
def spread(i,k,title,lead,ids,labels,h,body,foot):
 page(i,k,title)
 para(149,lead)
 shots(ids.split(),labels.split('|'))
 sub(586,h)
 para(620,body)
 para(720,foot,12)
spread(1,'Direction','The post office',
 'How can a six-cent job exceed a ten-cent limit? Three miniature sets tell the same story. A required review adds up to five cents before anything starts.',
 'Gauge355 Measure355 Pip430','01   /   Gauge|02   /   Measure|03   /   Pip',
 'One question, three ways to see it',
 'Read a dial, count the keys or follow a postmaster. The 24-second cuts share the same voice, argument and credit. The scenes vary the visual explanation and the physical response to a stop.',
 'The amounts are simulated. The closing test count belongs to Holdshort at b094c7a.')
spread(2,'Cinematography','A small room with depth',
 'The lamps and cubbies sit behind the action. A moving camera shifts them against the foreground while highlights travel along the beveled edges.',
 'Gauge79 Measure79 Pip79','Brass and enamel|Repeated edges|Layered cubbies',
 'Keep the evidence in focus',
 'Each modeling unit represents five centimeters. The Blender cameras use a 24 mm sensor width and f/7.1. Soft light separates metal, paper and lacquer. The motion pass approximates lens blur from camera distance.',
 'Reading  /  American Cinematographer on miniatures, ARRI Lighting Handbook and Blender Cameras. See research.md for links and implementation notes.')
spread(3,'Mechanism 01','Gauge   /   72 points',
 'A brass dial points at six. The demonstration resets and replays both amounts. A brake closes once the needle crosses the limit.',
 'Gauge16 Gauge119 Gauge430','Opening bid|Reset|Brake engaged',
 'Precision has a reading cost',
 'Moving the six clear of the needle protects the numeral. The small angle between ten and eleven still requires a careful look. The reset briefly leaves the viewer to work out which quantity the dial represents.',
 'Story 4   /   Silent clarity 3   /   Acting 3   /   Craft 5   /   Novelty 3')
spread(4,'Mechanism 02','Measure   /   83 points',
 'The first six keys slide forward in teal. Four gold keys reach the rail. The last key breaks the boundary, with an X to reinforce the color change.',
 'Measure206 Measure268 Measure355','Loading|Review begins|Above the limit',
 'Best silent explanation',
 'An early render left numbers visible on retracted keys. The corrected mechanism hides those faces. The extra unit reads immediately, though the machine has little to do after the crossing.',
 'Story 5   /   Silent clarity 5   /   Acting 2   /   Craft 4   /   Novelty 4')
spread(5,'Performance 03','Pip   /   92 points',
 'A postmaster has to decide whether to release a parcel. A second parcel makes the required review tangible. Both estimates stay in the room.',
 'Pip16 Pip268 Pip430','The job|Second parcel|Stop',
 'An actor gives the decision a motive',
 'Eight bones control the body, head, bill, eyes, wings and signal. The face makes the pause expressive. The wide middle shot leaves the amounts small and the signal needs a stronger connection to the gesture.',
 'Story 5   /   Silent clarity 4   /   Acting 5   /   Craft 4   /   Novelty 5')
spread(6,'Revision','Make the prices larger',
 'A 68 mm insert puts the review directly above the job. The glance anticipates the landing. Pip nods on impact and starts lifting a wing before the signal rises.',
 'Pip322 Final322 Final430','Before|Revised insert|Revised response',
 'The price cards gained 76% in width',
 'Across frames 265–323 their mean projected width grows from 295 to 521 pixels. Both faces fit inside the test area. The ribbon gap settles at 0.05 mm. A low impact cue marks the landing at 10.46 seconds.',
 'Measurements use projected mesh vertices. They describe framing and clearance. Comprehension still needs a viewer test.')
spread(7,'Rendering','Two passes, one set',
 'Blender supplies the geometry, material values, rig and camera animation. Each moving frame uses a depth buffer, shadow map and glossy studio reflections.',
 'Final16 Final355 Final541','Opening orbit|Reaction|Cycles credit',
 'The credit holds for 3.5 seconds',
 'The moving sequence uses 492 rasterized 3D frames. A CPU Cycles render supplies the closing portrait under the credit. The portrait has different contrast and indirect lighting. Titles and captions are composited last.',
 'Reading  /  Burley on physically based shading, Blender Cycles and Pixar on contact. The full animated scenes remain editable for path tracing.')
spread(8,'Evaluation','What the tests establish',
 'Story carries 30%, silent clarity 25%, acting 20%, craft 15% and novelty 10%. The scores reflect editorial judgment. No viewers were surveyed.',
 'Final79 Final268 Final481','Premise|Cost|Decision',
 'Check geometry first, then the audience',
 'The saved scenes reopen at 16 sampled times. Six decoded crops per cut are checked against fresh renders. All three V15 substitutions fail. A geometry check cannot tell whether viewers understand the stop.',
 'Next test  /  Randomize the first cut, mute it and ask what triggered the block. Track correct explanations and recall of both prices separately.')
c.save()
doc=fitz.open('V16/Studio-V16.pdf')
doc.insert_pdf(fitz.open('V15/Complete-V15.pdf'))
doc.rewrite_images(quality=85,dpi_threshold=190,dpi_target=160)
doc.save('V16/Complete-V16.pdf',garbage=4,deflate=True)
