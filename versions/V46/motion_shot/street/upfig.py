import sys,numpy as np,cv2; sys.path.insert(0,'/home/claude/x/motion/code'); import up_fast as U
a=np.load(sys.argv[1]); H=int(sys.argv[3]); net=U.load(); o=[]
for f in a: u=U.up(net,f); o.append(cv2.resize(u,(round(H*f.shape[1]/f.shape[0]),H),interpolation=cv2.INTER_AREA))
np.save(sys.argv[2],np.stack(o)); print(np.stack(o).shape)
