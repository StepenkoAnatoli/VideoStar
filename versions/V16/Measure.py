def create():
    for z,w,h,k in [(.2,3.9,.36,'ink'),(.45,3.65,.15,'gold'),(.615,3.51,.18,'blue')]:box((0,0,z),(w,2.9,h),k,.06)
    box((0,.95,3.66),(2.83,.55,6.51),'ink')
    box((0,.45,6.57),(2.76,.44,.652),'blue')
    text('CENTS',(0,.187,6.57),.352,'ivory')
    for j in range(11):box((0,.22,.736+j*.489),(2.724,.87,.064),'blue')
    for sign in (-1,1):
        cyl((1.455*sign,.21,3.73),.102,6.25,'gold')
        egg((1.455*sign,.21,6.91),(.165,)*3,'gold')
        box((1.531*sign,-.34,5.632),(.54,2.07,.107),'gold',.04)
        box((1.531*sign,-1.404,5.632),(.54,.055,.067),'red',.02)
    box((0,-1.411,5.632),(2.79,.033,.044),'gold',.01)
    parts=[]
    for j in range(11):
        z=.973+.489*j
        axis=pivot((0,-.305,z),'Key '+str(j+1))
        k='teal' if j<6 else 'amber' if j<10 else 'red'
        attach(axis,box((0,-.305,z),(2.34,1.54,.451),k,.068))
        attach(axis,box((0,-1.087,z),(1.29,.032,.355),'ink',.016))
        attach(axis,text(str(j+1).zfill(2) if j<10 else '11   X',(0,-1.12,z),.345,'white'))
        for sign in (-1,1):attach(axis,box((.91*sign,-1.093,z),(.257,.043,.05),'ivory',.015))
        parts.append(axis)
    def pose(t):
        for j,axis in enumerate(parts):
            start=7.25+.40*j if j<6 else 10.46+.59*(j-6)
            v=1 if t<3.75 and j<6 else ease((t-start)/.42)
            axis.location.y=C*(.46-.765*v)
            axis.scale=(.001+.999*ease(v*3),.013+.987*v,.001+.999*ease(v*3))
        if t<3.75:camera((0,-.31,3.47),-.54+.1*t,.24,15,48)
        elif t<7.25:camera((.36,-.21,5.19),.48-.12*(t-3.75),.21,11,61)
        elif t<13.5:
            q=ease((t-7.25)/6.25)
            camera((0,-.23,3.38+.12*q),-.49+.42*q,.24-.18*q,15.4+.6*q,49)
        elif t<16.625:camera((0,-.68,4.48),.54-.13*(t-13.5),.128,12.2,54)
        else:camera((0,-.3,3.65),.12+.37*ease((t-16.625)/4),.14,15.76,53)
    return pose
