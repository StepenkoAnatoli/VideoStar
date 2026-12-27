from keyguide import *
W0=[]
for i in range(1,66):
    a=cv2.imread(f'head/d_{i:04d}.png',-1)[...,3]; ys,xs=np.where(a>128); t=ys.min(); hh=C[i-1][2]; q=(ys<t+.10*hh); W0.append([xs[q].mean(),t+.105*hh,.31*hh])
W0=np.array(W0); k=np.hanning(9);k/=k.sum(); W0=np.stack([np.convolve(np.pad(W0[:,j],4,'edge'),k,'valid') for j in range(3)],1); json.dump(W0.tolist(),open('headwin.json','w'))
N=448; os.makedirs('head/dc',exist_ok=True); os.makedirs('head/keys',exist_ok=True); G=[]
def win(i): x,y,s=W0[i-1]; k=N/s; return np.float32([[k,0,N/2-x*k],[0,k,N/2-y*k]])
for i in range(1,66):
    a=cv2.imread(f'head/d_{i:04d}.png',-1); v=a[...,0].copy(); v[a[...,3]<60]=0; o=cv2.warpAffine(v,win(i),(N,N)); cv2.imwrite(f'head/dc/dc_{i:04d}.png',o)
    if i in (1,17,33,49,65):
        x,y,hh=C[i-1]; kk=hh/1024; B=np.vstack([np.float32([[kk,0,x-288*kk],[0,kk,y-512*kk]]),[0,0,1]]); im=cv2.imread(f'keys/fit/k_{i:04d}.png'); up=f'keys/fit/up_{i:04d}.png'; s=1
        if os.path.exists(up): im=cv2.imread(up); s=im.shape[0]/1024
        M=np.vstack([win(i),[0,0,1]])@B@np.diag([1/s,1/s,1]); 
        if s>1: im=cv2.GaussianBlur(im,(0,0),.7)
        q=cv2.warpAffine(im,M[:2],(N,N),flags=cv2.INTER_AREA if s>1 else cv2.INTER_CUBIC,borderValue=(40,200,60)); cv2.imwrite(f'head/keys/k_{i:04d}.png',q); G.append(np.vstack([q,cv2.cvtColor(o,cv2.COLOR_GRAY2BGR)]))
cv2.imwrite('/tmp/g.jpg',np.hstack(G))
