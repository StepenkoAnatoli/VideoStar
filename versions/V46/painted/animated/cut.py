"""Painted panel -> layers: figure cut-out, filled background, depth of each, and the parts that glow."""
import sys,cv2,numpy as np,onnxruntime as ort
U='/home/claude/x/up/'; o=ort.SessionOptions(); o.intra_op_num_threads=2
SEG=ort.InferenceSession(U+'isnet-anime.onnx',o); DEP=ort.InferenceSession(U+'depth_anything_v2_vits.onnx',o)
HINT={
 's05_a1':dict(inc=[[(225,800),(300,800),(305,870),(290,880),(215,880)],[(385,190),(350,215),(400,220)],[(355,212),(385,215),(432,85),(452,72),(432,52),(412,62),(415,85)]],exc=[[(0,880),(576,880),(576,1024),(0,1024)]]),
 's05_b':dict(inc=[[(195,840),(290,840),(296,900),(280,930),(200,930),(180,900)],[(355,212),(385,215),(432,85),(452,72),(432,52),(412,62),(415,85)]],exc=[[(0,935),(576,935),(576,1024),(0,1024)],[(300,838),(576,838),(576,1024),(300,1024)]]),
 's07_down':dict(inc=[[(110,300),(180,250),(400,250),(470,320),(460,470),(420,560),(330,640),(240,640),(130,540),(100,420)],[(235,640),(312,640),(300,710),(298,895),(248,895),(243,710)],[(225,225),(260,240),(330,240),(352,225),(350,330),(230,330)]],exc=[[(0,0),(576,0),(576,205),(0,205)],[(0,905),(576,905),(576,1024),(0,1024)]]),
 's06_palm':dict(inc=[[(75,0),(470,0),(475,60),(455,300),(415,370),(420,400),(395,590),(445,790),(425,825),(405,800),(345,650),(342,860),(320,880),(300,860),(280,660),(272,850),(250,875),(232,850),(222,650),(200,625),(140,780),(115,800),(105,770),(150,600),(60,590),(18,575),(30,550),(150,455),(185,370),(125,300),(100,180)]],exc=[[(0,200),(100,250),(138,320),(172,385),(150,440),(95,490),(28,535),(0,560)],[(0,610),(100,590),(100,760),(0,760)]]),
 's05':dict(inc=[[(238,815),(320,825),(328,900),(322,940),(300,945),(240,942),(224,915)]]),
 's07':dict(inc=[[(66,12),(80,14),(135,45),(330,268),(405,410),(385,422),(345,392),(300,402),(285,330),(240,308),(78,85)],[(125,455),(170,420),(228,350),(250,317),(300,320),(345,340),(385,345),(395,385),(432,425),(470,465),(450,520),(405,575),(385,610),(350,680),(420,720),(455,830),(490,945),(545,1023),(75,1023),(63,920),(120,830),(205,705),(215,600),(150,500)],[(215,575),(60,690),(20,782),(72,790),(78,850),(120,838),(205,705)],[(400,575),(450,540),(575,545),(575,700),(520,760),(455,808),(410,720)],[(262,455),(355,455),(360,560),(255,560)],[(350,600),(412,600),(412,715),(350,715)]],exc=[[(238,392),(300,404),(345,398),(368,408),(382,470),(352,505),(355,450),(340,480),(315,472),(290,472),(268,452),(262,500),(228,478)],[(190,925),(238,888),(262,935),(340,935),(352,890),(385,935),(400,1023),(195,1023)]]),
 'd8':dict(inc=[[(75,400),(110,375),(170,380),(190,430),(165,480),(225,540),(240,640),(235,835),(35,835),(30,640),(45,510),(100,475)]],exc=[[(200,0),(576,0),(576,1024),(262,1024),(252,900),(246,845),(250,740),(240,600),(222,500),(196,440)],[(174,436),(184,452),(188,470),(212,488),(226,500),(246,560),(262,560),(262,400),(190,400),(188,425)]]),
 'k8':dict(exc=[[(0,0),(160,0),(100,140),(110,250),(60,400),(0,440)],[(410,0),(576,0),(576,440),(520,400),(450,220),(470,120)],[(330,535),(576,480),(576,576),(330,576)],[(0,480),(45,480),(50,545),(200,545),(360,540),(576,540),(576,576),(0,576)]]),   # traced by hand on the 576x1024 picture: parts that are surely the figure, and surely not
 's02':dict(exc=[[(0,0),(576,0),(576,470),(322,470),(330,545),(576,560),(576,1024),(390,1024),(390,720),(384,600),(345,555),(326,520),(318,470),(262,470),(256,520),(248,540),(222,565),(200,700),(200,1024),(0,1024)]]),
 's03':dict(inc=[[(108,600),(215,508),(240,480),(380,438),(410,470),(575,562),(575,1023),(0,1023),(0,985),(55,938),(84,890),(88,700)]],exc=[[(0,0),(55,0),(60,400),(90,425),(118,492),(145,440),(205,466),(226,492),(205,510),(130,562),(100,592),(78,650),(70,880),(50,932),(0,962)],[(374,405),(410,378),(440,430),(520,450),(575,500),(575,548),(500,520),(440,490),(400,462),(385,440)]]),
 's04':dict(inc=[[(112,640),(230,590),(480,500),(500,610),(575,780),(575,1023),(25,1023),(70,945),(165,780),(160,745)]],exc=[[(504,480),(576,480),(576,765),(548,700),(508,610),(490,580)],[(0,600),(100,640),(150,752),(60,925),(10,1023),(0,1023)]]),
 's10':dict(inc=[[(70,745),(165,650),(200,745),(300,810),(400,700),(430,625),(520,640),(530,760),(575,810),(575,1023),(0,1023),(0,875)],[(150,120),(420,90),(520,300),(440,600),(300,750),(180,680),(110,450)],[(230,720),(340,720),(340,820),(230,820)]],exc=[[(538,735),(576,745),(576,800),(556,790)],[(0,770),(40,775),(48,805),(35,845),(0,862)]]),
 's06':dict(inc=[[(70,430),(100,370),(330,325),(490,380),(520,520),(490,640),(400,760),(330,770),(180,720),(170,660),(80,600)],[(40,0),(500,0),(480,230),(470,360),(100,360),(110,240)]]),
 's09':dict(inc=[[(60,300),(150,120),(290,60),(420,70),(530,150),(575,260),(575,1023),(0,1023),(0,870),(105,830),(175,700),(110,560)],[(30,420),(60,300),(100,560),(100,700)]])}
