"""Extend the last two-shot to catch the reply when a tight angle hides it."""
import bpy,json,numpy as np
from pathlib import Path
from mathutils import Matrix
s=bpy.context.scene
d=Path(bpy.data.filepath).parent
take=json.loads((d/'takes.json').read_text())[-1]
track=json.loads((d/'performance.json').read_text())[take['who']]
missed=[i for i in range(303) if i/24>=take['start']-.03 and not all(.025<x<.975 for x in track[i]['mouth'])]
if missed:
    assert len(missed)<=6 and missed==list(range(missed[0],303))
    with np.load(d/'geo.npz') as data:cache=dict(data)
    view=cache['cam']
    cam=s.camera
    for i in missed:
        # Continue the established dolly backward. Re-orthogonalize the basis.
        v=view[303]+(i-303)*(view[304]-view[303])
        m=v[:16].reshape(4,4)
        u,_,vt=np.linalg.svd(m[:3,:3]);m[:3,:3]=u@vt
        s.frame_set(i+1)
        cam.matrix_world=Matrix(m.tolist());cam.data.lens=float(v[16]);cam.data.dof.focus_distance=float(v[17])
        for prop in ['location','rotation_euler']:cam.keyframe_insert(prop,frame=i+1)
        cam.data.keyframe_insert('lens',frame=i+1);cam.data.dof.keyframe_insert('focus_distance',frame=i+1)
        bpy.context.view_layer.update()
        view[i]=[*np.array(cam.matrix_world).flatten(),cam.data.lens,cam.data.dof.focus_distance]
    np.savez(d/'geo.npz',**cache)
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(d/'GlowPlus.blend'),compress=True)
(d.parent.parent/'pickup.json').write_text(json.dumps({'before':303,'after':min(missed,default=303),'rerender':missed},indent=2))
