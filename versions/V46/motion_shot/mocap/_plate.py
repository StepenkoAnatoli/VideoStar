import bpy,sys
bpy.ops.wm.open_mainfile(filepath='/home/claude/x/mocap/out/16_17_c2/scene.blend'); sc=bpy.context.scene
for o in bpy.data.objects:
    if o.type=='MESH' and not (o.name.startswith('Cube') or o.name.startswith('Plane')): o.hide_render=True
cu=sorted([o for o in bpy.data.objects if o.name.startswith('Cube')],key=lambda o:o.name)
for o in cu[-5:-2]: o.hide_render=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.05,.34,1)
sc.render.resolution_x=1024; sc.render.resolution_y=1024; sc.cycles.samples=8
for f in (1,33,65): sc.frame_set(f); sc.render.filepath=f'/home/claude/x/street/e_{f:04d}.png'; bpy.ops.render.render(write_still=True)
