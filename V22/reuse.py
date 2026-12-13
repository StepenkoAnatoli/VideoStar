"""Prove that two briefs use identical asset vertices and animation with different lighting and cameras."""
from pathlib import Path
import numpy as np,hashlib,json
def check(a='Coral',b='Seconds'):
    def measure(n):
        p=np.load(Path('work')/n/'geo.npz')
        def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
        v=p['v']
        return dict(geometry=digest(v[:,:7]),index=digest(p['ix']),poses=digest(p['m']),materials=digest(v[:,7:]),camera=digest(p['cam']))
    x,y=measure(a),measure(b)
    same={k:x[k]==y[k] for k in x}
    if same!=dict(geometry=True,index=True,poses=True,materials=False,camera=False):raise ValueError(same)
    Path('reuse.json').write_text(json.dumps({a:x,b:y,'equal':same},indent=2))
if __name__=='__main__':check()
