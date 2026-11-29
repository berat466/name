import bpy, sys, math
from mathutils import Vector
argv=sys.argv[sys.argv.index("--")+1:]; PRE=argv[0]
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=False
sc.render.resolution_x=480; sc.render.resolution_y=480
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.6,0.65,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sun.data.energy=3; sun.rotation_euler=(0.7,0,-0.6); sc.collection.objects.link(sun)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
for an in ('walk.001','run.001'):
    act=bpy.data.actions[an]; arm.animation_data.action=act
    if hasattr(arm.animation_data,'action_slot') and act.slots: arm.animation_data.action_slot=act.slots[0]
    f0,f1=[int(x) for x in act.frame_range]
    for i in range(4):
        fr=f0+int((f1-f0)*i/4); sc.frame_set(fr)
        hand=arm.matrix_world@arm.pose.bones['R_Hand'].head
        cam.location=hand+Vector((-0.35,-0.45,0.12)); cam.rotation_euler=(hand-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=50
        sc.render.filepath=f"{PRE}_{an[:4]}_{i}.png"; bpy.ops.render.render(write_still=True)
