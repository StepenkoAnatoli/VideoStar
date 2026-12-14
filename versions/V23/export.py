b.context.view_layer.update()
graph=b.context.evaluated_depsgraph_get()
meshes=[o for o in s.objects if o.type=='MESH']
vertices=[];indices=[];total=0
dynamic={};offsets=[]
for idx,o in enumerate(meshes):
    m=o.evaluated_get(graph).data
    m.calc_loop_triangles()
    xyz=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',xyz)
    vi=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',vi)
    no=np.empty(len(m.corner_normals)*3,'f');m.corner_normals.foreach_get('vector',no)
    tri=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('loops',tri)
    vertices.append(np.column_stack((xyz.reshape(-1,3)[vi],no.reshape(-1,3),np.tile([idx,*o.data.materials[0]['data']],(len(vi),1)))))
    if o.data.shape_keys:dynamic[idx]=[];offsets.append(total)
    indices.append(tri+total);total+=len(vi)
mat=[];view=[];glow=[]
for i in range(360):
    
    s.frame_set(i+1);pose(i/24)
    if "camera" in project:
        j=sum(i>=a for a in edit)-1
        f=ease((i-edit[j])/(edit[j+1]-edit[j]))
        start,stop=project["camera"][j]
        x,z,w,yaw,el,lens=[a+(b1-a)*f for a,b1 in zip(start,stop)]
        frame((x,-.39,z),w,yaw,el,lens)
    glow.append(list(beacon.location) if beacon is not None else [0.,0.,0.])
    for o in [cam,*moving]:
        for prop in ['location','rotation_euler','scale']:o.keyframe_insert(prop,frame=i+1)
    for obj,prop in [(cam.data,'lens'),(cam.data.dof,'focus_distance')]:obj.keyframe_insert(prop,frame=i+1)
    for key in deform:key.keyframe_insert("value",frame=i+1)
    b.context.view_layer.update()
    for idx,frames in dynamic.items():
        m=meshes[idx].evaluated_get(graph).data
        xyz=np.empty(len(m.vertices)*3,"f");m.vertices.foreach_get("co",xyz)
        ids=np.empty(len(m.loops),"i");m.loops.foreach_get("vertex_index",ids)
        ns=np.empty(len(m.corner_normals)*3,"f");m.corner_normals.foreach_get("vector",ns)
        frames.append(np.column_stack((xyz.reshape(-1,3)[ids],ns.reshape(-1,3))))
    mat.append(np.array([np.asarray(o.matrix_world) for o in meshes],dtype='f'))
    view.append([*np.asarray(cam.matrix_world).flatten(),cam.data.lens,cam.data.dof.focus_distance])
for a in b.data.actions:
    for f in a.fcurves:
        for k in f.keyframe_points:k.interpolation='LINEAR'
for j,(idx,frames) in enumerate(dynamic.items()):np.save(out/f"shape{j}.npy",np.array(frames))
np.savez(out/'geo.npz',offsets=offsets,gift=np.array(glow),v=np.concatenate(vertices).astype('f'),ix=np.concatenate(indices).astype('i'),m=np.array(mat),cam=np.array(view,dtype='f'))
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')),compress=True)
