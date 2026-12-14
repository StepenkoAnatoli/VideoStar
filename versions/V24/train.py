"""Multiplane cut. Every cel is drawn in local coordinates, at exposure time."""
import cairo,random,os,math,json
from math import sin,cos,pi
from PIL import Image
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
ink='151733'
plus=os.getenv('DIRECTOR')=='1'
@lru_cache(None)
def rgb(s):return tuple(v/255 for v in bytes.fromhex(s))
def col(s,a=1):
 if isinstance(s,str):c.set_source_rgba(*rgb(s),a)
 else:c.set_source(s)
def paint(f,edge=None,w=2,a=1):
 if f:col(f,a);c.fill_preserve()
 if edge:col(edge,a);c.set_line_width(w);c.stroke()
 c.new_path()
def path(s,f=None,e=ink,w=2,a=1):
 for k in s.split(';'):
    p=list(map(float,k.split()))
    if len(p)==6:c.curve_to(*p)
    elif len(p)==2:c.line_to(*p)
    else:c.close_path()
 paint(f,e,w,a)
def line(x,y,u,v,k,w=1,a=1):
 c.move_to(x,y);c.line_to(u,v);paint(None,k,w,a)
def box(x,y,w,h,k,a=1):
 c.rectangle(x,y,w,h);paint(k,a=a)
@contextmanager
def at(x,y,s=1,r=0,sy=None):
 c.save();c.translate(x,y);c.rotate(r);c.scale(s,s if sy is None else sy);yield;c.restore()
def oval(x,y,rx,ry,k,a=1):
 with at(x,y,rx,0,ry):c.arc(0,0,1,0,7);paint(k,a=a)
def grad(y,h,*cs):
 g=cairo.LinearGradient(0,y,0,h)
 for i,v in enumerate(cs):g.add_color_stop_rgba(i/(len(cs)-1),*rgb(v),1)
 return g
def glow(x,y,r,k,a):
 g=cairo.RadialGradient(x,y,0,x,y,r)
 for p,b in [(0,1),(.21,.47),(.54,.14),(1,0)]:g.add_color_stop_rgba(p,*rgb(k),a*b)
 box(x-r,y-r,2*r,2*r,g)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
@lru_cache(None)
def cues():
 return json.loads(Path('work/final/takes.json').read_text())
def lips(t,m):
 for a in cues():
    if (a['who']=='Mother')==m:
        for ch,u,v in a['phones']:
            if u<=t<v:
                if ch in 'bmp':return 0
                return (4 if ch in 'ɪsfðzlt' else 9)*(.65+.35*sin(pi*(t-u)/(v-u)))
 return 0
def bird(x,y,s,r,f=0,red=False):
 with at(x,y,-s if red else s,r,s):
    path('-93 -31;-16 -9;24 -4;57 -46;78 -39;59 -36;37 12;-3 25;;','ffefd5','924554',1)
    path('-14 3;-62 -69;27 -4;;','f54435' if red else 'fff8dd','aa4a56',1.2)
    path('-28 -7;6 23;24 -4;;','e79177',None)
    path(f'-4 23;{-61+f*42} {48-f*101};26 -4;;','fc7453' if red else 'ffcfac','a84656',1.3)
    line(-5,22,11,2,'fff9cc',1.5)
def eyes(x,y,s,blink,look):
 with at(x,y,s,0,abs(s)):
    path('-47 -17;-24 -32 3 -37 28 -26',None,'47203a',4)
    if blink<.12:
        path('-39 0;-26 9 -6 14 24 4',None,'35172c',5);return
    with at(0,1,1,0,blink):
        path('-39 -3;-26 -20 3 -17 23 2;16 30 -21 29 -34 17;;','fff3df',None)
        oval(-4+look,4,16,20,grad(-15,25,'211633','40304e','ce7655','ffb57c'))
        oval(-4+look,2,8,13,'291833')
        oval(-10+look,-6,5.8,5.3,'fffdf7');oval(4+look,11,2,3,'ffe9ae')
        path('-47 -12;-27 -4 -11 -30 25 2;-5 -13 -24 -8 -37 3;;','271528','25142e',2)
        path('-30 18;-18 26 -4 23 4 23',None,'a04745',1.7)
        line(-37,-4,-46,-18,ink,2.5)
