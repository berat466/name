import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
body=[o for o in bpy.data.objects if o.type=='MESH' and o.name!='Sword'][0]
sw=bpy.data.objects['Sword']
g=bpy.data.actions['grip_pose']; arm.animation_data.action=g
if g.slots: arm.animation_data.action_slot=g.slots[0]
bpy.context.scene.frame_set(1)
swM=sw.matrix_world.copy()
dg=bpy.context.evaluated_depsgraph_get()
newme=bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
# store pose, apply as rest
bpy.context.view_layer.objects.active=arm
for o in bpy.context.view_layer.objects: o.select_set(o==arm)
bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='OBJECT')
arm.animation_data.action=None
old=body.data; body.data=newme; bpy.data.meshes.remove(old)
for b in arm.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
sw.matrix_world=swM
def fcurves(act):
    out=[]
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out+=list(cb.fcurves)
    return out
fing=('Index','Mid','Ring','Pinky','Thumb')
for act in bpy.data.actions:
    for fc in fcurves(act):
        if 'rotation_quaternion' in fc.data_path:
            bn=fc.data_path.split('"')[1]
            if bn.startswith('R_') and any(k in bn for k in fing):
                v=1.0 if fc.array_index==0 else 0.0
                for kp in fc.keyframe_points: kp.co.y=v; kp.handle_left.y=v; kp.handle_right.y=v
bpy.data.actions.remove(bpy.data.actions['grip_pose'])
bpy.ops.wm.save_as_mainfile(filepath=argv[0]); print("OK")
