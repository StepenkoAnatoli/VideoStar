from pathlib import Path
import re,json
root=Path(__file__).resolve().parent
def brief(name):
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',name):raise ValueError('name')
    b=json.loads((root/'briefs'/(name+'.json')).read_text())
    b['art']=json.loads((root/'looks.json').read_text())[b['look']]
    c=b['cuts']
    if not (c==sorted(set(c)) and c[0]==0 and c[-1]==360 and all(type(i)==int for i in c)):raise ValueError('cuts')
    if b['set'] not in ('lunar','calibre','meadow'):raise ValueError('set')
    if b['sound'] not in ('pulse','drift','steps'):raise ValueError('score')
    if "camera" in b:
        if len(b["camera"])!=len(c)-1:raise ValueError("one path per shot")
        for pair in b["camera"]:
            if len(pair)!=2 or any(len(p)!=6 or min(p[2],p[5])<=0 for p in pair):raise ValueError("camera path")
    elif len(c)-1!={"calibre":7,"lunar":6,"meadow":8 if b.get("revision") else 6}[b["set"]]:raise ValueError("provide camera paths for custom shot counts")
    for i,(t,actor,line,phones,speed) in enumerate(b['lines']):
        if not (0<=t<14.9 and (not i or t>b['lines'][i-1][0]) and actor in b['voices'] and line and phones and .7<=speed<=1.3):raise ValueError('dialogue')
    return b
def cuts(name):return brief(name)['cuts']
def refs(name):
    a=cuts(name)
    return [(i+j)//2 for i,j in zip(a,a[1:])]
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
