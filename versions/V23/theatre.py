# Closing night. A stage and its reverse angle share one world.
for i in range(-10,11):box((i*1.02,0,-.11),(1.013,14,.22),'oak',.013)
box((0,6,5),(30,.45,15),'ink')
for i in range(-15,16):
    x=i*.56
    egg((x,4.54+.07*cos(i),4.4),(.43,.43,5.54),'wine' if i%2 else 'shadow')
    if i%3==0:rod((x,3.98,0),(x,3.98,9),.018,'gold')
for side in (-1,1):
    for k in range(4):egg((side*(3.93+.57*k),1.53,4),(.646,.78,5.63),'wine')
    for k in range(14):egg((side*3.47,.918,.31+.55*k),(.089,.085,.089),'lamp')
for k in range(18):dot((-5.1+.596*k,3.75,5.68+.04*(k-9)**2),.094,'lamp')
for k in range(7):
    for i in range(-5,6):
        if i==0:continue
        y=-4.91-k*1.38;x=1.24*i;z=.18+.295*k
        box((x,y,z),(1.121,.91,.292),'wine',.13)
        box((x,y-.42,z+.54),(1.127,.265,1.2),'wine',.13,rot=(.15,0,0))
        box((x+.559,y,z+.32),(.093,.87,.186),'gold')
    for side in [-1,1]:dot((side*.55,-4.88-k*1.38,.055+.27*k),.069,'lamp')
box((0,-15,6),(38,1,19),'ink')
for j in range(21):dot(((j-10)*.83,-14,5.3),.079,'lamp')
# Fluted ticket stand
X=1.37;Y=-.83
for z,r,h,k in [(.11,.66,.22,'gold'),(.617,.244,1.17,'walnut'),(1.21,.848,.154,'gold'),(1.32,.824,.08,'wine')]:
    cyl((X,Y,z),r,h,k)
# Iris. Tapered cheek, lower jaw and asymmetric silver wave.
A=-.79
for side in [-1,1]:
    egg((A+side*.22,-.07,.152),(.218,.401,.155),'black')
    cyl((A+side*.22,0,.553),.137,.74,'skin')
def profile(label,rows,k):
    pts=[];faces=[];n=48
    for i,(z,w,d,y) in enumerate(rows):
        for j in range(n):
            a=j*2*pi/n;pts.append((w*sin(a),y-d*cos(a),z))
            u=i*n+j;v=i*n+(j+1)%n
            if i:faces.append((u-n,v-n,v,u))
    return poly(label,pts,faces,k)
dress=profile('Velvet gown',[(.23,.92,.65,0),(.36,.91,.66,0),(.76,.761,.61,0),(1.5,.62,.48,0),(1.94,.442,.372,0),(2.28,.54,.456,-.025),(2.55,.669,.468,0),(2.73,.69,.393,0),(2.82,.44,.32,0),(2.91,.23,.229,0)],'coat')
dress.location=loc((A,0,0))
for z,r,k in [(.26,.908,'gold'),(1.91,.465,'gold'),(1.96,.457,'wine'),(2.83,.415,'gold')]:
    loop=ring((A,0,z),r,.036,k,(0,0,0));loop.scale.y=.77
cyl((A,0,2.98),.224,.762,'skin')
for j in range(15):
    a=(j-7)*.178
    egg((A+.54*sin(a),-.44*cos(a)-.014,2.704-.14*cos(a)),(.058,)*3,'ivory')
head=pivot((A,0,3.74),'Iris head')
face=egg((0,0,0),(.795,.718,.937),'skin');face.name='Iris face'
for v in face.data.vertices:
    x,y,z=v.co/C
    v.co.x*=1-.32*max(0,-z)**1.6
    v.co.y-=C*(.141*max(0,-z)+.036*exp(-((z+.26)/.22)**2))*max(0,-y)
def own(*pieces):
    for o in pieces:o.parent=head
