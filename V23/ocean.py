# A traveling vertical wave passes from the torso into each tail stock.
box((0,19,0),(90,1,60),'sea')
box((0,4,-6.5),(100,55,1),'sand')
for j in range(29):
    x=rng.uniform(-16,16);y=rng.uniform(4.7,14)
    egg((x,y,-5.7),(1.26,1.39,rng.uniform(1.76,5.39)),'dorsal')
for j in range(42):
    x=rng.uniform(-11,14);z=rng.uniform(4.71,7)
    egg((x,rng.uniform(1,10),z),(1.48,1.13,.074),'mist',(0,.027*x,0))
def whale(tag,size):
    root=pivot((0,0,0),tag);root.scale=(size,)*3
    stock=[(-2.89,.082,.064),(-2.62,.096,.112),(-2.26,.188,.182),(-1.73,.261,.297),(-1.24,.405,.438),(-.77,.551,.56),(-.23,.646,.635),(.33,.722,.689),(.97,.709,.645),(1.49,.61,.52),(1.86,.447,.351),(2.17,.222,.197),(2.298,.016,.011)]
    def skin(lo,hi,k):
        pts=[];faces=[];n=21
        for j,(x,w,h) in enumerate(stock):
            for i in range(n):
                a=lo+(hi-lo)*i/(n-1)
                pts.append((x,w*cos(a),h*sin(a)))
                q=len(pts)-1
                if j and i:faces.append((q-n-1,q-n,q,q-1))
        o=poly(tag+' '+k,pts,faces,k);o.parent=root
        keys=[]
        for sign in [-1,1]:
            keys.append(shape(o,'Tail '+str(sign),lambda x,y,z:(x,y,z+sign*.691*(max(0,-x)/2.89)**1.82)))
        return keys
    keys=skin(-.27,pi+.27,'dorsal')+skin(pi+.27,2*pi-.27,'belly')
    tail=pivot((-2.85,0,0),tag+' fluke');tail.parent=root
    fins=[]
    for sign in [-1,1]:
        f=egg((-.076,.523*sign,0),(.383,.677,.078),'dorsal',(0,0,-.48*sign));f.parent=tail
        fin=pivot((.411,.539*sign,-.097),'Pectoral');fin.parent=root
        fins.append(fin)
        o=egg((-.449,sign*.536,-.085),(.23,.919,.104),'mist',(.157*sign,0,.72*sign));o.parent=fin
        eye=pivot((1.13,.664*sign,.062),'Eye');eye.parent=root
        for y,r,k in [(0,.109,'black'),(.092,.029,'white')]:
            o=egg((.038 if y else 0,y*sign,.04 if y else 0),(r,r*.56,r),k);o.parent=eye
        for i in range(12):
            a=i*.1+.04
            o=egg((.49+a,sign*(.706-.079*a-.117*a*a),.158+.066*sin(i*4)),(.039,.037,.022),'mist');o.parent=root
    for k in range(6):
        a=pi+.36+.235*k
        points=[(x,1.01*w*cos(a),1.01*h*sin(a)) for x,w,h in stock[6:]]
        o=tube('Pleat',points,.013,'mist');o.parent=root
    def move_body(t,p,angle,phase):
        root.location=loc(p);root.rotation_euler=(.205*sin(phase*.47),angle,-.16+.11*sin(.72*t))
        v=sin(phase)
        for j,key in enumerate(keys):key.value=max(0,v*(1 if j%2 else -1))
        tail.location.z=C*.674*v
        tail.rotation_euler.y=.46*v+.155*cos(phase)
        for j,o in enumerate(fins):o.rotation_euler.x=(1 if j==0 else -1)*(.272+.246*sin(phase-.6))
    return move_body
child=whale('Calf',.647);mom=whale('Mother',1.18)
dust=[]
for i in range(152):
    x=rng.uniform(-12,14);y=rng.uniform(-2.5,8);z=rng.uniform(-6,7)
    o=move(dot((x,y,z),rng.uniform(.012,.051),'lamp' if i%5==0 else 'belly'))
    dust.append((o,x,y,z))
def pose(t):
    j,f=section(t)
    x=-4.36+.62*t
    z=2.48-3.26*smooth(t,5.71,4.68)+.14*sin(t*1.87)
    p=Vector((x,0,z))
    q=Vector((x+.48+1.33*beat(t,2.94,7.61),2.17,1.22-4.87*smooth(t,2.34,2.51)+1.26*smooth(t,9.5,4.62)))
    child(t,p,.63*beat(t,5.43,4.541),2.42*t+3.01*smooth(t,5.14,4.6))
    mom(t,q,1.1*beat(t,2,3.42)-.19*beat(t,9.51,4.27),1.74*t)
    for o,u,v,w in dust:o.location=loc((u+.16*sin(t+u),v,-6+(w+6+t*.361)%13))
    shots=[(p+Vector((.69,-.32,.041)),1.81+1.7*f,.37-.48*f,.06,58),
        (p+Vector((.29,0,-.84)),5.6+.26*f,.52-.54*f,.093,49),
        (p,4.12-.61*f,-.671+.75*f,-.27,55),
        (p,4.15+.48*f,.47-.82*f,.14+.7*f,46),
        (p.lerp(q,.582),6.63-.38*f,.21+.38*f,-.111,49),
        (p.lerp(q,.53),6.75+.84*f,.36-.76*f,-.214+.14*f,53)]
    frame(*shots[j])