FULL={'s01'}
def seg(im,n=''):
    h,w=im.shape[:2]
    if n in FULL: return np.ones((h,w),np.float32)
    r=cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255
    a=((r-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])).transpose(2,0,1)[None]; m=SEG.run(None,{'img':a})[0].squeeze()
    W,H=576,int(576*h/w); q=(cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA)>.5).astype(np.uint8); hint=HINT.get(n,{})
    for p in hint.get('inc',[]): cv2.fillPoly(q,[np.int32(p)],1)
    for p in hint.get('exc',[]): cv2.fillPoly(q,[np.int32(p)],0)
    k,l,st,_=cv2.connectedComponentsWithStats(q); keep=np.zeros(k,np.uint8); keep[1:]=st[1:,4]>.03*st[1:,4].max(initial=1); q=keep[l]
    k,l,st,_=cv2.connectedComponentsWithStats(1-q); f=np.zeros(k,np.uint8); f[1:]=st[1:,4]<350; q=np.maximum(q,f[l])
    # the band around the edge follows the drawing
    s=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); b=9; E=lambda x,r:cv2.erode(x,np.ones((2*r+1,)*2,np.uint8),borderValue=1); g=np.where(E(q,b)>0,cv2.GC_FGD,np.where(E(1-q,b)>0,cv2.GC_BGD,np.where(q>0,cv2.GC_PR_FGD,cv2.GC_PR_BGD))).astype(np.uint8)
    cv2.grabCut(s,g,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8); q=cv2.morphologyEx(cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    m=cv2.resize(q.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); return np.clip((cv2.GaussianBlur(m,(0,0),3.2)-.5)*3+.5,0,1)
def depth(im):
    h,w=im.shape[:2]; H,W=(518,518); a=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255
    a=((a-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])).transpose(2,0,1)[None]
    d=DEP.run(None,{DEP.get_inputs()[0].name:a})[0].squeeze(); return cv2.resize(d,(518,int(518*h/w)),interpolation=cv2.INTER_CUBIC)
