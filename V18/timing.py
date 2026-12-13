import json,numpy as np
from pathlib import Path
p=Path('work/probe')
ts=lambda x:json.loads((p/(x+'.json')).read_text())
c=ts('CYCLES')
timing={'Cycles':np.mean(c['times']),'Eevee':ts('BLENDER_EEVEE_NEXT')['times'][0],'Raster':float((p/'gl.time').read_text())}
allowed=[n for n,v in timing.items() if v*360<=600]
report={'seconds':timing,'devices':c['devices'],'maximum_seconds_per_cut':600,'qualifying':allowed,'choice':min(allowed,key=timing.get) if allowed else 'require new budget','cycles_samples':2,'eevee_samples':4,'cycles_frames':5,'eevee_frames':1,'raster_frames':5}
Path('timing.json').write_text(json.dumps(report,indent=2))
