import cairocffi as c,numpy as np,cv2
# text, size, when it comes in after the start of the line, line on the screen, bold
L={"1":[[("You run a business.",74,0)]],"2":[[("Orders.",58,0),("Bills.",58,.65),("Staff.",58,1.28),("Customers.",58,1.86)],[("All on you.",58,3.8)]],"3":[[("Imagine having help.",74,0)]],"4":[[("Aidal helps you",74,0)],[("manage it all.",74,.75)]],"5":[[("You see what matters.",74,0)],[("You make the call.",74,1.65)]],"6":[[("Aidal",150,0)],[("Helps you manage your business.",50,1.45)]]}
_c={}
def lay(k,w,h):
    if k in _c: return _c[k]
    out=[]; n=L[k]; Y=h*(.905 if k=="6" else .900 if len(n)>1 else .915)
    for i,row in enumerate(n):
        s=c.ImageSurface(c.FORMAT_A8,8,8); x=c.Context(s); x.select_font_face("Poppins",0,0 if k=="6" and i else 1); x.set_font_size(row[0][1]); sp=x.text_extents("a a")[4]-2*x.text_extents("a")[4]; T=sum(x.text_extents(q[0])[4] for q in row)+sp*(len(row)-1); X=w/2-T/2
        for t,z,d in row:
            s=c.ImageSurface(c.FORMAT_A8,w,220); y=c.Context(s); y.select_font_face("Poppins",0,0 if k=="6" and i else 1); y.set_font_size(z); y.move_to(X,160); y.show_text(t); X+=y.text_extents(t)[4]+sp
            m=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(220,s.get_stride())[:,:w].astype(np.float32)/255; out.append((m,int(Y)-160,d))
        Y+=84 if k=="6" else 92
    _c[k]=out; return out
def put(o,k,t,a,b):
    h,w=o.shape[:2]; f=lambda u:max(0,min(1,u)); e=lambda u:f(u)**2*(3-2*f(u)); out=1-e((t-b+.3)/.3)
    y=np.arange(h,dtype=np.float32)/h; g=np.clip((y-.74)/.2,0,1); g=g*g*(3-2*g); o=o*(1-.62*e((t-a)/.4)*out*g)[:,None,None]; M=np.zeros((h,w),np.float32)
    for m,Y,d in lay(k,w,h):
        q=e((t-a-d)/.32)*out
        if q>0: Y+=int(round(14*(1-e((t-a-d)/.45)))); z=min(220,h-Y); M[Y:Y+z]=np.maximum(M[Y:Y+z],m[:z]*q)
    sh=cv2.GaussianBlur(M,(0,0),9)[...,None]; M=M[...,None]; o=o*(1-.45*sh); return o*(1-M)+np.float32([236,246,252])*M
