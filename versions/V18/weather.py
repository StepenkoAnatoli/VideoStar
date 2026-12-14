"""Project wind-driven drops and steam through the active perspective camera."""
import numpy as np
from PIL import Image, ImageDraw,ImageFilter
class Weather:
    def __init__(self):
        g=np.random.default_rng(813)
        self.drops=g.uniform([-9,-6,0],[9,-1.71,13],(540,3))
        self.phase=g.uniform(0,1,34)
    def composite(self,im,proj,i,plus):
        t=i/24;w,h=im.size
        def screen(points):
            xyz=points*.05@proj[:,:3].T+proj[:,3]
            return (xyz[:,:2]/xyz[:,3,None]*[.5,-.5]+.5)*[w,h]
        def e(a,d):
            u=np.clip((t-a)/d,0,1);return u*u*(3-2*u)
        if 54<=i<228 or (plus and 276<=i<303):return im
        steam=Image.new('RGBA',(w//4,h//4));brush=ImageDraw.Draw(steam)
        u=self.phase+t*.52;age=u%1
        loc=7.11-7.24+7.24*e(0,5.28)+31.36*e(11.73 if plus else 10.94,3.02)
        centers=screen(np.column_stack([loc-1.79*age+np.sin(17*u)*age*.46,np.full(len(u),3.94),4.26+age*3.37]))/4
        for (x,y),a in zip(centers,age):
            r=w*(.003+.019*a)
            brush.ellipse((x-r,y-r,x+r,y+r),(182,213,238,int(104*(1-a))))
        steam=steam.filter(ImageFilter.GaussianBlur(w/220)).resize((w,h),2)
        im.paste(steam,(0,0),steam.getchannel('A'))
        draw=ImageDraw.Draw(im,'RGBA')
        p=self.drops.copy()
        p[:,2]=(p[:,2]-t*16)%13
        p[:,0]+=.22*p[:,2]+.27*np.sin(2.1*t)
        a=screen(p);b=screen(p+[.052,0,.24])
        for (x,y),(u,v),(X,Y,Z) in zip(a,b,p):
            if 0<x<w and 0<y<h:
                amp=24+57*np.exp(-((abs(X)-3.34)**2+(Z-4.5)**2)*.24)
                draw.line((x,y,u,v),(172,219,247,int(amp)),max(1,int(w/540)))
        return im