own(face)
smile=shape(face,'Cheek lift',lambda x,y,z:(x,y-.049*exp(-((z+.264)/.16)**2)*abs(x)*2,z+.06*abs(x)*exp(-((z+.25)/.22)**2)))
jaw=shape(face,'Jaw',lambda x,y,z:(x,y,z-.074*max(0,-z-.28)))
own(egg((0,.19,.18),(.865,.708,.971),'hair'),egg((-.31,.509,.993),(.605,.567,.493),'hair'))
for j in range(9):
    a=(j-4)*.134
    own(egg((a,.03,.804+.136*cos(3*a)),(.237,.697,.214),'hair',(0,.44+.22*a,-.3)))
for j in range(6):
    path=[(-.77+.152*u,-.69+.016*(u-5)**2+.012*j,.44+.043*j+.05*u+.15*sin(u*.49)) for u in range(11)]
    own(tube('Silver lock',path,[.01]+[.046]*9+[.01],'hair'))
own(egg((0,-.677,-.055),(.107,.115,.237),'skin'),egg((0,-.772,-.195),(.145,.136,.109),'skin'))
for h in [-1,1]:own(egg((h*.067,-.864,-.24),(.026,.018,.014),'fur'))
eyes=[];jewels=[]
for h in [-1,1]:
    own(egg((h*.757,.017,-.045),(.147,.114,.257),'skin'),egg((h*.735,.044,.366),(.155,.423,.508),'hair',(0,-h*.23,0)))
    jewel=pivot((h*.799,-.046,-.222),'Earring')
    pin(jewel,egg((h*.799,-.046,-.222),(.076,)*3,'gold'),egg((h*.799,-.046,-.393),(.064,.06,.117),'ivory'))
    own(jewel);jewels.append(jewel)
    eye=pivot((h*.319,-.644,.05),'Lids')
    def add(o):o.parent=eye
    add(egg((0,0,0),(.199,.107,.209),'ivory'))
    gaze=pivot((0,0,0),'Gaze');gaze.parent=eye
    for p,d,k in [((0,-.088,0),(.13,.059,.17),'walnut'),((0,-.122,.003),(.093,.052,.134),'black'),((-.04,-.17,.062),(.035,.021,.039),'white'),((.052,-.163,-.038),(.012,.012,.012),'ivory')]:
        o=egg(p,d,k);o.parent=gaze
    add(tube('Eyeliner',[(h*(u-.5)*.447,-.059,.188-.504*(u-.49)**2+.044*u) for u in np.linspace(0,1,11)],.021,'black'))
    brow=move(tube('Brow',[(h*(u-.5)*.36,0,.043*sin(pi*u)) for u in np.linspace(0,1,9)],[.025,.038,.04,.04,.037,.031,.023,.017,.006],'shadow'))
    brow.location=loc((h*.342,-.617,.343))
    own(brow,eye);eyes.append((eye,gaze,brow))
    for j in range(4):
        x=h*(.344+.048*j);z=-.205+.027*(j%2)
        own(egg((x,-.654+j*.035,z),(.015,.018,.014),'fur'))
lips=move(egg((0,-.706,-.423),(.224,.044,.076),'lip'),'Lips')
mouth=move(egg((0,-.739,-.423),(.183,.029,.052),'ink'),'Iris mouth')
own(lips,mouth)
curves=[shape(o,'Upturned corners',lambda x,y,z:(x,y,z+1.62*x*x)) for o in [lips,mouth]]
# Expressive palms, cuffed sleeves and individually layered fingers.
arms=[]
for h in [-1,1]:
    upper=move(egg((0,0,0),(.216,.203,.393),'coat'))
    lower=move(egg((0,0,0),(.144,.154,.403),'coat'))
    palm=pivot((0,0,0),'Hand')
    pin(palm,egg((0,0,0),(.122,.098,.176),'skin'),egg((-.116*h,-.04,-.042),(.062,.063,.112),'skin',(0,h*.42,0)))
    for j in range(4):pin(palm,egg(((j-1.5)*.054,-.02,-.148),(.036,.052,.117-.012*abs(j-1)),'skin'))
    arms.append((upper,lower,palm))
