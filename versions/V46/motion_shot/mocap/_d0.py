import bpy,json
bpy.ops.wm.open_mainfile(filepath='/home/claude/x/mocap/out/16_17_c2/scene.blend'); sc=bpy.context.scene
rig=[o for o in bpy.data.objects if o.type=='ARMATURE' and 'Hips' in o.pose.bones and any(x.parent==o for x in bpy.data.objects if x.type=='MESH')][0]; h=[]
for f in range(1,66): sc.frame_set(f); h.append(list(rig.matrix_world@rig.pose.bones['Hips'].head))
import math; d=[h[16][0]-h[0][0],h[16][1]-h[0][1],0]; n=math.hypot(*d[:2]); json.dump([d[0]/n,d[1]/n,0],open('/home/claude/x/street/d0.json','w')); json.dump(h,open('/home/claude/x/street/hip.json','w'))
