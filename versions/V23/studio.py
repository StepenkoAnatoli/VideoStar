"""Convenience commands for the four V23 productions."""
from timeline import brief,refs,root
import argparse,subprocess,sys,json
def run(*args):subprocess.run(args,cwd=root,check=True)
def py(*args):run(sys.executable,*args)
def produce(task,n):
    b=brief(n)
    print(json.dumps({**{k:b[k] for k in ('title','audience','promise','look','set','sound')},'board_frames':refs(n)},indent=2))
    if task=='plan':return
    d=root/'work'/n
    if task=='preview':
        if d.exists():raise FileExistsError('Use a fresh source copy')
        py('models.py');py('voices.py',n);py('score.py',n)
        run('bash','proof.sh',n);run('bash','check.sh',n)
        (d/'inputs.json').write_text(json.dumps(b))
    else:
        if b!=json.loads((d/'inputs.json').read_text()):raise ValueError('Brief changed. Rebuild preview.')
        if n=='EncorePlus':
            run('bash','render.sh',n)
            run('blender','-b',d/(n+'.blend'),'-t','5','--python-exit-code','1','-P','sequence.py')
            py('composite.py');py('film.py',n);py('film.py',n,'clean')
            py('audit.py','Final-V23.mp4','Clean-V23.mp4')
            py('stability.py','Final-V23.mp4','Clean-V23.mp4')
            py('hear.py','Final-V23.mp4');py('audition.py')
        else:run('bash','draft.sh',n)
        py('verify.py',n)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=['plan','preview','finish'])
    p.add_argument('name',choices=['Encore','Deep','Glaze','EncorePlus'])
    args=p.parse_args();produce(args.task,args.name)
