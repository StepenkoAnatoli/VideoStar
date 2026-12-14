def create():
    z=3.44
    for r,y,k in [(3.87,3.03,'copper'),(3.65,2.8,'ink'),(3.32,2.56,'gold'),(3.18,2.32,'room'),(2.67,2.11,'black'),(2.45,1.91,'blue')]:disc(0,y,z,r,.236,k)
    ring=pivot((0,1.7,z),'Combination')
    for i in range(60):
        a=i*pi/30
        attach(ring,box((2.19*sin(a),1.7,z+2.19*cos(a)),(.074,.087,.33 if i%5==0 else .16),'gold' if i%5 else 'lamp',.01,(0,a,0)))
        if i%3==0:disc(3.5*sin(a),2.58,z+3.5*cos(a),.106,.27,'gold')
    bolts=[]
    for i in range(8):
        a=i*pi/4
        p=pivot((3.61*sin(a),1.43,z+3.61*cos(a)),'Lock')
        for r,y,h,k in [(3.61,1.43,1.26,'gold'),(3.12,1.43,.192,'red'),(3.73,1.43,.16,'copper')]:
            attach(p,box((r*sin(a),y,z+r*cos(a)),(.43 if k=='gold' else .47,.36 if k=='gold' else .42,h),k,.041,(0,a,0)))
        bolts.append((a,p))
    for r,h,mid,k in [(2.17,.39,.195,'room'),(2.05,.091,.4355,'gold'),(1.94,.22,.591,'ink')]:cyl((0,-.79,mid),r,h,k)
    coins=[]
    for i in range(11):
        h=.701+.32*(i+.5)
        p=pivot((0,-.79,h),'Cent '+str(i+1))
        for r,d,k in [(1.025,.32,'red' if i==10 else 'gold'),(1.039,.204,'red' if i==10 else 'copper' if i<6 else 'sea')]:
            attach(p,cyl((0,-.79,h),r,d,k,n=64))
        for n in range(-6,7):
            a=n*.199
            attach(p,box((1.04*sin(a),-.79-1.04*cos(a),h),(.047,.025,.162),'gold' if i!=10 else 'ivory',.007,(0,-a,0)))
        attach(p,disc(0,-1.86,h,.112,.054,'ivory'))
        coins.append((p,h))
    for x in [-1.44,1.44]:
        cyl((x,-.79,2.301),.086,3.2,'gold')
        cyl((x,-.79,3.85),.285,.102,'red')
    bar=pivot((0,-2.06,2.29),'Seal')
    attach(bar,box((0,-2.06,2.29),(3.74,.21,.96),'red',.09))
    attach(bar,text('LOCKED',(0,-2.195,2.29),.508,'ivory'))
    for x in [-1.58,1.58]:attach(bar,disc(x,-2.18,2.29,.116,.12,'gold'))
    def pose(t):
        j=shot(t)
        for i,(p,h) in enumerate(coins):
            p.location.z=C*(h+fall(t-(i-6)*.37-5.75,6.45)) if i>=6 else C*h
        ring.rotation_euler.y=.46*t-1.9*ease((t-7.5)/1.78)-.46*max(0,t-9.5)
        for i,(a,p) in enumerate(bolts):
            r=3.61-1.16*ease((t-9.18-i*.096)/.29)
            p.location=loc((r*sin(a),1.43,z+r*cos(a)))
        bar.location.x=C*(-9+9*ease((t-9.92)/.49))
        if j==0:camera((0,-.81,2.73),.43-.186*t,.27,15,47)
        if j==1:camera((0,-1.51,1.74),-.41+.218*(t-2.25),.22-.09*(t-2.25),10.15,69)
        if j==2:camera((0,-1.31,2.42+.23*(t-4.75)),.22-.134*(t-4.75),.088,12.09,60)
        if j==3:camera((.49,-1.17,3.58),.43-.13*(t-7.5),.27,9.6,68)
        if j==4:camera((0,-.8,3.06),-.37+.15*(t-9.5),.1,16.1,46)
        if j==5:camera((0,-1.63,2.54),-.07+.072*(t-11.5),.16,13.98+.72*(t-11.5),52)
    return pose
