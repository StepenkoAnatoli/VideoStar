"""Sample reopened meshes, poses and projections independently of the animation script."""
from pathlib import Path
import bpy,numpy as np,json,sys,math
from bpy_extras.object_utils import world_to_camera_view
path=Path(bpy.data.filepath).parent
sys.path.insert(0,str(path.parent.parent))
from timeline import brief,melody
b=brief(path.name)
scene=bpy.context.scene
objs=scene.objects
takes=json.loads((path/'takes.json').read_text())
def inside(name):
    q=world_to_camera_view(scene,scene.camera,objs[name].matrix_world.translation)
    return .015<q.x<.985 and .028<q.y<.985 and q.z>0
stats={}
def push(k,v):stats.setdefault(k,[]).append(float(v))
meshes=[o for o in objs if o.type=='MESH']
dynamic=[o for o in meshes if o.data.shape_keys]
buffers=[np.load(path/f'shape{j}.npy',mmap_mode='r') for j in range(len(dynamic))]
for i in range(360):
    scene.frame_set(i+1);t=i/24
    if i%4==0 or i==359:
        dg=bpy.context.evaluated_depsgraph_get()
        for obj,buf in zip(dynamic,buffers):
            m=obj.evaluated_get(dg).data
            xyz=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',xyz)
            ids=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ids)
            push('morph_vertex_error',np.max(abs(xyz.reshape(-1,3)[ids]-buf[i,:,:3])))
    if b['set']=='theatre':
        face=objs['Iris face'].data.shape_keys.key_blocks
        push('smile',face['Cheek lift'].value)
        push('jaw',face['Jaw'].value)
        if 7.4<t<8.15:push('ticket_in_frame',inside('Button'))
        for line,row in enumerate(takes):
            if row['start']<=t<=row['end']:
                who=row['who'];other='Iris' if who=='Pip' else 'Pip'
                visible=inside(who+' mouth')
                push('all_dialogue_visible',visible)
                shot=sum(i>=k for k in b['cuts'])-1
                reverse=any(o['actor']==who and o['line']==line and o['shot']==shot for o in b['offscreen'])
                if reverse:push('offscreen_samples',not visible)
                else:push('speaker_in_frame',visible)
                push('listener_aperture',objs[other+' mouth'].scale.z)
                if any(k in ['p','b','m'] and a<=t+.031<z for k,a,z in row['phones']):
                    push('closed_aperture',objs[who+' mouth'].scale.z)
        if b.get('revision'):
            for actor,a,d,hz in melody():
                if abs(t-a-d/2)<.021:push('note_peak_'+actor,objs[actor+' mouth'].scale.z)
    elif b['set']=='ocean':
        for k in ['Mother','Calf']:
            push(k+'_fluke',(objs[k+' fluke'].location.z/.05))
        push('center_distance',(objs['Mother'].location-objs['Calf'].location).length/.05)
    else:
        for o in objs:
            if o.name.startswith('Shard') and i>=216:push('assembled_offset',o.location.length)
        if i>=289:push('bloom_visible',inside('Bloom'))
results={k:dict(n=len(v),low=round(min(v),8),high=round(max(v),8),mean=round(sum(v)/len(v),6)) for k,v in stats.items()}
Path(path.name+'-checks.json').write_text(json.dumps(dict(keyed_meshes=len(dynamic),measures=results),indent=2))
print(path.name,results,flush=True)
for k,v in stats.items():
    if k.endswith(('error','offset')):assert max(v)<.00001
    if k.endswith('aperture'):assert max(v)<.14
    if k.startswith('note_peak'):assert min(v)>.9
    if k.endswith('in_frame') and b.get('revision'):assert min(v)==1
    if k=='offscreen_samples' and b.get('revision'):assert min(v)==1
