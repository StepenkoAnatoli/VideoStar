# Rue is a stylized biped. Solve the hinged limbs in design space before export.
box((0,1,-.19),(41,36,.38),'moss')
box((0,12,5),(72,1,36),'ink')
for i in range(23):
    x=rng.uniform(-13,13);y=rng.uniform(3.8,10)
    rod((x,y,-.3),(x+rng.uniform(-2,2),y,14),rng.uniform(.18,.76),'walnut')
    for j in range(2):egg((x+rng.uniform(-1,1),y,6.6+j*2),(2.3,1.65,1.84),'sea')
for i in range(30):
    x=rng.uniform(-10,10);y=rng.uniform(1.68,6);h=rng.uniform(.7,2.45)
    for k in [-1,0,1]:egg((x+k*.192,y,.29*h),(.228,.132,.64*h),'teal' if i%3 else 'mint',(0,k*.53,0))
    if i%2:egg((x,y,h),(.139,.139,.12),'peach')
for i in range(56):
    dot((rng.uniform(-10,10),rng.uniform(2.2,9),rng.uniform(.3,7)),rng.uniform(.013,.049),'lamp')
for x in [-4.4,4.2]:
    for i in range(3):
        p=x+i*.41;y=-.56+.38*i;h=.5+.34*i
        cyl((p,y,h*.5),.071,h,'linen')
        egg((p,y,h),(.432,.432,.246),'red')
        for j in range(5):egg((p+.29*cos(j*1.25),y+.29*sin(j*1.25),h+.18),(.064,.064,.038),'cream')
torso=pivot((0,0,0),'Torso')
pin(torso,egg((0,0,0),(.608,.53,.739),'coat'),egg((0,.47,-.305),(.3,.284,.282),'cream'),
    egg((0,-.005,.47),(.672,.614,.201),'wine'),egg((0,-.525,.304),(.202,.124,.214),'red'))
for z in [-.063,-.312]:pin(torso,egg((0,-.529,z),(.057,.04,.057),'gold'))
head=pivot((0,0,0),'Head')
pin(head,egg((0,0,0),(.847,.742,.797),'honey'),egg((0,-.61,-.172),(.51,.222,.315),'cream'),
    egg((0,-.85,-.066),(.148,.081,.091),'black'))
mouth=move(egg((0,-.827,-.28),(.113,.035,.041),'wine'),'Rue mouth')
pin(head,mouth)
ears=[];eyes=[];legs=[];arms=[]
def limb(prefix,k,length):
    pieces=[move(egg((0,0,0),(.137,.135,.5*length+.05),k),prefix+' '+n) for n in ('upper','lower')]
    return pieces
for h in [-1,1]:
    ear=pivot((h*.344,0,.431),'Ear')
    pin(ear,egg((h*.344,0,1.115),(.268,.186,.884),'honey'),egg((h*.344,-.155,1.153),(.159,.069,.684),'peach'))
    pin(head,ear);ears.append(ear)
    eye=pivot((h*.352,-.649,.081),'Eye')
    iris=move(egg((h*.352,-.704,.081),(.116,.072,.174),'black'),'Pupil')
    pin(eye,egg((h*.352,-.649,.081),(.153,.097,.21),'ivory'),iris,
        egg((h*.318,-.775,.153),(.041,.027,.047),'white'))
    brow=move(egg((h*.37,-.588,.348),(.147,.052,.034),'walnut'))
    pin(head,eye,brow,egg((h*.556,-.559,-.169),(.13,.047,.074),'peach'))
    eyes.append((eye,iris,brow))
    legs.append((limb('Leg','walnut',.52),move(egg((0,0,0),(.225,.382,.173),'honey'),'Foot')))
    arms.append((limb('Arm','coat',.58),move(egg((0,0,0),(.195,.24,.145),'cream'),'Palm')))
