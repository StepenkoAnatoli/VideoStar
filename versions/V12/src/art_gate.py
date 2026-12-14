"""Bind side-by-side creative decisions to the exact hero stills and three-second proofs."""
from pathlib import Path
import json,sys,hashlib,subprocess as sp,math
from fractions import Fraction
from PIL import Image
weights=dict(originality=15,camera=15,fidelity=15,story=15,motion=10,attention=10,light=10,sound=5,delivery=5)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(cond,msg):
 if not cond:raise ValueError(msg)
def validate(path):
 path=Path(path);d=json.loads(path.read_text());root=path.parent
 need(len(d['options'])>=3,'Compare three distinct approaches')
 results={};pairs=set()
 for row in d['options']:
  name=row['name'];still=root/row['still'];clip=root/row['clip']
  need(name and name not in results and row['clip_sha256'] not in pairs,'Repeated option')
  need(digest(still)==row['still_sha256'] and digest(clip)==row['clip_sha256'],'Changed media, review again')
  pairs.add(row['clip_sha256'])
  with Image.open(still) as im:
   need(min(im.size)>=1080,'Use production-size stills');im.verify()
  v=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',str(clip)]))['streams'][0]
  fps=float(Fraction(v['avg_frame_rate']))
  need(min(v['width'],v['height'])>=1080 and fps>=23.97 and int(v['nb_read_frames'])/fps>=2.99,'Require native-size motion proof of at least three seconds')
  scores=row['scores']
  need(set(scores)==set(weights) and all(type(n) is int and 0<=n<=10 for n in scores.values()),'Nine integer ratings from 0 to 10')
  need(row['observation'].strip() and row['risk'].strip(),'Record evidence and a reversal condition')
  results[name]=sum(weights[k]*scores[k] for k in weights)/10
 chosen=d['choice'];r=next(x for x in d['options'] if x['name']==chosen)
 need(d['reviewer'].strip() and d['reason'].strip(),'Name the reviewer and selection rationale')
 need(r['still_approved'] is True and r['motion_approved'] is True and r['blockers']==[],'Resolve the still, motion or blocker first')
 need(results[chosen]>=85 and min(r['scores'][k] for k in ('fidelity','motion','story','camera'))>=8,'Revise the weakest dimension and rerun')
 return dict(choice=chosen,scores=results,status='ready for production only')
if __name__=='__main__':print(json.dumps(validate(sys.argv[1]),indent=2))
