import bpy, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
sw=[o for o in bpy.data.objects if 'Sword' in o.name][0]
body=[o for o in bpy.data.objects if o.type=='MESH' and o!=sw and o.parent==arm][0]
K=1.8/body.dimensions.z
def measure(tag):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    swM=sw.matrix_world; SWI=swM.inverted(); s=swM.to_scale()[0]
    sm=sw.data; L=[v.co.copy() for v in sm.vertices]
    lb=BVHTree.FromPolygons(L,[tuple(p.vertices) for p in sm.polygons],all_triangles=False)
    bm=body.evaluated_get(dg).to_mesh(); V=[body.matrix_world@v.co for v in bm.vertices]
    gidx={g.index:g.name for g in body.vertex_groups}
    NB=400; zs=[v.z for v in L]; z0,z1=min(zs),max(zs); prof=[0]*NB
    for v in L:
        k=min(NB-1,int((v.z-z0)/(z1-z0)*NB)); prof[k]=max(prof[k],math.hypot(v.x,v.y))
    def gap(p):
        q=SWI@p; d=lb.find_nearest(q)[3]*s
        if q.z>0.405: return -d if (abs(q.y)<0.0065 and abs(q.x)<0.028 and q.z<z1) else d
        if q.z<0.19: return d
        if q.z<0.25: return -d if (abs(q.y)<0.012 and abs(q.x)<0.139) else d
        k=min(NB-1,int((q.z-z0)/(z1-z0)*NB)); return (math.hypot(q.x,q.y)-max(prof[max(0,k-1):k+2]))*s
    res={}
    for v in body.data.vertices:
        if not v.groups: continue
        n=gidx[max(v.groups,key=lambda g:g.weight).group]
        if n=='R_Hand' or (n.startswith('R_') and n[2:-1] in ('Index','Mid','Ring','Pinky','Thumb')):
            res.setdefault(n,[]).append(gap(V[v.index]))
    for n in sorted(res): print(f"{tag} {n:10s} {min(res[n])*K*1000:6.2f} mm")
if arm.animation_data: arm.animation_data.action=None
for b in arm.pose.bones: b.matrix_basis.identity()
measure("REST")
