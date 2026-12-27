"""Figure alone: colour with alpha, depth stretched over the body, ground shadow from the light at the end of the street."""
import bpy,sys,math,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=__import__('os').environ.get('SRC','/home/claude/x/mocap/out/16_17_c2/scene.blend')); sc=bpy.context.scene; O=__import__('os').environ.get('DST','/home/claude/x/street/fig/'); cam=sc.camera
fig=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith(('Cube','Plane'))]; pl=[o for o in bpy.data.objects if o.name.startswith('Plane')][0]
for o in bpy.data.objects:
    if o.name.startswith('Cube'): o.hide_render=True
c=sc.cycles; r=sc.render; r.resolution_x,r.resolution_y=1080,1920; r.film_transparent=True; r.image_settings.color_mode='RGBA'; c.samples=1; c.use_denoising=False; w=sc.world.node_tree.nodes['Background']; vl=sc.view_layers[0]
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE' and not o.hide_render and 'Hips' in o.pose.bones and any(x.parent==o for x in fig)); L=range(1,66)
hip=[]
for f in L: sc.frame_set(f); hip.append((rig.matrix_world@rig.pose.bones['Hips'].head).copy())
d0=(hip[16]-hip[0]); d0.z=0; d0.normalize()
what=sys.argv[1]; what_head=__import__('os').environ.get('HEAD')
if what_head:
    for o in fig:
        if o.name.startswith('Coat'): o.hide_render=True; print('hidden',o.name)
    print([o.name for o in fig])
if what=='depth':
    pl.hide_render=True; dm=bpy.data.materials.new('depth'); dm.use_nodes=True; q=dm.node_tree; q.nodes.clear(); oo=q.nodes.new('ShaderNodeOutputMaterial'); em=q.nodes.new('ShaderNodeEmission'); cd=q.nodes.new('ShaderNodeCameraData'); mr=q.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=1; mr.inputs['To Max'].default_value=.3; q.links.new(cd.outputs['View Z Depth'],mr.inputs['Value']); q.links.new(mr.outputs[0],em.inputs[0]); q.links.new(em.outputs[0],oo.inputs[0]); vl.material_override=dm; sc.view_settings.view_transform='Raw'; c.samples=4
    for f in (map(int,sys.argv[2].split(',')) if len(sys.argv)>2 else L):
        sc.frame_set(f); HD=what_head; z=-(cam.matrix_world.inverted()@((rig.matrix_world@(rig.pose.bones['Head'].head+rig.pose.bones['Head'].tail)*.5) if HD else hip[f-1])).z; R=.2 if HD else .75; mr.inputs['From Min'].default_value=z-R; mr.inputs['From Max'].default_value=z+R; r.filepath=O+f'd_{f:04d}.png'; bpy.ops.render.render(write_still=True)
if what=='colour':
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.data.use_shadow=False
    pl.hide_render=True; c.samples=8; c.use_denoising=True; r.resolution_x,r.resolution_y=1080,1920
    for f in map(int,sys.argv[2].split(',')): sc.frame_set(f); r.filepath=O+f'c_{f:04d}.png'; bpy.ops.render.render(write_still=True)
if what=='shadow':
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.hide_render=True
    for o in fig: o.visible_camera=False
    m=bpy.data.materials.new('white'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.8,1); pl.data.materials.clear(); pl.data.materials.append(m); w.inputs[0].default_value=(0,0,0,1); r.film_transparent=False
    s=bpy.data.lights.new('s','SUN'); s.energy=4; s.angle=.02; so=bpy.data.objects.new('s',s); sc.collection.objects.link(so); so.rotation_euler=(d0*1.0+Vector((0,0,-.62))).to_track_quat('-Z','Y').to_euler(); sc.view_settings.view_transform='Raw'; c.max_bounces=0; r.resolution_x,r.resolution_y=540,960; c.samples=4
    for f in L: sc.frame_set(f); r.filepath=O+f's_{f:04d}.png'; bpy.ops.render.render(write_still=True)