def girl(x,y,s,t,mom=False,close=False):
 tt=math.floor(t*12)/12;wind=sin(tt*3.1);w=wind*11
 skin='ffe4c6' if mom else 'ffd4b4'
 hair='542e42' if mom else '191b35'
 hite='a7554b' if mom else '3b3d60'
 scarf='ea452f' if not mom else 'b22f30'
 blink=min(1,min(abs(t-u) for u in [3.1,5.33,12.14,14.73,17.67,23.58,26.52,28.66])*7.5)
 with at(x,y,s):
    with at(0,0,1,.038*wind-.077*ease((t-16)*1.8)+.15*ease((t-23)*.86)):
        path(f'-115 47;-172 -166 101 -201 129 -45;164 75 102 151 {185+w} 211;80 192 69 165 56 155;69 213;4 152 -151 203 {-172+w} 149;-116 144 -135 103 -115 47;;',hair,ink,4)
        if mom:oval(-105,-67,62,58,hair)
        path('-51 68;-31 156;-84 209;71 198;40 121;44 58;;','e89677')
        path('-98 24;-107 -131 86 -111 103 -39;123 51 90 86 46 121;35 133 26 133 10 126;-46 100 -71 88 -77 65;;',skin,'51223a',2.7)
        path('-95 10;-71 100 -41 97 14 126;-36 89 -56 74 -59 42;-10 1 39 -20 55 -48;81 -18 93 -1 108 8;109 -87 -49 -142 -95 10;;','eb9a84',None)
        oval(-82,42,18,24,'ffb393')
        for k in [0,1]:
            eyes(-8+84*k,18-k*4,1 if not k else -.69,blink,(-4 if k else 5)*(1 if t<24 else .3))
        for j in range(4):line(-49+6*j,53,-42+j*6,47,'df706b',1.6)
        path('50 35;56 49;50 51',None,'b75a50',1.8)
        if plus and (mom or 16<t<18.83) and lips(t,mom)>0:
            oval(43,81,8+.54*lips(t,mom),lips(t,mom),'862c42')
        elif mom or t>23:path('21 78;38 87 51 83 63 75',None,'852e36',2.6)
        elif not plus and t>16 and t<18.8:oval(43,82,10,3+6*(16.88<t<17.46),'832b38')
        else:line(31,82,54,81,'8a393b',2.4)
        if not plus and mom and 13<t<15.6:oval(42,81,13,3+5*abs(sin(t*15)),'903441')
        if t>16 and not mom:
            q=38+62*ease((t-17)/2)
            line(-22,39,-30,q,'fff7de',2,.72);oval(-30,q,3.7,5,'ffffff',.9)
        path(f'-122 61;-161 -141 -14 -175 86 -101;135 -65 146 -22 124 67;109 2 79 -4 51 -65;58 -18 39 -5 32 6;37 -15 35 -33 28 -45;18 -3 -36 -10 -55 28;-51 7 -38 0 -34 -19;-75 17 -51 64 {-76+w} 113;-97 84 -77 46 -97 21;-119 53 -91 104 {-132+w} 155;;',hair,ink,3)
        path('-116 -29;-114 -103 -15 -157 71 -105;20 -117 -7 -104 -50 -75;-31 -92;-63 -77 -83 -57 -116 -29',hite,None)
        path('-102 -39;-82 -59 -31 -78 22 -72;-9 -64;-1 -61;-46 -58;-44 -65;;',hite,None)
        path('56 -114;98 -99 131 -72 134 -12',None,'ffda9c',4)
        path(f'-68 -48;-137 17 -71 71 {-155+2*w} 121',None,hair,3)
        if not mom:
            for j in [0,9]:line(-104,-15+j,-70,-2+j,'ffb443',4)
        else:
            oval(-78,64,6,8,'fff1b6')
    path('-68 142;-153 161 -175 199 -184 402;172 400;146 224 139 155 67 149;;', '74404e' if mom else '253454',ink,4)
    path('-80 139;-125 210;-77 212;-91 243;11 360;;','465379')
    path('70 149;126 225;95 224;109 252;14 353;;','414567')
    if not mom:
        path(f'-63 123;-223 {128+w*4} -242 {217+w*4} -428 {127-w*5};-386 {178-w*4};-454 {194-w*5};-232 {277+w*3} -206 {147+w*4} -73 181;;',scarf,ink,3)
    path('-92 111;-26 139 73 153 90 109;116 154 92 166 112 180;44 228 -87 182 -118 163;-106 119;;',scarf,ink,3)
    path('-108 141;-50 179 55 182 96 152;32 220 -75 171 -108 141','9c2535',None)
    path('-84 124;-54 146 48 161 79 142',None,'ff9060',4)
    if close:
        path('43 375;94 274;157 238;191 261;150 409;;','394976',ink,4)
        path('130 245;114 203;118 161 125 159 132 202;170 186 202 166 218 180;207 201;223 199;216 223 196 234 170 252;;',skin,'752537',2)
        bird(186,159,.74,-.12)
