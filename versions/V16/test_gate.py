from gate import *
q=data('Gauge-gate')
assert check(q)
cases=dict(meshes=1,triangles=0,thick=0,lights=2,materials=2,camera_travel=0,parts=0,motion_unique=42,name='Pip',reopen_error=.02,max_repeat=5,blockers=['flash'],mae=10,format=[720,1280,24,576])
for k,v in cases.items():
    try:check(dict(q,**{k:v}))
    except ValueError:continue
    raise AssertionError(k)
print(len(cases),'negative checks passed and one positive')
