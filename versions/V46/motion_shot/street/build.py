"""Street built from the painting's own perspective: level camera, vanishing point, wall lines, roof corners."""
import sys; sys.path.insert(0,'/home/claude/x/street')
from street import *
old=json.load(open('/home/claude/x/street/scene.json')); hip=json.load(open('/home/claude/x/street/hip.json')) if os.path.exists('/home/claude/x/street/hip.json') else None
F=old['f']; C1=np.array(old['cams'][0]); d0=np.array(json.load(open('/home/claude/x/street/d0.json'))) ; s=-d0; r=np.cross(s,[0,0,1]); r/=np.linalg.norm(r); P=np.array([C1[0,3],C1[1,3],0.])   # s: into the street, r: right
CH=.75; VX,VY=505,700; N=1024; f=F*N
def level(yaw,pitch,pos):
    """camera with a level horizon; yaw to the left of the street, pitch up (radians)"""
    a=s*np.cos(yaw)-r*np.sin(yaw); fwd=a*np.cos(pitch)+np.array([0,0,1.])*np.sin(pitch); rt=np.cross(fwd,[0,0,1]); rt/=np.linalg.norm(rt); up=np.cross(rt,fwd); return np.stack([rt,up,-fwd,pos],1).astype(np.float32)
PIT=np.arctan((VY-N/2)/f); YAW=np.arctan((VX-N/2)/f)
V1=level(YAW,PIT,P+np.array([0,0,CH]))
def box(x0,x1,z0,z1,h):
    c=P+r*(x0+x1)/2+s*(z0+z1)/2+np.array([0,0,h/2]); A=np.stack([r/((x1-x0)/2),s/((z1-z0)/2),np.array([0,0,2/h])]); return [list(map(float,list(A[k])+[-A[k]@c])) for k in range(3)]+[[0,0,0,1],1.0]
L,R=-4.97,4.0
BOX=[box(L-2.2,L,7.6,11.4,14),box(L-6,L,-40,1.6,10.5),box(L-3,L,11.4,18.5,12),box(L-8,L,23.8,30,11.8),box(L-8,L,40,47,13.5),box(L-8,L,54,66,14),box(L-14,L-8,22,70,9),box(L-40,L-32,2,9,5),box(L-44,L-32,24,36,8),box(R,R+8,9.4,15.4,6.8),box(R,R+8,20,24.5,9.3),box(R,R+8,41.8,56,11.6),box(R+8,R+14,-40,70,8),box(R,R+8,-40,4,9)]
json.dump({"boxes":BOX,"cams":old['cams'],"f":F},open('/home/claude/x/street/scene2.json','w'))
