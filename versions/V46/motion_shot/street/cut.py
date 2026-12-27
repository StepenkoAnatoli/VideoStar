"""Cut the painted man out: anime cut-out model, limited to the neighbourhood of the 3D figure's outline."""
import sys
from keyguide import *
import onnxruntime as ort
SS=None
def matte(im):
    global SS
    if SS is None: o=ort.SessionOptions(); o.intra_op_num_threads=2; SS=ort.InferenceSession('/home/claude/x/up/isnet-anime.onnx',o)
    h,w=im.shape[:2]; s=1024/max(h,w); nh,nw=round(h*s),round(w*s); p=np.zeros((1024,1024,3),np.float32); y,x=(1024-nh)//2,(1024-nw)//2; p[y:y+nh,x:x+nw]=cv2.resize(im,(nw,nh))[...,::-1]/255.
    a=SS.run(None,{SS.get_inputs()[0].name:p.transpose(2,0,1)[None]})[0][0,0]; return cv2.resize(a[y:y+nh,x:x+nw],(w,h))
if __name__=='__main__':
    os.makedirs('keys/cut',exist_ok=True); G=[]
    for f in map(int,sys.argv[1].split(',')):
        k=cv2.imread(f'keys/k_{f:04d}.png'); q=cv2.imread(f'fig/d_{f:04d}.png',-1)[...,3]; d=crop(q,f,W,H); ins=crop(np.pad(np.full((1918,1078),255,'uint8'),1),f,W,H); d[ins<128]=0; low=int(.89*H); D=lambda r:cv2.dilate(d,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r))); nd=D(121 if f==1 else 61); nd[low:]=D(61 if f in (1,17) else 41)[low:]; near=cv2.GaussianBlur(nd.astype(np.float32)/255,(0,0),3)
        a=np.clip((matte(k)-.15)/.7,0,1)*near; core=cv2.erode((d>128).astype('uint8'),np.ones((19,19))); a=np.maximum(a,core)
        n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype('uint8')); big=1+np.argmax(st[1:,4]); a*=cv2.dilate((l==big).astype('uint8'),np.ones((5,5)))
        cv2.imwrite(f'keys/cut/a_{f:04d}.png',(a*255).astype('uint8')); o=(k*a[...,None]+np.float32([40,200,60])*(1-a[...,None])).astype('uint8'); cv2.imwrite(f'keys/cut/k_{f:04d}.png',o); G.append(cv2.resize(o,(432,768)))
    cv2.imwrite('/tmp/g.jpg',np.hstack(G))
