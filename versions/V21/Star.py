# Night workbench. The smaller robot's brass light socket is empty.
for j in range(-10,11):box((j*1.43,0,-.14),(1.425,17,.28),'oak',.02)
box((0,8,5),(42,.5,24),'blue')
for j in range(62):
    dot((rng.uniform(-9,9),7.4,rng.uniform(1.8,10)),rng.uniform(.022,.078),'lamp')
disc((-2.74,7.2,6.79),1.34,.14,'lamp')
for x in [-6,6]:
    box((x,4.98,4),(3.44,.5,17),'room')
    for z in [1,4,7]:
        box((x,4.12,z),(3.6,1.48,.14),'walnut')
        for j in range(6):
            h=rng.uniform(1.29,2.41)
            box((x+(j-2.5)*.51,4.25,z+.07+h/2),(.48,1.03,h),rng.choice(['wine','sea','linen','moss','peach']))
for x in [-4.15,0,4.15]:box((x,4.7,5),(.14,.25,14),'walnut')
for z in [1.22,5.9,9.3]:box((0,4.7,z),(11,.28,.22),'walnut')
for j in range(10):
    x=(-1)**j*(3.81+rng.random()*2.84);y=rng.uniform(-.3,3)
    cyl((x,y,.21),.29,.42,'copper',n=6);cyl((x,y,.44),.125,.055,'gold')
for j in range(2):
    box((-3.64,1.72,.24+j*.48),(2.14,1.34,.48),['sea','wine'][j],.08,rot=(0,0,.23*j))
def robot(x,z,k,label,direction):
    small=direction==1
    r=.84 if small else 1.
    visor=.8*r
    body=box((x,0,z-1.28*r),(1.65*r,1.3*r,1.73*r),k,.38)
    for side in (-1,1):
        u=x+.48*side*r
        box((u,-.15,.226),(.73*r,1*r,.45),'ink',.19)
        box((u,-.15,.35),(.74*r,1.01*r,.161),k,.07)
        cyl((u,0,.66),.177,.65,'copper')
    cyl((x,0,z-.8*r),.43,.72,'gold')
    head=pivot((x,0,z),label+' head')
    pin(head,box((x,0,z),(2.4*r,1.7*r,1.84*r),k,.52),
        box((x,-.67*r,z),(2.12*r,.61*r,1.39*r),'gold',.30),
        box((x,-.76*r,z),(2.06*r,.56*r,1.31*r),'black',.27))
    eyes=[];brows=[]
    for side in [-1,1]:
        u=x+.471*r*side
        for offset,rad,h,col in [(1.18,.41,.21,'ink'),(1.31,.33,.12,'gold'),(1.4,.18,.11,k)]:
            pin(head,cyl((x+side*r*offset,0,z),rad*r,h*r,col,(0,pi/2,0)))
        eye=pivot((u,-1.046*r,z+.04),label+' eye')
        pin(eye,egg((u,-1.046*r,z+.04),(.118*r,.064,.186*r),'lamp' if small else 'sky'))
        pin(head,eye);eyes.append(eye)
        brow=move(box((u,-1.052*r,z+.379*r),(.31*r,.032,.044),'linen'))
        pin(head,brow);brows.append(brow)
        if small:pin(head,egg((u+side*.15,-1.036*r,z-.21),(.111,.032,.045),'red'))
    mouth=move(egg((x,-1.05*r,z-.244*r),(.20*r,.046,.051),'peach'),label+' mouth')
    pin(head,mouth)
    pin(head,cyl((x,0,z+1.08*r),.057,.46,'gold'),egg((x,0,z+1.36*r),(.146,.146,.146),'red' if small else 'teal'))
    home=(x,-.71,z-1.43*r)
    disc(home,.535*r,.16,'ink');ring((x,-.82,home[2]),.454*r,.059,'gold')
    for j in range(8):
        a=j*pi/4;dot((x+.465*r*sin(a),-.858,home[2]+.465*r*cos(a)),.041,'linen')
    outer=x-direction*.96*r
    rod((outer,0,home[2]+.38),(outer-direction*.2,-.18,home[2]-.32),.177,'walnut')
    egg((outer-direction*.2,-.23,home[2]-.42),(.24,.26,.29),k)
    shoulder=(x+direction*.805*r,-.06,home[2]+.46)
    egg(shoulder,(.26,.28,.26),'gold')
    links=[move(cyl((0,0,0),.127,1,'slate')),move(cyl((0,0,0),.148,1,'copper'))]
    joint=move(egg((0,0,0),(.19,.19,.19),'ink'))
    palm=move(egg((0,0,0),(.18,.18,.18),k),label+' palm')
    def animate(t,hand):
        e=lambda a,d:smooth(t,a,d)
        see=e(.78+.25*small,.41)-e(7.2,.53)+e(13.04,.64)
        look=1-see
        if revised:see+=.33*e(12.8,.78)
        sigh=beat(t,7.37 if small else 7.93,1.98)
        head.rotation_euler=(.254*look+.215*sigh+.045*sin(5*t+small),direction*(.107*sin(t*1.8)+.14*sigh),direction*(.14+.51*see+.054*sin(t*3.7)))
        head.location.z=C*(z+.051*sin(t*3+small)-.123*sigh+.063*beat(t,12.39,.81))
        if revised:
            lean=smooth(t,12.74,1.51)
            head.location.x=C*(x+direction*.105*lean)
            head.rotation_euler.y+=direction*.103*lean
        for j,(eye,brow) in enumerate(zip(eyes,brows)):
            blink=min(abs(t-a) for a in ([.91,3.72,6.11,7.8,10.88,13.39] if small else [1.42,4.03,6.95,8.65,11.77,14.39]))
            eye.scale.z=.078+.922*ease(blink/.117)
            eye.location.x=C*((j*2-1)*.471*r+direction*(.053+.064*see))
            eye.location.z=C*(.04-.073*look+.04*(1 if small else -1))
            brow.rotation_euler.y=(2*j-1)*(.36*sigh+.14*look-.13)
        gape=gap(t,takes,label)
        mouth.scale=(.67+.44*gape,1,.45+2.16*gape)
        elbow=Vector(shoulder).lerp(Vector(hand),.52)+Vector((direction*.32,-.44,-.35))
        link(links[0],shoulder,elbow);link(links[1],elbow,hand)
        palm.location=loc(hand);joint.location=loc(elbow)
    return animate,Vector((x,-1.05,home[2]))