beacon=pivot((0,0,0),'Pip')
bulb=move(egg((0,0,0),(.192,.168,.239),'lamp'),'Signal')
pin(beacon,bulb,egg((0,-.04,.174),(.199,.181,.182),'ink'))
wings=[]
for h in [-1,1]:
    w=pivot((0,.048,.083),'Wing')
    pin(w,egg((h*.254,.048,.122),(.269,.062,.114),'mint'))
    pin(beacon,w,egg((h*.077,-.212,.19),(.029,.024,.048),'lamp'));wings.append(w)
jaw=move(egg((0,-.222,.111),(.041,.022,.016),'peach'),'Pip mouth')
pin(beacon,jaw)
if revised:
    for j in range(40):
        x=rng.uniform(-5.7,5.7);y=rng.uniform(.83,2.14)
        for k in [-1,1]:
            egg((x+.09*k,y,.207),(.087,.052,rng.uniform(.262,.51)),rng.choice(['teal','moss','mint']),(0,k*.43,0))
    for j in range(39):
        x=rng.uniform(-4.1,4.1);y=rng.uniform(-2.5,-.95)
        egg((x,y,.006),(.113,.053,.013),rng.choice(['peach','gold','mint']),(0,0,rng.uniform(0,pi)))
family=[]
for i in range(9):
    o=pivot((0,0,0),'Kin')
    pin(o,egg((0,0,0),(.128,.117,.157),'lamp'),egg((0,0,.103),(.11,.11,.116),'ink'))
    for h in [-1,1]:pin(o,egg((h*.16,.03,.072),(.182,.048,.059),'mint',(0,-h*.41,0)))
    family.append(o)
def solve(parts,a,b,pole,r):
    v=b-a;n=v.normalized()
    tangent=Vector(pole);tangent=(tangent-n*tangent.dot(n)).normalized()
    assert v.length<2*r,(a,b,v.length)
    mid=(a+b)*.5+tangent*sqrt(r*r-v.length_squared*.25)
    for o,u,z in zip(parts,[a,mid],[mid,b]):
        o.location=loc((u+z)*.5);o.rotation_euler=(z-u).to_track_quat('Z','Y').to_euler()
