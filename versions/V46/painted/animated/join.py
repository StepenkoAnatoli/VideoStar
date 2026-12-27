"""Shots + balloons + short transitions + sound -> the film. Nothing of the pictures is drawn again here."""
import cv2,numpy as np,subprocess,sys,math
from shots2 import F,T,at as END
from sound2 import VO
FPS=24; W,H=1080,1920
v={f:t for f,t,_,_ in VO}
# file, x, y, from, to, how it enters
e=lambda s,t:T[s]+t
B=[('b01',540,400,v['v01']-.06,e('s01',2.95),'slide'),('b02',540,1560,v['v02']-.06,e('s02',3.42),'slide'),('b03a',360,1440,v['v03a']-.04,e('s03',.92),'pop'),('b03b',540,1470,v['v03b']-.04,e('s03',3.2),'pop'),
('b04',640,1480,v['v04']-.05,e('s04',2.52),'soft'),('b05',500,1500,v['v05']-.05,e('s05',4.55),'shake'),('b07',540,1500,v['v07']-.04,e('s07',1.62),'slam'),('b08',560,1640,v['v08']-.05,e('s08',4.3),'soft'),
('b09',560,1480,v['v09']-.05,e('s09',2.42),'soft'),('b10a',560,1530,v['v10a']-.05,e('s10',2.35),'soft'),('b10b',540,1540,v['v10b']-.05,e('s10',4.9),'soft')]
IM={b[0]:cv2.imread(f'../text2/{b[0]}.png',-1) for b in B}
def crop(i): a=i[:,:,3]>2; y=np.where(a.any(1))[0]; x=np.where(a.any(0))[0]; c=((x[0]+x[-1])/2-i.shape[1]/2,(y[0]+y[-1])/2-i.shape[0]/2); return i[y[0]:y[-1]+1,x[0]:x[-1]+1],c
IM={k:crop(i) for k,i in IM.items()}
def place(fr,name,x,y,s,rot,op):
    i,(ox,oy)=IM[name]; h,w=i.shape[:2]; m=min(1,1000/w); s*=m; M=cv2.getRotationMatrix2D((w/2,h/2),rot,s); M[0,2]+=x-w/2; M[1,2]+=y-h/2
    o=cv2.warpAffine(i,M,(W,H),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0)); a=cv2.LUT(o[:,:,3],np.clip(np.arange(256)*op,0,255).astype(np.uint8)); a=cv2.merge([a]*3)
    return cv2.add(cv2.multiply(fr,255-a,scale=1/255),cv2.multiply(o[:,:,:3],a,scale=1/255))
def text(fr,t,f):
    for n,x,y,a,b,how in B:
        if not a<=t<b: continue
        u=t-a; op=min(1,u/.07+.35)*min(1,(b-t)/.10+.2); k=math.exp(-u*16)*math.cos(u*34); s,r,dx,dy=1,0,0,0
        if how=='pop': s=1+.55*k; r=-3+4*k
        elif how=='slam': s=1+1.1*k; r=-4; j=max(0,1-u/.7)*14; g=np.random.default_rng(f//2); dx,dy=g.uniform(-j,j,2)
        elif how=='shake': s=1+.25*k; g=np.random.default_rng(f//2); dx,dy=g.uniform(-4,4,2)
        elif how=='slide': dx=-90*math.exp(-u*14)
        else: s=1+.12*k
        fr=place(fr,n,x+dx,y+dy,s*(1+.012*u),r,op)
    return fr
def whip(fr,d,ang):   # directional blur for the first/last frames around a cut
    n=int(d)|1; k=np.zeros((n,n),np.float32); k[n//2]=1; M=cv2.getRotationMatrix2D((n/2-.5,n/2-.5),ang,1); k=cv2.warpAffine(k,M,(n,n)); return cv2.resize(cv2.filter2D(cv2.resize(fr,(W//2,H//2),interpolation=cv2.INTER_AREA),-1,k/k.sum()),(W,H))
WH={'s03':80,'s05':90,'s06':0,'s07':20,'s10':0}    # cuts that arrive as a whip
def main(out,only=None):
    enc=None
    if not only: enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','mix.wav','-vf','zscale=min=gbr:rin=full:m=709:r=limited:p=709:t=709:pin=709:tin=709,format=yuv420p','-c:v','libx264','-preset','slow','-crf','17','-maxrate','14M','-bufsize','20M','-g','48','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
    f=0; names=list(F)
    for si,s in enumerate(names):
        n=round(F[s]['duration']*FPS); c=cv2.VideoCapture(f'out/{s}.mp4')
        for i in range(n):
            ok,fr=c.read(); assert ok,(s,i)
            if only and f not in only: f+=1; continue
            nx=names[si+1] if si+1<len(names) else None
            if s in WH and i<3: fr=whip(fr,(110,60,26)[i],WH[s])
            if nx in WH and i>=n-2: fr=whip(fr,(40,90)[i-(n-2)],WH[nx])
            t=f/FPS; fr=text(fr,t,f)
            if t>END-.30: q=max(0,1-(t-(END-.30))/.24); fr=cv2.LUT(fr,np.clip(np.arange(256)*q,0,255).astype(np.uint8))
            if only: cv2.imwrite(f'/tmp/j_{f:04d}.jpg',fr)
            else: enc.stdin.write(fr.tobytes())
            f+=1
    if enc: enc.stdin.close(); assert enc.wait()==0
    print('frames',f)
if __name__=='__main__': main(sys.argv[1],{int(x) for x in sys.argv[2].split(',')} if len(sys.argv)>2 else None)
