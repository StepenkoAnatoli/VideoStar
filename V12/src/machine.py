"""S08 • one unit = one centimetre on Foundry. Procedural GL 3.3 miniatures."""
from pathlib import Path
import numpy as np, moderngl as gl,os,sys
from math import *
from PIL import Image,ImageFilter,ImageChops
base=Path(__file__).resolve().parent
out=base.parent/'case'
def unit(a):return a/np.linalg.norm(a)
def smooth(t):
 t=min(1,max(0,t));return t*t*(3-2*t)
def sphere(n=88):
 u,v=np.meshgrid(np.linspace(0,2*pi,n+1),np.linspace(0,pi,n//2+1))
 p=np.stack([np.sin(v)*np.cos(u),np.sin(v)*np.sin(u),np.cos(v)],-1)
 return grid(p,p)
def grid(p,n):
 x=np.concatenate((p,n),-1);a,b,c,d=x[:-1,:-1],x[:-1,1:],x[1:,:-1],x[1:,1:]
 return np.stack([a,b,c,b,c,d],2).reshape(-1,6)
def box():
 all=[]
 for axis in range(3):
  for s in (-1,1):
   u,v=np.meshgrid([-1,1],[-1,1]);n=np.zeros((2,2,3));n[:,:,axis]=s;p=n.copy()
   p[:,:,(axis+1)%3]=u;p[:,:,(axis+2)%3]=v;all.append(grid(p,n))
 return np.concatenate(all)
def torus():
 u,v=np.meshgrid(np.linspace(0,2*pi,129),np.linspace(0,2*pi,17));n=np.stack([np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)],-1)
 return grid(np.stack([np.cos(u),np.sin(u),u*0],-1)+.038*n,n)
def studio():
 # Linear radiance cubemap. Large scrims, strip lights and black flags.
 u,v=np.meshgrid(np.linspace(-1,1,384),np.linspace(-1,1,384));one=u*0+1
 cube=ctx.texture_cube((384,384),3,dtype='f2')
 for j,xyz in enumerate([(-v*0+1,-v,-u),(-one,-v,u),(u,one,v),(u,-one,-v),(u,-v,one),(-u,-v,-one)]):
  x,y,z=xyz/np.sqrt(u*u+v*v+1)
  a=np.maximum(0,z*.55+.4)[...,None]*np.array([.27,.36,.48])+.016
  for direction,color,n in [((-.66,.5,.58),(7,6.8,5.7),24),((.88,.05,.35),(3,4.5,7),42),((-.7,-.5,.01),(2.5,.62,.17),24)]:
   a+=np.maximum(0,x*direction[0]+y*direction[1]+z*direction[2])[...,None]**n*np.array(color)
  for coord,length,intensity in [(x+.52*z,y,5),(y-.41*z,x,3),(x-.32*z,y,1.7)]:
   a+=np.clip((.086-abs(coord))*55,0,1)[...,None]*np.clip((.78-abs(length))*15,0,1)[...,None]*(z>0)[...,None]*intensity
  cube.write(j,a.astype('f2').tobytes())
 cube.build_mipmaps();return cube
def bevel():
 all=[]
 for axis in range(3):
  for side in (-1,1):
   q=np.array([-1,-.985,-.95,-.9,.9,.95,.985,1]);u,v=np.meshgrid(q,q)
   p=np.zeros((*u.shape,3));p[:,:,axis]=side;p[:,:,(axis+1)%3]=u;p[:,:,(axis+2)%3]=v
   core=np.clip(p,-.9,.9);n=p-core;n/=np.linalg.norm(n,axis=2)[:,:,None]
   all.append(grid(core+.1*n,n))
 return np.concatenate(all)
def barrel(inner):
 a=np.linspace(0,2*pi,97);r,z=np.array([[inner,-1],[inner,1],[.976,1],[1,.8],[1,-.8],[.976,-1],[inner,-1]]).T
 p=np.stack([r[:,None]*np.cos(a),r[:,None]*np.sin(a),z[:,None]+a*0],2)
 d=np.diff(p,axis=0);n=np.cross(np.stack([-np.sin(a),np.cos(a),a*0],1),d);n/=np.maximum(.0001,np.linalg.norm(n,axis=2)[:,:,None])
 return np.concatenate([grid(p[i:i+2],np.repeat(n[i:i+1],2,0)) for i in range(len(n))])
def setup(width):
 global ctx,w,h,pg,env,grain,fb,final,parts,instances
 w=width;h=w*16//9
 ctx=gl.create_standalone_context(backend='egl');ctx.enable(gl.DEPTH_TEST)
 pg=ctx.program(vertex_shader=(base/'main.vert').read_text(),fragment_shader=(base/'main.frag').read_text())
 parts=[]
 for x in [bevel(),barrel(.8),barrel(.001),sphere(40),box(),sphere(8)]:
  buf=ctx.buffer(reserve=8192*44)
  parts.append((ctx.vertex_array(pg,[(ctx.buffer(x.astype('f4').tobytes()),'3f 3f','pos','norm'),(buf,'3f 3f 3f 2f /i','center','size','rot','mat')]),buf))
 instances=[[] for _ in parts]
 env=studio();grain=ctx.texture((1024,1024),1,np.random.default_rng(205).integers(0,256,(1024,1024),dtype=np.uint8).tobytes());grain.build_mipmaps()
 env.use(0);grain.use(1);pg['noiseMap']=1;pg['studio']=0
 final=ctx.simple_framebuffer((w,h),components=4);fb=ctx.simple_framebuffer((w,h),components=4,samples=4);fb.use()
 return ctx.info['GL_RENDERER']
def eye(at,az,el,d,span,roll=0):
 z=np.array([sin(az)*cos(el),-cos(az)*cos(el),sin(el)]);x=np.array([cos(az),sin(az),0]);y=np.cross(z,x)
 camera=np.array(at)+z*d
 f=2*d/span;m=np.eye(4);m[:3,:3]=[x*cos(roll)+y*sin(roll),y*cos(roll)-x*sin(roll),z];m[:3,3]=-m[:3,:3]@camera
 proj=np.array([[f,0,0,0],[0,f*w/h,0,0],[0,0,-1.0001,-.06],[0,0,-1,0]])
 pg['vp'].write((proj@m).T.astype('f4').tobytes());pg['cam']=tuple(camera);pg['distanceToHero']=d
def item(shape,m,x,y,z,X,Y=None,Z=None,a=0,b=0,c=0,l=0):
 instances[shape].append((x,y,z,X,Y or X,Z or X,b,c,a,m,l))
def polar(shape,m,r,t,z,X,Y,Z,l=0):
 item(shape,m,r*cos(t),r*sin(t),z,X,Y,Z,t,l=l)
def ring(m,r,z,d=.05,l=0):item(1,m,0,0,z,r,r,d,l=l)
def chip(z,t):
 a=.65+.43*min(t,3.75)-1.61*smooth(t/3.75)
 for m,s,d,e in [(1,1.4,0,.118),(3,1.33,.12,.026),(0,1.25,.15,.048),(2,.89,.21,.034),(7,.837,.264,.027)]:
  item(0,m,0,0,z+d,s,s,e,a,l=1)
 for k in range(4):
  v=a+k*pi/2
  for j in range(-10,11):
   u=j*.112
   item(4,2,1.442*cos(v)-u*sin(v),1.442*sin(v)+u*cos(v),z,.13,.027,.045,v)
   if j%2==0:item(4,4,1.08*cos(v)-u*sin(v),1.08*sin(v)+u*cos(v),z+.205,.093,.017,.009,v)
CUT=334
def foundry(t):
 u=smooth(t/3.7);z=2.65-2.26*u-.15*smooth((t-16.45)*10)
 if t<3.75:eye((0,0,z-.24),-.92+u*1.11,.43+.54*u,8.9+u*2,5.6+u*2.9,.18-.18*u)
 elif t<7.25:
  v=(t-3.75)/3.5;eye((0,-.82,.55),.87-.94*v,.23+.36*v,7.95,5.45+.7*v,-.14+.18*v)
 elif t<CUT/24:
  v=smooth((t-7.25)/6.85);eye((0,0,.28),.12-.24*v,1.32+.22*v,13.8,8.8+.25*sin(v*pi))
 elif t<16.125:
  v=smooth((t-13.416)/2.709);eye((2.21+.61*v,-.29+v*.55,.14),-.29+.48*v,.76+.24*v,6.1,3.8-1.05*v,.035)
 elif t<20.4:
  v=(t-16.125)/4.275;eye((0,0,.32),.5+.3*v,.61+.42*v,10+v*3,7.+2.7*v,-.06)
 else:
  v=(t-20.4)/3.6;eye((0,0,.3),.8+.35*v,1.03+.5*v,13+8*v,9.7+12*v)
 chip(z,t)
 # Iris, circuit tracks, machined pedestal
 item(2,0,0,0,-.54,3.99,3.99,.5)
 for m,r,h0,depth in [(1,2.38,.0,.11),(3,2.29,.102,.012),(0,2.23,.11,.021),(1,3.88,.01,.03),(2,3.79,.044,.013),(0,3.75,.061,.018)]:ring(m,r,h0,depth)
 item(2,1,0,0,.08,1.84,1.84,.09)
 for i in range(48):
  a=i*pi/24
  polar(4,2 if i%4==0 else 1,2.16,a,.148,.106,.023,.015)
  polar(4,3 if i%3==0 else 0,3.57,a,.101,.086,.013,.009)
 # Two banks of cost segments around the housing
 for j in range(10):
  a=(j-9)*2*pi/10
  hit=7.30+j*.4 if j<6 else 10.55+(j-6)*.52
  on=smooth((t-hit)*8)
  polar(0,1,2.92,a,.138,.444,.714,.087)
  polar(0,0,2.94,a,.229,.355,.635,.03)
  for i in [0]:
   polar(4,4 if j<6 else 5,2.94,a,.27,.258,.48,.026,on)
  for i in [-1,1]:polar(2,2,3.25,a+.177*i,.242,.045,.045,.017)
 # Inspection head, shutter and arresting jaws
 if t>=3.75:
  z2=4.6-3.07*smooth((t-3.75)/1.05)+4.5*smooth((t-6.2)/.88)
  if t<7.14:
   ring(2,2.63,z2,.081);ring(4,2.56,z2-.083,.027,1)
   for j in range(20):
    a=j*pi/10+t*.83
    polar(0,1,2.49,a,z2+.085,.246,.29,.116)
    polar(4,4,2.49,a,z2+.212,.158,.032,.012,1)
 v=smooth((t-16.17)/.38)
 for i in range(4):
  a=i*pi/2+.65
  dt=max(0,t-16.55)
  rad=5.58-3.44*v+.115*exp(-12*dt)*abs(sin(26*dt))
  polar(0,0,rad+.8,a,.56,1.21,.49,.26)
  polar(0,2,rad,a,.55,.55,.37,.29)
  polar(4,6,rad,a,.866,.28,.066,.018,v)
  for j in [-1,1]:polar(0,1,rad+1.38,a+.078*j,.82,.76,.104,.075)
 # repeating gantries with narrow emitters and haze
 for i in range(32):
  a=i*pi/16
  polar(0,1,4.67,a,-.8,.58,.38,.74)
  polar(4,0,5.46,a,-.8,.51,.45,.55)
  polar(4,5 if i%4 else 4,4.65,a,-.045,.32,.03,.016,.83)
  polar(4,2,6.0,a,-.97,.046,.5,.05)
  polar(4,1,8.2,a,-.78,1.71,.67,.37)
  polar(4,4,8.2,a,-.31,1.64,.038,.018,.64)
  if i%4==2:
   polar(2,1,11.55,a,2.3,.46,.46,5)
   polar(4,4,11.09,a,2.3,.04,.085,4.3,.91)
 for j in range(48):
  a=j*pi/24
  polar(4,0,13,a,3,.61,.92,10.8)
  polar(4,1,12.28,a,4,.18,.115,9)
  if j%3==0:polar(4,5,12.01,a,4,.12,.044,4.4,.62)
 for j in range(5):
  ring(0,14.6,j*1.7+.4,.21)
  ring(1,14.65,j*1.7+.18,.055)
 for i in range(68):
  a=i*1.76
  item(5,5,5.2*cos(a),6.7*sin(a),-3+(i*.773+t*.38)%9,.016+.009*sin(a),l=.7)
 item(4,0,0,0,-2.6,50,50,.1)
def silk(t):
 eye((0,0,0),.35*t,.62+.15*t,11,8.2-.46*t,.04*t)
 for i in range(52):
  a=i*2.4+.6*t;r=.19+.06*i;v=.28+.95*smooth((t-i*.036)/1.3)
  item(3,8+i%3,r*cos(a),r*sin(a),1.6-.05*i,.58+v,.38,.074,a,.15,-1.38+v)
 item(3,2,0,0,1.77,.66)
 for i in range(42):
  a=i*2.4;item(5,5,3.54*cos(a),3.54*sin(a),sin(i+t)*1.89,.041,l=1)
 item(4,8,0,0,-2.1,50,50,.1)
def bridge(t):
 eye((0,2,0),.09-.065*t,.29+.11*t,11.2-1.7*t,8.9-t,.08)
 for i in range(-1,15):
  x=1.25*sin(i*.31+t*.3);z=.38*sin(i*.65+t*1.8)
  for side in [-1,1]:
   item(0,11,x+side*2.43,1.4*i,z,1.1,.45,4.7,.08*i,0,side*.26)
   item(4,5,x+side*1.6,1.4*i-.46,z,.065,.03,4.5,0,0,side*.26,.94)
  item(0,2,x,1.4*i,z-1.1,1.28,.56,.086)
 item(3,6,.55,1+t,.42,.68,l=.78)
 item(4,11,0,0,-4.3,60,60,.1)
def render(t,world=0):
 fb.use();fb.clear(*[(.025,.05,.067),(.92,.79,.71),(.95,.52,.26)][world],depth=1)
 pg['world']=world;pg['time']=t
 for s in instances:s.clear()
 if 7.25<=t<16.125:stage(t)
 else:foundry(t)
 for rows,(vao,buf) in zip(instances,parts):
  if rows:
   buf.write(np.asarray(rows,dtype='f4').tobytes());vao.render(instances=len(rows))
 ctx.copy_framebuffer(final,fb)
 raw=Image.frombytes('RGBA',(w,h),final.read(components=4,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 im=raw.convert('RGB')
 mini=im.resize((w//5,h//5),Image.Resampling.BILINEAR)
 blur=mini.filter(ImageFilter.GaussianBlur(max(1,w/590))).resize((w,h),Image.Resampling.BILINEAR)
 im.paste(blur,(0,0),raw.getchannel('A'))
 glow=mini.point(lambda v:max(0,(v-188)*.68)).filter(ImageFilter.GaussianBlur(5)).resize((w,h),Image.Resampling.BILINEAR)
 return ImageChops.add(im,glow)
