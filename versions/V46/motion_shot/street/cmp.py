from keyguide import *
import sys
R=[]
for d in sys.argv[1].split(','):
  for f in (1,33,65):
    p=f'keys/k_{f:04d}.png'; k=cv2.imread(p if os.path.exists(p) else f'keys/g_{f:04d}.png'); a=cv2.imread(f'{d}/d_{f:04d}.png',-1)[...,3]; m=crop(a,f,576,1024); e=cv2.Canny(m,50,150); k[cv2.dilate(e,np.ones((3,3)))>0]=(0,255,255); R.append(cv2.resize(k,(360,640)))
cv2.imwrite('/tmp/g.jpg',np.hstack(R))
