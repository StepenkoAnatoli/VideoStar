def create():
    patch=json.loads((root/'work/repair.json').read_text()) if revised else dict(foot=0,ribbon=0,insert_scale=1)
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
    joint('Scarf',(x-.45,-.87,2.38),'Body')
    for side in [-1,1]:joint('Brow'+str(side),(x+.444*side,-1.05,3.82),'Head')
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
        egg((u,-.155,.23-patch["foot"]),(.35,.51,.192),'amber')
        cyl((u,0,.57),.121,.72,'gold')
        tie(egg((x+side*.97,-.06,1.72),(.379,.56,.795),'red',rot=(0,-side*.2,0)),'Wing'+str(side))
    tie(egg((x,0,1.69),(1.04,.89,1.193),'orange'))
    tie(egg((x,-.32,1.58),(.83,.655,.92),'ivory'))
    tie(egg((x,0,2.385),(1.065,.98,.32),'teal'))
    tie(box((x-.45,-.87,2.085),(.36,.153,.85),'teal',.065,(0,.21,-.06)),'Scarf')
    for j in range(2):tie(box((x-.52,-.97,1.786+.105*j),(.347,.023,.044),'gold',.012,(0,.21,0)),'Scarf')
    def head(o):return tie(o,'Head')
    head(egg((x,0,3.34),(1.19,1.046,1.107),'orange'))
    for side in [-1,1]:
        u=x+.444*side
        head(egg((u,-.761,3.30),(.54,.42,.621),'ivory'))
        k='Eye'+str(side)
        tie(egg((u,-1.133,3.30),(.226,.178,.312),'black'),k)
        tie(egg((u-.057,-1.296,3.426),(.069,.055,.077),'white'),k)
        tie(egg((u,-1.052,3.823),(.26,.09,.056),'walnut',rot=(0,.18*side,0)),'Brow'+str(side))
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
        add(text(body,(1.48,-1.035,z-.126),.49,'ink'))
        add(text('REVIEW' if review else 'WORK',(1.48,-1.029,z+.238),.165,'walnut'))
        return p
    job=parcel(1.274,1.25,'peach','6¢',False)
    extra=parcel(2.492,1.126,'teal','+5¢',True)
    def signal(o):tie(o,'Signal')
    signal(box((.02,-.74,2.84),(.129,.129,2.45),'gold'))
    signal(cyl((.02,-.74,4.03),.698,.168,'gold',turn,n=64))
    signal(cyl((.02,-.849,4.03),.621,.103,'red',turn,n=64))
    signal(box((.02,-.936,4.03),(.913,.086,.182),'white',.04))
    hand=clock(1.08,1.9,5.7,1.16)
    train=pivot((0,3.94,2.37),'Night mail')
    for j in range(-5,3):
        u=j*4.18
        attach(train,box((u,3.94,2.37),(4.13,1.68,4.45),'blue',.19))
        for z in [1.38,3.82,4.24]:attach(train,box((u,3.064,z),(4.1,.088,.072),'copper'))
        for i in [-1,0,1]:
            attach(train,box((u+i*1.28,3.062,2.88),(.98,.118,1.32),'gold',.052))
            attach(train,box((u+i*1.28,2.99,2.88),(.806,.072,1.17),'lamp',.03))
        for i in [-1,1]:attach(train,disc(u+1.35*i,3,.48,.48,.21,'black'))
    if revised:
        # Last car has a luminous destination board, handrails and red tail lamps.
        for o in [box((0,2.91,2.92),(3.81,.18,1.69),'ink',.099),text('NIGHT',(0,2.79,3.25),.57,'lamp'),text('MAIL',(0,2.79,2.59),.62,'gold')]:attach(train,o)
        for i in [-1,1]:
            attach(train,box((1.69*i,2.78,2.92),(.052,.072,1.43),'gold'))
            attach(train,disc(i*1.32,2.89,1.81,.219,.14,'red'))
        for j in range(-5,3):
            u=j*4.18
            attach(train,box((u,3.89,4.57),(4.16,1.99,.24),'ink',.1))
            for i in [-1,0,1]:attach(train,box((u+1.28*i,2.94,2.89),(.83,.051,.087),'copper'))
        for side in [-1,1]:
            u=x+.444*side
            head(egg((u+.178*side,-1.014,3.039),(.192,.079,.073),'peach'))
    def pose(t):
        def e(a,d):return ease((t-a)/d)
        def beat(a,d):return sin(pi*e(a,d))
        hand.rotation_euler.y=-1.35+1.35*e(0,10.55)
        train.location.x=C*(.24*t+31*e(10.25,4.5))
        if revised:
            train.location.x=C*(-1.12+1.12*e(0,2.25)+32*e(11.63,3.25))
            rig['Signal'].scale=(1,1,1)
        extra.location.z=C*(2.492-patch["ribbon"]+fall(t-5.75,8.8))
        hurry=1-e(2.26,.68)
        look=e(2.48,.27)-e(3.25,.37)+e(4,.32)-e(5.63,.22)+e(7.63,.28)-e(8.48,.38)+e(10.78,.68)-e(12.6,.72)
        q=e(9.46,.55);sigh=beat(12.55,1.45)
        rig['Body'].location.z=C*(.054*sin(t*13)*hurry+.026*sin(t*3)-.143*beat(9.05,.72)-.084*sigh)
        rig['Body'].rotation_euler.y=.11*hurry+.072*beat(5.78,.38)-.075*beat(9.44,.76)
        rig['Head'].rotation_euler=(.232-.585*look+.236*beat(5.79,.42)+.17*sigh,-.09+.19*beat(7.56,1.61)+.12*beat(13.45,1.52),.54+.31*look-.49*e(13.24,1))
        rig['Scarf'].rotation_euler.y=.25*sin(t*13-.86)*hurry-.14*beat(9.39,.92)+.26*beat(11.56,1.5)
        rig['Bill'].rotation_euler.x=.39*beat(4.05,1.75)+.32*beat(7.67,.89)+.14*sigh
        for side in [-1,1]:
            blink=min(abs(t-y) for y in (1.31,2.37,3.88,5.84,8.64,9.29,12.89,14.62))
            eye=rig['Eye'+str(side)]
            eye.scale.z=.063+.937*ease(blink/(.162 if t>12 else .098))
            eye.location.x=C*(.094-.112*e(12.95,.27)-.105*beat(8.36,.52))
            eye.location.z=C*(.09*look-.045)
            brow=rig['Brow'+str(side)]
            brow.location.z=C*(.103*look-.088*beat(8.72,1.24))
            brow.rotation_euler.y=side*(.28*beat(7.67,1.32)-.48*beat(8.76,1.86))
            rig['Wing'+str(side)].rotation_euler.y=-side*(.17+.24*hurry*sin(13*t)+(.99*e(9.19,.6)-.79*e(11.72,1.03) if side==1 else .45*beat(5.55,1.12)))
        sign=rig['Signal']
        sign.location=(C*1.98,C*1.99,C*(-5.2*(1-q)))
        sign.rotation_euler.y=.06+.17*exp(-6*max(0,t-10.01))*sin(18*max(0,t-10.01))
        j=shot(t)
        if j==0:camera((.18,-.34,2.92),-.34+.15*t,.122,15.8-.49*t,49)
        if j==1:
            camera((x+.14,-.79,3.29),.75-.154*(t-2.25),.044,10.8-.54*(t-2.25),66)
        if j==2:camera((1.48,-.95,1.81+.27*beat(5.38,.72)),.27-.124*(t-4.75),.115-.036*(t-4.75),10.9-.22*(t-4.75),67*patch["insert_scale"])
        if j==3:camera((x+.12,-.91,3.25),.44+.115*(t-7.5),-.036,10.5-.53*(t-7.5),74)
        if j==4:camera((.12,-.28,2.78),.34-.14*(t-9.5),.076,14.6,49)
        if j==5:
            camera((-.05,-.32,2.71),.083-.061*(t-11.5),.09,14.7+.47*(t-11.5),49)
            cam.data.dof.focus_distance+=C*3.38*(1-e(11.65,.87))
        if revised:
            # Read the clock before the cut. The pupil hits the mark ahead of the head.
            for side in [-1,1]:
                eye=rig['Eye'+str(side)]
                eye.location.z+=C*.061*(beat(2.31,.31)+beat(7.52,.28))
                eye.location.x+=C*.065*beat(12.31,1.07)
            if j==0:
                camera((.14,-.55,2.64),-.22+.087*t,.18,14.46-.28*t,49)
            if j==3:
                camera((x+.08,-.94,3.43),.59-.12*(t-7.5),.052,10.75-.7*(t-7.5),78)
                rig['Head'].rotation_euler.x+=.182*beat(8.77,.59)
            if j==4:
                camera((.155,-.22,2.69),-.157+.136*(t-9.5),.094,14.47,49)
            if j==5:
                if t<12.625:
                    camera((.02+.43*e(11.52,1),2.79,2.92),.025-.045*(t-11.5),.006,1.12,5.35)
                    cam.data.dof.focus_distance+=C*.52
                else:
                    camera((-.14,-.46,2.58),-.14+.05*(t-12.625),.155,13.75+.65*(t-12.625),48)
                    cam.data.dof.focus_distance+=C*2.58*(1-e(12.625,.46))
                    rig['Wing-1'].rotation_euler.y=.22+.95*beat(12.62,1.73)+.19*sin(14*t)*beat(12.62,1.68)
    return pose
