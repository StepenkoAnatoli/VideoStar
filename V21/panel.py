"""Local pilot allocator and intention-to-treat report. No network or participant identifiers."""
import json,secrets,sys,math,random
from pathlib import Path
arms=['20m','20s','21m','21s','AB','BA']
def allocate(blocks,rng=None):
    if blocks<1:raise ValueError('Need at least one block')
    rng=rng or random.SystemRandom()
    return {secrets.token_hex(8):k for _ in range(blocks) for k in rng.sample(arms,len(arms))}
def interval(k,n):
    if not n:return None
    z=1.96;p=k/n;d=1+z*z/n
    mid=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0,mid-h),4),round(min(1,mid+h),4)]
def analyze(plan,records):
    seen=set()
    groups={a:[] for a in arms}
    for r in records:
        key=r['id'];a=plan[key]
        if a!=r['arm'] or key in seen:raise ValueError('Mismatched or duplicate allocation')
        seen.add(key)
        if a in arms[:4]:
            if (type(r['seconds']) not in (int,float) or not 0<=r['seconds']<=15.1
                or type(r['ended'])!=bool or (r['ended'] and r['seconds']<14.8)
                or any(r[k] not in opts for k,opts in [('max',['8','10','11','?']),('paid',['0','8','11','?']),
                ('cause',['limit','delay','stock','?']),('end',['stay','give','buy','?'])])):raise ValueError('Invalid film record')
        elif r['choice'] not in ['first','second','tie'] or r['reason'] not in ['warmth','clarity','pace','other']:
            raise ValueError('Invalid voice record')
        groups[a].append(r)
    out={}
    for a,rows in groups.items():
        n=len(rows);assigned=list(plan.values()).count(a)
        s=out[a]=dict(slots=assigned,returned=n,unreturned=assigned-n)
        if a in arms[:4]:
            right='give' if a.startswith('21') else 'stay'
            hits=sum(r['max']=='11' and r['paid']=='0' and r['cause']=='limit' for r in rows)
            s.update(budget_correct=hits,returned_wilson95=interval(hits,n),
                correct_if_missing_fail_or_pass=[hits,hits+assigned-n],
                ending_correct=sum(r['end']==right for r in rows),completed=sum(r['ended'] for r in rows),
                reached={t:sum(r['seconds']>=t for r in rows) for t in [3,8,12]})
        else:
            for name in 'AB':
                s[name]=sum(r['choice']==['first','second'][a.index(name)] for r in rows)
            s['tie']=n-s['A']-s['B']
            s['reasons']={k:sum(r['reason']==k for r in rows) for k in ['clarity','warmth','pace','other']}
    return out
if __name__=='__main__':
    path=Path('panel-private')
    if sys.argv[1]=='plan':
        path.mkdir(exist_ok=False);plan=allocate(int(sys.argv[2]))
        (path/'plan.json').write_text(json.dumps(plan))
        (path/'links.txt').write_text(''.join((Path('watch.html').resolve().as_uri()+'#'+k+'-'+a+'\n') for k,a in plan.items()))
    elif sys.argv[1]=='report':
        plan=json.loads((path/'plan.json').read_text())
        print(json.dumps(analyze(plan,[json.loads(f.read_text()) for f in path.glob('result-*.json')]),indent=2))
    else:raise ValueError('Specify plan or report')