def city(t):
 box(0,0,1280,720,grad(0,610,'111a42','43487d','d87878','ffbd79'))
 rng=random.Random(23)
 for j in range(84):
    x=rng.randrange(-170,1410);y=rng.randrange(49,370)
    oval(x-t*1.8,y,rng.randrange(40,317),rng.randrange(3,13),'ffb686',.078)
 for j in range(2):
    for i in range(-2,39):
        x=i*42-t*(1+j);h=rng.randrange(30,143)
        box(x,495-h,44,h+149,['555280','353461'][j])
        for k in range(6):box(x+7+(k%2)*15,507-h+int(k/2)*16,7,5,'ffe899',rng.random()*.75)
 for x in [92,970,1175]:
    box(x,108,12,470,ink);box(x-47,147,112,6,ink)
    path(f'{x} 154;{x+298} 264 {x+666} 206 {x+878} 154',None,ink,2)
 box(0,539,1280,181,grad(549,720,'1d2443','454970','131f41'))
 for _ in range(155):
    x=rng.randrange(1280);y=rng.randrange(547,720)
    line(x,y,x+rng.randrange(11,159),y,'ffb479',rng.randrange(1,4),.21)
 line(0,627,1280,627,'efa36a',6)
def train(x,t):
 with at(x,0):
    box(0,104,4800,429,'222944');box(0,124,4800,368,grad(124,520,'546786','285067','182138'))
    for y in [168,419,464]:box(0,y,4800,8,'eb7848')
    for i in range(15):
        X=i*326+32
        if X+x>1300 or X+x<-340:continue
        box(X-9,194,300,200,ink);box(X,203,282,182,grad(203,395,'fffbd2','ffd48c','e88b68'))
        for k in range(3):box(X+32+k*79,203,3,31,'a56961')
        box(X+300,128,4,358,ink)
        if i==2:
            c.save();c.rectangle(X,203,282,182);c.clip()
            if plus:
                with at(X+176,304,-.585,0,.585):girl(0,0,1,t,True)
                bird(X+72,338+4*sin(4*t),.39,.14,.41+.28*sin(4*t),True)
            else:girl(X+125,300,.66,t,True)
            c.restore()
        else:
            box(X+134,203,7,182,ink)
        path(f'{X+141} 205;{X+206} 205;{X+79} 385;{X+23} 385;;','fffbdd',None,1,.24)
        glow(X+138,287,219,'ffc36b',.25)
    for y in [123,496]:box(0,y,4800,4,'95a7ae')
    glow(12,357,184,'fff8bf',.8);oval(12,359,14,14,'fff9c2')
def rain(t,amount):
 if amount<=0:return
 for j in range(321):
    x=(j*129.3-t*(85+j%53))%1390;y=(j*j*11.7+t*(522+j%197))%790
    line(x,y,x-4,y+19+j%19,'dde6ff',.72+j%3*.4,amount*(.09+.075*(j%3)))
