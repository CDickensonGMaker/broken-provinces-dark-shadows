"""PROBE (read-only): report, per anatomical region, which sheet rect a body's UV
island occupies and what that rect currently holds (mean RGB, p95/p5 contrast,
unique colours).  This is how you find out whether a surface is wearing painted
art or a flat fill, WITHOUT guessing from the sheet.

Regions are classified by DOMINANT VERTEX GROUP (the skinning is the anatomy),
never by z-band alone -- a z-band puts a hand and a hip in the same bucket when
the arms are in T-pose.

  blender -b --factory-startup --python probe_body_uv.py -- <blend> <object> [more objects]
"""
import sys, os
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ARGV = sys.argv[sys.argv.index("--") + 1:]
BLEND, OBJECTS = ARGV[0], ARGV[1:]

GROUPS = {
    "head":     ["Head", "HeadTop_End"],
    "neck":     ["Neck"],
    "torso":    ["Spine", "Spine1", "Spine2", "Hips"],
    "shoulder": ["LeftShoulder", "RightShoulder"],
    "uparm":    ["LeftArm", "RightArm"],
    "forearm":  ["LeftForeArm", "RightForeArm"],
    "hand":     ["LeftHand", "RightHand"],
    "upleg":    ["LeftUpLeg", "RightUpLeg"],
    "leg":      ["LeftLeg", "RightLeg"],
    "foot":     ["LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"],
}


def region_of(obj, poly, names):
    acc = {}
    for v in poly.vertices:
        for g in obj.data.vertices[v].groups:
            n = names[g.group].split(":")[-1]
            for reg, keys in GROUPS.items():
                if n in keys:
                    acc[reg] = acc.get(reg, 0.0) + g.weight
    return max(acc, key=acc.get) if acc else "?"


def stats(sub):
    if sub.size == 0:
        return "empty"
    L = sub.reshape(-1, 3).mean(1)
    p5, p95 = np.percentile(L, [5, 95])
    c = (p95 / 255 + .05) / (p5 / 255 + .05)
    uniq = len(np.unique(sub.reshape(-1, 3).astype(np.uint8), axis=0))
    mu = sub.reshape(-1, 3).mean(0)
    return f"mean {tuple(mu.round(1))} L{L.mean():5.1f} contrast {c:5.2f} uniq {uniq}"


bpy.ops.wm.open_mainfile(filepath=BLEND)
for OB in OBJECTS:
    obj = bpy.data.objects[OB]
    names = [g.name for g in obj.vertex_groups]
    img = None
    for m in obj.data.materials:
        if not m:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
    w, h = img.size
    px = (np.array(img.pixels[:], np.float32).reshape(h, w, 4)[:, :, :3] * 255.0)
    px = px[::-1]                       # -> top-left origin, matches PIL
    lay = obj.data.uv_layers[0].data
    print(f"\n===== {OB}  ({len(obj.data.polygons)} polys)  image {img.name} {w}x{h}")
    buckets = {}
    for p in obj.data.polygons:
        r = region_of(obj, p, names)
        uv = [lay[li].uv for li in p.loop_indices]
        buckets.setdefault(r, []).append(
            (min(u.x for u in uv), min(u.y for u in uv),
             max(u.x for u in uv), max(u.y for u in uv), len(uv)))
    for r in GROUPS:
        if r not in buckets:
            continue
        b = np.array([x[:4] for x in buckets[r]])
        u0, v0, u1, v1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()
        # px rect, top-left origin
        x0, x1 = int(np.floor(u0 * w)), int(np.ceil(u1 * w))
        y0, y1 = int(np.floor((1 - v1) * h)), int(np.ceil((1 - v0) * h))
        sub = px[max(0, y0):y1, max(0, x0):x1]
        print(f"  {r:9s} n={len(buckets[r]):3d}  px ({x0:4d},{y0:4d})-({x1:4d},{y1:4d}) "
              f"{x1-x0:3d}x{y1-y0:3d}  {stats(sub)}")
print("\n[objects in file]", sorted(o.name for o in bpy.data.objects))
print("[images]", [(i.name, tuple(i.size)) for i in bpy.data.images if i.name != 'Render Result'])
