# A fictional skeleton-backed watch, dial faces -Y.
center=Vector((0,0,2.8))
for sign in [-1,1]:
    for i in range(12):
        z=2.8+sign*(2.27+.346*i)
        box((0,.12,z),(1.77,.33,.337),'sea',.065)
        box((0,-.06,z),(.77,.121,.317),'gold',.046)
        for side in [-1,1]:box((side*.74,-.07,z),(.16,.087,.276),'ink',.028)
    for x in [-.91,.91]:box((x,0,2.8+sign*2),( .29,.48,.94),'copper',.107)
disc(center,2.14,.57,'gold')
disc((0,-.296,2.8),2.043,.076,'ink')
for r,w,k in [(2.06,.093,'copper'),(1.946,.031,'gold'),(1.55,.012,'gold'),(1.28,.009,'sea')]:
    ring((0,-.358,2.8),r,w,k)
for i in range(60):
    a=i*pi/30
    def dial(r):return (r*sin(a),-.387,2.8+r*cos(a))
    box(dial(1.759 if i%5 else 1.706),(.035 if i%5 else .104,.063,.09 if i%5 else .289),'gold',.014,(0,a,0))
    if i%5==0:dot(dial(1.882),.037,'lamp')
text('C O R A L',(0,-.35,3.51),.231,'gold')
text('Nº  01',(0,-.35,2.094),.18,'copper')
for i in range(4):cyl((2.15+.071*i,0,2.8),.214,.067,'gold' if i%2 else 'copper',(0,pi/2,0))
hands=[]
for i,(length,w,k) in enumerate([(1.156,.148,'gold'),(1.53,.088,'gold'),(1.842,.038,'copper')]):
    o=pivot(center,'Hand')
    pin(o,box((0,-.46-i*.084,2.8+.5*length-.21),(w,.061,length+.42),k))
    hands.append(o)
disc((0,-.736,2.8),.141,.154,'gold');disc((0,-.822,2.8),.074,.039,'copper')
disc((0,.303,2.8),1.951,.035,'black');ring((0,.39,2.8),1.98,.098,'gold')
gears=[]
for i,(x,z,r,n) in enumerate([(-.52,2.8,.88,32),(.856,2.8,.495,18),(.856,3.901,.605,22),(.856,1.699,.605,22)]):
    g=pivot((x,.419,z),'Drive');gears.append((g,n))
    k='copper' if i%2 else 'gold'
    pin(g,ring((x,.419,z),r-.085,.062,k),disc((x,.419,z),.146,.245,k))
    for j in range(n):
        a=2*pi*j/n
        pin(g,box((x+r*sin(a),.419,z+r*cos(a)),(.077,.109,.14),k,.012,(0,a,0)))
    for j in range(6):
        a=pi*j/3
        pin(g,box((x+.5*r*sin(a),.419,z+.5*r*cos(a)),(.081,.116,r-.132),k,.014,(0,a,0)))
    disc((x,.574,z),.094,.077,'wine')
for i in range(16):
    a=i*pi/8
    disc((1.799*sin(a),.351,2.8+1.799*cos(a)),.055,.12,'copper')
for i in range(54):
    a=rng.uniform(0,2*pi)
    dot((9*cos(a),9*sin(a),rng.uniform(-6,12)),.073,'lamp')
def pose(t):
    for o,v in zip(hands,[-.98+t*pi/21600,1.04+t*pi/1800,2.09+t*pi/30]):o.rotation_euler.y=v
    for i,(o,n) in enumerate(gears):o.rotation_euler.y=(1 if i!=1 else -1)*t*13/n+(pi/n if i==1 else 0)
    j,f=section(t)
    frame(*[((.12,-.46,2.91),2.58+f*1.85,-.82+.67*f,.22,58),
            ((0,-.31,2.88),4.97+.39*f,.18+.67*f,.18-.24*f,53),
            ((-.44,.44,2.8),2.99-.69*f,pi-.65+.64*f,-.22,69),
            ((.86,.48,3.21),1.84+.49*f,pi+.36-.73*f,.18,61),
            ((0,0,2.8),5.6,pi-3.14*ease(f),.38-.54*f,55),
            ((0,-.35,3.63),2.76+.76*f,-.33+.32*f,.24,73),
            ((0,0,2.8),5.03+.43*f,.31-.35*f,.14-.13*f,54)][j])
