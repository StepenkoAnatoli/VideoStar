"""What an animator adds by hand, made by code: speed lines, the frame of a blow, smears, held drawings, the look of a cel."""
import cv2,numpy as np,math
def spikes(w,h,cx,cy,seed,n=170,inner=.26,ink=(12,8,14),paper=None,thick=1.0,base=None):
    """Wedges of ink that run from the edge to a point. inner: how much round the point stays free (part of the width)."""
    g=np.random.default_rng(seed); k=2; im=np.full((h*k,w*k,3),paper,np.uint8) if base is None else cv2.resize(base,(w*k,h*k),interpolation=cv2.INTER_CUBIC); R=math.hypot(w,h)*k; a=0; P=[]
    while a<2*math.pi:
        a+=g.gamma(1.6,2*math.pi/n/1.6); r0=inner*w*k*g.uniform(.75,1.0) if g.random()<.35 else inner*w*k*g.uniform(1.0,2.1); d=g.gamma(1.3,.0062)*thick; q=lambda r,a:(int((cx*k+r*math.cos(a)*1.0)*16),int((cy*k+r*math.sin(a)*.72)*16)); P.append(np.array([q(r0,a),q(R,a-d),q(R,a+d)],np.int32))
    for p in P: cv2.fillConvexPoly(im,p,ink,cv2.LINE_AA,4)
    return cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
def blow(w,h,cx,cy,seed,dark=False):
    """The one or two pictures on which steel meets steel: ink on paper, a ragged ring and a star."""
    ink,pap=((12,8,14),(250,250,252)); ink,pap=(pap,ink) if dark else (ink,pap); im=spikes(w,h,cx,cy,seed,210,.20,ink,pap,1.5); g=np.random.default_rng(seed+9); n=64; R=w*.082
    ring=np.array([[cx+R*(1+(.34 if i%2 else -.02)*g.uniform(.4,1.4))*math.cos(2*math.pi*i/n),cy+R*(1+(.34 if i%2 else -.02)*g.uniform(.4,1.4))*math.sin(2*math.pi*i/n)] for i in range(n)]); cv2.fillPoly(im,[(ring*16).astype(np.int32)],ink,cv2.LINE_AA,4); hole=np.array([[cx+R*.86*(1+g.normal(0,.035))*math.cos(2*math.pi*i/40),cy+R*.86*(1+g.normal(0,.035))*math.sin(2*math.pi*i/40)] for i in range(40)]); cv2.fillPoly(im,[(hole*16).astype(np.int32)],pap,cv2.LINE_AA,4); return im
def ink(im,dark=(20,10,24),light=(250,250,252),at=None):
    """A drawing turned into two tones and its own outlines: for the picture after the blow."""
    g=cv2.bilateralFilter(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),9,40,9); at=at or float(np.percentile(g,58)); m=cv2.GaussianBlur((g>at).astype(np.float32),(0,0),1.1); m=np.clip((m-.35)/.3,0,1)[...,None]; e=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,15,5); e=cv2.GaussianBlur(e,(0,0),.7)[...,None]/255.; return (np.array(dark)*(1-m*e)+np.array(light)*m*e).astype(np.uint8)
def zoom(im,s,cx=.5,cy=.5,dx=0,dy=0):
    h,w=im.shape[:2]; return cv2.warpAffine(im,np.float32([[s,0,w*cx*(1-s)+dx],[0,s,h*cy*(1-s)+dy]]),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def rush(w,h,seed,col,ang=0,n=90):
    """The background of a dash: long streaks of the colours of the place."""
    g=np.random.default_rng(seed); im=np.full((h,w,3),col[0],np.uint8)
    for i in range(n): y=g.uniform(-.1,1.1)*h; L=g.uniform(.3,1.4)*w; x=g.uniform(-.5,1)*w; t=g.gamma(1.4,h*.006); c=col[1+int(g.integers(len(col)-1))]; p=np.array([[x,y],[x+L*.5,y-t],[x+L,y],[x+L*.5,y+t]]); cv2.fillConvexPoly(im,(p*16).astype(np.int32),tuple(int(v) for v in c),cv2.LINE_AA,4)
    return cv2.warpAffine(im,cv2.getRotationMatrix2D((w/2,h/2),ang,1.25),(w,h),borderMode=cv2.BORDER_REFLECT)
def cel(im,k,grain=2.2,glow=.30):
    """The last touch on every picture: a little glow of the lights (added so that nothing bright is burnt out) and the breath of film."""
    h,w=im.shape[:2]; b=cv2.GaussianBlur(cv2.subtract(cv2.resize(im,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),(165,165,165,0)),(0,0),8); b=cv2.resize(cv2.convertScaleAbs(b,alpha=glow*2.4),(w,h)); im=cv2.add(im,cv2.multiply(b,cv2.bitwise_not(im),scale=1/255))
    if grain<=0: return im
    g=np.random.default_rng(k%4).normal(0,grain,(h,w)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),.7)*1.5; return cv2.add(im,cv2.merge([g]*3),dtype=cv2.CV_8U)
