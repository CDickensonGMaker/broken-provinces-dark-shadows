"""Render a head under a CALIBRATED orthographic front camera, so any feature
visible in the image can be converted straight back to world (x, z).

Why: the orc's mouth exists only in painted pixels, and inverting the UV chain to
find it turned out to be ambiguous -- the face island is a trapezoid and the
painted art does not fill it symmetrically.  A calibrated render answers the
question the eye actually asks ("where is the mouth on the model?") without any
inversion at all.  Feature pixel -> world is then exact arithmetic.

  blender -b --factory-startup --python probe_head_render_map.py -- \
      <blend> <body_obj> [<extra_obj> ...] <out.png>

Prints the mapping constants and a luminance profile of the lower face so the
mouth band can be located numerically, not by eye.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
BLEND, OBJS, OUT = A[0], A[1:-1], A[-1]
RES = 512

bpy.ops.wm.open_mainfile(filepath=BLEND)
keep = set(OBJS)
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = o.name not in keep
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)

body = bpy.data.objects[OBJS[0]]
dg = bpy.context.evaluated_depsgraph_get()
pts = [body.evaluated_get(dg).matrix_world @ Vector(c) for c in body.bound_box]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
top = max(p.z for p in pts)
SPAN = 0.26                       # metres across the frame
ctr = Vector((cx, 0.0, top - 0.10))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'TEXTURE'
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = sc.render.resolution_y = RES
cd = bpy.data.cameras.new("C")
cd.type = 'ORTHO'
cd.ortho_scale = SPAN
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
cam.location = ctr + Vector((0, -4.0, 0))
cam.rotation_euler = (np.pi / 2, 0, 0)
sc.camera = cam
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)

# world <- pixel:  x = ctr.x + (px + .5 - RES/2) * SPAN/RES
#                  z = ctr.z - (py + .5 - RES/2) * SPAN/RES
k = SPAN / RES
print(f"[map] centre world ({ctr.x:.4f}, {ctr.z:.4f})  span {SPAN} m over {RES} px  "
      f"{k*1000:.4f} mm/px")
print(f"[map] x = {ctr.x:.4f} + (px + 0.5 - {RES/2:.0f}) * {k:.6f}")
print(f"[map] z = {ctr.z:.4f} - (py + 0.5 - {RES/2:.0f}) * {k:.6f}")

from PIL import Image                                              # noqa: E402
im = Image.open(OUT).convert("RGBA")
a = np.asarray(im).astype(float)
alpha = a[:, :, 3] > 128
L = a[:, :, :3].mean(2)
L[~alpha] = np.nan
print("\n[profile] mean luminance per render row over the silhouette "
      "(row, world z, mean L, min L and its world x):")
for py in range(0, RES):
    m = alpha[py]
    if m.sum() < 6:
        continue
    row = L[py].copy()
    row[~m] = np.nan
    z = ctr.z - (py + 0.5 - RES / 2) * k
    xi = int(np.nanargmin(row))
    x = ctr.x + (xi + 0.5 - RES / 2) * k
    if py % 4 == 0:
        print(f"  py {py:3d}  z {z:+.4f}  meanL {np.nanmean(row):6.1f}  "
              f"minL {np.nanmin(row):5.1f} @ x {x:+.4f}  width {m.sum():3d}px "
              f"x {ctr.x + (np.where(m)[0][0]+.5-RES/2)*k:+.4f}..{ctr.x + (np.where(m)[0][-1]+.5-RES/2)*k:+.4f}")
print(f"\nwrote {OUT}")
