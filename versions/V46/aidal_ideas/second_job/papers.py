"""The pieces of the business: orders, bills, staff plans, customer messages. Drawn here, so every word is real."""
import cairocffi as c, numpy as np, random, math, glob
FONT="Poppins"
INK=(.16,.17,.20)
def T(x,s,X,Y,size,bold=False,col=INK,a=1):
    x.select_font_face(FONT,c.FONT_SLANT_NORMAL,c.FONT_WEIGHT_BOLD if bold else c.FONT_WEIGHT_NORMAL); x.set_font_size(size); x.set_source_rgba(*col,a); x.move_to(X,Y); x.show_text(s)
def W(x,s,size,bold=False):
    x.select_font_face(FONT,c.FONT_SLANT_NORMAL,c.FONT_WEIGHT_BOLD if bold else c.FONT_WEIGHT_NORMAL); x.set_font_size(size); return x.text_extents(s)[4]
def rr(x,X,Y,w,h,r):
    x.new_path(); x.arc(X+w-r,Y+r,r,-math.pi/2,0); x.arc(X+w-r,Y+h-r,r,0,math.pi/2); x.arc(X+r,Y+h-r,r,math.pi/2,math.pi); x.arc(X+r,Y+r,r,math.pi,1.5*math.pi); x.close_path()
def sheet(w,h,bg,r=6):
    s=c.ImageSurface(c.FORMAT_ARGB32,w,h); x=c.Context(s); rr(x,1,1,w-2,h-2,r); x.set_source_rgb(*bg); x.fill(); return s,x
def out(s,w,h): return np.frombuffer(bytes(s.get_data()),np.uint8).reshape(h,w,4).copy()
PRICE={"Bowl, large":35,"Cup, white":8,"Vase, tall":48,"Plate, blue":18,"Teapot":42,"Mug, green":12,"Jug, small":24}; ITEMS=list(PRICE)
NAMES=["Anna","Daniel","Maya","Omar","Lena","Tom","Sofia","Noah"]
ASK=["Is my order ready?","Can I change the date?","Do you deliver today?","Is the blue vase back?","Can I pay on Friday?","Do you have 40 cups?"]
PAPER=(.975,.965,.94)
def order(n):
    r=random.Random(n); w,h=420,560; s,x=sheet(w,h,PAPER); T(x,"ORDER",34,72,44,1); T(x,f"No. {1040+n}",34,108,22,a=.6)
    x.set_source_rgba(*INK,.8); x.rectangle(34,130,w-68,3); x.fill(); tot=0
    for i,it in enumerate(r.sample(ITEMS,4)):
        q=r.randint(1,9); p=PRICE[it]; tot+=q*p; Y=186+i*56; T(x,f"{q} x {it}",34,Y,25); t=str(q*p); T(x,t,w-34-W(x,t,25),Y,25)
    x.set_source_rgba(*INK,.35); x.rectangle(34,410,w-68,2); x.fill(); T(x,"Total",34,462,30,1); t=str(tot); T(x,t,w-34-W(x,t,30,1),462,30,1)
    T(x,f"For {r.choice(NAMES)}",34,516,22,a=.6); return out(s,w,h)
def bill(n):
    r=random.Random(n+50); w,h=420,560; s,x=sheet(w,h,(.98,.95,.93)); T(x,"BILL",34,72,44,1,(.72,.16,.12)); who=r.choice(["Rent","Electricity","Clay supplier","Insurance","Delivery van"]); T(x,who,34,112,26,a=.75)
    x.set_source_rgba(.72,.16,.12,.9); x.rectangle(34,134,w-68,4); x.fill()
    T(x,"To pay",34,206,24,a=.6); T(x,str(r.choice([240,380,615,920,1450])),34,290,82,1); T(x,"Due",34,372,24,a=.6); T(x,r.choice(["Today","Tomorrow","Friday","Monday"]),34,424,42,1)
    return out(s,w,h)
def staff(n):
    r=random.Random(n+90); w,h=600,430; s,x=sheet(w,h,(.94,.96,.97)); T(x,"STAFF",30,64,40,1,(.12,.30,.42)); D=["Mon","Tue","Wed","Thu","Fri"]
    for i,d in enumerate(D): T(x,d,150+i*88,118,22,1,a=.7)
    for j,nm in enumerate(r.sample(NAMES,4)):
        Y=140+j*66; T(x,nm,30,Y+36,23)
        for i in range(5):
            on=r.random()<.62; rr(x,146+i*88,Y+6,76,48,8); x.set_source_rgba(*((.20,.50,.62,.85) if on else (.5,.55,.6,.18))); x.fill()
    return out(s,w,h)
def cust(n):
    r=random.Random(n+130); w,h=560,250; s,x=sheet(w,h,(1,1,1),34); C=[(.86,.48,.22),(.25,.52,.42),(.36,.40,.68),(.70,.28,.36),(.24,.50,.66)][n%5]; nm=NAMES[(n*3+2)%8]
    x.arc(70,78,38,0,7); x.set_source_rgb(*C); x.fill(); T(x,nm[0],70-W(x,nm[0],40,1)/2,92,40,1,(1,1,1)); T(x,nm,128,72,30,1); T(x,"CUSTOMER",128,104,19,a=.5); T(x,ASK[n%len(ASK)],36,186,36)
    return out(s,w,h)
def ask(on=0.0):
    w,h=640,520; s,x=sheet(w,h,(1,1,1),40); x.arc(84,92,42,0,7); x.set_source_rgb(.86,.48,.22); x.fill(); T(x,"D",84-W(x,"D",44,1)/2,107,44,1,(1,1,1))
    T(x,"Daniel",150,84,34,1); T(x,"CUSTOMER",150,118,20,a=.5); T(x,"40 cups for Friday.",44,218,46,1); T(x,"Take the order?",44,282,40,a=.75)
    rr(x,44,350,250,112,30); x.set_source_rgba(.5,.55,.6,.20); x.fill(); T(x,"Not now",169-W(x,"Not now",36)/2,419,36,a=.7)
    rr(x,326,350,270,112,30); x.set_source_rgb(.93-.05*on,.55+.05*on,.16); x.fill(); T(x,"Yes",461-W(x,"Yes",44,1)/2,422,44,1,(1,1,1)); return out(s,w,h)
def allp(): return [f(i) for i in range(6) for f in(order,bill,staff,cust)]
if __name__=="__main__":
    import cv2; g=np.full((600,2090,3),60,np.uint8); X=20
    for f in(order,bill,staff,cust):
        p=f(1); h,w=p.shape[:2]; a=p[...,3:]/255; g[20:20+h,X:X+w]=(g[20:20+h,X:X+w]*(1-a)+p[...,:3]).astype(np.uint8); X+=w+15
    cv2.imwrite('/tmp/p.png',g)
