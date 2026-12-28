"""An anime film is one JSON file. This module says what is wrong with it and turns it into work for the painter and the animator.

{"title", "size": [w,h], "fps": 24, "style": words that end every drawing's description,
 "people": {name: {"sheet": what the reference drawing shows, "seed"}},
 "shots": [{"id", "seconds", "why": what the shot is for,
    "first": {"draw": words, "see": [names or drawings to keep to], "seed"},     the first drawing
    "last":  {...} or none,                                                     the last one
    "move": what happens in between, "frames": 4n+1 (none: the drawing is held),
    "step": a new drawing every so many frames (1, 2 or 3), "from", "to": which part of the clip, "ease",
    "leave": [a,b] part of the clip that is hidden behind streaks, "push": [from,to,x,y], "shake": [start,end],
    "lines": {"at":[x,y], "n", "inner"}, "blow": {"at":[x,y], "to": shot whose first drawing is inked, "dark"},
    "hold": frames the last picture stays,
    "sound": [{"at": seconds, "what": see sound.WHAT, "db", "pan", ...}]}]}"""
import json,os,re
MOVES=(17,21,25,29,33,37,41); BIG=33*1280*720*1.25                     # what fits the animator's card (measured: 41 pictures of 1280x720)
KEYS={'id','seconds','why','first','last','move','frames','step','from','to','ease','leave','push','shake','lines','blow','hold','sound'}
def load(path):
    with open(path,encoding='utf-8') as f: return json.load(f)
def num(v): return isinstance(v,(int,float)) and not isinstance(v,bool)
def faults(film):
    """Everything that stops the film, before anything is drawn. No model is needed."""
    from . import sound
    F=[]; add=F.append
    if not isinstance(film,dict): return ['the film is not an object']
    z=film.get('size')
    if not(isinstance(z,list) and len(z)==2 and all(isinstance(v,int) and not isinstance(v,bool) and 256<=v<=1920 and v%16==0 for v in z)): add('size: two whole numbers from 256 to 1920 that 16 divides'); z=[1280,720]
    if film.get('fps')!=24: add('fps: 24')
    if not str(film.get('style') or '').strip(): add('style: say what every drawing looks like')
    people=film.get('people') if isinstance(film.get('people'),dict) else {}
    for n,p in people.items():
        if not re.fullmatch('[a-z][a-z0-9_]*',n): add(f'people: "{n}" must be a small word')
        if not isinstance(p,dict) or not str(p.get('sheet') or '').strip(): add(f'{n}: no sheet to draw')
    shots=film.get('shots') if isinstance(film.get('shots'),list) else []
    if not shots: add('no shots')
    seen=set(); total=0
    for k,s in enumerate(shots):
        if not isinstance(s,dict): add(f'shot {k+1} is not an object'); continue
        i=s.get('id'); w=f'shot {i or k+1}'
        if not isinstance(i,str) or not re.fullmatch('[a-z][a-z0-9_]*',i): add(f'{w}: id must be a small word'); continue
        if i in seen or i in people: add(f'{w}: the id is taken')
        for x in sorted(set(s)-KEYS): add(f'{w}: "{x}" is not known')
        if not num(s.get('seconds')) or not .04<=s['seconds']<=8: add(f'{w}: seconds from 0.04 to 8')
        else: total+=s['seconds']
        if s.get('step',2) not in(1,2,3): add(f'{w}: step 1, 2 or 3')
        for side in('first','last'):
            d=s.get(side)
            if d is None: continue
            if not isinstance(d,dict) or not str(d.get('draw') or '').strip(): add(f'{w}: {side} has nothing to draw'); continue
            for r in d.get('see',[]):
                if r not in people and r not in {f'{q}.first' for q in seen}|{f'{q}.last' for q in seen}|({f'{i}.first'} if side=='last' else set()): add(f'{w}: {side} looks at "{r}", which is not drawn before it')
        if s.get('blow'):
            b=s['blow']; T=b.get('to') if isinstance(b,dict) else None; ids=[q.get('id') for q in shots if isinstance(q,dict)]
            if T not in ids or not next((q for q in shots if isinstance(q,dict) and q.get('id')==T),{}).get('first'): add(f'{w}: blow needs "to", a shot with a first drawing')
        elif not s.get('first'): add(f'{w}: no first drawing')
        if s.get('last') and not s.get('frames'): add(f'{w}: a last drawing without frames in between')
        f=s.get('frames')
        if f is not None:
            if f not in MOVES: add(f'{w}: frames one of {", ".join(map(str,MOVES))}')
            elif f*z[0]*z[1]>BIG: add(f'{w}: {f} frames of {z[0]}x{z[1]} do not fit the card')
            if not str(s.get('move') or '').strip(): add(f'{w}: say what moves')
            for e in('from','to'):
                if e in s and not(isinstance(s[e],int) and num(f) and 0<=s[e]<f): add(f'{w}: "{e}" lies outside the clip')
            if 'from' in s and 'to' in s and num(s['from']) and num(s['to']) and s['from']>=s['to']: add(f'{w}: "from" is not before "to"')
        for e,m in(('leave',2),('push',4),('shake',2)):
            if e in s and not(isinstance(s[e],list) and len(s[e])==m and all(num(v) for v in s[e])): add(f'{w}: {e} is a list of {m} numbers')
        for c in s.get('sound',[]):
            if not isinstance(c,dict) or c.get('what') not in sound.WHAT: add(f'{w}: sound "{c.get("what") if isinstance(c,dict) else c}" is not known'); continue
            if not num(c.get('at',0)): add(f'{w}: a sound without a time')
        seen.add(i)
    if total>60: add('longer than a minute')
    return F
def draw_jobs(film,folder):
    """In the order in which they must be drawn: the people, then every shot's drawings."""
    st=' '+film['style'].strip(); J=[dict(out=f'{folder}/{n}.png',prompt=p['sheet'].strip()+st,seed=p.get('seed',1),size=film['size'],refs=[]) for n,p in film.get('people',{}).items()]
    for s in film['shots']:
        for side in('first','last'):
            d=s.get(side)
            if d: J.append(dict(out=f'{folder}/{s["id"]}.{side}.png',prompt=d['draw'].strip()+st,seed=d.get('seed',1),size=film['size'],refs=[f'{folder}/{r}.png' for r in d.get('see',[])]))
    return J
def move_jobs(film,folder):
    return [dict(out=f'{folder}/{s["id"]}.mp4',first=f'{folder}/{s["id"]}.first.png',prompt=s['move'],frames=s['frames'],size=film['size'],seed=s.get('seed',5),**({'last':f'{folder}/{s["id"]}.last.png'} if s.get('last') else {})) for s in film['shots'] if s.get('frames')]
