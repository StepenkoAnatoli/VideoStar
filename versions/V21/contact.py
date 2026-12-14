"""Verify targeted constraints in the saved animation. Lengths in miniature design units."""
import bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
s=bpy.context.scene
d=Path(bpy.data.filepath).parent
takes=json.loads((d/'takes.json').read_text())
def p(n):return s.objects[n].matrix_world.translation/.05
def visible(n):
    a=world_to_camera_view(s,s.camera,s.objects[n].matrix_world.translation)
    return a.z>0 and .015<a.x<.985 and .018<a.y<.982
values={}
def check(k,v):values.setdefault(k,[]).append(float(v))
for i in range(360):
    t=i/24;s.frame_set(i+1)
    if d.name.startswith('Star'):
        for actor,sign,start,end in [('Pico',-1,10.53,12.63),('Vale',1,9.05,10.96)]:
            if start<=t<=end:
                err=(p(actor+' palm')-p('Gift')-Vector((sign*.6725,0,0))).length
                check('grip_error',err)
                assert err<.0001
            if 10.53<=t<=10.96:check('shared_grip_in_frame',visible(actor+' palm'))
            jaw=s.objects[actor+' mouth'].scale.z
            for row in takes:
                if row['start']<=t<=row['end']:
                    if actor==row['who']:
                        check('speaker_in_frame',visible(actor+' mouth'))
                        check(actor+' jaw',jaw)
                        if any(ph in 'pbm' and a<=t+.031<b for ph,a,b in row['phones']):
                            assert jaw<.451
                            check('closure',jaw)
                    else:assert jaw<.451
        if 9.12<=t<=12.59:
            check('gift_in_frame',visible('Gift'))
            if not visible('Gift'):print('outside',i)
    elif d.name=='Scoop':
        a=s.objects['First'].scale
        check('volume_error',abs(a.x*a.y*a.z-1))
        check('clearance',(p('Second')-p('First')).length-1.21*(1+max(a)))
        check('cherry_clearance',(p('Second')-p('Cherry')).length-1.55)
        if t>=13.1:check('landed_error',abs(p('Cherry').z-.34-p('First').z-1.21))
    else:
        y=p('Canyon car').y
        check('bumper_to_gate',y-2.048+.13)
        for o in s.objects:
            if o.name.startswith('Axle'):
                check('rail_error',abs(p(o.name).z-.44))
                check('rolling_error',abs(y-2.74+.44*o.rotation_euler.x))
        if i:assert y<=last+.0001
        last=y
metrics={k:[len(v),round(min(v),6),round(max(v),6)] for k,v in values.items()}
for k,v in values.items():
    if k.endswith('error'):assert max(v)<.0001
    if 'clearance' in k or 'bumper' in k:assert min(v)>0
print(metrics)
Path(d.name+'-contact.json').write_text(json.dumps(dict(count_min_max=metrics),indent=2))
