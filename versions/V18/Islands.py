exec((root/'pilot.py').read_text())
def create():
    s.world.color=(.52,.71,.97)
    target=json.loads((root/'work/direct.json').read_text()) if revised else {}
    start=set(s.objects)
    act,objects,rig=pilot()
    # Hand-built sky ferry with copper hoops and separate cell seams.
    box((0,0,-.126),(6.75,3.29,.252),'oak',.122)
    for z,w,h,k in [(-.28,6.96,.16,'gold'),(-.62,6.42,.66,'teal'),(-.96,5.88,.16,'copper'),(-1.16,5.06,.26,'ink')]:
        box((0,0,z),(w,3.08,h),k,.116)
    for j in range(-4,5):
        disc(j*.686,-1.568,-.619,.225,.084,'gold')
        disc(j*.686,-1.625,-.619,.151,.057,'lamp')
    for u in [-3.14,3.14]:
        for y in [-1.18,1.18]:
            cyl((u,y,3.35),.041,6.7,'gold')
            cyl((u,y,.36),.099,.72,'copper')
            cyl((u,y,5.65),.076,.39,'copper')
    egg((0,.18,7.59),(4.55,2.64,2.21),'wine')
    for k in range(-4,5):
        x=k*.95
        r=sqrt(1-(x/4.59)**2)
        egg((x,.18,7.59),(.82,2.719*r,2.289*r),'linen' if k%2==0 else 'red')
    for x in [-3.23,3.23]:
        box((x,0,5.52),(.13,2.76,.146),'gold')
        cyl((x,0,5.96),.086,.95,'copper')
    cyl((1.48,0,5.627),.074,.716,"copper")
    box((1.48,0,5.281),(1.04,.85,.188),"gold",.042)
    pennant=ribbon()
    cloth=[box((0,0,0),(.194,.044,.42-i*.033),'red' if i<6 else 'gold') for i in range(8)]
    moving.extend(cloth)
    if revised:
        # Copper roof struts and a striped apron above the gondola.
        for side in (-1,1):
            for j in range(6):
                x=side*(.32+j*.54)
                box((x,-1.49,-.62),(.061,.188,.68),'gold',.018)
            cyl((side*3.14,-1.18,4.63),.109,.41,'lamp')
        for x in [-1.03,-.34,.34,1.03]:box((x,-1.63,-1.16),(.413,.18,.088),'gold')
    ship=pivot((0,0,0),'Aerostat')
    for o in set(s.objects)-start:
        if not o.parent and o!=ship:o.parent=ship
    rng=np.random.default_rng(82)
    box((0,23,3),(94,.21,75),'sky')
    for j in range(17):
        x,y,z=rng.uniform(-14,14),rng.uniform(7,17),rng.uniform(-8,10)
        for k in range(4):egg((x+k*.91,y,z),(.97,1.35,rng.uniform(.58,1.36)),'cloud')
    for x,y,z,r in [(-5.6,5,2.3,1.65),(5.6,5.4,1.38,1.92),(-1,10,4.42,1.31),(2.07,6,-3,1.26),(-5,5,-4.02,1.45)]:
        egg((x,y,z),(r,r,.46),'moss')
        for k in range(5):cyl((x,y,z-.44-.3*k),r*(.88-.136*k),.42,'brass' if k%3 else 'walnut',n=9)
        for k in range(3):
            u=x+.65*(k-1)
            cyl((u,y,z+.65),.071,.76,'walnut')
            egg((u,y,z+1+.28*(k%2)),(.366,.376,.77),'teal' if k%2 else 'moss')
        box((x-.54,y-.62,z+.67),(.52,.57,.69),'ivory')
        box((x-.54,y-.62,z+1.04),(.52,.73,.52),'red',.05,(0,.785,0))
    if revised:
        sun=disc(6.9,15.2,7.2,2.34,.24,'lamp')
        # A second ferry is already leaving the dock, giving the refusal a cost.
        fleet=pivot((0,0,0),'Outbound')
        for x in [-.66,0,.66]:
            attach(fleet,egg((x,0,0),(.769,.92,.96),'linen' if x==0 else 'wine'))
        attach(fleet,box((0,0,-1.44),(1.69,.75,.45),'copper'))
        for side in [-1,1]:attach(fleet,cyl((side*.61,0,-.98),.037,.8,'gold'))
    def pose(t):
        act(t);j=shot(t)
        e=lambda a,d:ease((t-a)/d)
        dt=max(0,t-5.75)
        ship.location.z=C*(.129*sin(2.5*t)-.61*e(5.74,.5)-.32*exp(-2.5*dt)*sin(11*dt))
        ship.rotation_euler.y=.033*sin(t*2.16)+.129*exp(-1.4*dt)*sin(9*dt)
        for o,a,h in zip(cloth,pennant[round(t*24)],pennant[round(t*24)][1:]):
            u,v=(a+h)*.5
            o.location=loc((3.14+u,-1.14,4.97+v))
            o.rotation_euler.y=-atan2(*(h-a)[::-1])
            o.scale.x=hypot(*(h-a))/.19
        if j==0:camera((0,-.16,3.65),-.59+.38*e(0,2.25),.16,19.4-3*e(0,2.25),44)
        elif j==1:camera((-.97,-.68,3.14),.79-.39*e(2.25,2.5),-.056,11.7,58)
        elif j==2:camera((1.48,-.92,1.85+ship.location.z/C),-.31+.36*e(4.75,2.75),.087,11.2,77)
        elif j==3:camera((-.91,-.84,2.7),.18+.43*e(7.5,2),-.104,10.39,65)
        elif j==4:camera((.027,0,1.98),.36-.42*e(9.5,2),.18,14.78,48)
        else:camera((0,0,3.22),-.04-.49*e(11.5,3.5),.067,16.6+7*e(11.5,3.5),43)
        if revised:
            fleet.location=loc((-7.4+12.88*e(7.2,7.8),5.18,2.12+2.18*e(10.4,4.5)+.15*sin(2*t)))
            if j==0:camera((.15,-.11,2.81),-.51+.51*e(0,2.25),.19,16.84-3*e(0,2.25),48)
            if j==1:
                camera((-1.03,-.68,3.23),.78-.48*e(2.25,2.5),-.038,10.95,68)
                cam.data.dof.focus_distance+=C*.59*(1-e(2.37,.78))
            if j==2:cam.data.lens=target['lens']
            if j==3:camera((-.96,-.85,2.97),.28+.25*e(7.5,2),.049,10.82-.59*e(7.5,2),71)
            if j==4:camera((.08,-.26,1.98),.28-.19*e(9.5,2),.161,14.29,49)
            if j==5:
                camera((-.34,0,2.42+1.07*e(12.15,2.85)),.27-.64*e(11.5,3.5),.08,14.68+6.94*e(11.83,3.17),46)
                cam.data.dof.focus_distance+=0  # Hold on the ferry.
    return pose
