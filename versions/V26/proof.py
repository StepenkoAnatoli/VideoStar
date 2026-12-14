from director import *
import subprocess as sp
from PIL import Image
for name,prompt in BRIEFS.items():
    p=plan(prompt)
    take=[at+d*f for a,at,d in timing(p) for f in (.12,.54,.93)]
    w=320
    buf=sp.check_output(['./stage',str(w),str(p['seed'])],input=b''.join(frame(p,k) for k in take))
    sheet=Image.new('RGB',(w*3,180*(len(take)//3)))
    for i in range(len(take)):
        sheet.paste(Image.frombytes('RGB',(w,180),buf[i*w*540:(i+1)*w*540]),(i%3*w,i//3*180))
    sheet.save(name+'.jpg',quality=92)
