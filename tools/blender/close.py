import bpy, sys, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
info = json.load(open(argv[0] + ".json")); PRE=argv[1]
C = Vector(info["C"]); a = Vector(info["a"]); n = Vector(info["n"]); f = Vector(info["f"])
sc = bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False
sc.render.resolution_x=600; sc.render.resolution_y=600
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.6,0.65,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); sun.data.energy=3; sun.rotation_euler=(0.7,0,0.5); sc.collection.objects.link(sun)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
side=a.cross(n).normalized()
views={"A_along_grip_from_pommel": -a, "B_palm": n, "C_back": -n, "D_fingertips": f}
for k,d in views.items():
    cam.location = C + d*0.12
    cam.rotation_euler=(C-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=70; cam.data.clip_start=0.06
    sc.render.filepath=f"{PRE}_{k}.png"; bpy.ops.render.render(write_still=True)
