"""The storyboard: every shot as its first and last drawing, with its time and what it is for. Looked at before anything moves."""
import cv2,os,textwrap,numpy as np
def board(film,D,out,w=448):
    h=round(w*film['size'][1]/film['size'][0]); R=[]; t=0
    for k,s in enumerate(film['shots']):
        P=[]
        for side in('first','last'):
            i=cv2.imread(os.path.join(D,f'{s["id"]}.{side}.png')) if s.get(side) else None; P.append(cv2.resize(i,(w,h),interpolation=cv2.INTER_AREA) if i is not None else np.full((h,w,3),24,np.uint8))
        c=np.full((h,w,3),244,np.uint8); L=[f'{k+1}  {s["id"]}',f'{t:.1f} - {t+s["seconds"]:.1f} s']+textwrap.wrap(s.get('why',''),34)+['']+textwrap.wrap(s.get('move') or ('a blow: ink' if s.get('blow') else 'held'),40)
        for j,x in enumerate(L[:9]): cv2.putText(c,x.encode('ascii','replace').decode(),(14,28+j*24),cv2.FONT_HERSHEY_SIMPLEX,.62 if j==0 else .46,(20,20,30),2 if j==0 else 1,cv2.LINE_AA)
        t+=s['seconds']; R.append(np.hstack([c]+P))
    cv2.imwrite(out,np.vstack(R))
