import bpy, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index("--")+1:]; GLB,PRE=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sw=[o for o in bpy.data.objects if 'Sword' in o.name][0]
print("ACTIONS",[a.name for a in bpy.data.actions])
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=20; sc.cycles.use_denoising=False
sc.render.resolution_x=600; sc.render.resolution_y=600
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.6,0.65,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sun.data.energy=3; sun.rotation_euler=(0.7,0,-0.6); sc.collection.objects.link(sun)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
def shots(tag):
    bpy.context.view_layer.update()
    M=sw.matrix_world; s=M.to_scale()[0]
    # grip center: sword origin + local z 0.33 (scale-aware via matrix)
    C=M@Vector((0,0,0.33)); ax=(M.to_3x3()@Vector((0,0,1))).normalized(); X=(M.to_3x3()@Vector((1,0,0))).normalized(); Y=ax.cross(X)
    for k,d in (("a",(X+Y*0.6+ax*0.4).normalized()),("b",(-X+Y*0.3).normalized()),("c",(Y-X*0.3).normalized())):
        cam.location=C+d*0.13; cam.rotation_euler=(C-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=45; cam.data.clip_start=0.01
        sc.render.filepath=f"{PRE}_{tag}_{k}.png"; bpy.ops.render.render(write_still=True)
if arm.animation_data: arm.animation_data.action=None
for b in arm.pose.bones: b.matrix_basis.identity()
shots("rest")
act=[a for a in bpy.data.actions if a.name.startswith('walk')][0]
arm.animation_data_create(); arm.animation_data.action=act
if act.slots: arm.animation_data.action_slot=act.slots[0]
f0,f1=[int(x) for x in act.frame_range]; sc.frame_set(f0+int((f1-f0)*0.25))
shots("walk")
