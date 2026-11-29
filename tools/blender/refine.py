"""Millimetre refinement: close/open every finger joint until each segment
just touches the sword (signed gap in [0, TGT]) without penetration.
Works on a blend where the fist is already the rest pose; bakes result
back into rest pose."""
import bpy, sys, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
SCALE_TO_GAME = 1.8 / 0.969
TGT = 0.5e-3 / SCALE_TO_GAME          # 0.5 mm in game scale
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
body = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Sword'][0]
sw = bpy.data.objects['Sword']
arm.animation_data.action = None
for b in arm.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
swM = sw.matrix_world.copy()
sm = sw.data
SV = [swM @ v.co for v in sm.vertices]
lbvh = BVHTree.FromPolygons([v.co.copy() for v in sm.vertices], [tuple(p.vertices) for p in sm.polygons], all_triangles=False)
class _S:
    def find_nearest(self, p):
        q = STATE['SWI'] @ p
        loc, nor, i, d = lbvh.find_nearest(q)
        if loc is None: return None, None, None, None
        return loc, nor, i, d * swM.to_scale()[0]
sbvh = _S()
gidx = {g.index: g.name for g in body.vertex_groups}
seg_vi = {}
for v in body.data.vertices:
    if v.groups:
        n = gidx[max(v.groups, key=lambda g: g.weight).group]
        seg_vi.setdefault(n, []).append(v.index)
MW = arm.matrix_world
def head(n): return MW @ arm.pose.bones[n].head
def tail(n): return MW @ arm.pose.bones[n].tail
# grip axis from sword
ax = (swM.to_3x3() @ Vector((0, 0, 1))).normalized()
C = swM @ Vector((0, 0, 0.33))
def eval_V():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    V = [body.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear(); return V
# radial profile of the sword in its local space (body of revolution approx)
import math as _m
NB = 400; zmin = min(v.co.z for v in sm.vertices); zmax = max(v.co.z for v in sm.vertices)
prof = [0.0] * NB
for v in sm.vertices:
    k = min(NB - 1, int((v.co.z - zmin) / (zmax - zmin) * NB))
    prof[k] = max(prof[k], _m.hypot(v.co.x, v.co.y))
SWI = swM.inverted(); s_scale = swM.to_scale()[0]
STATE = {'SWI': SWI}
def local_gap(p):
    q = STATE['SWI'] @ p
    if q.z > 0.405:  # pommel: flat diamond, slab test like the guard
        loc, nor, _, d = sbvh.find_nearest(p)
        inside = abs(q.y) < 0.0065 and abs(q.x) < 0.028 and q.z < zmax
        return -d if inside else d
    if q.z < 0.19:   # blade side: unsigned mesh distance
        loc, nor, _, d = sbvh.find_nearest(p)
        return d if loc is not None else 1e9
    if q.z < 0.25:  # guard: thin slab in Y
        loc, nor, _, d = sbvh.find_nearest(p)
        inside = abs(q.y) < 0.012 and abs(q.x) < 0.139
        return -d if inside else d
    k = min(NB - 1, int((q.z - zmin) / (zmax - zmin) * NB))
    R = max(prof[max(0, k - 1):k + 2])
    return (_m.hypot(q.x, q.y) - R) * s_scale
def seg_gap(bn, V):
    return min((local_gap(V[i]) for i in seg_vi.get(bn, [])), default=1e9)
def rot(bn, axis, ang):
    b = arm.pose.bones[bn]; h = b.head.copy()
    b.matrix = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-h) @ b.matrix
    bpy.context.view_layer.update()
def closing_axis(bn):
    # axis that moves segment tail toward the grip axis
    h = head(bn); t = tail(bn)
    w = C - h; w = w - w.dot(ax) * ax
    a = (t - h).cross(w)
    return a.normalized() if a.length > 1e-9 else ax
FING = ["Index", "Mid", "Ring", "Pinky", "Thumb"]
seg_vi_hand = None
chains = {f: [f"R_{f}{j}" for j in (1, 2, 3) if f"R_{f}{j}" in arm.pose.bones] for f in FING}
def chain_ok(bones, V, start):
    return all(seg_gap(b, V) >= 0 for b in bones[start:])
