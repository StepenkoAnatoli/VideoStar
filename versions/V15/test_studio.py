from studio import *
from copy import deepcopy
from itertools import permutations
p=get('brief')
j=get('judgment')
for order in permutations(j):
    assert choose(p,{n:j[n] for n in order})['winner']=='Pip'
for change in ['duplicate','score','bool','missing','evidence']:
    a,b=deepcopy(p),deepcopy(j)
    if change=='duplicate':a['treatments']['Measure']=a['treatments']['Gauge']
    if change=='score':b['Pip']['craft']=6
    if change=='bool':b['Gauge']['cause']=True
    if change=='missing':del b['Gauge']
    if change=='evidence':del b['Measure']['evidence']
    try:choose(a,b)
    except ValueError:continue
    raise AssertionError(change)
assert choose(p,{n:j['Gauge'] for n in j})['winner'] is None
assert recall('  grouped    TILES ')[0]['id']=='V13'
assert action('Pip',[dict(flagged=3)])=='recompose signal'
assert action('Pip',[dict(flagged=0)])=='retain and review'
assert action('Measure',[])=='editorial review'
print('16 checks passed')
