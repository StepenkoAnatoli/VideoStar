import cv2,numpy as np,onnxruntime as ort,sys
_s={}
def cut(im,model="isnet-general-use"):
    if model not in _s: _s[model]=ort.InferenceSession(f"/home/claude/x/biz/seg/{model}.onnx",providers=["CPUExecutionProvider"])
    s=_s[model]; n=s.get_inputs()[0]; k=n.shape[2] if isinstance(n.shape[2],int) else 1024
    x=cv2.resize(im,(k,k),interpolation=cv2.INTER_AREA)[...,::-1].astype(np.float32)/255
    x=(x-.5) if "isnet" in model else (x-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])
    m=s.run(None,{n.name:x.transpose(2,0,1)[None].astype(np.float32)})[0][0,0]; m=(m-m.min())/(m.max()-m.min()+1e-9)
    return cv2.resize(m,im.shape[1::-1],interpolation=cv2.INTER_LINEAR)
if __name__=="__main__":
    im=cv2.imread(sys.argv[1]); o=[im]
    for m in("isnet-general-use","u2net_human_seg"): a=cut(im,m)[...,None]; o.append((im*a+np.float32([200,60,200])*(1-a)).astype(np.uint8))
    cv2.imwrite('/tmp/c.jpg',np.hstack(o))
