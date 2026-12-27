"""Replacement drawings -> small patches: only where the new drawing differs from the base, inside a box, with a soft edge."""
import sys,cv2,numpy as np
B='/home/claude/x/gate/big/'
#  name: base, box on the 576x1024 picture
P={'s03_open':('s03_shut',(140,325,275,490)),'s03_half':('s03_shut',(140,325,275,490)),'s09_wide':('s09_shut',(205,560,350,700)),'s09_blink':('s09_shut',(70,330,500,510)),
's04_talk':('s04',(150,425,320,580)),'s04_blink':('s04',(140,310,350,380)),'s10_talk':('s10',(165,560,400,790)),'s10_blink':('s10',(140,415,430,510)),'s01_blink':('s01',(10,425,566,600))}
def patch(n,src=None):
    base,(x0,y0,x1,y1)=P[n]; r=lambda f:cv2.resize(cv2.imread(B+f+'.png'),(1728,3072),interpolation=cv2.INTER_AREA); a,b=r(base),r(src or n)
    d=cv2.GaussianBlur(cv2.absdiff(a,b).max(2),(0,0),3); q=(d>26).astype(np.uint8); X0,Y0,X1,Y1=[v*3 for v in (x0,y0,x1,y1)]
    e=np.zeros_like(q); cv2.ellipse(e,((X0+X1)//2,(Y0+Y1)//2),((X1-X0)//2,(Y1-Y0)//2),0,0,360,1,-1); q*=e
    q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((9,9),np.uint8)); q=cv2.dilate(q,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(35,35))); q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((71,71),np.uint8)); q*=e
    # the new drawing takes over the skin tone around it, so no edge is left
    ys,xs=np.where(q>0); x,y,X,Y=max(2,xs.min()-60),max(2,ys.min()-60),min(1726,xs.max()+60),min(3070,ys.max()+60); A,Bc,Q=a[y:Y,x:X],b[y:Y,x:X],q[y:Y,x:X]*255; Q[:3]=Q[-3:]=0; Q[:,:3]=Q[:,-3:]=0
    yy,xx=np.where(Q>0); c=(int((xx.min()+xx.max()+1)//2),int((yy.min()+yy.max()+1)//2)); R=cv2.seamlessClone(Bc,A,Q,c,cv2.NORMAL_CLONE); out=a.copy(); out[y:Y,x:X]=R
    m=cv2.GaussianBlur(cv2.dilate((q*255).astype(np.uint8),np.ones((9,9),np.uint8)),(0,0),3); cv2.imwrite(f'scene/layers/{n}.png',np.dstack([out,m]),[16,1]); print(n,'changed',round(float((q>0).mean()*100),2),'%'); return cv2.resize(out,(450,800),interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    SRC={'s03_open':'s03','s09_wide':'s09'}; T=[patch(n,SRC.get(n)) for n in sys.argv[1:]]; cv2.imwrite('/tmp/p.jpg',np.hstack(T))
