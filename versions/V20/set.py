import random
rng=random.Random(2020)
pip=actor(-1.72,0);moss=actor(1.72,1)
def ring(p,r,h,k,rot=turn):
    b.ops.mesh.primitive_torus_add(major_radius=C*r,minor_radius=C*h,location=loc(p),major_segments=48,minor_segments=8)
    return end(k,rot,0,True)
def pin(root,*objects):
    for o in objects:attach(root,o)
def disc(p,r,d,k):return cyl(p,r,d,k,turn)
def dot(p,r,k):
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=r*C,location=loc(p))
    return end(k,(0,0,0),0,True)
# A miniature carousel with a narrow brass rim and a motorized cost semaphore.
wood={'Glow':'moss','Snow':'ivory','Fold':'oak'}[style]
for rad,h,z,k in [(3.98,.38,-.64,'ink'),(3.99,.12,-.39,'gold'),(3.94,.27,-.195,'walnut'),(3.93,.06,-.03,wood)]:cyl((0,0,z),rad,h,k,n=96)
for j in range(27):
    a=j*pi/13.5
    dot((3.96*sin(a),3.96*cos(a),-.19),.06,'gold')
box((0,10,4),(54,.6,35),{'Glow':'room','Snow':'blue','Fold':'cloud'}[style])
box((0,0,-2),(66,62,.4),'sea' if style=='Fold' else 'slate')
meter=pivot((0,-1.8,0),'Ticker')
for r,z,h,k in [(.61,.09,.18,'ink'),(.48,.22,.08,'gold'),(.147,.65,.87,'copper')]:pin(meter,cyl((0,-1.8,z),r,h,k))
for size,k in [((2.78,.39,1.11),'gold'),((2.63,.44,1.),'ink')]:pin(meter,box((0,-1.8,1.48),size,k,.16))
labels=[]
for j,(word,k) in enumerate([('6¢','linen'),('+5¢','sky'),('11¢','amber'),('STOP','red')]):
    o=text(word,(0,-2.055,1.48),.68 if j<3 else .53,k)
    pin(meter,o);labels.append(o);moving.append(o)
for x in [-1.14,1.14]:pin(meter,disc((x,-2.055,1.48),.061,.043,'lamp'))
motes=[]
if style=='Glow':
    disc(((-6.37 if revised else 2.37),8.81,6.52),1.04,.22,'lamp')
    for j in range(21):
        x=(-1)**j*(3.38+rng.random()*7)
        y=rng.uniform(2,7)
        cyl((x,y,3.42),rng.uniform(.21,.52),10,'walnut',(0,rng.uniform(-.21,.21),0),14)
        for z in [1.01,7.6]:
            egg((x,y,z),(.96,1.45,rng.uniform(.53,1.22)),'moss' if j%3 else 'room')
    for j in range(22):
        a=j*.285
        egg((4.62*cos(a),2.49+1.12*sin(a),.21),(.35,.29,.92),'teal',(0,a,0))
    for sign in [-1,1]:
        x=sign*3.42
        cyl((x,.92,2.66),.058,5.56,'gold')
        for z,r,h,k in [(5.44,.4,.085,'ink'),(5.06,.34,.68,'red'),(4.71,.38,.1,'gold')]:
            cyl((x,.92,z),r,h,k,n=12)
        for j in range(5):cyl((x,.92,4.84+.108*j),.346,.016,'gold',n=12)
    for j in range(58):
        o=dot((0,0,0),rng.uniform(.035,.084),'lamp')
        moving.append(o);motes.append(o)
    if revised:
        b.ops.object.light_add(type='POINT',location=loc((0,-1,5.1)))
        fill=b.context.object.data;fill.color=(1,.54,.156);fill.energy=.36;fill.shadow_soft_size=.075
        for sign in [-1,1]:
            for j in range(7):
                x=sign*(3+.31*j)
                egg((x,.46+sin(j),.29),(.31,.42,.68),'sea' if j%2 else 'moss',(0,sign*.89,0))
elif style=='Fold':
    disc((-2.46,8.91,6.22),1.65,.18,'orange')
    for j in range(13):
        x=rng.uniform(-12,12)
        b.ops.mesh.primitive_cone_add(vertices=5,radius1=.18,depth=.43,location=loc((x,7.3,rng.uniform(-.6,1.21))))
        end('sea' if j%2 else 'mist',(0,0,0))
    for j in range(28):
        x=rng.uniform(-11,11);y=rng.uniform(3,7)
        box((x,y,-1.67),(1.26,.15,.11),'sky')
    for x in [-3.64,3.64]:
        cyl((x,1.02,2.5),.084,5.2,'walnut')
        box((x+.38,1.02,4.72),(.8,.083,.47),'red')
    plane=pivot((0,0,0),'Air mail')
    wings=[]
    for side in [-1,1]:
        mesh=b.data.meshes.new('Fold')
        mesh.from_pydata([loc(p) for p in [(0,-1.36,0),(side*1.31,.96,0),(0,.53,0),(0,-1.36,-.054),(side*1.31,.96,-.054),(0,.53,-.054)]],[],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)])
        mesh.update();o=b.data.objects.new('Letter wing',mesh);s.collection.objects.link(o);mesh.materials.append(mats['ivory' if side>0 else 'linen']);pin(plane,o);moving.append(o);wings.append(o)
    pin(plane,box((0,0,-.1),(.12,1.9,.18),'wine'))
