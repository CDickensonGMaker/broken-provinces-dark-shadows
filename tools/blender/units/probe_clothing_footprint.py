"""Emit the AREA-WEIGHTED texel footprint the body's clothing islands cast on a
garment cell -- the map that lets a sheet pass be judged before it is built.

WHY.  The value gate measures the texels the MESH samples, area-weighted.  The
composer was judging garment cells by their own uniform statistics, and the two
do not agree: two tabard colourways lifted to the identical cell mean of L89.0
and identical cell frac-below-L40 of 0.010 and 0.018 built out at body mean 77.8
(pass) and 67.3 (fail, frac 0.272).  The cell is not what the man wears; the part
of the cell his islands land on is, and that footprint is IDENTICAL for every
unit because a variant's clothing is a pure translation of the same wrap.

So the footprint is measured once, here, from the approved spearman, and the
composer weights every candidate cell through it.  Same sampling scheme as
`unit_lib.sheet_luminance` (barycentric grid, weight = poly area / samples) so
the prediction and the gate are the same measurement.

  blender -b --factory-startup --python probe_clothing_footprint.py
"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L  # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clothing_footprint.json")
CELL = (43, 268, 92, 359)          # set8_cw0, the benchmark unit's garment cell
GRID = 6

bpy.ops.wm.open_mainfile(filepath=os.path.join(
    ROOT, r"assets\models\units\human_empire\human_empire_units.blend"))
body = bpy.data.objects["he_spearman_body"]
img = None
for m in body.data.materials:
    for n in (m.node_tree.nodes if m and m.node_tree else []):
        if n.type == 'TEX_IMAGE' and n.image:
            img = n.image
W, H = img.size
x0, y0, x1, y1 = CELL
w, h = x1 - x0, y1 - y0
wt = np.zeros((h, w), np.float64)

polys = L.polys_in_uv_rect(body, CELL, (W, H))
lay = body.data.uv_layers[0].data
for pi in polys:
    p = body.data.polygons[pi]
    if sum(body.data.vertices[v].co.z for v in p.vertices) / len(p.vertices) >= 1.56:
        continue                                    # head polys, as the gate excludes
    uvs = [lay[li].uv for li in p.loop_indices]
    samples = []
    for k in range(1, len(uvs) - 1):
        a, b, c = uvs[0], uvs[k], uvs[k + 1]
        for i in range(GRID + 1):
            for j in range(GRID + 1 - i):
                u, v = i / GRID, j / GRID
                t = 1 - u - v
                samples.append((a.x * t + b.x * u + c.x * v,
                                a.y * t + b.y * u + c.y * v))
    per = p.area / len(samples)
    for su, sv in samples:
        px = int(su * W) - x0
        py = int((1 - sv) * H) - y0
        if 0 <= px < w and 0 <= py < h:
            wt[py, px] += per

print(f"[footprint] {len(polys)} clothing polys -> {int((wt > 0).sum())} of {w*h} "
      f"texels in cell {CELL} carry weight ({(wt > 0).mean()*100:.1f}%)")

# the benchmark's own numbers, through this footprint
from PIL import Image  # noqa: E402
a = np.asarray(Image.open(os.path.join(
    ROOT, r"assets\textures\units\human_units_sheet.png")).convert("RGB")).astype(float)
cell = a[y0:y1, x0:x1]
lum = (cell * np.array([0.2126, 0.7152, 0.0722])).sum(-1)
m = wt > 0
mean = float((lum[m] * wt[m]).sum() / wt[m].sum())
frac = float(wt[m][lum[m] < 40].sum() / wt[m].sum())
print(f"[benchmark] weighted mean L{mean:.2f}  frac<L40 {frac:.4f}")

json.dump({"cell": list(CELL), "grid": GRID, "weights": wt.tolist(),
           "benchmark_mean": mean, "benchmark_frac40": frac,
           "polys": len(polys)}, open(OUT, "w"))
print(f"[write] {OUT}")
