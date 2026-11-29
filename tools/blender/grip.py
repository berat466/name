"""Seat a sword in a Tripo-rigged character's right hand.
Grip cylinder is placed on the palm surface first; finger joints then close
until the finger mesh touches the cylinder (wrap solver)."""
import bpy, sys, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
CHAR, SWORD_BLEND, OUT = argv[0], argv[1], argv[2]
P = dict(x.split("=") for x in argv[3:])
SWORD_FRAC = float(P.get("swordfrac", "0.56"))  # sword length / character height
KNUCKLE_T = float(P.get("kt", "0.85"))        # where across the palm (0=wrist,1=knuckles)
GAP = float(P.get("gap", "0.0004"))
SIDE = P.get("side", "R")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=CHAR)
for ac in bpy.data.actions: ac.use_fake_user = True
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.parent is None: bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm][0]
arm.animation_data_clear()
bpy.context.view_layer.update()
MW = arm.matrix_world
def pb(n): return arm.pose.bones[n]
def head(n): return MW @ pb(n).head
def tail(n): return MW @ pb(n).tail
def upd(): bpy.context.view_layer.update()
S = SIDE
H = head(f"{S}_Hand"); I = head(f"{S}_Index1"); M = head(f"{S}_Mid1"); Pk = head(f"{S}_Pinky1")
f = (M - H).normalized()
a = (I - Pk); a = (a - a.dot(f) * f).normalized()
n = f.cross(a).normalized()
thumb_sign = (tail(f"{S}_Thumb3") - H).dot(n) > 0
body_c = Vector((0.0, 0.0, H.z))
if (body_c - H).dot(n) < 0: n = -n   # A-pose: palm faces the body
print("PALM_NORMAL", tuple(round(x,3) for x in n), "thumb_agrees", thumb_sign == ((tail(f"{S}_Thumb3") - H).dot(n) > 0))
FING = ["Index", "Mid", "Ring", "Pinky"]
gidx = {g.index: g.name for g in body.vertex_groups}
def verts_for(prefixes, thr=0.5):
    ids = {i for i, nm in gidx.items() if any(nm.startswith(p) for p in prefixes)}
    return [vv.index for vv in body.data.vertices if sum(g.weight for g in vv.groups if g.group in ids) > thr]
hand_vi = set(verts_for([f"{S}_Hand"] + [f"{S}_{x}" for x in FING + ["Thumb"]], 0.3))
finger_vi = {fn: verts_for([f"{S}_{fn}"], 0.5) for fn in FING + ["Thumb"]}

def eval_verts():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    mw = body.matrix_world
    V = [mw @ vv.co for vv in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return V, polys

flex = (tail(f"{S}_Mid3") - head(f"{S}_Mid1")); flex = flex - flex.dot(f)*f
tipv = (tail(f"{S}_Mid3") - H)
print("DIAG flex.n", round(flex.dot(n),4), "tip.n", round(tipv.dot(n),4), "thumb.n", round((tail(f"{S}_Thumb3")-H).dot(n),4))
# --- 1. grip cylinder on palm surface
V, polys = eval_verts()
hp = [p for p in polys if all(x in hand_vi for x in p)]
bvh = BVHTree.FromPolygons(V, hp, all_triangles=False)
knuck_w = (I - Pk).length
s = SWORD_FRAC * body.dimensions.z / 0.95
r_g = 0.0115 * s
lo = min((I - H).dot(a), (Pk - H).dot(a)); hi = max((I - H).dot(a), (Pk - H).dot(a))
mid = (lo + hi) / 2
base = H + f * ((M - H).dot(f) * KNUCKLE_T) + a * mid
# find palm surface: cast from far outside along -n back to the hand
start = base + n * 0.05
hit = bvh.ray_cast(start, -n, 0.1)
palm_pt = hit[0] if hit[0] is not None else base
C = palm_pt + n * (r_g + GAP)
print(f"GRIP r_g={r_g:.4f} knuck_w={knuck_w:.4f} palm_hit={hit[0] is not None}")

def dist_axis(p):
    w = p - C; return (w - w.dot(a) * a).length
def along(p): return (p - C).dot(a)
half_len = 0.075 / 2  # generous; real grip length checked later

def rotate_bone_world(name, axis, ang):
    b = pb(name); h = b.head.copy()
    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-h) @ b.matrix
    upd()

bone_vi = {}
for fn in FING + ["Thumb"]:
    for j in (1, 2, 3):
        bone_vi[f"{S}_{fn}{j}"] = verts_for([f"{S}_{fn}{j}"], 0.5)
def joint_min_dist(fn, j):
    V, _ = eval_verts()
    jb = f"{S}_{fn}{j}"; hh = head(jb); L = (tail(jb) - hh).length
    ids = [i for k in range(j, 4) for i in bone_vi.get(f"{S}_{fn}{k}", []) if (V[i] - hh).length > 0.6 * L]
    ds = [dist_axis(V[i]) for i in ids if abs(along(V[i])) < half_len]
    return min(ds) if ds else 1e9

# curl direction: rotating finger about +a*sg moves tip toward palm (+n)
t = tail(f"{S}_Mid1"); h = head(f"{S}_Mid1")
sg = 1 if ((Matrix.Rotation(0.3, 3, a) @ (t - h)) - (t - h)).dot(n) > 0 else -1

