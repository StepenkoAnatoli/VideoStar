"""Small within-film check. Withhold alternate seconds. No colour, audio or aspect."""
import json,subprocess as sp
from pathlib import Path
from PIL import Image
import numpy as np
from studio import distance,signature
history=json.loads(Path('history.json').read_text())
labels=['Reference','Train','Watch','Clay']
F=[];Y=[];test=[]
sheet=Image.new('L',(768,4*144))
for j,k in enumerate(labels):
 path='../V23/Final-V23.mp4' if j==0 else k+'-V24.mp4'
 data=sp.check_output(['ffmpeg','-v','error','-i',path,'-vf','fps=1,crop=min(iw\\,ih):min(iw\\,ih),scale=192:192,format=gray','-f','rawvideo','-'])
 g=np.frombuffer(data,'uint8').reshape(-1,192,192)
 for i,q in enumerate(g):
    if i in [1,5,9,13]:sheet.paste(Image.fromarray(q).resize((144,144)),(192*[1,5,9,13].index(i),j*144))
    x=q.astype(float);parts=[]
    for z in [x,np.abs(np.diff(x,axis=0)),np.abs(np.diff(x,axis=1))]:
        parts.extend(np.percentile(z,[10,25,50,75,90,95,99]))
    F.append(parts);Y.append(j);test.append(i%2==1)
sheet.save('work/mono.png');f=np.array(F);y=np.array(Y);test=np.array(test)
z=f/np.maximum(.1,f[~test].std(0))
center=np.stack([z[(y==i)&~test].mean(0) for i in range(4)])
pred=np.linalg.norm(z[test,None,:]-center,axis=2).argmin(1)
matrix=np.zeros((4,4),int);np.add.at(matrix,(y[test],pred),1)
d=dict(order=labels,actual_rows_predicted_columns=matrix.tolist(),correct=int(matrix.trace()),total=len(pred),note='Alternating one-second grayscale samples from the same films. Descriptive only. Adjacent shots can leak. No human responses.',authored_distances=[[round(distance(signature(a),signature(b)),2) for b in history] for a in history])
print(d);Path('diversity.json').write_text(json.dumps(d,indent=2))