def pose(t):
    e=lambda a,d:smooth(t,a,d)
    walk=max(0,min(6,(t-4.5)*2));step=min(5,int(walk));u=walk-step
    wt=sin(pi*u)**2
    x=-1.85+.51*walk
    lift=e(6.94,.86);flight=e(9.49,2.44);joy=e(10.1,1.8)
    body=Vector((x,0,1.438+.067*wt+.025*sin(3*t)-.1*beat(t,3.74,.91)))
    torso.location=loc(body);torso.rotation_euler=(.04,.076*sin(pi*walk),.34)
    nod=.21*beat(t,.13,1.61)+.16*beat(t,3.62,1.66)
    head.location=loc(body+Vector((0,0,1.046+.034*sin(t*3.5))))
    head.rotation_euler=(.17+nod-.37*lift+.046*sin(t*2),-.105*cos(2*t),.282+.25*joy+.075*sin(t*1.74))
    mouth.scale.z=.5+gap(t,takes,'Rue')*2.81
    for i,h in enumerate([-1,1]):
        swing=i==step%2
        lo=max(0,step-1);hi=min(step+1,6)
        fx=-1.85+.51*((lo+(hi-lo)*ease(u)) if swing else step)
        foot=Vector((fx+h*.24,-.147+h*.169,.173+(.253*wt if swing else 0)))
        parts,o=legs[i];o.location=loc(foot);o.rotation_euler.z=.62
        solve(parts,body+Vector((h*.24,0,-.466)),foot+Vector((0,.079,.033)),(.61,-1,0),.52)
        hand=body+Vector((.32+h*.223,-.752+h*.092,.048+.422*lift-.47*joy))
        pieces,palm=arms[i];palm.location=loc(hand)
        solve(pieces,body+Vector((h*.46,0,.261)),hand,(h*.54,0,-1),.58)
        ear=ears[i];ear.rotation_euler=(.126*sin(t*3-.6)-.17*nod+.143*sin(walk*pi-.71)*wt,h*(.27+.32*beat(t,2.48,2)+.078*sin(3*t+h)),0)
        eye,iris,brow=eyes[i]
        eye.scale.z=.063+.937*ease(min(abs(t-a) for a in [.93,3.79,5.61,7.19,9.39,11.09,13.81])/.113)
        iris.location.z=C*(-.039+.062*lift);iris.location.x=C*(.017+.011*joy)
        brow.rotation_euler.y=h*(.25-.48*beat(t,2.37,2))
    p=body+Vector((.32,-.75,.317+.422*lift+.031*sin(t*5)))
    p=p.lerp(Vector((2.66,-.21,3.82+.18*sin(t*4))),flight)
    p.z+=.54*beat(t,9.49,2.44)
    beacon.location=loc(p);jaw.scale.z=.47+gap(t,takes,'Pip')*2.7
    for i,w in enumerate(wings):w.rotation_euler.y=(2*i-1)*(.17+.51*sin(45*t))
    for i,o in enumerate(family):
        a=2*pi*i/9+t*.37;r=1.32+.26*sin(t+i)
        o.location=loc((2.73+r*cos(a)+6*(1-e(8.55,2.5)),.41+sin(i*7),3.86+r*sin(a)+.1*cos(t*4+i)))
    if revised:
        # Keep the light clear of the speaker. Reply after two beats of silence.
        ask=beat(t,8.26,.32)+beat(t,8.92,.32)
        reply=beat(t,9.82,.34)+beat(t,10.36,.34)
        bulb.scale=(.8+.95*ask,)*3
        raised=e(7.54,.78)
        p=body+Vector((.69+.18*raised,-.862,.272+.537*lift+.43*raised+.041*sin(t*5)))
        away=e(11.55,2.06)
        p=p.lerp(Vector((2.98,-.13,3.78+.12*sin(t*4))),away)
        p.z+=.39*beat(t,11.55,2.06)
        beacon.location=loc(p)
        head.rotation_euler.z=.49+.21*raised+.07*sin(t*2.55)
        head.rotation_euler.x=.21+nod-.17*lift-.254*away+.052*sin(4*t)
        for iris in [item[1] for item in eyes]:
            iris.location.x=C*(.026+.016*raised)
        for i,o in enumerate(family):
            a=2*pi*i/len(family)+.26*t;r=1.08+.244*sin(t+i)
            o.location=loc((3.12+r*cos(a)+4.86*(1-e(8.88,.92)),.63+.38*sin(i*7),3.91+r*sin(a)+.1*cos(t*4+i)))
            o.scale=(.65+.91*reply+.33*away,)*3
    j,f=section(t)
    shots=[((x+.22,-.47,2.12),2.69+.47*f,.25,.073,62),
           ((p.x,p.y,p.z+.05),1.51+.41*f,-.29+.37*f,.021,71),
           ((x+.26,-.22,2.09),4.3-.43*f,1.08-.59*f,.187,49),
           ((x+.42,-.43,2.89),3.29+.87*f,.21,-.12,57),
           ((p.x,p.y,p.z+.11),2.54+2.18*f,.28-.54*f,.13,52),
           ((2.02,.06,2.81),5.1+1.17*f,-.1+.71*f,.23,47)]
    if revised:
        shots=[((x+.31,-.46,2.27),2.98-.43*f,.047,.078,63),
           ((p.x-.04,-.77,p.z+.083),1.44+.41*f,.01-.28*f,.072,70),
           ((x+.31,-.27,2.15),4.29-.63*f,.68-.44*f,.124,49),
           ((p.x,-.82,p.z+.05),1.71+.52*f,.07,.034,68),
           ((p.x,-.83,p.z+.08),2.48-.68*f,-.14,.04,60),
           ((2.87,.08,3.5),4.37-.62*f,-.084,.085,51),
           ((1.61,-.61,2.54),2.781+.48*f,.16-.28*f,.06,68),
           ((2.19,.07,2.62),5.12+.67*f,-.28+.12*f,.163,49)]
    frame(*shots[j])
