import cv2,numpy as np,math
from PIL import Image,ImageDraw,ImageFont
F='/home/claude/x/gate/fonts/'
R=lambda s:np.random.default_rng(s)
def outline(m,r): return cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
def sfx(path,text,size,top,bot,edge='#0b0414',glow='#8a2cff',font='BlackHanSans-Regular.ttf',seed=1,arc=10,vertical=False,shear=-.18,stroke=16):
    """Hand-lettered sound word: every syllable has its own size, tilt and torn edge."""
    rg=R(seed); f=ImageFont.truetype(F+font,size); n=len(text); W,H=(int(size*1.7),int(size*1.0*n+size)) if vertical else (int(size*1.0*n+size*1.0),int(size*2.1)); M=np.zeros((H,W),np.uint8)
    for i,c in enumerate(text):
        g=Image.new('L',(int(size*1.6),)*2); ImageDraw.Draw(g).text((size*.8,size*.8),c,255,font=f,anchor='mm'); g=np.array(g)
        k=1+.22*(i/max(1,n-1)) + rg.uniform(-.05,.05); a=rg.uniform(-arc,arc); T=cv2.getRotationMatrix2D((size*.8,size*.8),a,k); T=np.vstack([T,[0,0,1]]); S=np.float64([[1,shear,-shear*size*.8],[0,1,0],[0,0,1]]); T=S@T
        cx,cy=(W/2+rg.uniform(-.06,.06)*size,size*(.95+i*1.0)) if vertical else (size*(.95+i*.98),H/2+rg.uniform(-.08,.08)*size)
        T=np.float64([[1,0,cx-size*.8],[0,1,cy-size*.8],[0,0,1]])@T; M=np.maximum(M,cv2.warpAffine(g,T[:2],(W,H),flags=cv2.INTER_CUBIC))
    # torn like a fast brush: thin slivers slide along the stroke direction, and tips are pulled out to points
    y,x=np.mgrid[:H,:W].astype(np.float32); an=math.radians(-20); u=y*math.cos(an)-x*math.sin(an); band=size*.036; idx=np.floor(u/band).astype(int); idx-=idx.min(); sl=rg.standard_normal(idx.max()+2)*size*.022*(rg.random(idx.max()+2)>.45)
    dx=sl[idx].astype(np.float32); big=cv2.resize(M,None,fx=1,fy=1); M=cv2.remap(big,x+dx*math.cos(an),y+dx*math.sin(an),cv2.INTER_LINEAR); dry=np.zeros((H,W),np.uint8)
    for _ in range(7*n):
        q=rg.uniform(0,W),rg.uniform(0,H); l=rg.uniform(.25,.8)*size; w=rg.uniform(1.5,.02*size); c,s_=math.cos(an),math.sin(an); cv2.fillConvexPoly(dry,np.int32([[q[0],q[1]],[q[0]+l*.5*c-w*s_,q[1]+l*.5*s_+w*c],[q[0]+l*c,q[1]+l*s_],[q[0]+l*.5*c+w*s_,q[1]+l*.5*s_-w*c]]),255,cv2.LINE_AA)
    body=cv2.subtract(M,dry); e1=outline(M,stroke); e2=outline(M,stroke+7); gl=cv2.GaussianBlur(e2,(0,0),size*.09)
    hx=lambda h:np.float32([int(h[i:i+2],16) for i in (5,3,1)])
    v=(y/H)[:,:,None]; v=np.clip((v-.2)/.6,0,1); col=hx(top)*(1-v)+hx(bot)*v; o=np.zeros((H,W,3),np.float32)+hx(glow); al=gl.astype(np.float32)/255*.75
    for m,c in ((e2,hx('#f4eaff')),(e1,hx(edge)),(body,col)):
        q=(m.astype(np.float32)/255); o=c*q[:,:,None]+o*(1-q[:,:,None]); al=al+q*(1-al)
    cv2.imwrite(path,np.dstack([np.clip(o,0,255),al*255]).astype(np.uint8)); return W,H
def wrap(lines,f):
    d=ImageDraw.Draw(Image.new('L',(8,8))); return max(d.textlength(l,font=f) for l in lines)
