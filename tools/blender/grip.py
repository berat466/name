import bpy, sys, math
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
CHAR, SWORD_BLEND, OUT = argv[0], argv[1], argv[2]
P = dict(a.split("=") for a in argv[3:])
CURL = [float(x) for x in P.get("curl", "62,95,60").split(",")]
GRIP_SCALE_BIAS = float(P.get("gs", "1.0"))
PALM_OFF = float(P.get("palm", "0.0"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=CHAR)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.parent is None:  # stray icosphere
        bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm][0]
for ac in bpy.data.actions: ac.use_fake_user = True
for o in bpy.data.objects:  # stop any animation driving the pose
    if o.animation_data: o.animation_data.action = None
arm.animation_data_clear()
bpy.context.view_layer.update()
MW = arm.matrix_world

def pb(n): return arm.pose.bones[n]
def head(n): return MW @ pb(n).head
def tail(n): return MW @ pb(n).tail

H = head("R_Hand"); I = head("R_Index1"); M = head("R_Mid1"); Pk = head("R_Pinky1")
f = (M - H).normalized()
a = (I - Pk); a = (a - a.dot(f) * f).normalized()      # grip axis, toward index side
n = f.cross(a).normalized()
if (tail("R_Thumb3") - H).dot(n) < 0: n = -n            # palm side = thumb side

def rotate_bone_world(name, axis, ang):
    b = pb(name)
    h = b.head.copy()
    R = Matrix.Rotation(ang, 4, axis)
    m = b.matrix.copy()
    m = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ m
    b.matrix = m
    bpy.context.view_layer.update()

# sign: + rotation about a should push fingertip to palm side
def curl_sign():
    t = tail("R_Mid1"); h = head("R_Mid1")
    t2 = h + (Matrix.Rotation(0.3, 3, a) @ (t - h))
    return 1 if (t2 - t).dot(n) > 0 else -1
sg = curl_sign()
for fn in ["Index", "Mid", "Ring", "Pinky"]:
    for j, c in enumerate(CURL, 1):
        bn = f"R_{fn}{j}"
        if bn in arm.pose.bones:
            rotate_bone_world(bn, a * sg, math.radians(c))

# fit circle to middle finger joints in plane perpendicular to a
pts = [head("R_Mid1"), head("R_Mid2"), head("R_Mid3"), tail("R_Mid3"), head("R_Index2"), head("R_Ring2") if "R_Ring2" in arm.pose.bones else head("R_Mid2")]
u = f; v = n
P2 = [((p - H).dot(u), (p - H).dot(v)) for p in pts]
# Kasa fit
import itertools
Sx=Sy=Sxx=Syy=Sxy=Sxxx=Syyy=Sxyy=Sxxy=0.0; N=len(P2)
for x,y in P2:
    Sx+=x;Sy+=y;Sxx+=x*x;Syy+=y*y;Sxy+=x*y;Sxxx+=x**3;Syyy+=y**3;Sxyy+=x*y*y;Sxxy+=x*x*y
A = Matrix(((Sxx,Sxy,Sx),(Sxy,Syy,Sy),(Sx,Sy,N)))
bb = Vector((-(Sxxx+Sxyy), -(Sxxy+Syyy), -(Sxx+Syy)))
D,E,F = A.inverted() @ bb
cx, cy = -D/2, -E/2
r_fit = math.sqrt(max(cx*cx+cy*cy-F, 1e-9))
# along-axis center: middle of index/pinky knuckles
along = ((I - H).dot(a) + (Pk - H).dot(a)) / 2
C = H + u*cx + v*(cy + PALM_OFF) + a*along

# finger thickness estimate ~ 35% of proximal phalanx length
fing_len = (tail("R_Mid1") - head("R_Mid1")).length
thick = 0.38 * fing_len
r_grip = max(r_fit - thick * 0.5, 0.004) * GRIP_SCALE_BIAS
GRIP_R_LOCAL = 0.012
s = r_grip / GRIP_R_LOCAL
hand_half = (I - Pk).length / 2 + 0.25 * fing_len
print(f"GRIPINFO r_fit={r_fit:.4f} thick={thick:.4f} s={s:.3f} sword_len={0.95*s:.3f} hand_half={hand_half:.4f}")

# thumb: generic bend toward grip axis
def dist_axis(p):
    w = p - C; return (w - w.dot(a)*a).length
target = r_grip + thick * 0.5
for bn in ["R_Thumb1", "R_Thumb2", "R_Thumb3"]:
    if bn not in arm.pose.bones: continue
    h = head(bn); t = tail(bn)
    d = (t - h).normalized()
    w = C - h; w = w - w.dot(a)*a
    ax = d.cross(w).normalized()
    if ax.length < 1e-6: continue
    best = (1e9, 0)
    for deg in range(-30, 101, 2):
        t2 = h + Matrix.Rotation(math.radians(deg), 3, ax) @ (t - h)
        c = abs(dist_axis(t2) - target) + 0.0002*abs(deg)
        if c < best[0]: best = (c, deg)
    rotate_bone_world(bn, ax, math.radians(best[1]))

# sword
with bpy.data.libraries.load(SWORD_BLEND, link=False) as (src, dst):
    dst.objects = ["Tripo_Sag_El_Kilic"]
sw_src = dst.objects[0]
me = sw_src.data.copy()
sw = bpy.data.objects.new("Sword", me)
bpy.context.scene.collection.objects.link(sw)
# rotation: local Z -> -a (tip toward index side), local X -> edge ~ f
Zw = -a
Xw = (f - f.dot(Zw)*Zw).normalized()
Yw = Zw.cross(Xw)
R = Matrix((Xw, Yw, Zw)).transposed().to_4x4()
z_c = 0.25 + hand_half / s
T = C + a * (z_c * s)
Mw = Matrix.Translation(T) @ R @ Matrix.Diagonal((s, s, s, 1))
sw.parent = arm; sw.parent_type = 'BONE'; sw.parent_bone = 'R_Hand'
bpy.context.view_layer.update()
sw.matrix_world = Mw
bpy.context.view_layer.update()

# store grip pose as action for the game
act = bpy.data.actions.new("grip_pose")
arm.animation_data_create(); arm.animation_data.action = act
for b in arm.pose.bones:
    if any(k in b.name for k in ["R_Index", "R_Mid", "R_Ring", "R_Pinky", "R_Thumb"]):
        b.keyframe_insert("rotation_quaternion", frame=1)
        b.keyframe_insert("location", frame=1)

import json
json.dump({"C": list(C), "a": list(a), "n": list(n), "f": list(f), "H": list(H), "s": s,
           "height": body.dimensions.z}, open(OUT + ".json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
print("SAVED")