def fill(im,m):   # push-pull: hidden background from its surroundings
    a=(1-m)[:,:,None].astype(np.float32); f=im.astype(np.float32)*a; P=[(f,a)]
    while min(P[-1][0].shape[:2])>4: f,a=P[-1]; s=(max(1,f.shape[1]//2),max(1,f.shape[0]//2)); P.append((cv2.resize(f,s,interpolation=cv2.INTER_AREA),cv2.resize(a,s,interpolation=cv2.INTER_AREA)[:,:,None]))
    b=P[-1][0]/np.maximum(P[-1][1],1e-3)
    for f,a in P[-2::-1]: b=cv2.resize(b,(f.shape[1],f.shape[0]),interpolation=cv2.INTER_CUBIC); b=f+b*(1-a)
    return np.clip(b,0,255).astype(np.uint8)
def norm(d,m=None,s=2):
    v=d[m>.5] if m is not None and (m>.5).any() else d; lo,hi=np.percentile(v,[2,98]); d=np.clip((d-lo)/(hi-lo+1e-6),0,1)
    if m is not None:   # carry the figure's own depth past its edge, so outlines do not bend
        q=(cv2.erode(m,np.ones((9,9)))>.5).astype(np.float32); w=cv2.GaussianBlur(q,(0,0),14)+1e-4; e=cv2.GaussianBlur(d*q,(0,0),14)/w; d=np.where(q>0,d,e)
    return (cv2.GaussianBlur(d.astype(np.float32),(0,0),s)*255).astype(np.uint8)
HINT['s03_shut']=HINT['s03']; HINT['s09_shut']=HINT['s09']
GLOW={'s05_a1':[(.4,.16,.58,.22)],'s05_b':[(.4,.16,.58,.22)],'s07_down':[(.0,.3,1,.9)],'s03_shut':[(0,0,.001,.001)],'s09_shut':[(0,0,.001,.001)],'s06_palm':[(0,.3,1,.8)],'k8':[(.4,.2,.6,.34)],'s07':[(.05,0,.7,.36),(.45,.46,.6,.52)],'s05':[(.4,.2,.62,.26)],'s09':[(0,0,.001,.001)],'s03':[(0,0,.001,.001)],'s01':[(.12,.44,.95,.58)],'s04':[(.2,.28,.62,.38)],'s10':[(.2,.42,.75,.52)]}   # only the eyes light up
if __name__=='__main__':
    for n in sys.argv[1:]:
        im=cv2.imread(f'/home/claude/x/gate/big/{n}.png'); H0=int(1728*im.shape[0]/im.shape[1]); im=cv2.resize(im,(1728,H0),interpolation=cv2.INTER_AREA); L='scene/layers/'+n
        m=seg(im,n); a=m; 
        k=cv2.dilate((a>.05).astype(np.uint8),np.ones((57,57),np.uint8)).astype(np.float32); bg=fill(im,cv2.GaussianBlur(k,(0,0),3))
        d=depth(im); ms=cv2.resize(m,(d.shape[1],d.shape[0]),interpolation=cv2.INTER_AREA)
        cv2.imwrite(L+'_bg.png',bg,[16,1]); cv2.imwrite(L+'_bgd.png',norm(d,1-ms,6)); cv2.imwrite(L+'_fig.png',np.dstack([im,(a*255).astype(np.uint8)]),[16,1]); cv2.imwrite(L+'_figd.png',norm(d,ms))
        cv2.imwrite(L+'_full.png',im,[16,1]); cv2.imwrite(L+'_fulld.png',norm(d,None,3))
        h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); g=((h[:,:,0]>128)&(h[:,:,0]<160)&(h[:,:,1]>70)&(h[:,:,2]>205)).astype(np.float32); G=np.zeros_like(g)
        for x0,y0,x1,y1 in GLOW.get(n,[(0,0,1,1)]): G[int(y0*H0):int(y1*H0),int(x0*1728):int(x1*1728)]=1
        g=cv2.GaussianBlur(g*G,(0,0),2)
        cv2.imwrite(L+'_glow.png',np.dstack([im,(g*255).astype(np.uint8)]),[16,1])
        t=lambda i:cv2.resize(i if i.ndim==3 else cv2.cvtColor(i,cv2.COLOR_GRAY2BGR),(270,480),interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'/tmp/cut_{n}.jpg',np.hstack([t(im),t((a*255).astype(np.uint8)),t(bg),t(cv2.imread(L+'_figd.png')),t((g*255).astype(np.uint8))])); print(n,'figure',round(float(a.mean()),2))
