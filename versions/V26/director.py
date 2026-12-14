"""Parse ordered actions and stage them in shared coordinates."""
from puppets import *
import hashlib,re,struct


BRIEFS={
 'Nest':'An ivory winged crowned wheel automaton in a canyon spots an egg, looks, hesitates, watches it hatch and bows.',
 'Ember':'A copper wheel automaton in the ruins approaches a wilted flower, hesitates, gives its light, collapses, blooms and revives.',
 'Shell':'A coral stilt bird in the canyon spots an egg, chases it, trips, watches it hatch and bows.',
 'Echo':'A sapphire ribbon swimmer in the ocean searches for a calf, calls, waits, hears an answer and reunites.'}
RIG={'wheel':'wheel automaton robot','stilts':'stilt stilts bird','ribbon':'ribbon swimmer leviathan'}
PLACES={'ruins':'ruins garden','canyon':'canyon desert','ocean':'ocean sea reef'}
TARGETS={'plant':'bud flower plant','egg':'egg','kin':'kin calf family pod'}
COLORS={'copper':(0xc86228,0xffbf59),'coral':(0xf46650,0x812445),'sapphire':(0x225392,0x49dbd4),
        'jade':(0x169875,0x9be363),'violet':(0x6a48a7,0xffad80),'ivory':(0xe3d8bc,0x745d57)}
# action => seconds, lens width, framing, camera angle
ACTIONS={
 'approach':(2.7,5.82,'both',-.12),'hesitate':(2.3,2.52,'face',.31),
 'give':(2.6,4.91,'both',.12),'collapse':(2.1,3.75,'lead',-.19),
 'bloom':(3.3,5.33,'target',.13),'revive':(3,5.7,'both',.22),
 'spot':(2,5.32,'both',.08),'chase':(4,6.07,'both',-.24),
 'trip':(2.4,5.3,'both',.13),'hatch':(3.5,3.54,'target',.08),
 'bow':(3,5.6,'both',.25),'search':(3.5,7.3,'lead',-.25),
 'call':(3,3.82,'face',.28),'wait':(2.6,7.4,'both',.11),
 'answer':(3.3,6.6,'target',-.24),'reunite':(4,7.65,'both',.14),
 'look':(1.7,2.91,'face',.18),'rest':(2.2,5.62,'both',-.14)}
VERBS={'approaches':'approach','approach':'approach','hesitates':'hesitate','hesitate':'hesitate','gives':'give','give':'give','collapses':'collapse','collapse':'collapse','blooms':'bloom','bloom':'bloom','revives':'revive','revive':'revive','spots':'spot','spot':'spot','chases':'chase','chase':'chase','trips':'trip','trip':'trip','hatch':'hatch','hatches':'hatch','bows':'bow','bow':'bow','searches':'search','search':'search','calls':'call','call':'call','waits':'wait','wait':'wait','answer':'answer','answers':'answer','reunites':'reunite','reunite':'reunite','looks':'look','look':'look','rests':'rest','rest':'rest'}

def plan(prompt,seed=None):
    words=re.findall('[a-z]+',prompt.lower())
    if seed is None: seed=int(hashlib.sha256(prompt.encode()).hexdigest()[:4],16)
    if not 0<=seed<=65535:raise ValueError('seed outside 0..65535')
    def pick(table):
        hits=[k for k,v in table.items() if set(words)&set(v.split())]
        if len(hits)!=1:raise ValueError('Choose one of '+str(list(table)))
        return hits[0]
    rig=pick(RIG)
    world=list(PLACES).index(pick(PLACES))
    goal=pick(TARGETS)
    color,trim=COLORS[pick({k:k for k in COLORS})]
    acts=[VERBS[w] for w in words if w in VERBS]
    if len(acts)<2 or len(acts)>12:raise ValueError('Use 2–12 recognized actions')
    done=set()
    for a in acts:
        needs={'bloom':'give','revive':'bloom','collapse':'give','answer':'call','reunite':'answer','trip':'chase'}
        scope={'plant':'give collapse bloom revive','egg':'chase trip hatch','kin':'call answer reunite'}
        if a in needs and needs[a] not in done:raise ValueError(a+' requires '+needs[a])
        if any(a in v.split() and goal!=k for k,v in scope.items()):raise ValueError('Wrong target for '+a)
        if ('hatch' in done and a in ['chase','trip','hatch']) or (a in done and a in ['give','bloom','revive','collapse','answer','reunite']):raise ValueError('Repeated or reversed transition')
        done.add(a)
    return dict(prompt=prompt,seed=seed,rig=rig,color=color,trim=trim,world=world,goal=goal,
                count=4+seed%4,traits=sorted(set(words)&{"winged","crowned","antlered","striped"}),actions=acts)

