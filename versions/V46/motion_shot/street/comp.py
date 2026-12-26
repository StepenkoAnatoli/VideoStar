"""Final picture: painted street + ground shadow + figure + light, dust and grain. python comp.py frames.npy out.mp4 [only frames]"""
import sys
from keyguide import *
import subprocess
rng=np.random.default_rng(4); FPS=16; OW,OH=1080,1920
C1=np.array(S.cam(1),float); d=np.array(json.load(open('d0.json')))
hp=np.array(json.load(open('hip.json')))
# dust: points in the street around his path, drifting toward the camera with the wind
ND=420; D0=np.stack([rng.uniform(-6,6,ND),rng.uniform(-14,5,ND),rng.uniform(0,5.5,ND)],1); VD=np.stack([rng.uniform(-.25,.25,ND),rng.uniform(.5,1.4,ND),rng.uniform(-.12,.25,ND)],1); SZ=rng.uniform(.004,.016,ND)**1.0; side=np.cross([0,0,1],d)
def cam_pts(m,p): R,t=m[:,:3],m[:,3]; q=(p-t)@R; z=-q[:,2]; k=S.f*OH/np.maximum(z,1e-3); return q[:,0]*k+OW/2,-q[:,1]*k+OH/2,z
def key(im):
    f=im.astype(np.float32); b,g,r=f[...,0],f[...,1],f[...,2]; ex=g-np.maximum(r,b); a=1-np.clip((ex-14)/50,0,1); g2=np.minimum(g,(r+b)*.5+2); f[...,1]=g2
    a=cv2.GaussianBlur(cv2.erode(a,np.ones((3,3))),(0,0),.7); return f,a