else:
    for r,k in [(5.24,'copper'),(5.03,'gold'),(4.81,'ink')]:ring((0,2.13,2.23),r,.117,k)
    for j in range(17):
        x=rng.uniform(-9,9);z=rng.uniform(-.76,1)
        for l in range(3):
            b.ops.mesh.primitive_cone_add(vertices=9,radius1=C*(1.56-l*.26),depth=C*2.76,location=loc((x,5,z+1.33*l)))
            end('white' if l==2 else 'sea',(0,0,0))
    for j in range(51):
        o=dot((0,0,0),.053,'white');moving.append(o);motes.append(o)
    bells=[]
    for j in [-1,0,1]:
        x=j*1.6;z=5.63-.32*abs(j)
        pivotbell=pivot((x,1,z+.8),'Chime')
        cyl((x,1,z+2.34),.034,3.15,'copper')
        pin(pivotbell,egg((x,1,z),(.51,.48,.59),'gold'),cyl((x,1,z-.37),.57,.17,'gold'),egg((x,1,z-.59),(.14,.14,.14),'red'))
        bells.append(pivotbell)
def action(t):
    pip(t);moss(t)
    def e(a,d):return ease((t-a)/d)
    def pulse(a,d):return sin(pi*e(a,d))
    meter.location.z=C*(-2.41*(1-e(2.93,.64)+e(10.54,.62)))
    if revised:
        meter.scale.z=.005+.995*(e(2.93,.64)-e(10.54,.62))
        meter.location.z=-C*.07*(1-meter.scale.z)
    phase=sum(e(a,.28) for a in [5.66,7.48,9.1])
    for j,label in enumerate(labels):
        q=max(0,1-abs(phase-j)*2)
        label.scale.y=max(.008,q);label.location.y=C*(-.255+.12*(1-ease(q*5)))
    if style=='Glow':
        for i,o in enumerate(motes):
            a=i*2.4+t*.71;r=1.23+(i%9)*.32
            rise=e(11.69+i*.022,.98)
            x=r*cos(a);z=3.38+r*sin(a)
            if revised:
                # From a loose swarm to a single heart, with the gap above the hats.
                u=i*2*pi/len(motes)
                q=e(12.49+.004*i,1.28)
                x=x*(1-q)+q*(2.09*sin(u)**3+.065*sin(4*t+u))
                z=z*(1-q)+q*(6.81+.112*(13*cos(u)-5*cos(2*u)-2*cos(3*u)-cos(4*u))+.055*cos(5*t+u))
            o.location=loc((x,(.49+.11*cos(i*8+t) if revised else 1.7+1.13*cos(i*8+t)),z*rise-.55*(1-rise)))
            o.scale=(.004+rise*(1+.31*sin(i+7*t)),)*3
    elif style=='Fold':
        f=e(11.71,2.92)
        plane.location=loc((1.65*sin(f*5),.13-1.81*f,5.64+.19*sin(4*t)-1.12*sin(f*pi)))
        plane.rotation_euler=(.26+.15*sin(5*t),.32*sin(3*t),-.67+1.46*f)
        for j,o in enumerate(wings):o.rotation_euler.y=(2*j-1)*(.08+.77*pulse(11.91,.94)+.29*pulse(12.86,.72))
    else:
        for j,o in enumerate(motes):
            o.location=loc((4.7*sin(j*8+.15*t),1.6+cos(j),8.7-(j*1.5+t*(.68+j%5*.17))%9))
        for j,o in enumerate(bells):
            o.rotation_euler.y=.46*sum((-1)**l*pulse(12.03+.352*l,.56) for l in range(7) if j==l%3)
exec((root/'block.py').read_text())
plan=direct()
def pose(t):
    action(t)
    i=round(t*24);j=sum(i>=q for q in cuts)-1
    camera(*lens(style,j,plan[j],(i-cuts[j])/(cuts[j+1]-cuts[j]),revised))
    if revised and i>=336:
        f=(i-336)/23
        camera((0,-.4,4.15),-.124+.22*f,.015,16.21-1.14*f,51)
