"""Words in a picture: handwriting that writes itself, and calm print."""
import cairocffi as c,numpy as np,cv2,functools
@functools.lru_cache(None)
def ink(t,font,size,bold=0,rot=0.0):
    s=c.ImageSurface(c.FORMAT_A8,8,8); x=c.Context(s); x.select_font_face(font,0,bold); x.set_font_size(size); e=x.text_extents(t); w,h=int(e[2]+size*1.2),int(size*2.2)
    s=c.ImageSurface(c.FORMAT_A8,w,h); x=c.Context(s); x.select_font_face(font,0,bold); x.set_font_size(size); x.move_to(size*.5-e[0],size*1.45); x.show_text(t)
    m=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(h,s.get_stride())[:,:w].astype(np.float32)/255
    if rot: q=int(abs(rot)*w*.02)+4; m=cv2.copyMakeBorder(m,q,q,0,0,0); m=cv2.warpAffine(m,cv2.getRotationMatrix2D((w/2,m.shape[0]/2),rot,1),(w,m.shape[0]))
    return m
def put(o,m,cx,cy,col,a=1.0,write=1.0,glow=0.0,left=None):
    """cx, cy: the middle (or left edge with left=True) in the picture; write: how much of it is written, from the left"""
    if a<=0 or write<=0: return o
    H,W=o.shape[:2]; h,w=m.shape
    if write<1: x=np.arange(w,dtype=np.float32)/w; m=m*np.clip((write*1.06-x)/.05,0,1)[None]
    if glow: g=cv2.GaussianBlur(m,(0,0),h*.12)*glow; m=np.clip(m+g,0,1)
    x0=int(round(cx if left else cx-w/2)); y0=int(round(cy-h/2)); X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+w),min(H,y0+h)
    if X1<=X0 or Y1<=Y0: return o
    q=(m[Y0-y0:Y1-y0,X0-x0:X1-x0]*a)[...,None]; r=o[Y0:Y1,X0:X1]; o[Y0:Y1,X0:X1]=r*(1-q)+np.float32(col)*q; return o
