"""Which named sheet rect does every body poly sample from?

A roster variant retargets islands by TRANSLATION, so the partition has to be
exhaustive: any poly that belongs to no named rect keeps pointing at the parent
unit's cell and the variant silently wears half the spearman's coat.  This says
so out loud, per poly.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L  # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
bpy.ops.wm.open_mainfile(filepath=os.path.join(
    ROOT, r"assets\models\units\human_empire\human_empire_units.blend"))

RECTS = {
    "face_cell":  (49, 591, 76, 622),
    "clothing":   (43, 268, 92, 359),
    "arm_strip":  (40, 700, 136, 744),
    "neck_strip": (150, 700, 182, 724),
    "helm_cell":  (36, 506, 51, 526),
}
PAD = 1.5

for name in ("he_spearman_body", "he_spearman_helm", "he_spearman_spear"):
    obj = bpy.data.objects[name]
    W, H = 1228, 819
    lay = obj.data.uv_layers[0].data
    hits = {k: [] for k in RECTS}
    hits["UNCLAIMED"] = []
    for p in obj.data.polygons:
        uv = [lay[li].uv for li in p.loop_indices]
        bb = (min(u.x for u in uv) * W, (1 - max(u.y for u in uv)) * H,
              max(u.x for u in uv) * W, (1 - min(u.y for u in uv)) * H)
        for k, r in RECTS.items():
            if (bb[0] >= r[0] - PAD and bb[1] >= r[1] - PAD
                    and bb[2] <= r[2] + PAD and bb[3] <= r[3] + PAD):
                hits[k].append((p.index, bb))
                break
        else:
            hits["UNCLAIMED"].append((p.index, bb))
    print(f"=== {name}  {len(obj.data.polygons)} polys")
    for k, v in hits.items():
        if not v:
            continue
        zs = [sum(obj.data.vertices[i].co.z for i in obj.data.polygons[pi].vertices)
              / len(obj.data.polygons[pi].vertices) for pi, _ in v]
        print(f"  {k:12s} {len(v):3d} polys   z {min(zs):+.3f}..{max(zs):+.3f}")
        if k == "UNCLAIMED":
            for pi, bb in v[:40]:
                print(f"      poly {pi:3d} uv px ({bb[0]:.1f},{bb[1]:.1f})-({bb[2]:.1f},{bb[3]:.1f})")
