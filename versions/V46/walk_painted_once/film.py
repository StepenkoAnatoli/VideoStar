"""Frames: painting on the body, drawn head on the head bone, fresh ink lines and edge light, painted street."""
from skin import *
Z=np.load('paint/skin.npz'); FLOW,AM=Z['flow'],Z['am']; SS=2
_P0=proj(G.V[K0],KM,KF,KW*2,KH*2); Z0,I0,A0_,B0_=raster(_P0,G.T,KW*2,KH*2); N0,_=G.normals(K0)
def texture():
    p='paint/tex.png'
    if os.path.exists(p): return cv2.imread(p)
    t=cv2.imread('paint/clean.png'); h,w=t.shape[:2]; b,g,r=[t[...,i].astype(np.float32) for i in range(3)]; vio=(np.maximum(np.maximum(b,g),r)-np.minimum(np.minimum(b,g),r)>26)|((b+g+r)/3>118); pt=np.where(I0>=0,G.part[np.maximum(I0,0)],-1); cl=np.isin(pt,(0,1,2)).astype('uint8'); cl=cv2.dilate(cl,np.ones((21,21))); sk=cv2.erode((pt==4).astype('uint8'),np.ones((3,3))); cl[sk>0]=0
    cl=cv2.resize(cl,(w,h),interpolation=cv2.INTER_NEAREST)>0; shirt=np.zeros((h,w),bool); shirt[205*UP:560*UP,352*UP:452*UP]=True; shirt[545*UP:592*UP,372*UP:425*UP]=True; far=cv2.distanceTransform((cv2.resize((pt==4).astype('uint8'),(w,h),interpolation=cv2.INTER_NEAREST)==0).astype('uint8'),cv2.DIST_L2,5); bad=(vio&cl&~shirt).astype('uint8'); bad=cv2.dilate(bad,np.ones((9,9))); hz=(cl&~shirt&(far<26*UP)); hz[:620*UP]=False; bad[hz]=1      # cloth right beside a painted hand
    _,lab=cv2.distanceTransformWithLabels(bad,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(bad==0); mp=np.zeros(lab.max()+1,np.int64); mp[lab[ys,xs]]=ys*w+xs; f=t.reshape(-1,3)[mp[lab]]; t=np.where(bad[...,None]>0,cv2.GaussianBlur(f,(0,0),4),t); cv2.imwrite(p,t); return t
TEX=texture()
# --- the head: the drawing itself on a curved sheet that follows the head bone
HX0,HX1,HY0,HY1=300,540,8,232
def headsheet(n=3):
    zb=cv2.resize(Z0,(KW,KH),interpolation=cv2.INTER_NEAREST).copy(); pt=cv2.resize(np.where(I0>=0,G.part[np.maximum(I0,0)],-1).astype(np.int16),(KW,KH),interpolation=cv2.INTER_NEAREST); hd=np.isin(pt,(3,4,5,6)); hd[HY1:]=False; mid=float(-((HD[K0]-KM[:,3])@KM[:,2])); zz=np.where(hd,zb,0).astype(np.float32); cnt=hd.astype(np.float32)
    zs=np.zeros_like(zz); w_=np.zeros_like(zz)
    for s_,g_ in((3,1.),(9,1e-2),(25,1e-4)): zs+=cv2.GaussianBlur(zz,(0,0),s_)*g_; w_+=cv2.GaussianBlur(cnt,(0,0),s_)*g_
    zf=zs/np.maximum(w_,1e-9); d=cv2.distanceTransform((~hd).astype('uint8'),cv2.DIST_L2,5); zf=zf+np.clip(d/40,0,1)*.03                      # loose hair lies a little behind the face
    ys=np.arange(HY0,HY1+1,n); xs=np.arange(HX0,HX1+1,n); Y,X=np.meshgrid(ys,xs,indexing='ij'); z=zf[Y,X]; q=np.stack([(X+.5-KW/2)/(KF*KH)*z,-(Y+.5-KH/2)/(KF*KH)*z,-z],-1).reshape(-1,3)@KM[:,:3].T+KM[:,3]
    a,b=Y.shape; i=np.arange(a*b).reshape(a,b); T=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:]],-1).reshape(-1,3),np.stack([i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,3)]).astype(np.int32); return q,T,np.stack([X,Y],-1).reshape(-1,2).astype(np.float32),(np.clip((d[Y,X]-1)/16,0,1)*np.clip((165-Y)/40,0,1)).reshape(-1)
