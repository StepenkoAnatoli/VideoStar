cuts=[0,42,81,132,182,213,263,303,360]
def mouth(t,take):
    samples=[]
    for phone,a,b in take['phones']:
        at=t+.031
        w=max(0,1-max(a-at,0,at-b)/.048)
        if w==0:continue
        if phone in 'pbm' and a<=at<b:return 0,0
        rnd=phone in 'oɔuʊOwW'
        gape=.95 if phone in 'ɑɒæaIWAʌ' else .72 if phone in 'ɛiɪəɜɚ' or rnd else .09 if phone in 'svfzpm' else .3
        samples.append([w,gape,rnd])
    total=max(1,sum(x[0] for x in samples))
    return tuple(sum(x[0]*x[j] for x in samples)/total for j in (1,2))

def edit(name):
    import json
    from pathlib import Path
    c=cuts.copy()
    if name in ('GlowPlus','Clean-V20','Final-V20') and Path('pickup.json').exists():
        c[-2]=json.loads(Path('pickup.json').read_text())['after']
    return c
