import bpy, sys, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
OUT, PREFIX = argv[0], argv[1]
info = json.load(open(OUT + ".json"))
C = Vector(info["C"]); a = Vector(info["a"]); n = Vector(info["n"]); f = Vector(info["f"])
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'; sc.cycles.samples = int(argv[2]) if len(argv) > 2 else 24
sc.cycles.use_denoising = False
sc.render.resolution_x = 700; sc.render.resolution_y = 700
world = bpy.data.worlds.new("w"); sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.6, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN'))
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(40), 0, math.radians(30))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, pos, target, lens=50):
    cam.location = pos
    d = (target - pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    sc.render.filepath = f"{PREFIX}_{name}.png"
    bpy.ops.render.render(write_still=True)
h = info["height"]
body_c = Vector((0, 0, h * 0.5))
shot("full_front", Vector((0, -h * 2.6, h * 0.55)), body_c, 50)
shot("full_side", Vector((-h * 2.6, -h * 0.4, h * 0.55)), body_c, 50)
D = 0.22
X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1))
shot("hand_front", C - Y*D + Z*0.02, C, 60)
shot("hand_outside", C - X*D, C, 60)
shot("hand_below", C - Z*D - X*0.06 - Y*0.05, C, 60)
shot("hand_34", C + (-X-Y+Z*0.6).normalized()*D, C, 60)
