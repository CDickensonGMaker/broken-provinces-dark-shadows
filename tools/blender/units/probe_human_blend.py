"""Read-only survey of the human empire blend: objects, the helm donor's shape,
materials, images.  Nothing is written.  Run headless."""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L  # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    ROOT, r"assets\models\units\human_empire\human_empire_units.blend"))

print("=== OBJECTS")
for o in bpy.data.objects:
    extra = ""
    if o.type == 'MESH':
        extra = (f" fp={L.fingerprint(o)} tris={sum(len(p.vertices)-2 for p in o.data.polygons)}"
                 f" mats={[m.name if m else None for m in o.data.materials]}"
                 f" dims={tuple(round(d,4) for d in o.dimensions)}")
    if o.type == 'ARMATURE':
        extra = f" bones={len(o.data.bones)} pose={o.data.pose_position}"
    print(f"  {o.name:26s} {o.type:9s} parent={o.parent.name if o.parent else '-':22s}"
          f" ptype={o.parent_type:8s} pbone={o.parent_bone or '-':20s}"
          f" loc={tuple(round(v,4) for v in o.location)}{extra}")

print("=== IMAGES")
for i in bpy.data.images:
    print(f"  {i.name:26s} {tuple(i.size)} packed={bool(i.packed_file)} fp={i.filepath}")

print("=== MATERIALS")
for m in bpy.data.materials:
    print(f"  {m.name:26s} users={m.users}")

print("=== COLLECTIONS")
for c in bpy.data.collections:
    print(f"  {c.name}: {[o.name for o in c.objects]}")

helm = bpy.data.objects.get("he_spearman_helm")
if helm:
    me = helm.data
    zs = sorted(v.co.z for v in me.vertices)
    print(f"=== HELM  verts={len(me.vertices)} polys={len(me.polygons)} "
          f"tris={sum(len(p.vertices)-2 for p in me.polygons)}")
    print(f"  local bbox x {min(v.co.x for v in me.vertices):.4f}..{max(v.co.x for v in me.vertices):.4f}"
          f"  y {min(v.co.y for v in me.vertices):.4f}..{max(v.co.y for v in me.vertices):.4f}"
          f"  z {min(v.co.z for v in me.vertices):.4f}..{max(v.co.z for v in me.vertices):.4f}")
    print(f"  scale={tuple(round(s,4) for s in helm.scale)} world={tuple(round(v,4) for v in helm.matrix_world.translation)}")
    # radius profile by z band -- tells brim from crown
    import collections
    bands = collections.defaultdict(list)
    zmin = min(v.co.z for v in me.vertices)
    zmax = max(v.co.z for v in me.vertices)
    for v in me.vertices:
        b = int((v.co.z - zmin) / max(zmax - zmin, 1e-9) * 9.999)
        bands[b].append((v.co.x ** 2 + v.co.y ** 2) ** 0.5)
    for b in sorted(bands):
        r = bands[b]
        print(f"   band {b}: z~{zmin+(b+0.5)/10*(zmax-zmin):+.4f}  n={len(r):3d} "
              f"r {min(r):.4f}..{max(r):.4f}")
    lay = me.uv_layers[0].data
    W, H = 1228, 819
    us = [lay[i].uv for i in range(len(lay))]
    print(f"  UV px bbox ({min(u.x for u in us)*W:.1f},{(1-max(u.y for u in us))*H:.1f})-"
          f"({max(u.x for u in us)*W:.1f},{(1-min(u.y for u in us))*H:.1f})")
