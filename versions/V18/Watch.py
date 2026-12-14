def create():
    # Brass astrolabe, rotating counterwheel and escapement.
    def gear(x,y,z,r,teeth):
        p=pivot((x,y,z),'Escapement')
        for rr,d,k in [(1,.172,'copper'),(.944,.201,'gold'),(.801,.23,'walnut'),(.369,.24,'copper'),(.231,.27,'gold'),(.113,.31,'ink')]:
            attach(p,disc(x,y,z,rr*r,d,k))
        for i in range(teeth):
            a=2*pi*i/teeth
            attach(p,box((x+r*sin(a),y,z+r*cos(a)),(r*2.3/teeth,.157,r*.14),'gold',.014,(0,a,0)))
            if i%4==0:
                attach(p,box((x+.56*r*sin(a),y-.136,z+.56*r*cos(a)),(.105,.058,r*.53),'gold',.021,(0,a,0)))
                attach(p,disc(x+.87*r*sin(a),y-.124,z+.87*r*cos(a),.041,.052,'ink'))
        return p
    gears=[gear(x,1.94,z,r,n) for x,z,r,n in [(-2.23,3.25,1.7,32),(2.23,3.25,1.7,32),(0,4.75,.9,16)]]
    for side in [-1,1]:
        x=side*2.61
        cyl((x,0,2.78),.104,5.56,'copper')
        for z in [.18,.38,1.41,4.48,5.48]:cyl((x,0,z),.199,.17,'gold')
    for i in range(5):box((0,.38,.139+i*.18),(6.21-i*.32,2.31-i*.14,.18),'walnut' if i%2==0 else 'gold',.061)
    disc(0,.83,4.12,2.368,.452,'copper')
    disc(0,.54,4.12,2.27,.198,'gold')
    disc(0,.38,4.12,2.112,.172,'ink')
    disc(0,.264,4.12,1.449,.113,'room')
    for i in range(61):
        a=(i-30)*pi/45
        box((1.944*sin(a),.226,4.12+1.944*cos(a)),(.053 if i%5==0 else .024,.088,.24 if i%5==0 else .13),'red' if i>50 else 'gold',.008,(0,a,0))
        if i%5==0:text(str(i//5),(1.644*sin(a),.167,4.12+1.644*cos(a)),.294,'lamp' if i<55 else 'red')
    text('LIMIT',(0,.166,3.73),.205,'ivory')
    text('10¢',(0,.16,3.267),.58,'lamp')
    pointer=pivot((0,.01,4.12),'Cost')
    attach(pointer,box((0,.01,4.75),(.091,.093,1.85),'red'))
    attach(pointer,disc(0,-.04,5.47,.101,.063,'lamp'))
    disc(0,-.12,4.12,.226,.109,'copper');disc(0,-.19,4.12,.133,.059,'gold')
    rod=pivot((-1.9,-.36,3.638),'Regulator')
    attach(rod,box((-1.9,-.36,2.489),(.075,.095,2.298),'gold'))
    for r,y,k in [(.418,-.36,'gold'),(.338,-.45,'copper'),(.237,-.53,'gold')]:attach(rod,disc(-1.9,y,1.426,r,.162,k))
    osc=pendulum()
    box((.37,-1.18,.417),(3.04,1.46,.834),'walnut',.09)
    box((.37,-1.18,.896),(3.19,1.53,.124),'gold')
    def weight(z,k,title):
        p=pivot((.37,-1.18,z),title)
        attach(p,box((.37,-1.18,z),(2.75,1.16,.87),k,.085))
        attach(p,box((.37,-1.8,z),(2.46,.11,.70),'ink',.06))
        attach(p,text(title,(.37,-1.875,z),.423,'lamp'))
        for x in [-.737,1.477]:attach(p,disc(x,-1.88,z,.059,.075,'gold'))
        return p
    job=weight(1.393,'copper','JOB  6¢')
    fee=weight(2.263,'teal','CHECK  5¢')
    latch=pivot((.37,-1.18,3.067),'Lock')
    attach(latch,box((.37,-1.18,3.067),(3.12,1.33,.738),'red',.094))
    attach(latch,text('HALT',(.37,-1.88,3.067),.532,'ivory'))
    for x in [-.91,1.65]:attach(latch,disc(x,-1.88,3.067,.11,.086,'gold'))
    def pose(t):
        i=round(t*24);j=shot(t)
        def e(a,d):return ease((t-a)/d)
        rod.rotation_euler.y=osc[i]
        for k,g in enumerate(gears):g.rotation_euler.y=(1 if k<2 else -2)*(.65*min(t,9.62)+.048*e(9.62,.172))
        pointer.rotation_euler.y=(e(.26,1.58)*6+5*e(5.67,1.52)-6)*pi/9+.039*sin(32*t)*(1-e(7.04,.52))
        fee.location.z=C*(2.263+heights[i])
        latch.location.x=C*(.37-7*(1-e(9.48,.52)))
        if j==0:camera((.24,-1.11,2.74),-.56+.28*e(0,2.25),.236,14.58-1.04*e(0,2.25),50)
        elif j==1:camera((0,.18,4.19),.38-.54*e(2.25,2.5),.12,13.85,56)
        elif j==2:camera((.37,-1.78,1.87),.31-.42*e(4.75,2.75),11*pi/360,11.14,63)
        elif j==3:camera((.97,.079,4.28),.24-.26*e(7.5,2),.051,10.83,63)
        elif j==4:camera((.13,-1.49,2.31),-.47+.42*e(9.5,2),.065,12.38,54)
        else:camera((0,-.74,3.18),-.12+.25*e(11.5,3.5),.19,14+1.82*e(11.5,3.5),52)
    return pose
