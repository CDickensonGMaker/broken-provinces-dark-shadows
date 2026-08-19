"""PROBE (read-only): is a UV island a cylindrical unwrap, and which way round?

For every poly whose UV bbox falls inside a pixel rect, print the poly's
world-space azimuth around the body axis (0 deg = FRONT = -Y, growing toward +X),
its height, its polygon normal, and its UV pixel bbox.  Read the u-vs-azimuth
column to find where FRONT lands in the strip before you paint anything -- the
human's arm strip has front at u=0.75, and assuming 0.25 puts the painted
knuckles on the inside of the wrist.

  blender -b --factory-startup --python probe_island_layout.py -- <blend> <obj> x0,y0,x1,y1
"""
import math
import sys

import bpy

A = sys.argv[sys.argv.index("--") + 1:]
BLEND, OB = A[0], A[1]
RECTS = [tuple(float(t) for t in s.split(",")) for s in A[2:]]

bpy.ops.wm.open_mainfile(filepath=BLEND)
o = bpy.data.objects[OB]
img = None
for m in o.data.materials:
    if m:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
W, H = img.size
lay = o.data.uv_layers[0].data
names = [g.name for g in o.vertex_groups]

for R in RECTS:
    x0, y0, x1, y1 = R
    print(f"\n=== rect ({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f})   {OB}")
    print(" poly  region        normal            z-range        azimuth(deg)      "
          "u px        v px")
    rows = []
    for p in o.data.polygons:
        uvs = [(lay[l].uv.x * W, (1 - lay[l].uv.y) * H) for l in p.loop_indices]
        if not all(x0 - .6 <= u <= x1 + .6 and y0 - .6 <= v <= y1 + .6 for u, v in uvs):
            continue
        acc = {}
        for v in p.vertices:
            for g in o.data.vertices[v].groups:
                acc[names[g.group].split(":")[-1]] = acc.get(names[g.group].split(":")[-1], 0) + g.weight
        reg = max(acc, key=acc.get) if acc else "?"
        co = [o.data.vertices[v].co for v in p.vertices]
        az = [math.degrees(math.atan2(c.x, -c.y)) for c in co]
        rows.append((min(u for u, _ in uvs),
                     f" {p.index:4d}  {reg:12s} ({p.normal.x:+.2f},{p.normal.y:+.2f},{p.normal.z:+.2f}) "
                     f"z {min(c.z for c in co):.3f}-{max(c.z for c in co):.3f} "
                     f"az {min(az):+7.1f}..{max(az):+7.1f}  "
                     f"u {min(u for u,_ in uvs):6.1f}-{max(u for u,_ in uvs):6.1f}  "
                     f"v {min(v for _,v in uvs):6.1f}-{max(v for _,v in uvs):6.1f}"))
    for _, line in sorted(rows):
        print(line)
