import bpy,json
bpy.ops.wm.open_mainfile(filepath='/home/claude/x/mocap/out/16_17_c2/scene.blend'); sc=bpy.context.scene
rig=[o for o in bpy.data.objects if o.type=='ARMATURE' and 'Hips' in o.pose.bones and any(x.parent==o for x in bpy.data.objects if x.type=='MESH')][0]; R=[]
for f in range(1,66): sc.frame_set(f); R.append([list(rig.matrix_world@rig.pose.bones[b].head) for b in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase')])
json.dump(R,open('/home/claude/x/street/feet.json','w'))
