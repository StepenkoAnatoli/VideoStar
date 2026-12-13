def pilot():
    patch=dict(foot=.038,ribbon=.002,insert_scale=1.24)
    prior=set(s.objects)
    legs=[]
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
    for side in [-1,1]:
        joint('Lid'+str(side),(x+.444*side,-.761,3.30),'Head')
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
        legs.append([cyl((u,0,.57),.115,.48,'gold') for _ in range(2)])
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
        # Domed lid. Hinge from the upper brow onto the eyeball.
        pts=[];faces=[]
        for row in range(13):
            a=.012+row*(pi/2-.012)/12
            for col in range(32):
                th=col*pi/16
                pts.append(loc((u+.548*cos(th)*sin(a),-.761+.439*sin(th)*sin(a),3.30+.632*cos(a))))
                i=32*row+col;other=32*row+(col+1)%32
                if row:faces.append((i-32,i,other,other-32))
        mesh=b.data.meshes.new('Eyelid');mesh.from_pydata(pts,[],faces);mesh.update()
        lid=b.data.objects.new('Hinged lid',mesh);s.collection.objects.link(lid);mesh.materials.append(mats['orange'])
        mod=lid.modifiers.new('Shell','SOLIDIFY');mod.thickness=.0004
        for poly in mesh.polygons:poly.use_smooth=True
        tie(lid,'Lid'+str(side))
        k='Eye'+str(side)
        tie(egg((u,-1.133,3.30),(.226,.178,.312),'black'),k)
        tie(egg((u-.057,-1.296,3.426),(.069,.055,.077),'white'),k)
        tie(egg((u,-1.052,3.823),(.26,.09,.056),'walnut',rot=(0,.18*side,0)),'Brow'+str(side))
    head(egg((x,-1.211,3.031),(.377,.435,.172),'amber'))
    tie(egg((x,-1.203,2.902),(.294,.315,.118),'gold'),'Bill')
    if style=='Islands':
        for side in [-1,1]:
            head(egg((x+side*1.122,.026,3.42),(.183,.379,.395),'walnut'))
            head(egg((x+side*1.211,.026,3.42),(.123,.27,.27),'gold'))
    head(egg((x,.03,4.227),(1.18,1.075,.44),'walnut' if style=='Islands' else 'wine'))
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
    def pose(t):
        def e(a,d):return ease((t-a)/d)
        def beat(a,d):return sin(pi*e(a,d))
        frame=round(t*24)
        extra.location.z=C*(2.49+heights[frame])
        if revised:
            # Seal initially faces away, signed label turns into view before release.
            extra.rotation_euler.z=-pi*(1-e(4.63,.84))
            rig['Wing-1'].rotation_euler.y=.2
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
            rig['Lid'+str(side)].rotation_euler.x=-1.21*eye.scale.z+.11
            eye.location.y=C*.25*(1-eye.scale.z)
            eye.location.x=C*(.094-.112*e(12.95,.27)-.105*beat(8.36,.52))
            eye.location.z=C*(.09*look-.045)
            brow=rig['Brow'+str(side)]
            brow.location.z=C*(.103*look-.088*beat(8.72,1.24))
            brow.rotation_euler.y=side*(.28*beat(7.67,1.32)-.48*beat(8.76,1.86))
            rig['Wing'+str(side)].rotation_euler.y=-side*(.17+.24*hurry*sin(13*t)+(.99*e(9.19,.6)-.79*e(11.72,1.03) if side==1 else .45*beat(5.55,1.12)))
        sign=rig['Signal']
        sign.location=(C*1.98,C*1.99,C*(-5.2*(1-q)))
        sign.rotation_euler.y=.06+.17*exp(-6*max(0,t-10.01))*sin(18*max(0,t-10.01))
        if style=="Islands":
            sign.location.z=C*(-1.53*(1-q))
            sign.scale=(.001+.999*q,)*3

        rig['Body'].scale=(1+.018*sin(t*3),1,1+.023*cos(t*3))
        for k,pair in enumerate(legs):
            # Two equal links. Solve for the knee behind the planted ankle.
            u=x+(k*2-1)*.45
            ankle=Vector((u,-.072,.256))
            hip=Vector((u+.056*sin(t*3),0,1.037+rig['Body'].location.z/C))
            mid=(ankle+hip)*.5
            knee=mid+Vector((0,1,0)).cross(hip-ankle).cross(hip-ankle).normalized()*sqrt(max(0,.48**2-(hip-ankle).length_squared*.25))
            for o,a,h in zip(pair,[ankle,knee],[knee,hip]):
                o.location=loc((a+h)*.5);o.rotation_euler=(h-a).to_track_quat('Z','Y').to_euler()
        if revised:
            rig['Body'].rotation_euler.y+=.09*beat(5.74,.65)-.06*beat(6.18,.47)
            rig['Head'].rotation_euler.x+=.19*beat(8.74,.69)
            rig['Head'].rotation_euler.z-=.38*beat(11.76,2.53)
            rig['Wing-1'].rotation_euler.y+=.95*beat(11.77,2.81)+.16*beat(11.77,2.81)*sin(13*t)
            rig['Wing1'].rotation_euler.y-=.59*beat(5.61,.77)
            rig['Bill'].rotation_euler.x+=.27*beat(12.27,1.42)
        return look
    for pair in legs:moving.extend(pair)
    return pose,set(s.objects)-prior,rig
