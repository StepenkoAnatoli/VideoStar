import sys,os,time,fcntl,cv2,numpy as np,torch,torch.nn as nn,torch.nn.functional as F
class RDB(nn.Module):
    def __init__(s,n=64,g=32):
        super().__init__()
        for i in range(5): setattr(s,f'conv{i+1}',nn.Conv2d(n+i*g,g if i<4 else n,3,1,1))
    def forward(s,x):
        f=[x]
        for i in range(4): f.append(F.leaky_relu(getattr(s,f'conv{i+1}')(torch.cat(f,1)),.2))
        return s.conv5(torch.cat(f,1))*.2+x
class RRDB(nn.Module):
    def __init__(s):
        super().__init__(); s.rdb1=RDB(); s.rdb2=RDB(); s.rdb3=RDB()
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*.2+x
class Net(nn.Module):
    def __init__(s,b=6):
        super().__init__(); c=lambda i,o:nn.Conv2d(i,o,3,1,1)
        s.conv_first=c(3,64); s.body=nn.Sequential(*[RRDB() for _ in range(b)]); s.conv_body=c(64,64); s.conv_up1=c(64,64); s.conv_up2=c(64,64); s.conv_hr=c(64,64); s.conv_last=c(64,3)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f)); l=lambda t:F.leaky_relu(t,.2)
        f=l(s.conv_up1(F.interpolate(f,scale_factor=2))); f=l(s.conv_up2(F.interpolate(f,scale_factor=2)))
        return s.conv_last(l(s.conv_hr(f)))
torch.set_num_threads(2)
n=Net(); n.load_state_dict(torch.load(os.path.dirname(os.path.abspath(__file__))+'/RealESRGAN_x4plus_anime_6B.pth',weights_only=True,map_location='cpu')['params_ema']); n=n.eval().to(torch.bfloat16)
def up(im,t=256,p=12):
    h,w=im.shape[:2]; o=np.zeros((h*4,w*4,3),np.uint8); q=cv2.copyMakeBorder(im,p,p,p,p,cv2.BORDER_REFLECT_101)
    for y in range(0,h,t):
        for x in range(0,w,t):
            b=q[y:min(h,y+t)+2*p,x:min(w,x+t)+2*p]; a=torch.from_numpy(b[:,:,::-1].copy()).permute(2,0,1)[None].to(torch.bfloat16)/255
            with torch.inference_mode(): r=n(a)[0].float().clamp(0,1).mul(255).round().byte().permute(1,2,0).numpy()[:,:,::-1]
            r=r[p*4:-p*4,p*4:-p*4]; o[y*4:y*4+r.shape[0],x*4:x*4+r.shape[1]]=r
    return o
if __name__=='__main__':
    L=open('/tmp/klein.lock','w'); fcntl.flock(L,fcntl.LOCK_EX)
    out=sys.argv[1]
    for f in sys.argv[2:]:
        s=time.time(); cv2.imwrite(f'{out}/{os.path.basename(f)}',up(cv2.imread(f)),[16,1]); print(f,round(time.time()-s),'s',flush=True)
