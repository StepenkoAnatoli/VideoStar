"""One entry point for plans, previews and editions. Run from V22."""
import argparse,sys,subprocess,json
from pathlib import Path
from timeline import brief,refs,root
def run(*args):subprocess.run(args,cwd=root,check=True)
def py(*args):run(sys.executable,*args)
def plan(n):
    if n in ('Final','Clean') or '-' in n:raise ValueError('Use a unique alphanumeric brief name')
    b=brief(n)
    return {'name':n,'title':b['title'],'audience':b['audience'],'promise':b['promise'],
            'set':b['set'],'look':b['look'],'sound':b['sound'],'board_frames':refs(n),
            'actors':list(b['voices']),'width':1080 if n=='LumenPlus' else 540}
def produce(n,task):
    record=plan(n)
    print(json.dumps(record,indent=2),flush=True)
    if task=='plan':return
    d=root/'work'/n
    if task in ('preview','build'):
        if d.exists():raise FileExistsError('Preserve existing work. Start in a fresh copy or use finish.')
        py('models.py')
        py('voices.py',n);py('score.py',n)
        run('bash','proof.sh',n);run('bash','check.sh',n)
        (d/'plan.json').write_text(json.dumps(record,indent=2))
        (d/'inputs.json').write_text(json.dumps(brief(n),indent=2))
        if task=='preview':return
    if json.loads((d/'inputs.json').read_text())!=brief(n):raise ValueError('Brief changed. Rebuild in a fresh work folder.')
    run('bash','render.sh',n)
    if n=='LumenPlus':run('bash','master.sh')
    else:
        run('bash','cut.sh',n)
        if brief(n)['lines']:py('hear.py',n+'-V22.mp4')
    py('verify.py',n)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['plan','preview','finish','build'])
    p.add_argument('names',nargs='+')
    a=p.parse_args()
    for name in a.names:produce(name,a.stage)
