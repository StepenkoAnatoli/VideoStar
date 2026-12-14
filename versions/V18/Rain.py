exec((root/'pilot.py').read_text())
def create():
    act,objects,rig=pilot()
    # Station awning, overhead ribbing, rail and late express
    hand=clock(.94,2.05,5.51,1.04)
    for side in [-1,1]:
        x=side*4.08
        box((x,2.32,4.8),(.26,.31,9.6),'sea')
        box((x*.73,2.32,6.3),(.21,.33,3.56),'copper',.04,(0,-side*.766,0))
        box((0,2.32,7.54),(10,.35,.21),'gold')
        box((0,4+side*.69,.051),(50,.152,.102),'copper')
    train=pivot((0,0,0),'Morning service')
    def add(o):attach(train,o)
    for j in range(-4,2):
        u=j*4.24
        add(box((u,4,2.27),(4.21,1.81,3.32),'wine',.155))
        add(box((u,4,3.93),(4.23,2.04,.28),'ink',.135))
        for z in [1.22,1.44,3.58]:add(box((u,3.065,z),(4.18,.066,.074),'gold'))
        for i in [-1,0,1]:
            add(box((u+i*1.299,3.063,2.659),(1.103,.127,1.47),'ink',.06))
            add(box((u+i*1.299,2.997,2.659),(.882,.079,1.283),'lamp'))
            add(box((u+i*1.299,2.923,2.912),(.887,.072,.072),'gold'))
        for i in [-1,1]:
            add(disc(u+1.31*i,3.36,.599,.497,.21,'black'))
            add(disc(u+1.31*i,3.21,.599,.326,.12,'gold'))
    u=5.84
    add(cyl((u,4,2.124),.94,4.11,'room',(0,pi/2,0)))
    for i in [-1,0,1]:add(cyl((u+i*1.6,4,2.124),.993,.142,'gold',(0,pi/2,0)))
    add(box((u,4,1.087),(4.43,2,.36),'red'))
    for i in [-1,0,1]:
        for r,h,k in [(.672,3.07,'black'),(.52,2.953,'red'),(.22,2.86,'gold')]:add(disc(u+i*1.48,h,.774,r,.122,k))
    for z,r,h in [(3.38,.296,1.13),(3.99,.47,.31),(4.18,.51,.109)]:add(cyl((7.11,4,z),r,h,'black'))
    add(disc(6.63,3,2.126,.251,.134,'lamp'))
    if revised:
        add(box((0,2.91,2.64),(3.92,.133,1.46),'ink',.063))
        for z in [2.04,3.23]:add(box((0,2.818,z),(3.72,.046,.042),'gold'))
        add(text('LAST   EXPRESS',(0,2.79,2.637),.397,'lamp'))
    def pose(t):
        act(t);j=shot(t);e=lambda a,d:ease((t-a)/d)
        hand.rotation_euler.y=-1.72+1.72*e(0,10.1)
        train.location.x=C*(-7.24+7.24*e(0,5.28)+31.36*e(10.94 if not revised else 11.73,3.02))
        if j==0:camera((.07,-.18,2.184),-.49+.44*e(0,2.25),.107,15.51-.96*e(0,2.25),46)
        elif j==1:camera((xP+.13,-.71,3.39),.71-.45*e(2.25,2.5),.028,11.18,69)
        elif j==2:camera((1.48,-1,1.87+.21*sin(pi*e(5.38,.83))),-.24+.35*e(4.75,2.75),.125,10.84,79)
        elif j==3:camera((xP,-.77,3.33),.12+.48*e(7.5,2),.031,10.54-.58*e(7.5,2),74)
        elif j==4:camera((.07,-.59,2.4),.24-.34*e(9.5,2),.13,14.42,47)
        else:
            camera((-.07,-.09,2.28),-.1-.18*e(11.5,3.5),.12,14.47+1.25*e(11.5,3.5),47)
            cam.data.dof.focus_distance+=C*2.37*(1-e(11.51,.67))
        if revised:direct(t,j,e,rig)
    xP=-1.17
    return pose