# --- 2. grid search per finger with analytic FK (rigid segments)
import numpy as np, itertools
V0, _ = eval_verts()
V0n = np.array([tuple(v) for v in V0])
Cn = np.array(tuple(C)); an = np.array(tuple(a))
# dominant bone per vertex
dom = {}
for vv in body.data.vertices:
    if not vv.groups: continue
    g = max(vv.groups, key=lambda g: g.weight)
    dom.setdefault(gidx[g.group], []).append(vv.index)
def rotm(axis, ang):
    return np.array(Matrix.Rotation(ang, 3, axis))
def axis_dist(P):
    w = P - Cn; al = w @ an
    return np.linalg.norm(w - np.outer(al, an), axis=1), al
def solve(fn, axes, ranges, tol=0.0006, band=0.0035):
    bones = [f"{S}_{fn}{j}" for j in (1, 2, 3) if f"{S}_{fn}{j}" in arm.pose.bones]
    heads = [np.array(tuple(head(b))) for b in bones]
    segs = []
    for k, b in enumerate(bones):
        ids = np.array(dom.get(b, []), int)
        P = V0n[ids]
        L = np.linalg.norm(np.array(tuple(tail(b))) - heads[k])
        keep = np.linalg.norm(P - heads[k], axis=1) > (0.3 * L if k == 0 else 0.0)
        segs.append(P[keep])
    best = (-1e9, None)
    for angs in (ranges if callable(getattr(ranges,'__iter__',None)) and len(ranges)>0 and isinstance(ranges[0],tuple) else itertools.product(*ranges)):
        Rcum = np.eye(3); tcum = np.zeros(3)   # x -> Rcum x + tcum
        ok = True; score = 0.0
        for k in range(len(bones)):
            hk = Rcum @ heads[k] + tcum
            ax = Rcum @ np.array(tuple(axes[k]))
            R = rotm(Vector(ax), math.radians(angs[k]))
            Rcum = R @ Rcum; tcum = R @ (tcum - hk) + hk
            Pk = segs[k] @ Rcum.T + tcum
            d, al = axis_dist(Pk)
            m = np.abs(al) < half_len
            if not m.any(): continue
            if d[m].min() < r_g - tol: ok = False; break
            score += np.count_nonzero(d[m] < r_g + band)
        if ok:
            score += 0.002 * sum(angs)
            if score > best[0]: best = (score, angs)
    return best
log = {}
fa = [a * sg] * 3
coupled = [(t1, t2, round(0.67 * t2)) for t1 in range(0, 96, 3) for t2 in range(0, 116, 3)]
TOTAL = 0
for fn in FING:
    sc, angs = solve(fn, fa, coupled)
    TOTAL += sc
    log[fn] = list(angs)
    for j, ang in enumerate(angs, 1):
        rotate_bone_world(f"{S}_{fn}{j}", a * sg, math.radians(ang))
print("SG", sg)
print("CURL", log, "TOTAL", round(TOTAL,1))
def thumb_axis_at(bname):
    hh = head(bname); d = (tail(bname) - hh).normalized()
    w = C - hh; w = w - w.dot(a) * a
    ax = d.cross(w); return ax.normalized() if ax.length > 1e-6 else a
tax = [thumb_axis_at(f"{S}_Thumb{j}") for j in (1, 2, 3)]
sc, angs = solve("Thumb", tax, (range(-20, 61, 5), range(0, 71, 5), range(0, 71, 5)))
log["Thumb"] = list(angs)
for j, ang in enumerate(angs, 1):
    rotate_bone_world(f"{S}_Thumb{j}", thumb_axis_at(f"{S}_Thumb{j}"), math.radians(ang))
print("THUMB", angs)

# --- 3. sword: grip radius local 0.012, grip spans local z 0.25..0.41, tip at -Z
fing_len = (tail(f"{S}_Mid1") - head(f"{S}_Mid1")).length
hand_half = (hi - lo) / 2 + 0.3 * fing_len
z_c = 0.25 + hand_half / s
with bpy.data.libraries.load(SWORD_BLEND, link=False) as (src, dst):
    dst.objects = ["Tripo_Sag_El_Kilic"]
sw = bpy.data.objects.new("Sword", dst.objects[0].data.copy())
bpy.context.scene.collection.objects.link(sw)
Zw = -a
Xw = (f - f.dot(Zw) * Zw).normalized()
Yw = Zw.cross(Xw)
R = Matrix((Xw, Yw, Zw)).transposed().to_4x4()
T = C + a * (z_c * s)
sw.parent = arm; sw.parent_type = 'BONE'; sw.parent_bone = f"{S}_Hand"
upd()
sw.matrix_world = Matrix.Translation(T) @ R @ Matrix.Diagonal((s, s, s, 1))
upd()
print(f"SWORD s={s:.3f} len={0.95*s:.3f} char_h={body.dimensions.z:.3f}")

# penetration report: hand verts inside grip cylinder
V, _ = eval_verts()
pen = [r_g - dist_axis(V[i]) for i in hand_vi if abs(along(V[i])) < (0.41 - 0.25) * s / 2 and dist_axis(V[i]) < r_g]
print(f"PENETRATION verts={len(pen)} max={max(pen) if pen else 0:.4f}")

act = bpy.data.actions.new("grip_pose")
arm.animation_data_create(); arm.animation_data.action = act
for b in arm.pose.bones:
    if any(b.name.startswith(f"{S}_{k}") for k in FING + ["Thumb"]):
        b.keyframe_insert("rotation_quaternion", frame=1)
json.dump({"C": list(C), "a": list(a), "n": list(n), "f": list(f), "H": list(H), "s": s,
           "height": body.dimensions.z, "curl": log}, open(OUT + ".json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
print("SAVED")