HV,HT,HUV,HLOOSE=headsheet()
# loose hair follows late: a soft spring driven by the head
_v=np.gradient(HD-S1+S1[:1],axis=0)*24; HAIR=np.zeros((NF,3)); _x=np.zeros(3); _u=np.zeros(3)
for _i in range(NF):
    for _ in range(4): _a=-160*_x-9*_u-np.gradient(_v,axis=0)[_i]*24*1.0; _u=_u+_a/96; _x=_x+_u/96
    HAIR[_i]=np.clip(_x,-.02,.02)+(r*np.sin(_i*.31)+np.array([0,0,1])*np.sin(_i*.23+1)*.5)*.0022
Hm=G.head.copy(); RZ=np.eye(4); RZ[:3,:3]=Rz; RZ[:3,3]=T0; Hm=np.array([RZ@m for m in Hm])
BIG=cv2.imread('paint/k1_up.png'); HA=AM.copy(); yy_,xx_=np.mgrid[0:KH,0:KW].astype(np.float32)
jaw=np.interp(xx_[0],[300,350,372,410,447,470,540],[150,178,196,214,196,178,150]); HA*=np.clip((jaw[None]-yy_)/5+.5,0,1)          # down to the jaw: the neck belongs to the body
HAu=cv2.resize(HA,(KW*UP,KH*UP),interpolation=cv2.INTER_CUBIC).clip(0,1)
BASE=np.array([[74,68,68],[74,68,68],[22,20,22],[14,12,14],[205,222,250],[240,240,240],[14,12,14]],np.float32)
_c=G.V[K0]; _t=G.T[G.part==0]; _cen=_c[_t].mean(1); _fn=np.cross(_c[_t[:,1]]-_c[_t[:,0]],_c[_t[:,2]]-_c[_t[:,0]]); OUT=float(np.sign(((_fn)*(_cen-HP[K0])*[1,1,0]).sum()))
import scipy.sparse as _sp; from scipy.sparse.csgraph import connected_components as _cc
_ts=G.T[G.part==1]; _m=_sp.coo_matrix((np.ones(len(_ts)*2),(np.r_[_ts[:,0],_ts[:,1]],np.r_[_ts[:,1],_ts[:,2]])),shape=(G.V.shape[1],)*2); _,_lab=_cc(_m,directed=False); _ank=G.j('LeftFoot')[K0]; TROU=np.zeros(len(G.T),bool)
for _l in np.unique(_lab[_ts[:,0]]):
    _vi=np.where(_lab==_l)[0]; _zz=G.V[K0][_vi][:,2]
    if _zz.min()<.25: TROU|=(_lab[G.T[:,0]]==_l)&(G.part==1); print('trousers piece',len(_vi),round(float(_zz.min()),2),round(float(_zz.max()),2))
