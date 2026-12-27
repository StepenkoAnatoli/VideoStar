import cv2,numpy as np,storm,cut
def lum(o): return o@np.float32([.114,.587,.299])
def grade(im,tint,gain,sat,contrast=1.0,piv=95):
    o=im.astype(np.float32); l=lum(o)[...,None]; o=(l+(o-l)*sat)*np.float32(tint)*gain; return (o-piv)*contrast+piv
def glow(o,thr=165,amt=.35,r=26,col=(1,1,1)):
    h,w=o.shape[:2]; s=cv2.resize(np.clip(o-thr,0,None),(w//4,h//4),interpolation=cv2.INTER_AREA); s=cv2.GaussianBlur(s,(0,0),r*w/768/4); return o+cv2.resize(s,(w,h))*amt*np.float32(col)
def vign(o,a=.35):
    h,w=o.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32); d=((x/w-.5)**2*1.2+(y/h-.5)**2)*2; return o*(1-a*np.clip(d,0,1))[...,None]
def cam(w,level=.95,light=(-.8,-.35,.5)): return (2160*w/768,380*w/768,560*w/768,light,level)
def slot(P,i):
    """Where a sheet belongs once everything is in order: orders left, customers right, bills and staff above him"""
    f=2160; n=i//4
    def at(px,py,z,yaw): return np.array([(px-380)/f*z,(py-560)/f*z,z]),np.array([0,yaw,0.])
    if P.k==0: r=n%3; p,a=at(112,185+r*256,1.88+.004*(n//3),.30)
    elif P.k==1: r=n%2; p,a=at(292,152,1.96+.002*n,.12)
    elif P.k==2: r=n%2; p,a=at(476,112+r*132,1.96+.002*(n//2),-.12)
    else: r=n%5; p,a=at(652,150+r*128,1.88+.004*(n//5),-.30)
    return p,a
SC={0:.96,1:.82,2:.68,3:.80}
