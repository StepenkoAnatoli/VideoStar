"""Boxes and cameras of a guide scene, as plain numbers."""
import bpy,json,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc=bpy.context.scene
cu=sorted([o for o in bpy.data.objects if o.name.startswith('Cube')],key=lambda o:o.name); gone={o.name for o in cu[-5:-2]}
B=[[list(r) for r in o.matrix_world.inverted()]+[max(abs(v.co.x) for v in o.data.vertices)] for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Cube') and o.name not in gone]
C=[]
for f in range(1,int(sys.argv[2])+1): sc.frame_set(f); m=sc.camera.matrix_world; C.append([list(r) for r in m][:3])
json.dump({"boxes":B,"cams":C,"f":sc.camera.data.lens/sc.camera.data.sensor_height},open(sys.argv[3],'w')); print(len(B),'boxes',len(C),'cameras')
