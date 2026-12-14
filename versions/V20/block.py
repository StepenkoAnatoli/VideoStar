from director import lens,choose
from bpy_extras.object_utils import world_to_camera_view
def direct():
    graph=b.context.evaluated_depsgraph_get()
    rows=[];framing=[]
    for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        row=[];frame=[]
        for k in range(4):
            loss=0;crop=0;occluded=0
            for frac in [.06,.49,.95]:
                t=(lo+(hi-lo)*frac)/24
                action(t)
                p,a,el,dist,focal=lens(style,j,k,frac,revised)
                camera(p,a,el,dist,focal)
                b.context.view_layer.update()
                lone=j in [1,2,6]
                roles=['Moss' if j==1 else 'Pip'] if lone else ['Pip','Moss']
                for role in roles:
                    arm=s.objects[role];rig=arm.pose.bones
                    for bone in ['Eye-1','Eye1','Bill']:
                        pos=arm.matrix_world@rig[bone].head
                        uv=world_to_camera_view(s,cam,pos)
                        if not (.073<uv.x<.927 and .266<uv.y<.79):crop+=1
                        vec=pos-cam.location
                        hit,_,_,_,o,_=s.ray_cast(graph,cam.location,vec.normalized(),distance=vec.length)
                        if hit and o.parent!=arm:occluded+=1
                if j in [3,4,5] or (j==2 and (out/'repair.json').exists() and t>=3.62):
                    for u in [-1.23,1.23]:
                        v=world_to_camera_view(s,cam,loc((u,-2.03,1.49)))
                        crop+=int(not (.045<v.x<.955 and .268<v.y<.74))
                if j in [0,7]:
                    for u in [-3.03,3.03]:
                        v=world_to_camera_view(s,cam,loc((u,0,2.15)))
                        crop+=int(not (.033<v.x<.967))
            desired={'Glow':[2,1,2,0,2,1,1,2],'Fold':[3,2,1,1,0,2,2,3],'Snow':[2,1,1,0,1,2,1,2]}[style][j]
            if revised:desired=[2,2,1,0,1,2,0,2][j]
            loss=1.35*abs(desired-k)+crop*12+occluded*7
            row.append(dict(loss=round(loss,3),crop=crop,occlusion=occluded))
            frame.append([p[0],a,dist/focal])
        rows.append(row);framing.append(frame)
    value,path=choose([[q['loss'] for q in row] for row in rows],framing)
    (root/(name+'-direction.json')).write_text(json.dumps(dict(chosen=path,score=value,alternatives=rows),indent=2))
    return path