def ease(v):
    v=max(0,min(1,v))
    return v*v*(3-2*v)
def timing(p):
    total=sum(ACTIONS[a][0] for a in p['actions'])
    at=0
    for a in p['actions']:
        length=ACTIONS[a][0]/total
        yield a,at,length
        at+=length

def frame(p,f):
    scene=Set()
    b=scene.ball
    t=f*18
    start=0
    past={}
    for a,start,length in timing(p):
        if f<start+length:break
        past[a]=1
    u=(f-start)/length
    def progress(name,l=0,r=1):
        return ease((u-l)/(r-l)) if name==a else past.get(name,0)
    def here(name):return int(a==name)
    goal=p['goal']
    rig=p['rig']
    sea=p['world']==2
    ht={'wheel':.97,'stilts':1.2,'ribbon':1.32}[rig]
    face={'wheel':.65,'stilts':.68,'ribbon':.08}[rig]
    approach=progress('approach',0,.85)
    chase=progress('chase')
    trip=progress('trip',0,.51)
    bow=sin(pi*u)**2*here('bow')
    give=progress('give',.14,.85)
    off=progress('collapse',.12,.56)-progress('revive',.23,.63)
    grow=progress('bloom',.09,.94)
    back=progress('revive',0,.42)
    hatch=progress('hatch',.44,.67)
    search=progress('search')
    answer=progress('answer')
    meet=progress('reunite',0,.86)
    call=here('call')*sin(pi*u)**2
    travel=1.62*approach+7.1*chase+.96*trip+3.4*search+.88*meet
    x=-1.26+travel-(1.32 if 'approach' in p['actions'] else 0)
    if goal=='kin':x-=3.62
    move=t*1.95 if rig=='ribbon' else travel*(2.44 if rig=='wheel' else 4.32)
    y=ht+(.022*sin(3*t) if rig!="wheel" else 0)+(.08*abs(sin(move))*here('chase'))-.066*off
    if sea:y+=.21*sin(t*1.43)+.31*call
    tx=1.02+6.76*chase+.69*trip
    ty=.38
    if goal=='kin':
        tx=x+3.85-2.13*answer-.34*meet
        ty=y+.34+.3*sin(2*t)-.86*meet
    if goal=='egg':ty=.332+.112*abs(sin(t*6))*here('chase')+.37*sin(pi*progress('trip'))+.13*hatch
    if goal=='plant':ty=.372+grow*1.39
    lean=-.295*here('approach')*sin(2*pi*u)*ease(1-u)-.25*here('chase')-.154*bow
    lean+=.162*sin(pi*u)*here('hesitate')-.44*off+.13*call
    lean+=.08*sin(t*1.34) if rig=='ribbon' else .025*sin(3*t)
    if 'trip' in p['actions']:
        fall=trip-progress('bow',0,.37)
        lean-=1.12*fall
        y-=.52*fall
    if a=='trip':y+=.386*sin(pi*min(u*2,1))
    dx=.88-.47*here('hesitate')-.64*here('look')*sin(2*pi*u)
    dy=max(-1,min(1,ty-y-face))
    awake=1-off
    if a=='bow':awake*=1-bow
    if a=='rest':awake*=1-sin(pi*u)**4
    if goal=='plant':
        lx=(x+.08)*(1-give)+tx*give
        ly=(y-.07)*(1-give)+ty*give+.58*sin(pi*give)
        power=.72-.63*off+.67*grow
        if give>.005 and give<.999:b(lx,ly,.59,.134,.134,.134,LIGHT,LIT)
        scene.flower(tx,grow,t)
        if 0<back<1:
            lx,ly=tx+(x-tx)*back,ty+(y-ty-.08)*back+.363*sin(pi*back)
            b(lx,ly,.57,.112,.112,.112,LIGHT,LIT)
        if grow>.1:
            for i in range(7):
                k=ease(grow*2-.11*i)
                if k>.01:
                    for s in (-1,1):
                        xx=tx+s*(.42+i*.365)
                        b(xx,.026,-.14,.265*k,.142*k,.16,0x4f983d,FELT)
                        if back>.08:
                            rise=ease(1.55*back-.096*i)
                            if rise>.02:
                                with scene.joint(xx,.038,-.24,size=rise*(.21+.05*sin(i*77))):
                                    scene.flower(0,1,t)
    elif goal=='egg':
        lx,ly,power=tx,ty,.12
        b(tx,.015,.4,.409,.053,.02,0,-1)
        if hatch<.98:
            scene.egg(tx,ty,t,travel*2.2+.275*sin(u*39)*here('hatch'),1-hatch*.97)
        if hatch>.02:
            scene.flip=-1
            scene.actor(p,tx,(.481 if rig=='stilts' else .393*ht)+.482*sin(hatch*pi),t,3*t,-.11,(-1,.64),1,.393*hatch,.32,-.19)
            scene.flip=1
            for s in (-1,1):b(tx+s*.387,.071,.54,.128,.055,.056,MILK,0,s*.27)
    else:
        lx,ly,power=x+.61,y+.76,.31+call
        if answer>.01:
            scene.flip=-1
            scene.actor(p,tx,ty,t,t*3.14,.07,(-.71,-.24),size=.49*(.55+.45*ease(answer*3)),z=.53,turn=-.15)
            scene.flip=1
        if meet>.01:
            for j in range(2):
                scene.actor(p,x-1.4-j*.89,y+.86+.13*sin(t+j),t,t*2.4+j,.17,(.47,0),size=.34*meet,z=-.52)
        if a in ('call','answer'):
            for k in range(3):
                r=(u-.2*k)*2.78
                if .02<r<1.85:
                    for j in range(53):
                        v=(j/52-.5)*1.71
                        b((x+.85+r*cos(v)) if a=='call' else tx-r*cos(v), (y if a=='call' else ty)+r*sin(v),-.12,.014,.026,.014,0x59c5ce,LIT,v)
    accent=(1-give+int(back>.94) if rig=='wheel' else here('chase') if rig=='stilts' else call)
    if rig=='wheel' and a=='bow':
        lean-=.245*bow
    scene.actor(p,x,y,t,move,lean,(dx,dy),awake,turn=.11+.124*sin(t*1.33),accent=accent)
    # Foreground and midground share the camera transform.
    rng=Random(p['seed'])
    for j in range(48):
        xx=rng.uniform(-10,13)
        if sea:
            h=rng.uniform(.26,1.45)
            for k in range(4):
                b(xx+.15*k,-.5,-1.8,.079,h*rng.uniform(.55,1.1),.117,0x115766,0,.31*sin(t+xx+k))
        else:
            b(xx,-.053,-1.36,.21*rng.random()+.035,.069*rng.random()+.024,.117,0x623945 if p['world'] else 0x343943)
            if p['world']==0 and j%5==0:
                h=rng.uniform(.5,2.4)
                for k in range(int(h/.25)):
                    b(xx,.115+k*.235,-2.53,.245,.171,.22,0x324444)
                b(xx,.124+int(h/.25)*.235,-2.53,.33,.084,.224,0x586359)
            if p['world']==1 and j%3==0:
                for k in range(3):
                    b(xx+.09*k,.039,-1.76,.057,.1+rng.random()*.19,.08,0xa84445,0,.45-k*.38)
    _,width,subject,angle=ACTIONS[a]
    cx={'lead':x,'target':tx,'face':x+.33,'both':(x+tx)*.5}[subject]
    cy={'lead':y+.2,'face':y+face,'target':ty+.26,'both':1.17 if not sea else y+.09}[subject]
    if a=='bloom':cy=1.19;cx=tx-.57
    if a=='hatch':cy=.679
    if a=="answer":cx=tx-1.18-2.74*(1-ease(u*3))
    if a in ('chase','spot'):cy=1.21
    if a=='trip':cy=1.11
    if a=='give':cy=1.086
    if a=='revive':cy=1.17;width=5.32+1.72*ease(u)
    if a=='reunite':cx=x-.34
    if a=='wait':cx=x+1.19
    if a=='collapse':cy=1.132
    if a=='search':cx=x+.79
    width*=1-.083*ease(u)
    angle+=.092*u
    elevation=-.068 if subject=='face' else .061
    return struct.pack('14f',t,p['world'],cx,cy,width,angle,elevation,lx,ly,.62,power,1-.6*off+.6*grow,1,len(scene.data)//15)+scene.data.tobytes()
