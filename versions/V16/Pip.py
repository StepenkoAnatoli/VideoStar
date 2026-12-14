def create():
    x=-1.17
    b.ops.object.armature_add(enter_editmode=True)
    arm=b.context.object;arm.name='Pip | postmaster'
    ed=arm.data.edit_bones;ed.remove(ed[0])
    def joint(k,p,parent=None):
        o=ed.new(k);o.head=loc(p);o.tail=loc((p[0],p[1]+.35,p[2]))
        if parent:o.parent=ed[parent]
    joint('Body',(x,0,.9))
    joint('Head',(x,0,2.45),'Body')
    for side in [-1,1]:
        joint('Eye'+str(side),(x+.43*side,-.92,3.35),'Head')
        joint('Wing'+str(side),(x+side*.83,-.1,2.06),'Body')
    joint('Bill',(x,-1.03,2.96),'Head')
    joint('Signal',(.02,-.74,1.73))
    b.ops.object.mode_set(mode='OBJECT');b.context.view_layer.update()
    rig=arm.pose.bones
    for bone in rig:bone.rotation_mode='XYZ';bones.append(bone)
    def tie(o,k='Body'):
        o.parent=arm;o.parent_type='BONE';o.parent_bone=k
        bind=arm.matrix_world @ rig[k].matrix @ Matrix.Translation((0,rig[k].length,0))
        o.matrix_parent_inverse=bind.inverted()
        return o
    for side in [-1,1]:
        u=x+side*.45
        egg((u,-.155,.23),(.35,.51,.192),'amber')
        cyl((u,0,.57),.121,.72,'gold')
        tie(egg((x+side*.97,-.06,1.72),(.379,.56,.795),'red',rot=(0,-side*.2,0)),'Wing'+str(side))
    tie(egg((x,0,1.69),(1.04,.89,1.193),'orange'))
    tie(egg((x,-.32,1.58),(.83,.655,.92),'ivory'))
    tie(egg((x,0,2.385),(1.065,.98,.32),'teal'))
    tie(box((x-.45,-.87,2.085),(.36,.153,.85),'teal',.065,(0,.21,-.06)))
    for j in range(2):tie(box((x-.52,-.97,1.786+.105*j),(.347,.023,.044),'gold',.012,(0,.21,0)))
    def head(o):return tie(o,'Head')
    head(egg((x,0,3.34),(1.19,1.046,1.107),'orange'))
    for side in [-1,1]:
        u=x+.444*side
        head(egg((u,-.761,3.30),(.54,.42,.621),'ivory'))
        k='Eye'+str(side)
        tie(egg((u,-1.133,3.38),(.226,.178,.312),'black'),k)
        tie(egg((u-.057,-1.296,3.506),(.069,.055,.077),'white'),k)
        head(egg((u,-1.052,3.823),(.26,.09,.056),'walnut',rot=(0,.18*side,0)))
    head(egg((x,-1.211,3.031),(.377,.435,.172),'amber'))
    tie(egg((x,-1.203,2.902),(.294,.315,.118),'gold'),'Bill')
    head(egg((x,.03,4.227),(1.18,1.075,.44),'sea'))
    head(cyl((x,0,4.117),1.087,.224,'ink'))
    head(cyl((x,0,4.034),1.098,.05,'gold'))
    head(egg((x,-.683,4.043),(1.046,.81,.116),'sea'))
    head(cyl((x,-1.069,4.286),.214,.092,'gold',turn))
    head(box((x,-1.137,4.284),(.24,.037,.153),'ivory',.014))
    for side in [-1,1]:head(box((x+.06*side,-1.164,4.306),(.14,.02,.025),'copper',.005,(0,-side*.55,0)))
    for z,w,h,k in [(.18,2.95,.28,'ink'),(.38,2.79,.121,'gold'),(.54,2.74,.19,'sea')]:
        box((1.44,0,z),(w,2.39,h),k,.07)
    def parcel(z,h,k,body,review):
        p=pivot((1.48,0,z),body)
        def add(o):attach(p,o)
        add(box((1.48,0,z),(2.22,1.75,h),k,.107))
        add(box((1.48,0,z),(2.27,1.81,.127),'gold'))
        add(box((1.48,0,z),(.22,1.84,h+.028),'gold'))
        add(box((1.48,-.966,z),(1.704,.085,h*.77),'ivory',.04))
        add(text(body,(1.48,-1.035,z-.111),.53,'ink'))
        add(text('REVIEW' if review else 'WORK',(1.48,-1.029,z+.202),.166,'walnut'))
        return p
    job=parcel(1.276,1.25,'peach','6c',False)
    extra=parcel(2.493,1.126,'teal','+5c',True)
    def signal(o):tie(o,'Signal')
    signal(box((.02,-.74,2.84),(.129,.129,2.45),'gold'))
    signal(cyl((.02,-.74,4.03),.698,.168,'gold',turn,n=64))
    signal(cyl((.02,-.849,4.03),.621,.103,'red',turn,n=64))
    signal(box((.02,-.936,4.03),(.913,.086,.182),'white',.04))
    def pose(t):
        q=ease((t-15.86)/.765)
        a=ease((t-3.28)/.37)-ease((t-6.62)/.51)
        look=ease((t-.32)/1.6)-ease((t-3.2)/.5)*.54+.24*ease((t-10)/.7)-.46*q
        tilt=sin(t*2.9)*.039+.115*sin(t*1.43)
        rig['Body'].location.z=C*(.04*sin(t*3.1)-.122*sin(pi*ease((t-15.47)/.83)))
        rig['Head'].rotation_euler=(a*.19-.19*look+q*.107,tilt,.08+.69*look)
        rig['Bill'].rotation_euler.x=.27*sin(pi*ease((t-3.6)/.9))+.21*sin(pi*ease((t-13.45)/.55))
        blink=min(abs(t-y) for y in (1.33,4.8,8.07,10.31,14.62,18.91,22.4))
        for sign in (-1,1):
            eye=rig['Eye'+str(sign)]
            eye.scale.z=.091+.909*ease(blink/.10)
            eye.location.x=C*(.072*look)
            rig['Wing'+str(sign)].rotation_euler.y=-sign*(.13+.11*sin(t*2.3)+(.83*q if sign==1 else .26*a))
        if revised:
            attention=ease((t-8.71)/.61)-ease((t-10.13)/.48)
            nod=sin(pi*ease((t-10.42)/.46))
            raise_wing=ease((t-15.51)/.72)
            glance=ease((t-15.42)/.69)-ease((t-18.5)/.66)
            look=.21+.66*ease((t-.33)/1.34)-.63*a+.25*glance
            rig['Head'].rotation_euler=(.28*look-.53*attention+.154*nod-.46*glance,tilt*.62,.09+.84*look)
            rig['Wing1'].rotation_euler.y=-(.15+.07*sin(t*2.3)+1.12*raise_wing-.31*ease((t-17)/.55))
            for side in [-1,1]:rig['Eye'+str(side)].location.x=C*.087*look
        dt=max(0,t-10.46)
        extra.location.z=C*(2.493+6.9*(1-ease((t-9.31)/1.15))+.12*abs(sin(15*dt))*exp(-6*dt))
        sign=rig['Signal']
        sign.location=(C*.65,C*1.96,C*(-5.1*(1-q)))
        sign.rotation_euler.y=(.115 if revised else .19)+.11*exp(-7*max(0,t-16.625))*sin(18*(t-16.625))
        if revised and 7.25<=t<13.5:
            u=ease((t-7.25)/6.25)
            camera((1.48,-.94,1.69+.24*u),.30-.40*u,.155-.11*u,10.4-.4*u,68)
        elif revised and t<3.75:camera((.08,-.32,2.53),-.34+.115*t,.163,15.3,50)
        elif t<3.75:camera((-.31,-.32,2.63),-.29+.09*t,.154,14.7,51)
        elif t<7.25:camera((x+.24,-.69,3.31),.62-.066*(t-3.75),.06,12.2,68)
        elif t<13.5:
            u=ease((t-7.25)/6.25)
            camera((1.04-.48*u,-.5,1.96+.62*u),.42-.21*u,.235-.14*u,11.95+1.13*u,55-8*u)
        elif t<16.625:camera((0,-.34,2.49),.2-.08*(t-13.5),.105,14.1,48)
        else:camera((0,-.15,2.51),-.052-.22*ease((t-16.625)/4),.117,14.6,48)
    return pose
