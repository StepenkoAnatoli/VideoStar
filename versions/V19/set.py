import random
rng=random.Random(19)
pip=actor(-1.79,0);moss=actor(1.79,1)
def ring(p,r,h,k):
    b.ops.mesh.primitive_torus_add(major_radius=C*r,minor_radius=C*h,location=loc(p),major_segments=80)
    return end(k,turn,0,True)
def disc(p,r,d,k):return cyl(p,r,d,k,turn)
box((0,0,-.12),(24,16,.24),'oak')
box((0,-2.08,.72),(14,1.36,1.44),'walnut' if style=='Wish' else 'room')
box((0,-2.08,1.46),(14,1.55,.12),'gold')
box((0,-2.08,1.57),(14,1.59,.1),'oak' if style=='Wish' else 'slate')
for j in range(-8,9):
    box((j*.75,-2.8,.67),(.07,.12,1.36),'gold')
box((0,7.8,4),(44,.3,28),dict(Wish='wine',Reef='room',Comet='black')[style])
def make(o,p):attach(p,o)
if style=='Wish':
    for z in [1,3.75,6.5,9.25]:
        box((0,4.5,z),(22,1,.21),'oak')
        for j in range(-6,7):
            x=j*1.52
            cyl((x,4.5,z+.8),.57,1.37,rng.choice(['copper','sea','linen','peach']))
            cyl((x,4.5,z+1.54),.59,.15,'gold')
            disc((x,3.93,z+.85),.3,.04,'ivory')
    for j in range(-8,9):
        egg((j*.92,2.4,5.33+.031*j*j),(.125,.125,.125),'lamp')
        box((j*.92,2.45,5.51+.031*j*j),(.94,.044,.044),'walnut',.01,(0,-.067*j,0))
    cake=pivot((4.77,-2.05,1.62),'Birthday slide')
    for z,r,h,k in [(.06,.74,.12,'ivory'),(.22,.568,.2,'walnut'),(.36,.57,.08,'cloud'),(.5,.57,.2,'walnut'),(.65,.598,.12,'ivory'),(.93,.061,.51,'red')]:
        make(cyl((4.77,-2.05,1.62+z),r,h,k),cake)
    for i in range(8):
        a=i*pi/4
        make(egg((4.77+.45*sin(a),-2.05+.45*cos(a),2.368),(.104,.104,.13),'red'),cake)
    flame=egg((4.77,-2.05,2.97),(.083,.083,.182),'lamp');make(flame,cake);moving.append(flame)
else:
    for r,h,k in [(4.73,.35,'ink'),(4.45,.125,'gold'),(4.24,.09,'copper')]:ring((0,3.2,4.2),r,h,k)
    for i in range(32):
        a=i*pi/16;disc((4.77*sin(a),2.86,4.2+4.77*cos(a)),.087,.08,'gold')
    for j in range(74):
        x=rng.uniform(-8,8);z=rng.uniform(.4,10)
        disc((x,6,z),rng.uniform(.018,.071),.05,rng.choice(['sky','lamp','white']))
    visitor=pivot((0,3.74,5.24),'Visitor')
    if style=='Reef':
        for a in [-1,1]:
            make(egg((a*.91,3.74,5.38),(.47,.12,.24),'amber',(0,a*.46,0)),visitor)
        make(egg((0,3.74,5.24),(.94,.67,.73),'orange'),visitor)
        for a in [-1,1]:
            make(egg((a*.32,3.16,5.31),(.22,.16,.25),'ivory'),visitor)
            make(egg((a*.32,3.02,5.31),(.11,.09,.145),'ink'),visitor)
        make(egg((0,3.03,5.02),(.18,.11,.083),'wine'),visitor)
    else:
        for j in range(25):
            r=.35*exp(-j*.12)
            make(egg((-j*.16,3.74,5.24+j*.088),(r*1.48,r,r),'lamp' if j<5 else 'amber'),visitor)
        disc((-2.52,6.5,6.84),.92,.07,'linen')
for o in list(s.objects):
    if o.type=="MESH" and -3<o.location.y/C<-1.39 and not o.parent and o.location.z/C<1.7:o.location.z-=.39*C
