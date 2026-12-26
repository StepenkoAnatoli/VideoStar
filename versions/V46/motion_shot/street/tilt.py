"""Paint a tilted figure upright: turn the guide, paint, turn back."""
from keyguide import *
import sys
f=int(sys.argv[2]); d=crop(cv2.imread(f'fig/d_{f:04d}.png',-1)[...,3],f,W,H)
ys,xs=np.where(d>128); top=np.array([xs[ys<np.quantile(ys,.08)].mean(),np.quantile(ys,.04)]); bot=np.array([xs[ys>np.quantile(ys,.96)].mean(),np.quantile(ys,.98)]); A=np.degrees(np.arctan2(top[0]-bot[0],bot[1]-top[1])); A=float(sys.argv[3]) if len(sys.argv)>3 else A
M=cv2.getRotationMatrix2D((W/2,H/2),A,1.0)
if sys.argv[1]=='make':
    x,y,hh=C[f-1]; k=H/hh; bg,_=frame(S,f,1080,1920,1); sh=cv2.resize(cv2.imread(f'fig/s_{f:04d}.png',0),(1080,1920)); a,z=S.ids(S.cam(f),1080,1920); dk=cv2.GaussianBlur(((sh<40)&(a==0)&(z<20)).astype(np.float32),(0,0),2)[...,None]; c=cv2.imread(f'fig/c_{f:04d}.png',-1).astype(np.float32); al=c[...,3:]/255; im=(bg*(1-.85*dk)*(1-al)+(255*(c[...,:3]/255)**.95)*al).clip(0,255).astype('uint8')
    K=np.vstack([np.float32([[k,0,W/2-x*k],[0,k,H/2-y*k]]),[0,0,1]]); cv2.imwrite(f'keys/t_{f:04d}.png',cv2.warpAffine(im,(np.vstack([M,[0,0,1]])@K)[:2],(W,H),borderMode=cv2.BORDER_REPLICATE)); print('lean',A)
else:
    k=cv2.imread(f'keys/u_{f:04d}.png'); cv2.imwrite(f'keys/k_{f:04d}.png',cv2.warpAffine(k,cv2.invertAffineTransform(M),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
