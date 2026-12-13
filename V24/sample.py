from pathlib import Path
import sys,importlib
from PIL import Image
name=sys.argv[1]
w,h=(270,480) if name=='watch' else (480,270)
times=list(map(float,sys.argv[2:]))
cols=min(6 if name=='watch' else 3,len(times))
Path('work').mkdir(exist_ok=True)
sheet=Image.new('RGB',(cols*w,h*((len(times)+cols-1)//cols)))
draw=importlib.import_module(name).camera(w*2,h*2)
for i,t in enumerate(times):sheet.paste(draw(t).resize((w,h),1),(i%cols*w,i//cols*h))
sheet.save('work/'+name+'.jpg',quality=95)