back=-s                                                                             # he walks toward -s, the light is behind him
def figure(i,m,w,h,f=FL):
    W,H=w*SS,h*SS; P_=proj(G.V[i],m,f,W,H); z,k,a,b=raster(P_,G.T,W,H); hit=k>=0; t=np.maximum(k,0); part=G.part[t]
    X0_=attr(G.V[K0],G.T,k,a,b); q=proj(X0_.reshape(-1,3),KM,KF,KW,KH).reshape(H,W,3); n0=attr(N0,G.T,k,a,b); n0/=np.maximum(np.linalg.norm(n0,axis=2,keepdims=True),1e-6); vd=KM[:,3]-X0_; vd/=np.linalg.norm(vd,axis=2,keepdims=True); face=np.abs((n0*vd).sum(2))
    qx,qy=q[...,0],q[...,1]; zr=cv2.remap(Z0,qx*2-.5,qy*2-.5,cv2.INTER_NEAREST,borderValue=1e9); vis=np.clip((.012-(q[...,2]-zr))/.006,0,1)*np.clip((face-.12)/.16,0,1)*hit
    fx=cv2.remap(FLOW,qx,qy,cv2.INTER_LINEAR); sc=4*KF/f*H/KH; col=cv2.remap(TEX,(qx+fx[...,0])*UP,(qy+fx[...,1])*UP,cv2.INTER_LINEAR).astype(np.float32)
    n,_=G.normals(i); nn=attr(n,G.T,k,a,b); nn/=np.maximum(np.linalg.norm(nn,axis=2,keepdims=True),1e-6); view=m[:,3]-attr(G.V[i],G.T,k,a,b); view/=np.linalg.norm(view,axis=2,keepdims=True); fr=(nn*view).sum(2); inner=(part==0)&(fr*np.sign((n0*vd).sum(2)+1e-9)*1.<-2)
    ns=nn*np.sign(fr+1e-9)[...,None]; key=m[:,2]*.6+np.array([0,0,.55])+m[:,0]*.45; key/=np.linalg.norm(key); tone=np.clip(((ns@key)-.30)/.05,0,1)[...,None]; fall=BASE[part]*np.where((part==4)[...,None],.62+.38*tone,.06+.94*tone)
    cloth=np.isin(part,(0,1,2)); mx,mn=col.max(2),col.min(2); wx,wy=qx+fx[...,0],qy+fx[...,1]; keep=((wx>352)&(wx<452)&(wy>205)&(wy<560))|((wx>374)&(wx<424)&(wy>545)&(wy<592)); dirt=(cloth&~keep&((mx-mn>22)|(col.mean(2)>112))).astype(np.float32); dirt=cv2.dilate(dirt,np.ones((9,9))); vis=vis*(1-dirt)
    hand=(part==4)&(wy>640); sk_=(col[...,2]>150)&(col[...,1]>95); vis=np.where(hand&~sk_&(col.mean(2)>70),0,vis)
    s0=np.sign((n0*vd).sum(2)); s1=np.sign(fr); vis=np.where((part==0)&(s0!=s1),0,vis); lining=(part==0)&(s1*OUT<0); fall=np.where(lining[...,None],np.float32([96,34,74])*(.42+.58*tone),fall)
    tr=TROU[t]&hit; fall=np.where(tr[...,None],np.float32([40,35,38])*(.30+.70*tone),fall); hnd=(part==4)&(wy>560); vis=np.where(hnd,0,vis); fall=np.where((part==4)[...,None],np.where(tone>.5,np.float32([214,228,250]),np.float32([186,146,206])),fall)
    vis=np.clip((cv2.GaussianBlur(vis.astype(np.float32),(0,0),2.2)-.42)/.16,0,1)[...,None]*hit[...,None]; col=col*vis+fall*(1-vis)
    # ink: where the depth jumps or one part meets another
    zz=np.where(hit,z,50.).astype(np.float32); e=np.zeros((H,W),np.float32); pid=np.where(hit,np.where(part==1,0,part),-1).astype(np.float32); th=.05
    for dx,dy in((1,0),(0,1)):
        s1=np.roll(zz,-1,1 if dx else 0); jump=np.abs(s1-zz)>th; e=np.maximum(e,(jump).astype(np.float32))
    ink=cv2.dilate(e,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))); ink=cv2.GaussianBlur(ink,(0,0),.9)[...,None].clip(0,1); al=hit.astype(np.float32); edge=ink*al[...,None]; col=col*(1-edge)
    # the head sheet
    M=Hm[i]@np.linalg.inv(Hm[K0]); hv=HV@M[:3,:3].T+M[:3,3]+HLOOSE[:,None]*(HAIR[i]-HAIR[K0]); ph=proj(hv,m,f,W,H); hz,hk,ha,hb=raster(ph,HT,W,H); uv=attr(HUV,HT,hk,ha,hb); on=(hk>=0); hc=cv2.remap(BIG,(uv[...,0]*UP).astype(np.float32),(uv[...,1]*UP).astype(np.float32),cv2.INTER_LINEAR).astype(np.float32); hal=cv2.remap(HAu.astype(np.float32),(uv[...,0]*UP).astype(np.float32),(uv[...,1]*UP).astype(np.float32),cv2.INTER_LINEAR)*on
    own=np.isin(part,(3,5,6))|((part==4)&(np.abs(ph[:,1].min()-0)<1e9)&(np.arange(H)[:,None]<ph[len(ph)//2,1]+ .0)); 
    headpix=np.isin(part,(3,5,6))&hit; skinhead=(part==4)&hit&(z<1e8); Hb=G.V[i]; 
    al2=al.copy(); al2[headpix]=0; nb=attr((G.V[i]-HD[i])@Hm[i][:3,1:2],G.T,k,a,b)[...,0]; al2[skinhead&((nb>-.012)|((nb>-.09)&((qx<376)|(qx>446))))]=0           # the 3D head disappears behind the drawn one
    al2=al2[...,None]; hal=hal[...,None]; out=col*al2*(1-hal)+hc*hal; A=al2*(1-hal)+hal; return out,A[...,0],z

CL=None
def blinkhead(t):
    """1 = open, 0 = shut"""
    global CL
    if t>=1 or not os.path.exists('paint/head_closed.png'): return BIG
    if CL is None:
        c=cv2.imread('paint/head_closed.png'); o=cv2.imread('paint/head_src.png'); g=lambda x:cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype(np.float32); M=np.eye(2,3,dtype=np.float32)
        try: _,M=cv2.findTransformECC(g(o),g(c),M,cv2.MOTION_AFFINE,(3,60,1e-5),None,5)
        except cv2.error: pass
        c=cv2.warpAffine(c,M,(768,704),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP); CL=cv2.resize(c,(240*UP,224*UP),interpolation=cv2.INTER_CUBIC)
    b=BIG.copy(); reg=b[8*UP:232*UP,300*UP:540*UP]; m=np.zeros(reg.shape[:2],np.float32)
    for cx in(384,442): cv2.ellipse(m,(int((cx-300)*UP),int((135-8)*UP)),(20*UP,11*UP),0,0,360,1,-1)
    m=cv2.GaussianBlur(m,(0,0),6)[...,None]*(1-t); b[8*UP:232*UP,300*UP:540*UP]=(reg*(1-m)+CL*m).astype('uint8'); return b
def soft(im,s_,k=8):
    h,w=im.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(im,(w//k,h//k),interpolation=cv2.INTER_AREA),(0,0),s_/k),(w,h),interpolation=cv2.INTER_LINEAR)
rgd=np.random.default_rng(4); ND=460; D0=np.stack([rgd.uniform(-6,6,ND),rgd.uniform(-6,14,ND),rgd.uniform(0,5.5,ND)],1); VD=np.stack([rgd.uniform(-.25,.25,ND),rgd.uniform(-1.3,-.5,ND),rgd.uniform(-.1,.25,ND)],1); SZ=rgd.uniform(.004,.015,ND)
def shadow(i,m,w,h):
    """his shadow on the ground, thrown toward us by the light at the end of the street"""
    L=np.array(-s*1.0)*1.0; el=.46; V=G.V[i]; q=V+(-s)[None]*(V[:,2:3]/el); q=q.copy(); q[:,2]=.004; S_=2; P_=proj(q,m,FL,w//S_,h//S_); z,k,a,b=raster(P_,G.T,w//S_,h//S_); return cv2.resize(cv2.GaussianBlur((k>=0).astype(np.float32),(0,0),2.),(w,h))[...,None]
def make(i,ST,w=1080,h=1920):
    global BIG
    t=i/24; m=CAMS[i]; bg,_=frame(ST,i+1,w,h); bg=bg.astype(np.float32); gid,gz=ST.ids(m,w,h); gr=(gid==0)[...,None]; bg=bg*(1-.80*shadow(i,m,w,h)*gr)
    zf=float(-((HP[i]-m[:,3])@m[:,2])); keepB=BIG; bl={52:.5,53:.0,54:.0,55:.45}.get(i,1.); BIG=blinkhead(bl); c,A,_z=figure(i,m,w*1,h*1); BIG=keepB
    c=cv2.resize(c,(w,h),interpolation=cv2.INTER_AREA); al=cv2.resize(A.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)[...,None]
    f=c/np.maximum(al,.02); f=255*(f.clip(0,255)/255)**np.float32([1.02,1.14,1.08])*np.float32([1.,.90,.95]); hy=np.arange(h)[:,None,None]/h
    # edge light: a white-violet line just inside the outline, strongest where the sky behind is bright
    bright=soft(np.clip(bg-60,0,195),60); lum=(bright.mean(2,keepdims=True)/150).clip(.18,1); er=cv2.erode(al,np.ones((3,3)),iterations=1)[...,None]; e1=cv2.erode(al,np.ones((5,5)),iterations=max(1,int(5/zf)))[...,None]; line=np.clip(al-e1,0,1); f=f*(1-line*lum)+np.float32([255,190,235])*line*lum
    wrap=np.clip(al-soft(al,26,4).reshape(h,w,1),0,1); f=f+bright*wrap*.55
    o=bg*(1-al)+f.clip(0,255)*al
    P0=S1[0]*[1,1,0]; p=P0+r*D0[:,:1]+s*(D0[:,1:2]+VD[:,1:2]*t)+np.array([0,0,1])*(D0[:,2:]+VD[:,2:]*t)+r*(VD[:,:1]*t); q=proj(p,m,FL,w,h); L1=np.zeros((h,w,3),np.float32); L2=np.zeros((h,w,3),np.float32)
    for j in np.where((q[:,2]>.4)&(q[:,0]>-40)&(q[:,0]<w+40)&(q[:,1]>-40)&(q[:,1]<h+40))[0]:
        rr=min(SZ[j]*FL*h/q[j,2],15); br=float(230*np.clip(1.1-.3*abs(q[j,2]-zf)/zf,.3,1)); cv2.circle(L1 if q[j,2]>zf else L2,(int(q[j,0]*16),int(q[j,1]*16)),max(int(rr*16),14),(br,br*.6,br*.88),-1,cv2.LINE_AA,4)
    L1=cv2.GaussianBlur(L1,(0,0),1.5)*(1-al); L2=cv2.GaussianBlur(L2,(0,0),3.)*.6; o=o+L1+soft(L1,14,4)+L2+soft(L2,18,4)*.7
    o=o+soft(np.clip(o-178,0,77)*(1-.85*al)*1.5,46)*.75; yy=np.linspace(-1,1,h)[:,None]; xx=np.linspace(-1,1,w)[None]; o=o*(1-.28*np.clip(xx*xx*.6+yy*yy*.7-.25,0,1))[...,None]
    g=np.random.default_rng(i).normal(0,2.,(h//2,w//2)).astype(np.float32); return (o+cv2.resize(g,(w,h))[...,None]).clip(0,255).astype('uint8')
def street_():
    ST=load(True); ST.cams=CAMS; ST.f=FL; return ST
if __name__=='__main__' and sys.argv[1]=='render':
    ST=street_(); os.makedirs('fr',exist_ok=True)
    for i in range(int(sys.argv[2]),NF,int(sys.argv[3])):
        if os.path.exists(f'fr/f_{i:03d}.jpg'): continue
        cv2.imwrite(f'fr/tmp_{sys.argv[2]}.jpg',make(i,ST),[cv2.IMWRITE_JPEG_QUALITY,96]); os.replace(f'fr/tmp_{sys.argv[2]}.jpg',f'fr/f_{i:03d}.jpg')
    sys.exit()
if __name__=='__main__':
    R=[]; ST=street_()
    for i in map(int,sys.argv[1].split(',')): o=make(i,ST); cv2.imwrite(f'/tmp/w_{i:02d}.png',o); R.append(cv2.resize(o,(432,768),interpolation=cv2.INTER_AREA))
    cv2.imwrite('/tmp/g.jpg',np.hstack(R))