# Pip wears a little woven red scarf.
mouse=pivot((X,Y,1.36),'Pip')
def small(*pieces):
    for o in pieces:o.parent=mouse
small(egg((0,0,.326),(.262,.216,.308),'fur'),egg((0,-.085,.535),(.284,.217,.103),'wine'))
mhead=pivot((0,-.034,.8),'Pip head');small(mhead)
def tiny(*pieces):
    for o in pieces:o.parent=mhead
tiny(egg((0,0,0),(.391,.341,.351),'fur'),egg((0,-.271,-.077),(.177,.18,.143),'linen'),egg((0,-.437,-.051),(.078,.065,.061),'black'))
meyes=[]
for h in [-1,1]:
    tiny(egg((h*.31,0,.25),(.214,.111,.208),'fur'),egg((h*.31,-.068,.25),(.156,.062,.157),'rose'))
    small(egg((h*.133,-.122,.079),(.128,.204,.08),'fur'))
    eye=pivot((h*.166,-.298,.044),'Pip lid')
    pin(eye,egg((h*.166,-.298,.044),(.065,.057,.095),'black'),egg((h*.166-.012,-.353,.08),(.021,.015,.023),'white'))
    tiny(eye);meyes.append(eye)
    for z in [-.141,-.11,-.077]:tiny(rod((h*.1,-.362,z),(h*.437,-.39,z*2+.103),.005,'ivory'))
mjaw=move(egg((0,-.421,-.163),(.057,.031,.026),'ink'),'Pip mouth');tiny(mjaw)
small(tube('Tail',[(0,.12,.21),(.256,.252,.096),(.471,.214,.027),(.611,.03,.044),(.577,-.16,.126)],.028,'rose'))
button=pivot((X,Y-.419,1.67),'Button')
pin(button,disc((X,Y-.419,1.67),.248,.077,'gold'),ring((X,Y-.461,1.67),.201,.018,'copper'))
for h in [-1,1]:
    pin(button,egg((X+h*.23,Y-.439,1.67),(.072,.069,.073),'fur'))
    for v in [-1,1]:pin(button,disc((X+h*.056,Y-.461,1.67+v*.056),.031,.009,'walnut'))
