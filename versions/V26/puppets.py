"""Local joint frames and procedural geometry. Units are world space."""
from math import sin,cos,pi,atan2,hypot
from random import Random
from array import array
from contextlib import contextmanager

FELT,FUR,GLASS,LIT,BRASS=range(1,6)
INK=0x141225
GOLD=0xefab48
MILK=0xffebc2
LIGHT=0xffde6a
DARK=0x19323c
AQUA=0x62f6ee

class Set:
    def __init__(self):
        self.data=array('f')
        self.pose=(0,)*6
        self.scale=1
        self.flip=1

    @contextmanager
    def joint(self,x,y,z=0,yaw=0,roll=0,pitch=0,size=1):
        old=self.pose,self.scale
        self.pose=(x,y,z,yaw,roll,pitch)
        self.scale=size
        yield
        self.pose,self.scale=old

    def ball(self,x,y,z,a,b,d,c,m=0,r=0):
        sc=self.scale
        self.data.extend((*self.pose,self.flip*x*sc,y*sc,z*sc,a*sc,b*sc,d*sc,c,m,self.flip*r))

    def rod(self,x,y,u,v,z,w,c,m=0):
        self.ball((x+u)/2,(y+v)/2,z,hypot(u-x,v-y)/2+w*.5,w,w,c,m,atan2(v-y,u-x))

    def eye(self,x,y,z,r,open_,dx,dy,iris=GOLD):
        b=self.ball
        h=max(.023,open_)
        b(x,y,z,r*1.13,r*(h+.085),r*.37,INK)
        if h<.12:return
        b(x,y,z+.12*r,r,r*h,r*.41,MILK)
        x+=dx*r*.3
        y+=dy*r*.27*h
        b(x,y,z+.38*r,r*.78,r*.88*h,r*.37,iris,GLASS)
        b(x,y,z+.56*r,r*.57,r*.69*h,r*.31,INK,GLASS)
        b(x-.19*r,y+.24*r*h,z+.857*r,r*.145,r*.145*h,.045*r,0xffffff,LIT)

    def actor(self,p,x,y,t,move,lean,focus,awake=1,size=1,z=0,turn=0,accent=0):
        rig=p['rig']
        color=p['color']
        trim=p['trim']
        n=p['count']
        b=self.ball
        dx,dy=focus
        lid=awake*(1-max(0,1-abs((t+.3)%3.76-2.4)/.106))
        if p['world']!=2:
            b(x,.012,z,.84*size,.084*size,.01,0,-1)
        with self.joint(x,y,z,turn,lean,size=size):
            traits=p['traits']
            mount={'wheel':(.0,1.0),'stilts':(.33,1.03),'ribbon':(-.07,.45)}[rig]
            hx,hy=mount
            phase=p['seed']*.17
            if 'crowned' in traits:
                for j in range(n):
                    q=j/(n-1)-.5
                    r=.17+.075*cos(q*6)+.027*sin(phase+j)
                    b(hx+q*.54,hy+.042,.098,.046,r,.045,GOLD,BRASS,-q*.75)
                    b(hx+q*.54+r*sin(q*.75),hy+.04+r*cos(q*.75),.098,.044,.044,.045,trim,GLASS)
            if 'antlered' in traits:
                for s in (-1,1):
                    for j in range(n):
                        q=j/n
                        base=hx+s*(.138+.32*q)
                        yy=hy-.048+.39*q
                        self.rod(base,yy,base+s*.32/n,yy+.39/n,-.12,.033,trim,BRASS)
                        if j%2:self.rod(base,yy,base+s*.025,yy+.156,-.12,.023,trim,BRASS)
            if 'winged' in traits:
                for s in (-1,1):
                    for j in range(n):
                        angle=.06+.142*j+.187*sin(t*4.3+phase-j*.29)
                        w=.412+.121*sin(pi*j/n)
                        b(s*(.344+w*.74*cos(angle)),.02+w*.74*sin(angle),-.2,w,.087,.097,trim if j%2 else color,FELT,s*angle)
            if 'striped' in traits:
                for j in range(n):
                    b((j/n-.5)*.48,.046,.467,.019,.054,.019,trim,BRASS,-.21)
            if rig=='wheel':
                for radius,col in [(.415,INK),(.335,trim),(.29,DARK),(.176,GOLD),(.104,0x683527)]:
                    b(0,-.55,.06-radius*.44,radius,radius,.192,col,BRASS)
                for k in range(12):
                    a=k*pi/6-move
                    b(.367*cos(a),-.55+.367*sin(a),0,.045,.038,.072,trim,BRASS,a)
                for s in (-1,1):
                    self.rod(s*.266,-.14,0,-.55,.165,.075,color,BRASS)
                    self.rod(s*.426,.01,s*.54,-.26,.032,.074,trim,BRASS)
                    b(s*.54,-.26,.034,.093,.091,.103,GOLD,BRASS)
                b(0,0,0,.49,.363,.351,color,BRASS)
                b(0,-.098,.315,.233,.235,.092,INK,BRASS)
                b(0,-.098,.382,.173,.174,.062,trim,BRASS)
                b(0,-.098,.43,.129,.132,.057,LIGHT if accent>.5 else DARK,LIT if accent>.5 else GLASS)
                b(0,.324,0,.132,.27,.15,INK,BRASS)
                b(0,.627,0,.61,.409,.398,color,BRASS)
                for s in (-1,1):
                    b(s*.525,.62,0,.123,.24,.226,trim,BRASS)
                    for j in range(3):
                        b(s*.441,.511+j*.104,.237,.029,.029,.03,MILK,BRASS)
                b(0,.646,.305,.407,.351,.16,DARK,BRASS)
                b(0,.646,.397,.345,.316,.114,trim,BRASS)
                self.eye(0,.649,.49,.277,lid,dx,dy,AQUA)
                self.rod(-.22,.99,-.367,1.29,.04,.021,GOLD,BRASS)
                b(-.367,1.29,.04,.065,.065,.065,LIGHT if awake>.5 else DARK,BRASS)
            if rig=='stilts':
                for s in (-1,1):
                    phase=move+pi*(s<0)
                    hip=.13*s
                    foot=hip+.364*sin(phase)*min(1,abs(accent))
                    fy=-1.14+.304*max(0,cos(phase))*min(1,abs(accent))
                    if abs(lean)<.45 and size>.9:
                        fy=(-y/size+.053-foot*sin(lean))/cos(lean)+.304*max(0,cos(phase))*min(1,abs(accent))
                    knee=(hip+foot)*.5-.187
                    self.rod(hip,-.13,knee,-.58,s*.09,.044,INK)
                    self.rod(knee,-.58,foot,fy,s*.09,.034,INK)
                    b(knee,-.58,s*.09,.067,.069,.068,trim)
                    b(foot+.089,fy,s*.09,.169,.055,.087,GOLD)
                for j in range(n):
                    b(-.59,.056+j*.059,-.04,.446,.096,.093,trim if j%2 else color,FELT,-.24-j*.11)
                b(0,0,0,.519,.388,.36,color,FUR)
                b(.197,-.079,.176,.3,.268,.226,MILK,FUR)
                for j in range(5):
                    b(-.24+j*.067,-.08+j*.042,.319,.328,.102,.068,trim if j==0 else color,FELT,.28+.07*j+.22*accent*sin(move))
                self.rod(.221,.115,.312,.68,0,.155,color,FUR)
                b(.318,.68,0,.409,.38,.357,color,FUR)
                for j in range(3):
                    b(.092+.092*j,1.03+.046*j,0,.213,.058,.068,trim,FELT,-.48-.16*j+lean)
                b(.734,.594,.049,.369,.082,.121,0x9f3928,BRASS,-.101-.23*accent)
                b(.742,.695,.066,.416,.109,.138,GOLD,BRASS,-.053)
                self.eye(.388,.726,.308,.192,lid,dx,dy,0x36758a)
                b(.382,.961,.318,.142,.025,.035,INK,0,-.19*accent)
            if rig=='ribbon':
                # Trailing sections inherit a progressively delayed wave.
                for j in range(19):
                    f=j/18
                    h=.158*sin(move-f*4.1)*f
                    radius=.47*(1-f)**1.23+.055
                    b(-1.66*f,h,-.058*f,.38*(1-f)+.147,radius,radius*.86,color,0)
                    if j%3==0:
                        b(-1.66*f,h+.84*radius,0,.104,radius*.41,.064,trim,GLASS,.48)
                for s in (-1,1):
                    b(-1.82,h+s*.154,0,.313,.095,.076,trim,GLASS,-s*.66+sin(move)*.24)
                b(.18,0,0,.769,.544,.485,color,GLASS)
                b(.269,-.212,.014,.653,.354,.471,0xbce4e5)
                for j in range(n):
                    a=-.25+j*.145+.47*sin(move-.24*j)
                    b(-.366-j*.05,-.264+j*.033,.451,.484,.086,.074,trim,GLASS,a)
                for j in range(7):
                    b(.182-j*.138,.303-j*.016,.38-j*.025,.035,.024,.028,AQUA,LIT)
                self.eye(.467,.067,.421,.144,lid,dx,dy,0x484895)
                b(.769,-.147,.296,.126,.016+accent*.047,.021,INK,0,.086)
                for j in range(8):
                    a=j/7
                    b(.115+a*.48,.456+.344*sin(a*2.2)+sin(move)*.037,.018,.059,.054,.041,trim,BRASS)
                b(.607,.738+sin(move)*.037,.02,.1,.1,.1,AQUA,LIT)

    def egg(self,x,y,t,tilt=0,size=1):
        with self.joint(x,y,.42,roll=tilt,size=size):
            self.ball(0,0,0,.244,.322,.246,0xffedba)
            for k in range(9):
                a=k*2.4
                self.ball(.162*sin(a),.202*cos(a),.185,.037,.047,.026,0xb36745,0,a)

    def flower(self,x,grow,t):
        b=self.ball
        top=.372+grow*1.39
        self.rod(x,0,x,top,0,.044,0x438653)
        for s in (-1,1):
            b(x+s*.209,top*.47,0,.299,.086,.103,0x66b957 if grow>.1 else 0x755538,0,s*(grow-.44))
        for i in range(10):
            a=i*pi/5+.076*sin(t)
            r=.06+.37*grow
            b(x+cos(a)*r,top+sin(a)*r,.063,.082+.285*grow,.078+.061*grow,.084,0xda3359 if i%2 else 0xff7049,FELT,a)
        b(x,top,.16,.137+.09*grow,.137+.09*grow,.126,LIGHT if grow>.08 else 0x653636,LIT if grow>.08 else 0)