def camera(w,h):
 surface=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h)
 def draw(t):
    global c
    c=cairo.Context(surface);c.scale(w/1280,h/720);c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_line_cap(cairo.LINE_CAP_ROUND)
    city(t)
    x=1360-1490*ease((t-6.6)/5.8)-5090*ease((t-18)/5.7)
    if t<3.6:
        for j in range(38):
            glow((j*401)%1280,420+121*sin(j*9+t*.4),43+j%5*16,'fff4bb',.34)
        with at(640,270,3.96-.31*t,.042*sin(t*2)):
            path('-482 183;-159 68;-76 45;-58 4 -40 4 -39 40;83 16 102 14 96 32;124 23 136 33 122 45;153 36 154 50 129 61;93 90 30 101 -52 102;-481 300;;','ffb48d','532641',1.5)
            path('-490 142;-155 58;-114 157;-490 305;;','394772',ink,2)
            bird(0,17,1,-.14,.24*sin(t*4))
    elif 9.5<=t<12.25:
        with at(-510,-197,1.63):train(x,t)
    elif 12.25<=t<16:
        with at(640,336,3.79+.17*(t-12.25)):
            with at(-820,-295):train(0,t)
        glow(810,100,541,'ffe9aa',.49)
    elif 16<=t<19:
        box(0,0,1280,720,grad(0,720,'3a3060','ff9663'))
        girl(465,325,2.75+.24*ease(t-16),t)
        glow(1228,275,699,'ffcb7e',.6)
    elif plus and t>=26.5:
        glow(921,371,706,'ffefaf',.9)
        for i in range(51):
            glow((i*175.1+42*t)%1340,410+162*sin(i*6.4+t*.95),17+i%8*7,'fffabf',.45)
        with at(610,385,2.88+.147*(t-26.5),-.081):
            path('-482 183;-159 68;-76 45;-58 4 -40 4 -39 40;83 16 102 14 96 32;124 23 136 33 122 45;153 36 154 50 129 61;93 90 30 101 -52 102;-481 300;;','ffb48d','532641',1.5)
            path('-490 142;-155 58;-114 157;-490 305;;','394772',ink,2)
            u=ease((t-26.5)/2.12)
            bird(173-153*u,117*u-111,.87,-.14+.43*(1-u),(.5+.54*sin(t*10))*(1-u)+.35*u,True)
            glow(14,4,165,'ffec80',.18+.13*sin(t*3))
    elif t>=23:
        glow(976,383,612,'ffe59e',.68)
        girl(361,331,1.76+.069*(t-23),t)
        for j in range(7):
            u=t-23-j*.72
            if u>0:bird((735 if plus else 604)+u*166,528-128*u+38*cos(u*4+j),.62+j*.095,-.23,.5+.54*sin(u*7))
    else:
        train(x,t)
        if t<6.6:girl(505,296,1.46+.07*t,t,False,True)
        else:
            path('0 0;1280 0;1280 72;0 126;;',ink,None)
            for u in [110,1127]:
                box(u,55,36,618,ink);box(u-28,86,113,12,'535575')
            girl(352,412,.88+.019*(t-6),t,False,t<19)
            if t>=19:
                u=t-19;bird(511+192*u,492-83*u+38*sin(u*3),.89+.18*u,-.2,.5+.49*sin(u*9))
    if plus and 23<t<26.5:
        u=ease((t-23)/3.5)
        bird(1406-566*u,56+263*u,1.28,.32,.43+.54*sin(t*10),True)
    if plus and t>18:
        for j in range(65):
            tx=(j*349.5+t*64)%1350;ty=(j*j*42.91-t*61)%767
            glow(tx,ty,8+j%5,'fff4a7',.87*ease((t-18)/4))
    rain(t,1-ease((t-19)/4))
    return Image.frombuffer('RGB',(w,h),surface.get_data(),'raw','BGRX',0,1).copy()
 return draw
