"""PROBE (read-only): enumerate a mesh's UV ISLANDS (connected components in UV
space, welded by shared UV coordinate) and report each one's pixel rect, the
regions that feed it, and what the sheet holds under it.

A per-REGION bbox is useless here: left and right limbs are separate islands, and
one forearm legitimately spans a sleeve island and a bare-skin island.  Merging
them reported a 94x455 px "forearm rect" that exists nowhere.

  blender -b --factory-startup --python probe_uv_islands.py -- <blend> <object> [more]
"""
import sys, os
import numpy as np
import bpy

ARGV = sys.argv[sys.argv.index("--") + 1:]
BLEND, OBJECTS = ARGV[0], ARGV[1:]

GROUPS = {
    "head": ["Head", "HeadTop_End"], "neck": ["Neck"],
    "torso": ["Spine", "Spine1", "Spine2", "Hips"],
    "shoulder": ["LeftShoulder", "RightShoulder"],
    "uparm": ["LeftArm", "RightArm"], "forearm": ["LeftForeArm", "RightForeArm"],
    "hand": ["LeftHand", "RightHand"], "upleg": ["LeftUpLeg", "RightUpLeg"],
    "leg": ["LeftLeg", "RightLeg"],
    "foot": ["LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"],
    "tail": ["tail_01", "tail_02", "tail_03", "tail_04"],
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


def side_of(obj, poly):
    x = sum(obj.data.vertices[v].co.x for v in poly.vertices) / len(poly.vertices)
    return "L" if x > 0.03 else ("R" if x < -0.03 else "C")


def stats(sub):
    if sub.size == 0:
        return "empty"
    f = sub.reshape(-1, 3)
    L = f.mean(1)
    p5, p95 = np.percentile(L, [5, 95])
    return (f"mean {tuple(f.mean(0).round(1))} L{L.mean():5.1f} "
            f"contrast {(p95/255+.05)/(p5/255+.05):5.2f} "
            f"uniq {len(np.unique(f.astype(np.uint8), axis=0))}")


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
    px = (np.array(img.pixels[:], np.float32).reshape(h, w, 4)[:, :, :3] * 255.0)[::-1]
    lay = obj.data.uv_layers[0].data

    # union-find over polys sharing a UV coordinate (rounded to the texel)
    parent = list(range(len(obj.data.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    seen = {}
    for p in obj.data.polygons:
        for li in p.loop_indices:
            k = (round(lay[li].uv.x * w * 4), round(lay[li].uv.y * h * 4))
            if k in seen:
                union(seen[k], p.index)
            else:
                seen[k] = p.index
    isl = {}
    for p in obj.data.polygons:
        isl.setdefault(find(p.index), []).append(p)

    print(f"\n===== {OB}  {len(obj.data.polygons)} polys, {len(isl)} UV islands  "
          f"image {img.name} {w}x{h}")
    rows = []
    for polys in isl.values():
        uv = [lay[li].uv for p in polys for li in p.loop_indices]
        u0, u1 = min(a.x for a in uv), max(a.x for a in uv)
        v0, v1 = min(a.y for a in uv), max(a.y for a in uv)
        x0, x1 = int(np.floor(u0 * w)), int(np.ceil(u1 * w))
        y0, y1 = int(np.floor((1 - v1) * h)), int(np.ceil((1 - v0) * h))
        regs = {}
        for p in polys:
            k = region_of(obj, p, names) + side_of(obj, p)
            regs[k] = regs.get(k, 0) + 1
        tag = ",".join(f"{k}x{v}" for k, v in sorted(regs.items(), key=lambda t: -t[1]))
        rows.append((y0, x0, f"  ({x0:4d},{y0:4d})-({x1:4d},{y1:4d}) {x1-x0:3d}x{y1-y0:3d} "
                            f"n={len(polys):3d}  {stats(px[max(0,y0):y1, max(0,x0):x1]):58s} {tag}"))
    for _, _, line in sorted(rows):
        print(line)