def soft(im,s,k=8):
    h,w=im.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(im,(w//k,h//k),interpolation=cv2.INTER_AREA),(0,0),s/k),(w,h),interpolation=cv2.INTER_LINEAR)
HW=json.load(open('headwin.json')); HEAD=None
Yn=np.linspace(0,1,1920).astype(np.float32)
def make(i,fig,t):
    m=np.array(S.cam(i),float); bg,_=frame(S,i,OW,OH,2); bg=bg.astype(np.float32); a,z=S.ids(S.cam(i),OW,OH)
    sh=cv2.resize(cv2.imread(f'fig/s_{i:04d}.png',0),(OW,OH)); near=(a==0)&(z<20); dk=cv2.GaussianBlur(((sh<40)&near).astype(np.float32),(0,0),2.2)[...,None]; bg=bg*(1-.82*dk)*np.float32([1,.98,.98])
    fig=np.clip(fig.astype(np.float32)*np.float32([1,1,1]),0,255).astype('uint8'); x,y,hh=C[i-1]; h,w=fig.shape[:2]; f,al=key(fig); k=hh/h; M=np.float32([[k,0,x-w/2*k],[0,k,y-h/2*k]]); f=cv2.warpAffine(f,M,(OW,OH),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE); al=np.clip(cv2.warpAffine(al,M,(OW,OH),flags=cv2.INTER_LINEAR),0,1)[...,None]
    if HEAD is not None:                                          # the head from its own close-up pass, down to the collar
        hd=np.clip(HEAD[i-1][...,::-1].astype(np.float32)*np.float32([1,1,1]),0,255).astype('uint8'); hf,ha=key(hd); hx,hy,hs=HW[i-1]; q=hs/hd.shape[0]; HM=np.float32([[q,0,hx-hd.shape[1]/2*q],[0,q,hy-hd.shape[0]/2*q]]); hf=cv2.warpAffine(hf,HM,(OW,OH),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE); ha=cv2.warpAffine(ha,HM,(OW,OH))[...,None]
        Y,X=np.mgrid[0:OH,0:OW]; r=np.sqrt(((X-hx)/(hs*.25))**2+((Y-(hy-hs*.14))/(hs*.31))**2); mk=np.clip((1.12-r)/.22,0,1)[...,None].astype(np.float32); pre=f*al*(1-mk)+hf*ha*mk; al=al*(1-mk)+ha*mk; f=pre/np.maximum(al,.02)
    lum=f.mean(2,keepdims=True); f=255*(np.clip(f,0,255)/255)**np.float32([1.08,1.22,1.12])*np.float32([.97,.86,.93])        # night light: cooler, darker skin, coat toward violet
    low=np.clip((Yn[:,None,None]-.55)/.45,0,1); f=f*(1-.28*low)                                                                # he darkens toward the ground, away from the sky
    bright=np.clip(bg-165,0,90)*2.2; glow=soft(bright,70,8)                       # light behind him wraps around his edges
    wrap=np.clip(soft(al,14,4)[...,None] if soft(al,14,4).ndim==2 else soft(al,14,4),0,1); edge=al*(1-wrap); f=f+glow*edge*.9
    o=bg*(1-al)+f.clip(0,255)*al
    # dust
    P=C1[:,3]*[1,1,0]+side*D0[:,:1]+d*(D0[:,1:2]+VD[:,1:2]*t)+np.array([0,0,1])*(D0[:,2:]+VD[:,2:]*t)+side*(VD[:,:1]*t); u,v,zz=cam_pts(m,P); zf=float(cam_pts(m,hp[i-1:i])[2][0]); L1=np.zeros((OH,OW,3),np.float32); L2=np.zeros((OH,OW,3),np.float32)
    for q in np.where((zz>.35)&(u>-50)&(u<OW+50)&(v>-50)&(v<OH+50))[0]:
        r=SZ[q]*S.f*OH/zz[q]; r=min(r,16); blur=abs(zz[q]-zf)/zf; br=(210 if q%3 else 255)*np.clip(1.1-.35*blur,.25,1); col=(br,br*.55,br*.85) if q%3 else (br,br*.85,br)
        cv2.circle(L1 if zz[q]>zf else L2,(int(u[q]*16),int(v[q]*16)),max(int(r*16),14),col,-1,cv2.LINE_AA,4)
    L1=cv2.GaussianBlur(L1,(0,0),1.6)*(1-al); L2=cv2.GaussianBlur(L2,(0,0),3.2)*.55
    o=o+(L1+soft(L1,14,4)*1.2)*.8+(L2+soft(L2,18,4))*.7
    o=o+soft(np.clip(o-175,0,80)*(1-.85*al)*1.6,46,8)*.75                                     # bloom
    yy=np.linspace(-1,1,OH)[:,None]; xx=np.linspace(-1,1,OW)[None]; vig=1-.30*np.clip((xx*xx*.6+yy*yy*.7)-.25,0,1); o=o*vig[...,None]
    o=255*np.clip(o/255,0,1.0)**1.04; g=rng.normal(0,2.2,(OH//2,OW//2)).astype(np.float32); o=o+cv2.resize(g,(OW,OH))[...,None]; return o.clip(0,255).astype('uint8')
if __name__=='__main__':
    S.views.clear(); S.views+=load(True).views
    if sys.argv[1]=='test':
        G=[make(i,cv2.imread(f'keys/cut/k_{i:04d}.png'),(i-1)/FPS) for i in (1,17,33,49,65)]; [cv2.imwrite(f'/tmp/c_{i}.png',g) for i,g in zip((1,17,33,49,65),G)]; cv2.imwrite('/tmp/g.jpg',np.hstack([cv2.resize(g,(432,768),interpolation=cv2.INTER_AREA) for g in G]))
    else:
        A=np.load(sys.argv[1],mmap_mode='r'); HEAD=np.load(sys.argv[3],mmap_mode='r') if len(sys.argv)>3 else None; pr=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(1,66): pr.stdin.write(make(i,np.ascontiguousarray(A[i-1][...,::-1]),(i-1)/FPS).tobytes())
        pr.stdin.close(); pr.wait()
