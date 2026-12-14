"""Frame boundaries are zero-based. Each miniature has its own edit."""
def cuts(name):
    return {'Tram':[0,42,86,128,155,191,217,252,299,360],
            'Scoop':[0,60,114,159,219,257,315,360],
            'Star':[0,43,90,136,188,240,297,360],
            'StarPlus':[0,41,85,131,183,219,262,310,336,360]}[name]
def refs(name):
    e=cuts(name)
    return [(a+b)//2 for a,b in zip(e,e[1:])]
def gap(t,rows,actor):
    vals=[]
    for row in rows:
        if row['who']!=actor:continue
        for p,a,b in row['phones']:
            q=t+.031
            w=max(0,1-max(a-q,0,q-b)/.049)
            if w and a<=q<b and p in 'pbm':return 0.
            if w:vals.append(w*(1 if p in 'æɑɛAIWɔ' else .7 if p in 'ɚiɪəʌOu' else .24))
    return max(vals,default=0)
