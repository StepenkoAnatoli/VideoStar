def create():
    for z,w,h,k in [(.19,5,.36,'ink'),(.42,4.8,.12,'gold'),(.63,4.58,.32,'sea')]:box((0,0,z),(w,2,h),k,.08)
    z=3.02
    for y,r,h,k in [(0,2.47,1.25,'ink'),(-.55,2.41,.38,'gold'),(-.77,2.27,.15,'copper'),(-.85,2.2,.12,'ink')]:
        cyl((0,y,z),r,h,k,turn,96)
    for j in range(61):
        a=(j-30)*pi/40
        box((2.014*sin(a),-.94,z+2.014*cos(a)),(.045 if j%5==0 else .025,.04,.21 if j%5==0 else .108),'red' if j>50 else 'ivory',.009,(0,a,0))
        if j%10==0:text(str(j//5),(1.61*sin(a)+(.22 if j==30 else 0),-.976,z+1.61*cos(a)),.327,'ivory')
    text('LIMIT   10',(0,-.98,z-.87),.27,'gold')
    for j in range(3):box((0,-.98,z-1.16-.13*j),(1.15-.25*j,.04,.035),'gold')
    p=pivot((0,-1.07,z),'Needle')
    attach(p,box((0,-1.07,z+.89),(.105,.101,2.31),'red'))
    for y,r,k in [(-1.11,.289,'gold'),(-1.21,.21,'ink'),(-1.30,.105,'gold')]:cyl((0,y,z),r,.133,k,turn)
    q=pivot((2.92,-1.1,z),'Brake')
    for j in [-1,1]:
        attach(q,box((2.92,-1.1,z+j*.172),(.85,.285,.164),'gold'))
    attach(q,box((2.92,-1.1,z),(.81,.18,.2),'red'))
    def pose(t):
        v=6 if t<3.75 else 6*ease((t-7.25)/2.28)+5*ease((t-10.46)/2.99)
        p.rotation_euler.y=(v-6)*pi/8
        q.location.x=C*(2.92-.55*ease((t-16.12)/.51))
        if t<3.75:camera((.17,-.65,2.86),-.42+.121*t,.12,14,51)
        elif t<7.25:camera((0,-1,3.52),.51-.109*(t-3.75),.107,12,59)
        elif t<13.5:camera((.16,-.91,2.98),.32-.078*(t-7.25),.08,14.4,51)
        elif t<16.625:camera((.94,-.95,3.33),-.24+.12*(t-13.5),.15,12.2,56)
        else:camera((.16,-.87,2.78),-.09-.07*(t-16.625),.092,14.67,50)
    return pose
