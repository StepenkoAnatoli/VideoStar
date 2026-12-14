"""Score editorial inputs separately from encoded-media checks. No model service."""
import json,hashlib,sys
from pathlib import Path
from itertools import combinations
root=Path(__file__).resolve().parent
def get(name):return json.loads((root/(name+'.json')).read_text())
def choose(plan,reviews):
    weights=plan['criteria']
    if set(plan['treatments'])!=set(reviews) or sum(weights.values())!=100:raise ValueError('incomplete')
    for a,b in combinations(plan['treatments'].values(),2):
        if len(a)!=4 or len(b)!=4 or sum(x!=y for x,y in zip(a,b))<3:raise ValueError('similar concepts')
    scores={}
    for n,v in reviews.items():
        if not v.get('evidence') or any(type(v.get(k))!=int or not 1<=v[k]<=5 for k in weights):raise ValueError(n)
        scores[n]=sum(v[k]*w for k,w in weights.items())/5
    eligible=[k for k in scores if min(reviews[k]['cause'],reviews[k]['silent_read'])>=3]
    key=lambda n:(scores[n],reviews[n]['cause'],reviews[n]['silent_read'])
    rank=sorted(eligible,key=key,reverse=True)
    return dict(scores=scores,winner=rank[0] if rank and (len(rank)==1 or key(rank[0])!=key(rank[1])) else None)
def run():
    plan=get('brief')
    result=choose(plan,get('judgment'))
    result['hashes']={}
    for name in plan['treatments']:
        report=get(name)
        digest=hashlib.sha256((root/(name+'-V15.mp4')).read_bytes()).hexdigest()
        if digest!=report['sha256'] or report['frames']!=576 or report['blockers']:raise ValueError('inspect '+name)
        result['hashes'][name]=digest
    return result
if __name__=='__main__':print(json.dumps(run(),indent=2))
