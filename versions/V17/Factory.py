def create():
    def wheel(x,y,z,r,n):
        p=pivot((x,y,z),'Gear')
        for rr,h,k in [(1,.28,'copper'),(.92,.33,'gold'),(.79,.36,'ink'),(.46,.39,'copper'),(.32,.41,'gold'),(.18,.44,'black')]:
            attach(p,disc(x,y,z,rr*r,h,k))
        for i in range(n):
            a=i*2*pi/n
            attach(p,box((x+r*sin(a),y,z+r*cos(a)),(r*2.72/n,.235,.181*r),'gold',.012,(0,a,0)))
            if i%3==0:
                attach(p,box((x+r*.63*sin(a),y-.186,z+r*.63*cos(a)),(.12,.06,r*.37),'copper',.015,(0,a,0)))
                attach(p,disc(x+r*.86*sin(a),y-.209,z+r*.86*cos(a),.043,.056,'black'))
        return p
    gears=[wheel(-1.7,1.85,4.55,1.68,30),wheel(1.82,1.85,4.55,1.68,30),wheel(-.03,2.43,1.6,1.2,21)]
    for x in [-2.76,2.76]:
        cyl((x,1,4),.21,8,'copper')
        for z in [1,3,6]:cyl((x,1,z),.25,.3,'gold')
    for j in range(15):disc(j*.76-5.32,0,.723,.373,1.91,'copper');disc(j*.76-5.32,-.99,.723,.25,.101,'gold')
    box((0,0,.18),(15,2,.36),'sea')
    box((0,0,1.125),(16,2,.055),'black')
    belt=pivot((0,0,1.188),'Links')
    for i in range(-18,15):attach(belt,box((i*.51,0,1.188),(.494,2,.071),'room',.014))
    def load(z,k,t,price):
        p=pivot((0,0,z),t)
        for o in [box((0,0,z),(2.56,1.68,1.19),k,.1),box((0,-.85,z),(2.14,.076,1.02),'ivory'),text(t,(0,-.911,z+.292),.217,'walnut'),text(price,(0,-.918,z-.123),.59,'ink')]:attach(p,o)
        for x in [-1.16,1.16]:attach(p,box((x,0,z),(.095,1.7,1.19),'gold'))
        return p
    work=load(1.8185,'orange','WORK','6¢')
    check=load(3.0085,'sea','REVIEW','+5¢')
    brake=pivot((0,0,4.01),'Brake')
    for o in [box((0,0,4.01),(3.49,2,.813),'red',.081),text('STOP',(0,-1.03,4.01),.54,'ivory'),cyl((0,0,6.92),.41,5.04,'gold')]:attach(brake,o)
    for x in [-1.42,1.42]:attach(brake,disc(x,-1.018,4.01,.142,.061,'gold'))
    def pose(t):
        j=shot(t)
        slide=2.5*ease(t/4.75)
        roll=1.57*min(t,9.52)+.39*sin(pi/2*ease((t-9.52)/.58))
        for i,o in enumerate(gears):o.rotation_euler.y=(-roll+pi/30 if i==1 else roll)
        belt.location.x=C*(slide-1.25)
        work.location.x=C*(slide-2.5)
        check.location.z=C*(3.0085+fall(t-5.75,7.5))
        brake.location.z=C*(4.01+fall(t-10,9))
        if j==0:camera((-2.49+slide,0,2.52),-.69+.19*t,.23,13.4,52)
        if j==1:camera((-.54+.39*(t-2.25),1.71,4.55),.57-.21*(t-2.25),-.23,12.9,63)
        if j==2:camera((0,-.78,2.53),-.24+.113*(t-4.75),.08,11.43,67)
        if j==3:camera((0,-.68,2.72),.39-.096*(t-7.5),-.17,13.7,54)
        if j==4:camera((0,-.59,3.09),-.37+.14*(t-9.5),.17,13.7,54)
        if j==5:camera((0,0,2.97),-.09+.1*(t-11.5),.1,14.7+.84*(t-11.5),50)
    return pose
