import cairocffi as c,numpy as np,cv2,functools
# from, to, lines, size, middle of the block as a share of the height, colour
A=[(.5,2.85,["He opened a shop","to make bowls."],66,.735),(3.15,6.6,["Nobody told him it came","with a second job."],66,.735),(6.85,8.9,["The shop closes at six."],66,.745),(10.0,12.35,["The second job doesn't."],66,.745),
 (13.1,16.45,["We're building Aidal,","an AI for the second job."],66,.735),(17.3,20.45,["What we're building"],38,.745),(21.3,23.9,["So he can get back","to the first."],66,.80),
 (24.6,99,["Aidal"],168,.775),(25.5,99,["An AI to help you manage your business."],44,.838),(26.3,99,["In the making."],44,.866)]
@functools.lru_cache(None)
def m(ls,z,w):
    H=int(z*1.36*len(ls)+z); s=c.ImageSurface(c.FORMAT_A8,w,H); x=c.Context(s); x.select_font_face("Poppins",0,1 if z>50 else 0); x.set_font_size(z)
    for i,t in enumerate(ls): e=x.text_extents(t); x.move_to(w/2-e[2]/2-e[0],z*1.15+i*z*1.36); x.show_text(t)
    a=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(H,s.get_stride())[:,:w].astype(np.float32)/255; return a,cv2.GaussianBlur(cv2.copyMakeBorder(a,90,90,0,0,0),(0,0),30)*2.2,cv2.GaussianBlur(a,(0,0),7)
def draw(o,t,L=A):
    h,w=o.shape[:2]; e=lambda u:max(0,min(1,u))**2*(3-2*max(0,min(1,u)))
    for a,b,ls,z,y in L:
        k=e((t-a)/.28)*(1-e((t-b+.25)/.25))
        if k<=0: continue
        q,d,s=m(tuple(ls),z,w); H=q.shape[0]; Y=int(y*h-H/2); D=np.clip(d,0,1)[...,None]*k; r=slice(Y-90,Y-90+D.shape[0]); o[r]=o[r]*(1-.62*D); r=slice(Y,Y+H); o[r]=o[r]*(1-.4*k*np.clip(s*1.5,0,1)[...,None]); o[r]=o[r]*(1-q[...,None]*k)+np.float32([232,244,252])*q[...,None]*k
    return o
