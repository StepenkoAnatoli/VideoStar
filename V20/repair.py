"""Watch the projected price panel through the spoken cost, then rebuild if needed."""
from pathlib import Path
import json,numpy as np,subprocess as sp,shutil
d=Path('work/GlowPlus')
def measure():
    raw=np.load(d/'geo.npz')['cam']
    u=[]
    for i in range(88,131):
        cam=raw[i]
        for x in [-1.23,1.23]:
            v=np.linalg.inv(cam[:16].reshape(4,4))@[.05*x,-.1015,.074,1]
            u.append(.5-cam[16]/24*v[0]/v[2])
    return {'min':round(float(min(u)),3),'max':round(float(max(u)),3),'outside':sum(int(x<.045 or x>.955) for x in u)}
def repair():
    r={'before':measure()}
    if r['before']['outside']:
        shutil.copyfile(d/'board.jpg',d/'before.jpg')
        (d/'repair.json').write_text(json.dumps(r))
        sp.run(['bash','scene.sh','GlowPlus'],check=True)
        r['after']=measure()
        assert not r['after']['outside'],r
    Path('repair-report.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':repair()
