import cv2,numpy as np
T={1:(0,[[(85,495),(108,498),(116,530),(120,562),(98,565)]]),33:(704,[[(838,398),(848,360),(914,360),(914,381),(882,380),(862,388)]]),65:(1408,[[(1634,362),(1675,362),(1674,398),(1656,393),(1638,391)],[(1647,500),(1668,488),(1672,542),(1655,542)]])}
for f in (1,17,33,49,65):
    p=f'keys/cut/k_{f:04d}.png'; c=cv2.imread(p); a=cv2.imread(f'keys/cut/a_{f:04d}.png',0); ys,xs=np.where(a>128); y0=max(0,ys.min()-30); xm=int(xs[ys<ys.min()+60].mean()); x0=int(np.clip(xm-110,0,576-220)); m=np.zeros(a.shape,np.uint8)
    for poly in T.get(f,(0,[]))[1]: cv2.fillPoly(m,[np.int32([((x-T[f][0])/1.6+x0,(y-320)/1.6+y0) for x,y in poly])],255)
    a[m>0]=0; k=cv2.imread(f'keys/k_{f:04d}.png'); al=a[...,None]/255.; cv2.imwrite(f'keys/cut/a_{f:04d}.png',a); cv2.imwrite(p,(k*al+np.float32([40,200,60])*(1-al)).astype('uint8'))
k=cv2.imread('keys/k_0033.png'); al=cv2.imread('keys/cut/a_0033.png',0)[...,None]/255.; cv2.imwrite('keys/cut/ref.png',(k*al+255*(1-al)).astype('uint8'))
