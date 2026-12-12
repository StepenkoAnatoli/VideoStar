"""Run the bounded Pip repair pass against the initial geometry report."""
from geometry import analyze
import subprocess as sp,json
from pathlib import Path
s=analyze('Pip')
assert s['label'][2]>.25
patch={'foot':s['foot_deck'][0],'ribbon':s['review_work'][0],'insert_scale':max(1,min(1.32,.56/s['label'][2]))}
Path('work/repair.json').write_text(json.dumps(patch))
sp.run(['blender','-b','-t','6','--python-exit-code','1','-P','stage.py','--','PipPlus'],check=True)
r=analyze('PipPlus')
assert not r['unsupported'] and .535<r['label'][2]<.76 and r['label'][0]>.08 and r['label'][1]<.92,r
Path('PipPlus-geometry.json').write_text(json.dumps(r,indent=2))
for script in ['board','preview','score']:
    sp.run(['python',script+'.py','PipPlus'],check=True)
if __import__('sys').argv[-1]=='render':
    for script in ['plates','film']:sp.run(['python',script+'.py','PipPlus'],check=True)
