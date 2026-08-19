"""Does every spear poly sample its own swatch? This is the canary for the mixed-UV-frame
ordering bug: UV ranges can look entirely plausible and still land on the wrong content.

Run:  blender --background <unit>.blend --python verify_spear_texels.py

Two traps this test was written to avoid, both of which produced a confident wrong answer
on the first pass:

  (a) COLOUR SPACE. For an 8-bit image, `bpy.types.Image.pixels` returns the sRGB byte
      values scaled to 0-1 - it does NOT return linear light, even though
      `colorspace_settings.name` reads 'sRGB'. Applying a linear->sRGB encode "to correct"
      it shifts every sample by ~20/channel and reports a false PACKED-vs-DISK mismatch.
      Verified against a control image nobody had touched. Multiply by 255 and stop.

  (b) POLY CLASSIFICATION. Classifying spear polys geometrically ("the head is the far
      end") reports wrong-swatch hits that are not real: on this spear the iron polys span
      the WHOLE length (y -0.400 to 2.000), because the binding runs down the shaft. The
      only correct question is whether the DONOR GLB's own iron/wood material assignment
      matches the rect each poly now samples, so the donor is re-imported and read.

Read-only on the unit file.
"""
import bpy, os, math
import numpy as np
from PIL import Image

DST = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\gb_units_sheet.png"
GLB = r"D:\Projects\Asset COllector\armory\exports\horde\crude_spear.glb"

img = bpy.data.images["gb_units_sheet"]
W, H = img.size
# 8-bit image -> pixels are already sRGB, 0-1. See trap (a) above.
assert img.depth <= 32 and not img.is_float, "float image: this 0-255 assumption needs revisiting"
px = np.array(img.pixels[:], dtype=np.float64).reshape(H, W, 4)
tex = px[::-1, :, :3] * 255.0
disk = np.asarray(Image.open(DST).convert("RGB")).astype(float)
d = np.abs(disk - tex)
print(f"PACKED vs DISK: mean {d.mean():.3f}  max {d.max():.1f}  "
      f"-> {'MATCH' if d.mean() < 1.0 else 'MISMATCH'}")

RECTS = {
    "arms+hands": (0,0,96,46), "neck": (98,0,128,26), "skin swatch": (130,0,158,28),
    "spear shaft": (160,0,180,22), "spear head": (182,0,202,22),
    "vest": (0,48,40,92), "breeches+shins": (42,48,87,93), "face": (89,48,118,82),
}
def which(x, y, tol=0.75):
    for k, r in RECTS.items():
        if r[0]-tol <= x <= r[2]+tol and r[1]-tol <= y <= r[3]+tol: return k
    return "OUTSIDE"
def sample(u, v):
    return tex[int(min(max((1-v)*H,0),H-1)), int(min(max(u*W,0),W-1))]

print("\n=== TRUE COLOURS PER REGION (sRGB, 0-255) ===")
for name in ("gb_spearman_body", "gb_spearman_face", "gb_spearman_spear"):
    ob = bpy.data.objects[name]; me = ob.data; uvl = me.uv_layers.active
    b = {}
    for p in me.polygons:
        us = [uvl.data[l].uv for l in p.loop_indices]
        cu = sum(u[0] for u in us)/len(us); cv = sum(u[1] for u in us)/len(us)
        b.setdefault(which(cu*W, (1-cv)*H), []).append(sample(cu, cv))
    print(f"  {name}")
    for k, cols in sorted(b.items()):
        print(f"    {k:16s} polys={len(cols):4d} mean RGB {np.mean(cols,axis=0).round(1)}")

# ---------- spear vs the donor GLB's own material split ----------
sp = bpy.data.objects["gb_spearman_spear"]
me = sp.data; uvl = me.uv_layers.active
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
src = next(o for o in bpy.data.objects if o not in before and o.type == 'MESH')
sme = src.data
print(f"\n=== DONOR GLB {os.path.basename(GLB)} ===")
print("  materials", [m.name if m else None for m in sme.materials])
print(f"  polys donor={len(sme.polygons)} current={len(me.polygons)} "
      f"verts donor={len(sme.vertices)} current={len(me.vertices)}  "
      f"index-aligned={len(sme.polygons)==len(me.polygons)}")
iron_slots = {i for i, m in enumerate(sme.materials) if m and "iron" in m.name.lower()}
print("  iron material slots", iron_slots)

if len(sme.polygons) == len(me.polygons):
    tally = {}
    for i, sp_poly in enumerate(sme.polygons):
        want = "spear head" if sp_poly.material_index in iron_slots else "spear shaft"
        us = [uvl.data[l].uv for l in me.polygons[i].loop_indices]
        cu = sum(u[0] for u in us)/len(us); cv = sum(u[1] for u in us)/len(us)
        got = which(cu*W, (1-cv)*H)
        tally.setdefault((want, got), []).append(sample(cu, cv))
    print("\n=== SPEAR: donor material -> rect actually sampled ===")
    ok = True
    for (want, got), cols in sorted(tally.items()):
        good = want == got
        ok &= good
        print(f"  donor {want:12s} -> lands on {got:14s} {len(cols):3d} polys "
              f"mean RGB {np.mean(cols,axis=0).round(1)}   {'OK' if good else '*** WRONG ***'}")
    print("SPEAR TEXTURE VERDICT:", "PASS - every poly on its own swatch" if ok else "FAIL")

# geometry: which end is the point?
ys = [v.co.y for v in sme.vertices]
iron_y = [sme.vertices[i].co.y for p in sme.polygons if p.material_index in iron_slots for i in p.vertices]
print(f"\n  donor local y range [{min(ys):.3f},{max(ys):.3f}]  "
      f"iron polys occupy y[{min(iron_y):.3f},{max(iron_y):.3f}]")
print("OK")
