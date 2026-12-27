from second import *
def load(big=True):
    S=Street('scene2.json')
    for n,V,fe in (('p_0001.png',V1,60),('p2.png',np.load('V2.npy'),40),('p3.png',np.load('V3.npy'),4)):
        b='up_'+n; im=cv2.imread(b if big and os.path.exists(b) else n); S.add(im,V,feather=fe*im.shape[0]//1024)
    return S
def frame(S,i,w,h,ss=2):
    o=S.shade(S.cam(i),w,h,ss=ss); al=np.clip(o[...,3],0,1); rgb=o[...,:3]/np.maximum(al,.02)[...,None]; rgb=np.clip(rgb,0,255).astype('uint8'); hole=(al<.35).astype('uint8')
    if hole.any():
        k=4; W_,H_=w//k,h//k; sm=cv2.resize(rgb,(W_,H_),interpolation=cv2.INTER_AREA); hs=cv2.dilate(cv2.resize(hole*255,(W_,H_),interpolation=cv2.INTER_AREA),np.ones((5,5)))>8; d,_=S.ids(S.cam(i),W_,H_); sk=d==255
        ok=(sk&~hs&~(cv2.dilate((~sk).astype('uint8'),np.ones((5,5)))>0)).astype(np.float32); acc=np.zeros((H_,W_,3),np.float32); wt=np.zeros((H_,W_),np.float32)   # sky holes take only sky, near first
        for s_,g_ in ((5,1.),(16,1e-2),(60,1e-4)): ww=cv2.GaussianBlur(ok,(0,0),s_)*g_; acc+=cv2.GaussianBlur(sm.astype(np.float32)*ok[...,None],(0,0),s_)*g_; wt+=ww
        sky=acc/np.maximum(wt,1e-9)[...,None]; wall=cv2.inpaint(sm,(hs|sk).astype('uint8'),4,cv2.INPAINT_TELEA) if (~sk&hs).any() else sm; f=np.where(sk[...,None],sky,wall).clip(0,255).astype('uint8'); f=cv2.resize(f,(w,h),interpolation=cv2.INTER_LINEAR)
        m=cv2.GaussianBlur(cv2.dilate(hole,np.ones((5,5))).astype(np.float32),(0,0),2)[...,None]; rgb=(rgb*(1-m)+f*m).astype('uint8')
    return rgb,float(hole.mean())