register=pivot((0,-2.1,1.62),'Fare meter')
for z,d,k in [(.51,(3.09,.84,1.02),'gold'),(.51,(2.94,.91,.9),'ink')]:
    make(box((0,-2.1,1.62+z),d,k,.13),register)
labels=[]
for j,(word,k) in enumerate([('6¢','linen'),('+5¢','sky'),('11¢','amber'),('STOP','red')]):
    o=text(word,(0,-2.58,2.14),.62 if j<3 else .52,k)
    make(o,register);labels.append(o);moving.append(o)
for x in [-1.24,1.24]:
    make(disc((x,-2.58,2.14),.11,.065,'lamp'),register)
def pose(t):
    pip(t);moss(t)
    def e(a,d):return ease((t-a)/d)
    drop=e(11.53,.91)
    register.location.z=C*1.23
    register.location.x=C*(-6.34*drop)
    turn=sum(e(a,.31) for a in (5.74,7.18,8.94))
    for j,label in enumerate(labels):
        q=max(0,1-abs(turn-j)*2)
        label.scale.y=max(.005,q)
        label.location.y=C*(-.48+.11*(1-ease(q*5)))
    if style=='Wish':
        cake.location.z=C*1.23
        cake.location.x=C*(4.77-4.77*e(12.36,1.57));
        if revised:
            dt=max(0,t-13.93)
            cake.location.x+=C*.093*sin(dt*19)*exp(-7*dt)
        flame.scale.z=1+.13*sin(t*24)
    elif style=='Reef':
        visitor.location.x=C*(-6+6*e(12.25,1.66));visitor.location.z=C*(5.87+.19*sin(t*4))
    else:
        visitor.location.x=C*(-2.2+.84*t-12*e(10.6,1.74));visitor.location.z=C*(6.38-.086*t+.92*e(11,1.5))
    i=round(t*24);j=sum(i>=k for k in cuts)-1
    f=(i-cuts[j])/(cuts[j+1]-cuts[j])
    # Stay on the audience side. Leave space in the direction of each gaze.
    shots=[(0,-.9,3.28,-.1+.16*f,.058,15.9-f,48),
           (1.56,-.82,3.23,-.16,.03,10.2-.42*f,60),
           (-1.53,-.87,3.15,.16,.057,10.1-.61*f,60),
           (.016,-2.69,2.11,.13-.21*f,.105,10.4-.61*f,62),
           (-1.43,-.95,3.28,.17,0,8.82-.44*f,59),
           (0,-2.7,2.23,-.06,.08,10.42+.61*f,63),
           (-1.52,-.96,3.31,.19,.025,9.5+.61*f,63),
           (0,-.54,3.29,.11-.18*f,.04,15.15+2.05*f,48)]
    if revised:
        shots[0]=(0,-.7,3.15,-.19+.15*f,.05,15.74-.79*f,48)
        shots[1]=(1.65,-.92,3.47,-.06,.04,9.61-.48*f,72)
        shots[2]=(-1.57,-.93,3.41,.065,.046,9.57-.66*f,71)
        shots[4]=(0,-2.08,2.61,.073-.15*f,.018,11.72-.44*f,68)
        shots[5]=(0,-1.78,2.68,-.13+.2*f,.04,12.11+f,59)
        shots[6]=(-1.52,-.93,3.39,.061,.03,9.03-.36*f,70)
        shots[7]=(0,-.98,2.72,.085-.16*f,.067,15.21-.64*f,48)
        if i>=336:
            u=(i-336)/23
            shots[7]=(0,-2.18,1.98,.23-.36*u,.27,8.01-.64*u,71)
    if style=='Reef':
        shots[0]=(0,-.45,3.47,.15-.18*f,-.085,17.2-f,48)
        shots[5]=(.15,-2.4,2.22,.21-.19*f,.22,11.4+f,61)
    if style=='Comet':
        shots[0]=(.12,-.16,3.66,-.17+.21*f,-.13,18.48-1.99*f,48)
        shots[7]=(0,-.43,3.71,-.05+.1*f,-.15,15.11+3*f,48)
    x,y,z,a,beta,d,l=shots[j]
    camera((x,y,z),a,beta,d,l)
