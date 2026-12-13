"""Fit a bounded per-shot RGB exposure to corresponding Cycles frames."""
from timeline import refs
import numpy as np
from PIL import Image
from pathlib import Path
import json,sys
from raster import Stage
def calibrate(name):
    stage=Stage(name,216);settings=[]
    for i in refs(name):
        ref=Image.open(stage.path/f'gi{i}.png').convert('RGB')
        test=stage.draw(i)
        def cells(im):
            return np.array(im.resize((12,20),Image.Resampling.BOX),dtype=float)[3:17].reshape(-1,3)
        target= cells(ref);src=cells(test)
        gain=np.clip(np.sum(target*src,0)/np.sum(src**2,0),.79,1.13)
        settings.append({'frame':i,'rgb':gain.tolist(),'rmse':[np.mean((src*g-target)**2)**.5 for g in [1,gain]]})
    (stage.path/'grade.json').write_text(json.dumps(settings,indent=2))
if __name__=='__main__':calibrate(sys.argv[1])
