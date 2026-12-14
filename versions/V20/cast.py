def actor(x,role):
    patch=dict(foot=.038,ribbon=.002,insert_scale=1.24)
    prior=set(s.objects)
    legs=[]
    sign=1 if role==0 else -1
    b.ops.object.armature_add(enter_editmode=True)
    arm=b.context.object;arm.name=['Pip','Moss'][role]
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
    joint('Chin',(x,-1.02,2.965),'Head')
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
    tie(egg((x,-1.203,2.878),(.314,.358,.104),'peach'),'Bill')
    tie(egg((x,-1.18,2.91),(.266,.30,.07),'wine'),'Chin')
    if style=='Fold':
        for side in [-1,1]:
            head(egg((x+side*1.122,.026,3.42),(.183,.379,.395),'walnut'))
            head(egg((x+side*1.211,.026,3.42),(.123,.27,.27),'gold'))
    if not role:
        head(egg((x,.03,4.227),(1.18,1.075,.44),'walnut' if style=='Fold' else 'wine'))
        head(cyl((x,0,4.117),1.087,.224,'ink'))
        head(cyl((x,0,4.034),1.098,.05,'gold'))
        head(egg((x,-.683,4.043),(1.046,.81,.116),'sea'))
        head(cyl((x,-1.069,4.286),.214,.092,'gold',turn))
        head(box((x,-1.137,4.284),(.24,.037,.153),'ivory',.014))
        for side in [-1,1]:head(box((x+.06*side,-1.164,4.306),(.14,.02,.025),'copper',.005,(0,-side*.55,0)))
    else:
        for a in [-1,0,1]:
            head(egg((x+.24*a,0,4.41-.12*abs(a)),(.193,.36,.48),'sky',(0,a*.53,0)))
        for a in [-1,1]:
            b.ops.mesh.primitive_torus_add(major_radius=.488*C,minor_radius=.031*C,location=loc((x+.52*a,-1.223,3.34)))
            head(end('gold',turn,0,True))
        head(box((x,-1.26,3.392),(.164,.07,.053),'gold'))
        for o in set(s.objects)-prior:
            if o.type=='MESH':
                k=o.data.materials[0].name
                o.data.materials[0]=mats[{'orange':'sea','red':'sky','teal':'wine'}.get(k,k)]
    for pair in legs:moving.extend(pair)
    def animate(t):
        def e(a,d):return ease((t-a)/d)
        def pulse(a,d):return sin(pi*e(a,d))
        gape,rounding=map(max,zip(*(mouth(t,q) for q in takes[role::2])))
        jaw=rig['Bill'];jaw.rotation_euler.x=.56*gape
        jaw.location.z=-C*.092*gape;jaw.scale.x=1-.28*rounding
        chin=rig['Chin'];chin.scale=(1-.25*rounding,1,1+1.25*gape);chin.location.z=-C*.092*gape
        down=e(3.8+role*.54,.35)-e(7.33,.29)+e(8.58,.36)-e(10.54,.44)
        hope=e(12.42+(.5 if not role else 0),.52)
        worried=e(6.75+role*.41,.58)-hope
        look=e(1.04+.29*role,.32)-down*.52
        surprise=pulse(7.26+.46*role,.69)
        nod=sum(pulse(u,.44) for u in ([.12,3.65,4.55,11.16,13.97] if not role else [1.49,2.69,5.96,8.89,9.95,12.8]))
        dip=pulse(10.45+.19*role,1.56)
        rig['Body'].location.z=C*(.036*sin(t*4+role)+.078*surprise-.092*dip+.042*nod)
        rig['Body'].rotation_euler.y=sign*(.055*look-.12*surprise+.06*dip)
        yaw=.31+.46*look+.13*down
        if style!='Glow':yaw-=.58*hope
        if revised:
            # Moss leans in to reassure Pip. Pip starts with a nervous glance.
            yaw-=.34*hope
            rig['Body'].rotation_euler.y+=sign*(.135*hope-.097*pulse(.23,1.46))
            if not role:
                worried+=.81*(1-e(1.8,1.2))
                yaw+=.21*sin(7*t)*(1-e(.08,1.2))
                dip+=.36*pulse(.21,1.23)
            else:
                nod+=.68*pulse(12.26,.71)
            down-=.57*hope
            if not role:
                surprise+=.83*pulse(13.48,.58)
                rig['Body'].location.z+=C*.12*pulse(13.5,.67)
            else:
                yaw+=.18*pulse(11.46,1.13)
        rig['Head'].rotation_euler=(.27*down+.12*nod+.21*dip-.21*surprise-.15*hope,sign*(.06*sin(t*2+role)-.14*worried+.12*hope),sign*yaw)
        rig['Scarf'].rotation_euler.y=.15*sin(4*t+role)+.18*surprise
        for side in [-1,1]:
            k=str(side)
            clicks=([1.14,4.01,7.34,10.68,13.04] if not role else [.83,2.16,4.38,7.68,9.27,12.39])
            blink=min(abs(t-y) for y in clicks)
            eye=rig['Eye'+k];eye.scale.z=.05+.95*ease(blink/.112)
            rig['Lid'+k].rotation_euler.x=-1.21*eye.scale.z+.11
            eye.location.y=C*.25*(1-eye.scale.z)
            eye.location.x=C*sign*(.132-.09*down-.1*hope+.018*sin(5*t))
            eye.location.z=C*(.062*surprise-.107*down-.068*dip+.064*hope)
            brow=rig['Brow'+k];brow.location.z=C*(.07*surprise-.055*worried+.032*nod)
            brow.rotation_euler.y=side*(.29*worried-.16*nod)
            wave=(pulse(.1,1.3)+pulse(3.46,1.45)+pulse(11,1.28)) if not role else (pulse(1.34,1.8)+pulse(5.5,1.6)+pulse(8.7,1.7)+pulse(12.47,2))
            if revised and side==sign:wave+=1.02*e(11.87+.55*(1-role),1.1)
            rig['Wing'+k].rotation_euler.y=-side*(.23+.22*surprise+(.88*wave if sign==side else .41*hope))
        for j,pair in enumerate(legs):
            u=x+(j*2-1)*.45
            ankle=Vector((u,-.072,.256));hip=Vector((u,0,1.037+rig['Body'].location.z/C))
            knee=(ankle+hip)/2+Vector((0,-1,0))*sqrt(.48**2-(hip-ankle).length_squared/4)
            for o,a,h in zip(pair,[ankle,knee],[knee,hip]):
                o.location=loc((a+h)*.5);o.rotation_euler=(h-a).to_track_quat('Z','Y').to_euler()
    return animate
