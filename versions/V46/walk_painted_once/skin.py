"""One painting, fixed to the moving body. Every pixel of a frame looks up where that piece of cloth or skin was in the painted moment."""
from key import *
from scipy.ndimage import distance_transform_edt as edt
import onnxruntime as ort
KM,KF=paintcam(K0); UP=4
def matte(im):
    o=ort.InferenceSession('/home/claude/x/up/isnet-anime.onnx'); h,w=im.shape[:2]; s=1024/max(h,w); nh,nw=round(h*s),round(w*s); p=np.zeros((1024,1024,3),np.float32); y,x=(1024-nh)//2,(1024-nw)//2; p[y:y+nh,x:x+nw]=cv2.resize(im,(nw,nh))[...,::-1]/255.; a=o.run(None,{o.get_inputs()[0].name:p.transpose(2,0,1)[None]})[0][0,0]; return cv2.resize(a[y:y+nh,x:x+nw],(w,h))
def prepare():
    k=cv2.imread('paint/k1.png'); a3=cv2.imread('paint/a1.png',0)>127
    near=cv2.dilate(a3.astype('uint8'),np.ones((45,45))); am=np.clip((matte(k)-.2)/.6,0,1)*near; core=cv2.erode(a3.astype('uint8'),np.ones((25,25))); am=np.maximum(am,core); n,l,st,_=cv2.connectedComponentsWithStats((am>.5).astype('uint8')); am*=cv2.dilate((l==1+np.argmax(st[1:,4])).astype('uint8'),np.ones((3,3)))
    # warp: outline of the 3D figure -> outline of the drawing, spread smoothly inward
    ap=(am>.5).astype('uint8'); c3=cv2.findContours(a3.astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]; P3=np.concatenate([c[:,0] for c in c3 if len(c)>80]).astype(float)
    def nrm(mask): g=cv2.GaussianBlur(mask.astype(np.float32),(0,0),4); gx=cv2.Sobel(g,cv2.CV_32F,1,0); gy=cv2.Sobel(g,cv2.CV_32F,0,1); n=np.stack([gx,gy],-1); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-6)
    cp=cv2.findContours(ap,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]; PP=np.concatenate([c[:,0] for c in cp if len(c)>80]).astype(float); n3,np_=nrm(a3),nrm(ap); f3=np.c_[P3,n3[P3[:,1].astype(int),P3[:,0].astype(int)]*22]; fp=np.c_[PP,np_[PP[:,1].astype(int),PP[:,0].astype(int)]*22]
    from scipy.spatial import cKDTree
    dd,ii=cKDTree(fp).query(f3); disp=PP[ii]-P3; ok=(np.linalg.norm(disp,axis=1)<30)&(P3[:,1]>235); D=np.zeros((KH,KW,2),np.float32); Wt=np.zeros((KH,KW),np.float32); pi=P3[ok].astype(int); D[pi[:,1],pi[:,0]]=disp[ok]; Wt[pi[:,1],pi[:,0]]=1; num=np.zeros_like(D); den=np.zeros_like(Wt)
    for s_,g_ in((6,1.),(18,.12),(50,.004)): num+=cv2.GaussianBlur(D,(0,0),s_)*g_; den+=cv2.GaussianBlur(Wt,(0,0),s_)*g_
    fl=num/np.maximum(den,1e-9)[...,None]; dist=edt(a3); fl*=np.exp(-(dist/60)**2)[...,None]; print('outline fit: mean gap before',round(float(np.linalg.norm(disp[ok],axis=1).mean()),1),'px')
    # big clean version, and the outline band replaced by the colour just inside it
    up='paint/k1_up.png'
    if not os.path.exists(up):
        import subprocess; subprocess.run(['/home/claude/x/draw/bin/python','-c',"import sys;sys.path.insert(0,'/home/claude/x/motion/code');import up_fast as U,cv2,numpy as np;n=U.load();k=cv2.imread('paint/k1.png')[...,::-1].copy();cv2.imwrite('paint/k1_up.png',U.up(n,k)[...,::-1])"],check=True)
    big=cv2.imread(up); aw=cv2.resize(am,(KW*UP,KH*UP),interpolation=cv2.INTER_LINEAR); din=cv2.distanceTransform((aw>.5).astype('uint8'),cv2.DIST_L2,5); band=(din<9*UP); 
    src=np.where(band,0,1).astype('uint8'); _,lab=cv2.distanceTransformWithLabels(1-src,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(src>0); L_=lab[ys,xs]; mp=np.zeros(lab.max()+1,np.int64); mp[L_]=ys*(KW*UP)+xs; clean=big.reshape(-1,3)[mp[lab]]; clean=np.where(band[...,None],cv2.GaussianBlur(clean,(0,0),3),big)
    np.savez('paint/skin.npz',flow=fl.astype(np.float32),am=am.astype(np.float32)); cv2.imwrite('paint/clean.png',clean); return
if __name__=='__main__':
    prepare(); z=np.load('paint/skin.npz'); k=cv2.imread('paint/k1.png'); a3=cv2.imread('paint/a1.png',0); yy,xx=np.mgrid[0:KH,0:KW].astype(np.float32); w=cv2.remap(cv2.resize(cv2.imread('paint/clean.png'),(KW,KH),interpolation=cv2.INTER_AREA),xx+z['flow'][...,0],yy+z['flow'][...,1],cv2.INTER_LINEAR); w[a3<128]=(90,90,90); am=z['am'][...,None]; cv2.imwrite('/tmp/g.jpg',np.hstack([(k*am+np.float32([60,160,60])*(1-am)).astype('uint8'),w]))