def balloon(path,lines,kind='talk',size=66,tail=None,seed=3):
    """talk: ellipse; shout: spiky star; king: black, jagged, violet; think: dark box. tail=(dx,dy) from the centre."""
    font={'talk':'ComicNeue-Bold.ttf','shout':'Bangers-Regular.ttf','king':'Bangers-Regular.ttf','think':'ComicNeue-BoldItalic.ttf'}[kind]; f=ImageFont.truetype(F+font,size*2); lh=size*2*1.08; tw=wrap(lines,f); th=lh*len(lines); rg=R(seed)
    ax,ay=(tw/2+size*.9,th/2+size*.7) if kind=='think' else (tw/2*1.17+size*.55,th/2*1.3+size*.7)
    P=int(size*3.2)+(int(max(abs(tail[0]),abs(tail[1]))*2) if tail else 0); W,H=int(ax*2+P*2),int(ay*2+P*2); cx,cy=W/2,H/2; shape=Image.new('L',(W,H)); d=ImageDraw.Draw(shape)
    if kind=='think': d.rectangle([cx-ax,cy-ay,cx+ax,cy+ay],255)
    else:
        pts=[]; n=720
        spikes=34
        for i in range(n):
            t=2*math.pi*i/n; ex=2/2.5; x=math.copysign(abs(math.cos(t))**ex,math.cos(t)); y=math.copysign(abs(math.sin(t))**ex,math.sin(t)); pts.append((x,y,t))
        if kind=='talk': d.polygon([(cx+x*ax,cy+y*ay) for x,y,_ in pts],255)
        else:
            q=[]
            for i in range(spikes*2):
                x,y,_=pts[int(i*n/(spikes*2))]; k=1.0 if i%2 else 1+rg.uniform(.16,.42)*(1.15 if kind=='shout' else .8); q.append((cx+x*(ax+(k-1)*ay*1.3),cy+y*ay*k))
            d.polygon(q,255)
    if tail:
        tx,ty=tail[0]*2,tail[1]*2; L=math.hypot(tx,ty); nx,ny=-ty/L,tx/L; b=size*.62; ux,uy=tx/L,ty/L; s=.55*min(ax,ay); d.polygon([(cx+ux*s+nx*b,cy+uy*s+ny*b),(cx+tx,cy+ty),(cx+ux*s-nx*b,cy+uy*s-ny*b)],255)
    m=np.array(shape); st=9 if kind!='think' else 6; e=outline(m,st)
    fillc,edgec,txt={'talk':((255,255,255),(16,8,16),(16,8,16)),'shout':((255,255,255),(16,8,16),(16,8,16)),'king':((18,6,14),(255,70,176),(255,255,255)),'think':((26,10,18),(255,110,190),(255,255,255))}[kind]
    sh=cv2.GaussianBlur(e,(0,0),16 if kind in('king','think') else 9).astype(np.float32)/255; o=np.zeros((H,W,3),np.float32)+(np.float32(edgec) if kind=='king' else 0); al=sh*(.8 if kind=='king' else .5)
    T=Image.new('L',(W,H)); dt=ImageDraw.Draw(T)
    for i,l in enumerate(lines): dt.text((cx,cy+(i-(len(lines)-1)/2)*lh),l,255,font=f,anchor='mm')
    for q,c in ((e,edgec),(m,fillc),(np.array(T),txt)):
        q=q.astype(np.float32)/255; o=np.float32(c)*q[:,:,None]+o*(1-q[:,:,None]); al=al+q*(1-al)
    r=np.dstack([np.clip(o,0,255),al*255]).astype(np.uint8); r=cv2.resize(r,(W//2,H//2),interpolation=cv2.INTER_AREA); cv2.imwrite(path,r); return r.shape
if __name__=='__main__':
    D='scene/layers/'; sfx(D+'w_rumble.png','쿠구구구',330,'#c89aff','#6a22d0',glow='#a040ff',seed=4,vertical=True); sfx(D+'w_spark.png','파지직',300,'#ffffff','#b66bff',seed=7,glow='#9a3cff'); sfx(D+'w_boom.png','콰아앙',430,'#ffffff','#ff4a5e',edge='#1a0208',glow='#ff2a48',seed=9,arc=14,stroke=20); sfx(D+'w_kneel.png','쿵',620,'#cda4ff','#4a1296',seed=2); sfx(D+'w_thump.png','두근',340,'#dff4ff','#3a8cff',seed=5,glow='#2a7cff',font='EastSeaDokdo-Regular.ttf')
    B='../text2/'; import os; os.makedirs(B,exist_ok=True)
    balloon(B+'b01.png',['EVERYONE ELSE RAN.'],'think'); balloon(B+'b02.png',['I WAS TIRED','OF RUNNING.'],'think')
    balloon(B+'b03a.png',['DOHA, NO!!'],'shout',112,(70,-270)); balloon(B+'b03b.png',['YOU HAVE NO POWER!','GET BACK! GET BACK!!'],'shout',84,(30,-270)); balloon(B+'b04.png',["THAT'S WHAT",'I TOLD THEM.'],'talk',70,(-90,-230))
    balloon(B+'b05.png',['WHO DARES STAND','BEFORE MY GATE?'],'king',84); balloon(B+'b07.png',['YOU WILL','KNEEL!!'],'king',140); balloon(B+'b08.png',['...MY LORD.'],'king',92); balloon(B+'b09.png',['WHAT...','ARE YOU?'],'talk',74,(60,-220)); balloon(B+'b10a.png',['OH... I FORGOT','TO MENTION.'],'talk',74,(50,-250)); balloon(B+'b10b.png',['THE GATE','IS MINE.'],'talk',104,(50,-300))
    bgc=np.zeros((1500,2500,3),np.uint8)+np.uint8([90,50,70]); x=y=0; hh=0
    for p in [D+f for f in('w_rumble.png','w_spark.png','w_boom.png','w_kneel.png','w_thump.png')]+[B+f for f in('b01.png','b03a.png','b03b.png','b04.png','b05.png','b07.png','b10b.png')]:
        i=cv2.imread(p,-1); i=cv2.resize(i,None,fx=.45,fy=.45,interpolation=cv2.INTER_AREA); h,w=i.shape[:2]
        if x+w>2500: x=0; y+=hh; hh=0
        if y+h>1500: continue
        a=i[:,:,3:]/255.; bgc[y:y+h,x:x+w]=(i[:,:,:3]*a+bgc[y:y+h,x:x+w]*(1-a)).astype(np.uint8); x+=w; hh=max(hh,h)
    cv2.imwrite('/tmp/letters.jpg',bgc)
