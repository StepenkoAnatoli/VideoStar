# A continuous track through a canyon. The axle positions determine wheel phase.
box((0,26,5),(90,1,42),'peach')
disc((-5,24,8),3.7,.35,'lamp')
for j in range(31):
    x=(-1)**j*rng.uniform(11.4,18);y=rng.uniform(-6,23)
    top=rng.uniform(1.2,9.2)
    for u,k in enumerate(['walnut','copper','oak','peach']):
        b.ops.mesh.primitive_cone_add(vertices=8,radius1=(2.35-.32*u)*C,radius2=(2.07-.32*u)*C,depth=4.1*C,location=loc((x,y,top-13.9+4*u)))
        end(k,(0,0,0))
box((0,2,-8),(70,58,1),'sea')
for j in range(-3,7):
    y=j*3.36
    box((0,y,-3.84),(2.96,.72,6.43),'walnut',.16)
    for side in [-1,1]:
        rod((1.48*side,y,-3.53),(1.48*side,y+3.36,-.48),.113,'copper')
        rod((1.48*side,y,-.48),(1.48*side,y+3.36,-3.53),.113,'copper')
for side in (-1,1):
    box((side*1.34,5,-.45),(.28,32,.48),'wine')
    box((side*.86,5,-.075),(.155,32,.15),'slate')
    for j in range(-2,5):
        y=4.2*j+2.83
        cyl((side*1.61,y,1.69),.08,4.32,'walnut')
        box((side*1.61,y,3.76),(1.03,.13,.16),'ink')
for j in range(-16,33):
    box((0,.64*j,-.23),(2.96,.226,.16),'oak',.012)
tram=pivot((0,0,0),'Canyon car')
def part(*objs):pin(tram,*objs)
for z,w,h,k in [(.64,2.46,.45,'ink'),(.92,2.53,.13,'gold'),(1.43,2.44,.92,'red'),(1.89,2.46,.14,'ivory'),(2.99,2.52,.22,'red'),(3.16,2.78,.19,'ink')]:
    part(box((0,0,z),(w,3.62,h),k,.122))
part(box((0,0,2.46),(2.32,3.44,1.04),'room',.12))
for side in [-1,1]:
    for j in range(5):part(box((1.17*side,-1.68+.84*j,2.42),(.108,.117,1.05),'linen'))
    for y in [-1.04,1.04]:
        axle=pivot((side*.86,y,.44),'Axle')
        for x,r,h,k in [(.86,.44,.22,'ink'),(1.005,.346,.11,'copper'),(1.11,.127,.13,'gold')]:
            pin(axle,cyl((x*side,y,.44),r,h,k,(0,pi/2,0)))
        for j in range(6):
            a=j*pi/3
            pin(axle,box((side*1.079,y+.183*cos(a),.44+.183*sin(a)),(.038,.36,.055),'gold',.01,(a,0,0)))
        part(axle)
    part(box((.56*side,-1.737,2.43),(1.01,.089,.847),'sky',.07))
    part(disc((.81*side,-1.848,1.36),.219,.142,'gold'),disc((.81*side,-1.93,1.36),.154,.056,'lamp'))
part(box((0,-1.79,2.48),(.079,.12,.99),'ivory'))
part(box((0,-1.844,1.402),(1.02,.119,.655),'ink',.12),text('7¢',(0,-1.915,1.4),.558,'ivory'))
part(box((0,-1.878,.63),(2.59,.34,.18),'slate',.07))
part(box((0,0,3.36),(1.43,2.37,.23),'wine',.11))
for j in range(4):
    part(box((0,j*.51-.78,3.53),(1.24,.17,.14),'copper'))
axles=[q for q in moving if q.name.startswith('Axle')]
for side in [-1,1]:
    x=side*1.99
    cyl((x,0,1.99),.145,4.53,'ink')
    cyl((x,0,4.18),.22,.24,'gold')
    for j in range(4):cyl((x,0,1.79+j*.52),.153,.16,'amber')
box((0,0,4.14),(4.39,.32,.26),'copper')
box((0,0,4.37),(2.88,.46,1.27),'ink',.16)
text('TOLL',(0,-.26,4.69),.319,'linen')
text('+4¢',(0,-.28,4.173),.64,'lamp')
bar=pivot((-1.94,-.25,1.35),'Crossing')
pin(bar,box((0,-.25,1.35),(3.88,.24,.37),'ivory'))
for j in range(7):pin(bar,box((-1.68+.555*j,-.375,1.35),(.251,.028,.36),'red',.004))
pin(bar,disc((0,-.421,1.35),.55,.126,'red'),box((0,-.504,1.35),(.697,.03,.162),'white'))
for i in [-1,1]:disc((1.99*i,-.26,2.5),.258,.19,'red')
def pose(t):
    d=max(0,10.25-t)
    distance=.3*d*d if d<3 else 1.8*(d-1.5)
    y=2.74+distance
    tram.location.y=C*y
    for o in axles:o.rotation_euler.x=-distance/.44
    bar.rotation_euler.y=-1.52*(1-smooth(t,7.25,1.3))+.041*beat(t,8.55,.36)
    j,f=section(t)
    a=[((0,y-1.38,1.68),3.86+.84*f,.39-.62*f,-.14+.17*f,34),
       ((0,y,1.2),8.76,-1.01+.38*f,.39+.21*f,37),
       ((0,y-1.9,1.43),2.38+.51*f,-.19+.36*f,76),
       ((0,y,1.65),5.83,1.11,.24,44),
       ((0,-.15,4.09),4.48-1.04*f,.17-.24*f,-.06,60),
       ((0,.28,2.49),6.96-1.34*f,-.32+.42*f,.15,39),
       ((0,y-1,1.01),4.67,1.08-.60*f,.074,45),
       ((0,.1,1.68),3.72+.96*f,-.13+.31*f,.05,61),
       ((0,1.01,1.48),6.41+3*f,.34+.38*f,.23+.64*f,34)]
    frame(*a[j])
