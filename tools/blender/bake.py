import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
grip=bpy.data.actions['grip_pose']
# read grip quaternions from the action's fcurves (Blender 5 layered actions)
def fcurves(act):
    out=[]
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out+=list(cb.fcurves)
    return out
gq={}
for fc in fcurves(grip):
    if 'rotation_quaternion' in fc.data_path:
        bn=fc.data_path.split('"')[1]
        if any(k in bn for k in ('Index','Mid','Ring','Pinky','Thumb')) and bn.startswith('R_'):
            gq.setdefault(bn,[0,0,0,0])[fc.array_index]=fc.evaluate(1)
print("GRIP BONES",len(gq))
for name in [a.name for a in bpy.data.actions if a.name.split('.')[0] in ('walk','run','fire')]:
    act=bpy.data.actions[name]
    for fc in fcurves(act):
        if 'rotation_quaternion' in fc.data_path:
            bn=fc.data_path.split('"')[1]
            if bn in gq:
                v=gq[bn][fc.array_index]
                for kp in fc.keyframe_points:
                    kp.co.y=v; kp.handle_left.y=v; kp.handle_right.y=v
    print("BAKED",name)
bpy.ops.wm.save_as_mainfile(filepath=argv[0])
