"""python -m anime faults FILM.json | jobs FILM.json FOLDER | board FILM.json DIR OUT.jpg | cut FILM.json DIR OUT.mp4"""
import json,os,subprocess,sys
from . import plan
def main(a):
    if len(a)<2 or a[0] not in('faults','jobs','board','cut') or len(a)!={'faults':2,'jobs':3,'board':4,'cut':4}[a[0]]: print(__doc__); return 2
    film=plan.load(a[1]); F=plan.faults(film)
    if F: print('\n'.join(F)); return 1
    if a[0]=='faults': print('no faults:',len(film['shots']),'shots,',round(sum(s['seconds'] for s in film['shots']),2),'s'); return 0
    if a[0]=='jobs': print(json.dumps(dict(draw=plan.draw_jobs(film,a[2]),move=plan.move_jobs(film,a[2])),ensure_ascii=False,indent=1)); return 0
    if a[0]=='board':
        from .board import board; board(film,a[2],a[3]); return 0
    from . import cut,sound; v,w=a[3]+'.picture.mp4',a[3]+'.wav'; T=cut.make(film,a[2],v); sound.make(film,T,w)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v,'-i',w,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart',a[3]],check=True); os.remove(v); os.remove(w); print(json.dumps(T)); return 0
sys.exit(main(sys.argv[1:]))
