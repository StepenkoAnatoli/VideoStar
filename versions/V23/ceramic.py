# Porcelain shards meet along a shared, unevenly sampled rim.
box((0,0,-.19),(42,28,.38),'walnut')
box((0,7,7),(40,.24,19),'ink')
for i in range(-21,22):box((i*.52,6.77,5),(.088,.18,14),'oak')
disc((-2.07,6.39,4.66),2.42,.09,'peach')
for i in range(15):
    x=(-1)**i*rng.uniform(3.58,7.48);y=rng.uniform(1.89,5.9);z=rng.uniform(.81,5.6)
    rod((x,y,0),(x-.87,y,z),.034,'moss')
    for j in range(4):egg((x-.87+.17*(-1)**j,y,z-.35*j),(.55,.083,.096),'moss',(0,(-1)**j*.59,0))
for z,r,h,k in [(.17,2.31,.34,'ink'),(.352,2.27,.037,'gold'),(.411,2.15,.081,'walnut'),(.529,.698,.17,'glaze')]:cyl((0,0,z),r,h,k)
base=pivot((0,0,0),'Wheel')
shards=[];veins=[]
def edge(i,u):return pi*i/4+.096*sin(u*9+2.35619449*i)+.043*sin(u*27+pi*i*.5)+.017*sin(u*74)
def point(i,u,f,inset=0):
    a=edge(i,u)*(1-f)+edge(i+1,u)*f
    r=.51+1.46*sin(u*1.37)-inset*.074
    return (r*cos(a),r*sin(a),.579+1.53*u**1.74+inset*.083*(1-u))
for i in range(8):
    g=pivot((0,0,0),'Shard');g.parent=base;shards.append(g)
    pts=[];faces=[];N=37;M=14
    for layer in [0,1]:
        for j in range(N):
            for k in range(M):
                q=len(pts);pts.append(point(i,j/(N-1),k/(M-1),layer))
                if j and k:
                    v=(q-M-1,q-M,q,q-1)
                    faces.append(v if not layer else v[::-1])
                if not layer:continue
                if j in [0,N-1] and k:faces.append((q-1,q,q-N*M,q-N*M-1))
                if k in [0,M-1] and j:faces.append((q-M,q,q-N*M,q-M-N*M))
    shell=poly('Celadon',pts,faces,'glaze');shell.parent=g
    for h in [.24,.93,.99]:
        tube('Trim',[point(i,h,j/34) for j in range(35)],.016,'gold' if h!=.93 else 'ivory').parent=g
    for j in range(6):
        coords=[point(i,u,0) for u in np.linspace(j/6,(j+1)/6,20)]
        vein=tube('Repair',coords,.026,'gold')
        origin=Vector(coords[0]);vein.data.transform(Matrix.Translation(-loc(origin)))
        vein.location=loc(origin);vein.parent=g;move(vein);veins.append((i,j,vein))
cyl((0,0,.625),.561,.091,'glaze')
water=move(cyl((0,0,1.83),1.8,.036,'teal'))
flower=pivot((0,0,1.87),'Bloom')
for j in range(21):
    a=j*2.4;r=.43 if j<13 else .236
    pin(flower,egg((r*cos(a),r*sin(a),1.94+.013*j),(.48 if j<13 else .324,.16,.079),'ivory' if j<13 else 'peach',(0,-.32 if j<13 else -.77,a)))
pin(flower,egg((0,0,2.29),(.174,.174,.138),'gold'))
def pose(t):
    j,f=section(t);base.rotation_euler.z=.36*t+.61*beat(t,1.37,5.18)
    for i,g in enumerate(shards):
        a=(i+.5)*pi/4
        spread=smooth(t,1.26,.76)-smooth(t,4.84+i*.414,.98)
        g.location=loc(((1.08+.19*sin(i))*cos(a)*spread,(1.08+.19*sin(i))*sin(a)*spread,spread*(.32+.77*cos(i*2+t)*.34)))
        g.rotation_euler=(.269*sin(a)*spread,-.332*cos(a)*spread,.17*spread)
    for i,k,v in veins:v.scale=(.001+.999*smooth(t,5.78+i*.414+k*.182,.21),)*3
    water.scale=(.001+.999*smooth(t,10.08,1.21),)*3
    flower.scale=(.001+.999*smooth(t,11.18,2.28),)*3
    flower.rotation_euler.z=t*.264
    frame(*[((0,0,1.42),4.78+.84*f,-.26+.56*f,.34,59),
        ((0,0,1.62),7.28+.17*f,.53+.66*f,.64,39),
        ((0,0,1.15),7.71-.43*f,.21+.66*f,1.47,53),
        ((0,0,1.43),6.94-1.83*f,1.7-.86*f,.19,46),
        ((0,-1.12,1.48),3.19+.96*f,.11-.56*f,.32,67),
        ((0,0,1.64),4.82+.64*f,-.49+.46*f,.38+.84*f,56)][j])
