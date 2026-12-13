"""Independent tests on the archived Blender scene at the delivery frame rate."""
import bpy as b,sys,json,math
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
d=Path(b.data.filepath).parent
sys.path.insert(0,str(d.parent.parent))
from timeline import brief
cfg=brief(d.name)
s=b.context.scene
rows=json.loads((d/'takes.json').read_text())
out={}
def collect(k,v):out.setdefault(k,[]).append(float(v))
def objects(label):return sorted([o for o in s.objects if o.name.split('.')[0]==label],key=lambda o:o.name)
def position(o):return o.matrix_world.translation/.05
def on_screen(label):
    p=world_to_camera_view(s,s.camera,s.objects[label].matrix_world.translation)
    return p.z>0 and 0<p.x<1 and .075<p.y<.992
previous={}
for i in range(360):
    s.frame_set(i+1);t=i/24
    if cfg['set']=='meadow':
        feet=objects('Foot');assert len(feet)==2
        for o in feet:
            p=position(o)
            collect('clearance',p.z-.173)
            if o.name in previous and max(p.z,previous[o.name].z)<.17301:
                collect('planted_delta',(p-previous[o.name]).length)
            previous[o.name]=p
        for kind,r in [('Leg',.52),('Arm',.58)]:
            for u,v in zip(objects(kind+' upper'),objects(kind+' lower')):
                a=position(u)+u.matrix_world.to_3x3()@Vector((0,0,r/2))
                z=position(v)-v.matrix_world.to_3x3()@Vector((0,0,r/2))
                collect('joint_gap',(a-z).length)
        for row in rows:
            if row['start']<=t<row['end']:
                who=row['who'];listener='Rue' if who=='Pip' else 'Pip'
                collect('speaker_visible',on_screen(who+' mouth'))
                collect('listener_aperture',s.objects[listener+' mouth'].scale.z)
        if cfg.get('revision') and 8.22<t<9.27:collect('signal_visible',on_screen('Signal'))
        if cfg.get('revision'):
            if i in (202,218):collect('call',s.objects['Signal'].scale.z)
            if i in (240,253):collect('response',s.objects['Kin'].scale.z)
    elif cfg['set']=='calibre':
        angle=objects('Hand')[2].rotation_euler.y
        if not i:zero=angle
        collect('second_hand_phase_error',abs(angle-zero-t*math.pi/30))
        for o,n in zip(objects('Drive'),[32,18,22,22]):
            if not i:previous[o.name]=o.rotation_euler.y
            collect('tooth_phase_error',abs(abs(o.rotation_euler.y-previous[o.name])*n-13*t))
    else:
        v=s.camera.matrix_world.translation.normalized()
        collect('lit_disk_fraction',(1+v.x)/2)
        if 122<=i<185:collect('quarter_error',abs(v.x/2))
result={k:dict(n=len(v),minimum=round(min(v),7),maximum=round(max(v),7),mean=round(sum(v)/len(v),7)) for k,v in out.items()}
Path(d.name+'-motion.json').write_text(json.dumps(result,indent=2))
print(d.name,result,flush=True)
for k,v in out.items():
    if k.endswith('error') or k in ('joint_gap','planted_delta'):assert max(v)<.0001
    if k=='clearance':assert min(v)>-.0001
    if k=='listener_aperture':assert max(v)<=.501
    if k in ('call','response'):assert min(v)>1.5