pico,left=robot(-1.5,2.49,'amber','Pico',1)
vale,right=robot(1.41,3.066,'teal','Vale',-1)
gift=pivot(right,'Gift')
pin(gift,star(right,.453,'lamp'),cyl((right.x,right.y+.075,right.z),.419,.101,'gold',turn))
for sign in [-1,1]:
    pin(gift,box((right.x+.39*sign,right.y,right.z),(.205,.16,.127),'gold'))
dark=move(star(left,.376,'lamp'),'Spent light')
def pose(t):
    def e(a,d):return smooth(t,a,d)
    a=e(9.12,1.41);d=e(10.98,1.61)
    shared=Vector((0,-1.68,2.14))
    p=right.lerp(shared,a).lerp(left,d)
    p.z+=.116*(beat(t,9.12,1.41)+beat(t,10.98,1.61))
    gift.location=loc(p)
    dark.scale=(.002+.998*(1-e(.36,.31)),)*3
    # Rounded hand tips grip the two ends of the rigid brass crosspiece.
    hp=Vector((-.52,-.7,.88)).lerp(p+Vector((-.6725,0,0)),e(9.4,1.13)-e(12.63,.84))
    hv=Vector((.45,-.7,1.2)).lerp(p+Vector((.6725,0,0)),e(8.28,.77)-e(10.96,.79))
    pico(t,hp);vale(t,hv)
    j,f=section(t)
    options=[((-1.48,-.86,1.91),2.89-.35*f,.21,.11,66),
             ((1.15,-.58,2.52),3.94-.38*f,-.22,.07,56),
             ((-1.22,-.69,2.43),3.16,.48-.21*f,.04,64),
             ((.03,-.38,2.31),6.77-.44*f,-.24+.44*f,.13,44),
             ((-1.26,-.59,2.02),3.58-.59*f,.41,.1,67),
             ((.39,-1.21,2.03),4.31-.52*f,-.21+.27*f,.26,66),
             ((-.08,-.37,2.11),6.88+.48*f,.2-.32*f,.086,49)]
    if revised:
        options[5]=((.83*(1-f),-1.24,2.28),4.84-.8*f,-.27+.29*f,.12,61)
        options[6]=((-.54-.91*f,-1.03,1.95),4.6-.64*f,.24-.31*f,.17,62)
        options+= [((0,-.66,2.11),6.45-.39*f,-.135,.04,48),((0,-.63,2.03),6.56-.28*f,-.115+.154*f,.035,54)]
    frame(*options[j])
