from machine import *
import machine as m
def seat(x,y,z,w,h,kind,on,a=0,loose=False):
 def part(k,d,X,Y,Z,L=0,angle=0):item(0,k,x,y,z+d,X,Y,Z,a+angle,l=L)
 if not loose:
  part(1,-.16,w+.068,h+.067,.104);part(0,-.046,w+.017,h+.02,.027)
 if on<=0:return
 z+=.77*(1-on)
 part(2 if kind==5 else 1,.086,w,h,.105)
 part(0,.20,w-.048,h-.046,.032)
 part(kind,.244,w-.108,h-.119,.028,on)
 if loose and m.cross:
  for b in [-1,1]:part(0,.288,.27,.043,.02,angle=b*pi/4)
def stage(t):
 style=m.style
 impact=smooth((t-12.58)/.055)
 dt=max(0,t-12.63)
 drift=smooth((t-7.25)/5)
 push=smooth((t-13.56)/1.46)
 # Contact occurs at the front face. Damped rebound returns to a clear gap.
 gap=3.8*(1-smooth((t-12.14)/.49))+.52*(1-exp(-8*dt)*cos(14*dt))
 if style=='Dial':
  eye((0,-.7-.94*push,.2),.23-.23*drift,1.19+.26*drift,16,8.5-2*push)
  item(2,0,0,0,-.4,3.29,3.29,.21);ring(2,3.24,-.18,.042);chip(.04,0)
  for j in range(10):
   a=-pi/2+j*pi/5
   seat(2.34*cos(a),2.34*sin(a),.01,.52,.56,4 if j<6 else 5,smooth((t-(7.3+j*.4 if j<6 else 10.55+(j-6)*.52)+.23)/.23),a)
  wall=-3.35
 elif style=='Rail':
  eye((0,-.64-1.55*push,.2),-.17+.17*drift,1.19+.28*drift,18,9.2-2.22*push)
  item(0,1,0,.78,-.51,1.96,4.55,.20)
  for j in range(10):
   seat(0,4.5-j*.82,0,1.64,.32,4 if j<6 else 5,smooth((t-(7.3+j*.4 if j<6 else 10.55+(j-6)*.52)+.23)/.23))
  wall=-3.59
 else:

  eye((0,-.23-.12*push,.21),-.14+.14*drift,1.18+.27*drift,16,8.38-.36*drift-.13*push)
  for k,w,h,z in [(1,2.94,2.8,-.69),(2,2.87,2.73,-.52),(0,2.81,2.67,-.36)]:
   item(0,k,0,1.04,z,w,h,.117)
  for j in range(10):
   if style=='Pairs':
    x,y=(j%2-.5)*1.16,3.08-(j//2)*1.02
   elif style=='Rows':
    x,y=(j%5-2)*1.04,1.85-j//5*1.68
   else:
    x,y=((j%3-1)*1.14,2.84-(j//3)*1.13) if j<6 else (((j-6)%2-.5)*1.14,.26-((j-6)//2)*1.13)
   hit=7.3+j*.4 if j<6 else 10.55+(j-6)*.52
   seat(x,y,0,.44,.44,4 if j<6 else 5,smooth((t-hit+.25)/.25))
  wall=-1.82
 width=1.66 if style=='Rail' else 2.78
 for s in [-1,1]:
  item(0,1,s*3.24,0,-.36,.14,12,.16)
  item(4,3,s*3.24,0,-.18,.027,12,.02)
  for j in range(-12,13):
   item(0,1,s*4.04,j*.71,-.52,.57,.29,.19)
   item(2,2,s*3.69,j*.71,-.29,.084,.084,.033)
  for j in range(-10,11):
   item(0,0,s*5.3,j*1.3,-1.43,.64,.57,.3)
   item(4,4,s*5.45,j*1.3,-1.04,.032,.35,.02,l=.39)
  item(0,1,s*.82,wall-3,-.55,.096,3,.17)
  item(0,2,s*.82,wall-3,-.36,.045,3,.02)
  item(0,1,s*width*.92,wall,.07,.16,.26,.22)
 item(0,1,0,wall,.02,width,.17,.14)
 item(0,6,0,wall,.181,width*.83,.074,.031,l=impact)
 if t>12.13:
  seat(0,wall-.17-(.32 if style=="Rail" else .44)-gap,0,1.64 if style=="Rail" else .44,.32 if style=="Rail" else .44,5,1,loose=True)
 item(4,0,0,0,-1.84,25,30,.2)
 for i in range(40):
  item(0,1,0,i*.68-13,-1.6,3,.029,.037)
m.stage=stage
def draw(t,style):
 m.style=style;m.cross=t>=12.63
 return m.render(t)
