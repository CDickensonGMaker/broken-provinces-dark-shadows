"""Map a SHEET PIXEL back to the WORLD POSITION on the mesh that samples it.

Why this exists (orc tusks, Caleb 2026-08-18: *"the orc's tusks don't look like
they are coming out of the mouth really"*): the mouth exists only in PIXELS.
Placing anything on it from geometry alone lands it on the cheek, which is
exactly what happened.  The only honest way to find the mouth in world space is
to find its texels, then invert the UV map.

Method: for every poly, triangulate its UV loop fan, test the query texel's UV
against each triangle with barycentric coordinates, and evaluate the SAME
barycentric weights on the world-space corners.  Reports every hit, because a
texel legitimately lands on more than one poly when islands overlap.

  blender -b --factory-startup --python probe_texel_to_world.py -- <blend> <object> \
      x0,y0[ x1,y1 ...]                # PIL pixel coords, top-left origin
"""
import sys

import bpy
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
BLEND, OB, PTS = A[0], A[1], A[2:]

bpy.ops.wm.open_mainfile(filepath=BLEND)
obj = bpy.data.objects[OB]
img = None
for m in obj.data.materials:
    if m:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
W, H = img.size
lay = obj.data.uv_layers[0].data
mw = obj.matrix_world


def bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    d20, d21 = v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-12:
        return None
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    return (1 - v - w, v, w)


for s in PTS:
    px, py = [float(t) for t in s.split(",")]
    u, v = (px + 0.5) / W, 1.0 - (py + 0.5) / H
    q = Vector((u, v))
    print(f"\n[texel] ({px:.0f},{py:.0f})  uv ({u:.5f},{v:.5f})")
    hits = 0
    for p in obj.data.polygons:
        li = list(p.loop_indices)
        for k in range(1, len(li) - 1):
            tri = (li[0], li[k], li[k + 1])
            a, b, c = (lay[i].uv.copy() for i in tri)
            bc = bary(q, a, b, c)
            if bc is None or min(bc) < -1e-4:
                continue
            wa, wb, wc = (mw @ obj.data.vertices[obj.data.loops[i].vertex_index].co for i in tri)
            wp = wa * bc[0] + wb * bc[1] + wc * bc[2]
            print(f"   poly {p.index:3d}  world ({wp.x:+.4f}, {wp.y:+.4f}, {wp.z:+.4f})  "
                  f"normal ({p.normal.x:+.2f},{p.normal.y:+.2f},{p.normal.z:+.2f})")
            hits += 1
            break
    if not hits:
        print("   no poly samples this texel")
