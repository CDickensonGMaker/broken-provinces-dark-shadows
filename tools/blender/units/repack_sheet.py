"""Reload a sheet from disk and re-pack it into a blend.  The PACKED image is what
renders and what a GLB embeds -- editing the PNG on disk changes nothing until
this runs (psx-npc-pipeline FAILURE MODE 6 in reverse).

  blender -b --factory-startup --python repack_sheet.py -- <blend> <image_name> <png> [more image/png pairs]
"""
import os
import sys

import bpy

A = sys.argv[sys.argv.index("--") + 1:]
BLEND, PAIRS = A[0], list(zip(A[1::2], A[2::2]))

bpy.ops.wm.open_mainfile(filepath=BLEND)
for name, png in PAIRS:
    img = bpy.data.images[name]
    old = tuple(img.size)
    img.filepath = os.path.abspath(png)
    img.source = 'FILE'
    img.reload()
    img.pack()
    assert tuple(img.size) == old, f"{name}: size changed {old} -> {tuple(img.size)}; UVs would shift"
    print(f"[repack] {name} {old[0]}x{old[1]} <- {png} ({os.path.getsize(png)/1e6:.3f} MB)")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
b1 = BLEND + "1"
if os.path.exists(b1):
    os.remove(b1)
print(f"[saved] {BLEND} {os.path.getsize(BLEND)/1e6:.2f} MB")
