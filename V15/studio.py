"""A small, local decision loop for this story, with explicit editorial input."""
from direct import *
from sample import read
from audit import check
import subprocess as sp
def recall(motif):
    key=' '.join(motif.lower().split())
    return [row for row in get('memory')['archive'] if row['motif'].lower()==key]
def action(winner,prices):
    if winner!='Pip':return 'editorial review'
    if any(p['flagged'] for p in prices):return 'recompose signal'
    return 'retain and review'
def task(*args):
    sp.run([sys.executable,*map(str,args)],check=True)
def rebuild():
    decision=run()
    if decision['winner']!='Pip':raise SystemExit('New edit needs a treatment for the selected concept')
    if action('Pip',check(read('Pip')))!='recompose signal':raise SystemExit('Review changed source before applying the fix')
    task(root/'finish.py')
    for n in ('Final','Clean'):
        scan=sp.check_output([sys.executable,str(root.parent/'V12/src/quality.py'),str(root/(n+'-V15.mp4')),'--source',str(root.parent/'V12/source.json')])
        (root/(n+'.json')).write_bytes(scan)
    task(root/'sample.py','Gauge','Measure','Pip','Final','Clean')
    audit=sp.check_output([sys.executable,str(root/'audit.py')])
    (root/'audit.json').write_bytes(audit)
if __name__=='__main__':
    if sys.argv[1]=='rebuild':rebuild()
    elif sys.argv[1]=='recall':print(json.dumps(recall(' '.join(sys.argv[2:])),indent=2))
    else:print(action(run()['winner'],check(read('Pip'))))