def report(tag):
    V = eval_V()
    for f in FING:
        print(tag, f, [round(seg_gap(b, V) * SCALE_TO_GAME * 1000, 2) for b in chains[f]], "mm")
    print(tag, "Palm", round(seg_gap("R_Hand", V) * SCALE_TO_GAME * 1000, 2), "mm")
report("BEFORE")
V = eval_V()
import collections
hist = collections.Counter()
for bn in ("R_Hand", "R_Thumb1"):
    for i in seg_vi.get(bn, []):
        g = local_gap(V[i])
        if g < -0.0002:
            q = STATE['SWI'] @ V[i]; hist[(bn, round(q.z, 2))] += 1
print("PENZ", sorted(hist.items()))
# --- slide sword along its axis so the hand clears the guard (hand starts at local z >= 0.256)
V = eval_V()
HANDB = ["R_Hand"] + [f"R_{f}{j}" for f in ["Index","Mid","Ring","Pinky","Thumb"] for j in (1,2,3)]
near = [i for bn in HANDB for i in seg_vi.get(bn, [])]
qs = [STATE['SWI'] @ V[i] for i in near]
qs = [q for q in qs if math.hypot(q.x, q.y) < 0.05 and 0.15 < q.z < 0.45]
zmin_hand = min(q.z for q in qs)
dz = 0.256 - zmin_hand
if dz > 0:
    swM = swM @ Matrix.Translation((0, 0, -dz))
    STATE['SWI'] = swM.inverted(); sw.matrix_world = swM; C = swM @ Vector((0, 0, 0.33))
print("AXIAL local dz", round(dz, 4), "= mm", round(dz * s_scale * SCALE_TO_GAME * 1000, 1))
report("AXIAL")
# --- shift sword perpendicular to its axis so palm + thumb base do not penetrate
V = eval_V()
ids = [i for bn in ["R_Hand","R_Thumb1","R_Index1","R_Mid1","R_Ring1","R_Pinky1"] for i in seg_vi.get(bn, [])]
ids = [i for i in ids if (V[i] - C).length < 0.08]
X = (swM.to_3x3() @ Vector((1, 0, 0))).normalized(); Y = ax.cross(X)
best = None
for i in range(-24, 25):
    for j in range(-24, 25):
        off = X * (i * 0.00025) + Y * (j * 0.00025)
        M = Matrix.Translation(off) @ swM
        STATE['SWI'] = M.inverted()
        gs = [local_gap(V[k]) for k in ids]
        pen = max(0.0, -min(gs)); close = min(g for g in gs if g >= 0) if any(g >= 0 for g in gs) else 1
        key = (round(pen, 5), close)
        if best is None or key < best[0]: best = (key, off)
swM = Matrix.Translation(best[1]) @ swM
STATE['SWI'] = swM.inverted(); sw.matrix_world = swM
C = swM @ Vector((0, 0, 0.33))
print("SHIFT mm", round(best[1].length * SCALE_TO_GAME * 1000, 2), "residual pen mm", round(best[0][0] * SCALE_TO_GAME * 1000, 2))
report("SHIFTED")
for it in range(10):
    for f in FING:
        bones = chains[f]
        for k, bn in enumerate(bones):
            axis = closing_axis(bn)
            budget = [math.radians(25)]
            V = eval_V(); g = seg_gap(bn, V)
            # coarse then fine steps; close while gap > TGT, open while penetrating anywhere distal
            for step in (math.radians(1.0), math.radians(0.2), math.radians(0.05)):
                for _ in range(80):
                    V = eval_V(); g = seg_gap(bn, V)
                    pen = g < 0
                    if pen:
                        rot(bn, axis, -step); budget[0] -= step
                        if budget[0] < 0: break
                    elif g > TGT:
                        rot(bn, axis, step); budget[0] -= step
                        if budget[0] < 0: break
                        V2 = eval_V()
                        if seg_gap(bn, V2) < 0:
                            rot(bn, axis, -step); break
                    else:
                        break
    report(f"PASS{it}")
# bake as rest pose
dg = bpy.context.evaluated_depsgraph_get()
newme = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
bpy.context.view_layer.objects.active = arm
for o in bpy.context.view_layer.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='OBJECT')
old = body.data; body.data = newme; bpy.data.meshes.remove(old)
for b in arm.pose.bones: b.matrix_basis.identity()
bpy.context.view_layer.update()
sw.matrix_world = swM
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED")