beacon=button
from timeline import melody
def pose(t):
    def e(a,d):return smooth(t,a,d)
    j,f=section(t)
    notes={actor:sum(beat(t,a,d) for k,a,d,hz in melody() if k==actor) if revised else 0 for actor in ['Iris','Pip']}
    turnto=e(4.04 if revised else 4.48,.81)
    openup=e(7.69 if revised else 8.52,1.52)
    hope=beat(t,4.58,2.43)
    sigh=beat(t,1.1,3.61)
    dip=beat(t,11.95,2.84)
    nod=.18*sigh+.065*sin(t*2.3)+.23*turnto+.162*dip
    if revised:
        nod-=.089*notes["Iris"]+.135*e(12.48,.55)
    head.rotation_euler=(nod,.09*cos(t*1.74)-.137*openup,.064+.66*turnto-.18*openup+.042*sin(t*2))
    head.location.z=C*(3.74+.034*sin(t*3)-.093*sigh-.097*dip)
    gape=gap(t,takes,'Iris')+.96*notes['Iris']
    smile.value=openup;jaw.value=gape
    for key in curves:key.value=openup
    for o in [lips,mouth]:
        o.scale=(.81+.36*openup-.12*gape,1,(.48 if o==lips else .052)+1.29*gape)
        o.location.z=C*(-.416-.035*gape)
    for i,(eye,gaze,brow) in enumerate(eyes):
        h=2*i-1
        blink=min(abs(t-a) for a in [1.44,3.63,4.64,6.97,9.69,11.77,13.59])
        eye.scale.z=(.047+.953*ease(blink/.13))*(1-.16*openup-.26*sigh+.081*hope)
        gaze.location=loc((.053*e(4.36,.132)-.039*e(4.7,.44)+.018*sin(t*3),0,-.044*sigh-.04*turnto+.016*openup))
        brow.rotation_euler.y=h*(.32*sigh-.265*hope+.106*openup)
        brow.location.z=C*(.328+.105*hope+.036*h*beat(t,6.4,1.5)+.011*sin(2*t))
        jewels[i].rotation_euler.y=.152*sin(6*t+.53*i)*(.42+hope+dip)
        a,l,palm=arms[i];start=Vector((A+h*.591,0,2.619))
        gesture=beat(t,9.51,5.49)
        end=Vector((A+h*(.75+.53*gesture),-.43-.47*gesture,1.434+.911*gesture+.067*cos(t*2.5)))
        v=end-start;w=v.normalized();pole=Vector((h*.47,-.46,-.63));pole=(pole-w*pole.dot(w)).normalized()
        joint=(start+end)*.5+pole*sqrt(max(0,.683**2-v.length_squared*.25))
        for part,u,r in [(a,start,joint),(l,joint,end)]:
            part.location=loc((u+r)/2);part.rotation_euler=(r-u).to_track_quat('Z','Y').to_euler()
        palm.location=loc(end);palm.rotation_euler=(gesture*.9,-h*gesture*1.14,0)
    mg=gap(t,takes,'Pip')+.65*notes['Pip']
    mhead.rotation_euler=(-.153-.14*turnto,.108*sin(3*t),-.214-.357*turnto)
    mhead.location.z=C*(.8+.027*sin(4*t)+.056*mg)
    mjaw.scale.z=.13+2.09*mg
    for o in meyes:o.scale.z=.039+.961*ease(min(abs(t-a) for a in [5.31,7.87,9.13,12,14])/.108)
    button.location.z=C*(1.661+.267*e(6.83 if revised else 7.88,.49)-.145*e(9.74,.64)+.019*sin(4*t))
    button.rotation_euler=(.053*sin(t*4),.106*sin(t*3),-.182)
    shots=[((A,-.42,3.72),2.79-.48*f,.31-.39*f,.075,63),
        ((0,-8,.94),6.77-1.38*f,pi-.12+.226*f,.18,42),
        ((X,-1.05,2.03),1.92-.47*f,-.62+.37*f,.04,62),
        ((A,-.46,3.68),2.27,.91-.47*f,-.15,71),
        ((X,-1.18,2.08),1.54-.26*f,-.12-.22*f,.107,66),
        ((A,-.27,3.44),2.95+.33*f,.59,-.064,52),
        ((.18,-.3,2.54),4.49+1.17*f,-.19+.46*f,.141,44)]
    if revised:
        button.rotation_euler.y+=.18*notes['Pip']
        # A held reverse shot from the stage lip, with a clear view of the aisle.
        shots=[((A,-.42,3.66),2.47-.415*f,.32-.25*f,.081,68),
               ((0,-8,.93),4.86-.61*f,pi-.046+.06*f,.199,34),
               ((X,-1.14,2.01),1.994-.46*f,-.62+.32*f,.078,61),
               ((A,-.41,3.61),2.01+.27*f,.661-.31*f,-.116,66),
               ((X,-1.09,1.986),1.191+.31*f,-.23-.28*f,.077,66),
               ((A,-.31,3.41),2.66-.31*f,.67,.021,55),
               ((X,-1.13,2.23),1.39-.205*f,-.37+.12*f,.031,67),
               ((A,-.32,3.59),2.25+.29*f,.34-.18*f,-.045,63),
               ((.18,-.21,2.79),4.13+.93*f,-.092+.34*f,.136,49)]
    frame(*shots[j])
