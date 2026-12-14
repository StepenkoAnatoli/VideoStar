# A silent pastel comedy. One purchase is allowed. The next cannot fit.
box((0,0,-.23),(44,40,.46),'cloud')
for i in range(-10,11):
    box((i*1.35,5.31,4),(1.37,.17,22),'ivory' if i%2 else 'peach')
for x in (-4.5,4.5):
    box((x,2.11,2.25),(3,2.4,4.49),'teal',.32)
    box((x,2.11,4.49),(3.14,2.55,.22),'gold',.11)
    for j in range(3):
        cyl((x+.81*(j-1),2,5.24),.35,1.35,['red','sky','moss'][j])
        egg((x+.81*(j-1),2,5.94),(.36,.36,.21),'ivory')
for z,r,h,k in [(.18,2.13,.36,'sea'),(.39,2.046,.1,'gold'),(.47,1.95,.08,'white'),(.68,.5,.34,'gold')]:
    cyl((0,0,z),r,h,k,n=72)
for j in range(24):
    a=j*pi/12;egg((1.953*cos(a),1.953*sin(a),.48),(.1,.1,.086),'red' if j%2 else 'cloud')
b.ops.mesh.primitive_cone_add(vertices=48,radius1=.24*C,radius2=.93*C,depth=2.1*C,location=loc((0,0,1.78)))
end('amber',(0,0,0))
for i in range(12):
    z=.84+i*.17;r=.30+.05586*i
    ring((0,0,z),r,.027,'peach',(0,0,0))
for j in range(20):
    a=j*pi/10
    rod((.28*cos(a),.28*sin(a),.84),(.939*cos(a),.939*sin(a),2.83),.027,'peach')
cyl((0,0,2.74),1,.24,'gold')
disc((0,-.893,2.21),.494,.14,'red')
text('$3',(0,-.987,2.21),.486,'white')
def ice(k,face):
    group=pivot((0,0,0),'First' if face else 'Second')
    pin(group,egg((0,0,0),(1.26,1.22,1.21),k))
    for j in range(13):
        a=j*2*pi/13
        pin(group,egg((1.01*sin(a),1.01*cos(a),-.56),(.304,.319,.30),k))
    for j in range(33):
        a=rng.random()*6.28;el=rng.uniform(.36,1.24)
        pin(group,box((1.25*sin(a)*cos(el),1.228*cos(a)*cos(el),1.2*sin(el)),(.058,.166,.067),rng.choice(['red','wine','sky','gold','ivory']),.029,(el,0,-a)))
    eyes=[]
    for sign in [-1,1]:
        e=pivot((sign*.42,-1.14,.023),'Eye')
        pin(e,egg((sign*.42,-1.14,.023),(.106,.092,.19),'black'),dot((sign*.42-.041,-1.225,.106),.04,'white'))
        pin(group,e,egg((sign*.68,-1.011,-.17),(.151,.045,.073),'peach'))
        eyes.append(e)
    mouth=move(egg((0,-1.214,-.23),(.17,.052,.086),'wine'))
    pin(group,mouth)
    return group,eyes,mouth
one,eyes1,m1=ice('cloud',True)
two,eyes2,m2=ice('teal',False)
arm=pivot((0,0,0),'Dispenser')
for x in [-1,1]:
    pin(arm,box((x*1.33,0,.63),(.18,.52,1.92),'red'),box((x*1.143,0,-.213),(.49,.59,.19),'gold'))
pin(arm,cyl((0,0,1.54),1.57,.35,'wine'),cyl((0,0,3.81),.32,4.25,'gold'))
pin(arm,disc((0,-1.524,1.54),.608,.13,'ink'),text('$3',(0,-1.61,1.54),.57,'white'))
cherry=pivot((0,0,0),'Cherry')
pin(cherry,egg((0,0,0),(.33,.33,.34),'red'),rod((0,0,.22),(.34,0,.81),.038,'moss'),egg((.46,0,.67),(.29,.087,.12),'teal',(0,.44,0)))
for x in [-2.28,2.28]:
    cyl((x,.33,4.83),.091,9.66,'gold')
    for z in [2.7,5.81,8.4]:cyl((x,.33,z),.178,.27,'wine')
def pose(t):
    e=lambda a,d:smooth(t,a,d)
    hit=beat(t,3.26,.36)+.32*beat(t,3.69,.25)
    squash=1-.217*hit
    z=3.69-.86*(1-squash)
    if t<3.26:z+=3.85*(1-e(2.46,.8)**2)
    one.location=loc((0,0,z));one.scale=(1/sqrt(squash),1/sqrt(squash),squash)
    y=10.42-3.87*e(5.04,2.99)+.18*beat(t,8.03,.42)+4.22*e(9.49,1.48)
    arm.location=two.location=loc((6*e(9.49,1.48),0,y))
    one.rotation_euler.z=.18*sin(t*2.1)+.41*beat(t,9.47,1.44)
    two.rotation_euler.z=-.29*beat(t,8.11,1.35)
    for eyes,blink in [(eyes1,[1.14,3.27,5.83,9.09,12.34,14.49]),(eyes2,[6.78,8.21,9.45])]:
        for eye in eyes:eye.scale.z=.07+.93*ease(min(abs(t-q) for q in blink)/.109)
    m1.scale.z=.54+1.58*beat(t,7.01,3.28)+beat(t,12.05,1.1)
    m2.scale.z=1+1.46*beat(t,8.04,2.)
    h=10.45*(1-e(11.27,1.08)**2)+.43*beat(t,12.35,.45)+.095*beat(t,12.8,.24)
    cherry.location=loc((.15*beat(t,12.34,.79),0,5.24+h))
    cherry.rotation_euler.y=.14*sin(t*8)*(1-e(12.34,1.17))
    j,f=section(t)
    frame(*[((0,0,z),4.73-.66*f,.38-.59*f,.19,49),
            ((0,0,3.81+.73*(1-f)),5.64,-.13,.09,47),
            ((0,-.61,2.43),3.01+.76*f,-.31+.53*f,.02,62),
            ((0,-.08,5.77),6.69-.93*f,.41-.62*f,.01,45),
            ((4*e(9.49,1.48),0,y+.47),4.64,.235,-.14,54),
            ((0,0,4.65),4.25+.67*f,-.17+.31*f,.13,59),
            ((0,-.16,3.27),4.13+1.57*f,.13+.54*f,.15+.24*f,49)][j])
