import cv2,numpy as np
from scipy.optimize import minimize
G=[]
for f in range(1,66):
    d=cv2.imread(f'fig/dc_{f:04d}.png',0); ys,xs=np.where(d>0); t=ys.min(); big=cv2.dilate(d,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,11))); w=(np.arange(576)<t+26)[:,None]; o=np.where(d>0,d,big*w); cv2.imwrite(f'fig/hair/dc_{f:04d}.png',o)
import os; os.makedirs('keys/fit',exist_ok=True)
for f in (1,17,33,49,65):
    a=cv2.resize(cv2.imread(f'keys/cut/a_{f:04d}.png',0),(320,576),interpolation=cv2.INTER_AREA).astype(np.float32)/255; d=(cv2.imread(f'fig/hair/dc_{f:04d}.png',0)>0).astype(np.float32); lim=560 if f==65 else 576
    A=cv2.GaussianBlur(a,(0,0),1.5); B=cv2.GaussianBlur(d,(0,0),1.5)
    def M(v,s=1.): th=v[3]*.02; k=1+v[2]*.03; R=np.float32([[k*np.cos(th),-k*np.sin(th),0],[k*np.sin(th),k*np.cos(th),0]]); c=np.array([160,288]); R[:,2]=c-R[:,:2]@c+np.array([v[0]*8,v[1]*8]); R[:,2]*=s; return R
    L=lambda v:float(np.abs(cv2.warpAffine(A,M(v),(320,576))-B)[:lim].sum()/B.sum()+.01*(v**2).sum()); r=minimize(L,np.zeros(4),method='Powell'); print(f,'mismatch',round(L(np.zeros(4)),3),'->',round(L(r.x),3),np.round(r.x*[8,8,3,1.15],2))
    k=cv2.imread(f'keys/k_{f:04d}.png').astype(np.float32); al=cv2.imread(f'keys/cut/a_{f:04d}.png',0); W=M(r.x,1.8); k=cv2.warpAffine(k,W,(576,1024),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); al=cv2.warpAffine(al,W,(576,1024))[...,None]/255.; o=(k*al+np.float32([40,200,60])*(1-al)).clip(0,255).astype('uint8'); cv2.imwrite(f'keys/fit/k_{f:04d}.png',o)
    q=cv2.resize(o,(320,576)); q[cv2.Canny((d*255).astype('uint8'),40,120)>0]=(0,0,255); G.append(q)
cv2.imwrite('/tmp/g.jpg',np.hstack(G))
