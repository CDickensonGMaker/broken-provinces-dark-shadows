"""Relocate the orc face patch off the LIZARD face atlas on hd_units_sheet.png.

WHY
---
`hd_units_sheet.png` is the full three-army master (LIZARD MEN | UNDEAD ARMY |
ORC & GOBLIN, each with its own 100-face atlas).  Its presence on the horde
sheet is correct.  The defect was that the orc bruiser's face was hand-pasted at
2x ON TOP of lizard face-atlas cells (x 40-119, y 584-635), plus an orphan
one-cell paste at (134-170, 555-577) that nothing samples.  Any future horde
unit reaching into that atlas got a half-orc-half-lizard cell.

WHAT THIS DOES
--------------
1. Extends the canvas 1228x819 -> 1228x903 (the lizard-sheet precedent: extend,
   never re-flow, so every original cell keeps its pixel coordinates).
2. Moves the orc face patch into the new strip at (40, 828).
3. Restores the corrupted lizard cells from `lz_units_sheet.png`, which is a
   copy of the same master and is bit-identical to `hd_units_sheet.png.orig`
   everywhere except the three orc pastes.  The pixels are pushed through the
   hd sheet's own value-lift LUT (solved from .orig -> current) so the restored
   cells sit at the horde sheet's brightness, not the lizard sheet's.
4. Rewrites both `hd_units_sheet.png` and `hd_units_sheet.png.orig` so the
   `.orig` guard stays honest.
5. Retargets every UV on `hd_units_mat` in horde_units.blend:
      body polys : v' = 1 - (1-v)*819/903        (pure canvas rescale)
      face polys : v' = 1 - ((1-v)*819 + 244)/903 (rescale + the 244 px move)
   u is unchanged because the patch keeps x = 40.

NEVER source pixels from `D:\Projects\Asset COllector\*` to patch a unit copy --
the unit sheets were re-composited and the master's legend text lands across the
figures' chests.  This script only reads other unit-sheet copies.

Run:  blender -b --factory-startup --python fix_horde_sheet.py
"""
import os, sys, shutil
import numpy as np
from PIL import Image

TEX = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units"
MIRROR = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\textures"
BLEND = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\horde\horde_units.blend"

OLD_H, NEW_H = 819, 903
FACE_SRC = (40, 584, 120, 636)      # x0, y0, x1, y1  (PIL box, top-left origin)
FACE_DST_Y = 828
ORPHAN = (134, 555, 171, 578)
DY = FACE_DST_Y - FACE_SRC[1]       # 244


def solve_lut(orig, cur):
    """Per-channel value LUT that maps the pre-lift sheet to the lifted one."""
    luts = []
    for c in range(3):
        a, b = orig[:, :, c].ravel(), cur[:, :, c].ravel()
        lut = np.arange(256, dtype=np.uint8)
        for v in range(256):
            m = a == v
            if m.any():
                u = np.unique(b[m])
                assert len(u) == 1, f"lift is not a pure LUT on channel {c}, value {v}"
                lut[v] = u[0]
        luts.append(lut)
    return luts


def rebuild_sheet():
    cur = np.asarray(Image.open(os.path.join(TEX, "hd_units_sheet.png")).convert("RGB"), np.uint8)
    orig = np.asarray(Image.open(os.path.join(TEX, "hd_units_sheet.png.orig")).convert("RGB"), np.uint8)
    assert cur.shape[0] == OLD_H, f"sheet already {cur.shape[0]} px tall - already run?"
    lz = np.asarray(Image.open(os.path.join(TEX, "lz_units_sheet.png")).convert("RGB"), np.uint8)[:OLD_H]
    luts = solve_lut(orig, cur)
    lz_lifted = np.stack([luts[c][lz[:, :, c]] for c in range(3)], axis=2)

    out = {}
    for tag, src, donor in (("cur", cur, lz_lifted), ("orig", orig, lz)):
        big = np.zeros((NEW_H, src.shape[1], 3), np.uint8)
        big[:OLD_H] = src
        bg = src[0, 0]                          # top-left texel = sheet background
        big[OLD_H:] = bg
        patch = src[FACE_SRC[1]:FACE_SRC[3], FACE_SRC[0]:FACE_SRC[2]].copy()
        # restore lizard cells under both pastes
        big[FACE_SRC[1]:FACE_SRC[3], FACE_SRC[0]:FACE_SRC[2]] = \
            donor[FACE_SRC[1]:FACE_SRC[3], FACE_SRC[0]:FACE_SRC[2]]
        big[ORPHAN[1]:ORPHAN[3], ORPHAN[0]:ORPHAN[2]] = \
            donor[ORPHAN[1]:ORPHAN[3], ORPHAN[0]:ORPHAN[2]]
        # drop the face patch into the new strip
        h, w = patch.shape[:2]
        big[FACE_DST_Y:FACE_DST_Y+h, FACE_SRC[0]:FACE_SRC[0]+w] = patch
        out[tag] = big
    Image.fromarray(out["orig"]).save(os.path.join(TEX, "hd_units_sheet.png.orig"),
                                      format="PNG", optimize=True)
    Image.fromarray(out["cur"]).save(os.path.join(TEX, "hd_units_sheet.png"), optimize=True)
    for f in ("hd_units_sheet.png",):
        if os.path.isdir(MIRROR):
            shutil.copy2(os.path.join(TEX, f), os.path.join(MIRROR, f))
    print(f"[sheet] hd_units_sheet.png {OLD_H} -> {NEW_H} px; face patch "
          f"{FACE_SRC} -> y {FACE_DST_Y}; lizard cells restored from lz copy through the lift LUT")
    return out["cur"]


def retarget_uvs():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    objs = [o for o in bpy.data.objects
            if o.type == 'MESH' and any(m and m.name == 'hd_units_mat' for m in o.data.materials)]
    assert objs, "no hd_units_mat users found"
    nface = nbody = 0
    for o in objs:
        lay = o.data.uv_layers[0].data
        for p in o.data.polygons:
            py = [(1 - lay[li].uv.y) * OLD_H for li in p.loop_indices]
            is_face = (sum(py) / len(py)) >= (FACE_SRC[1] + FACE_SRC[3]) / 2 - 30
            for li in p.loop_indices:
                y_old = (1 - lay[li].uv.y) * OLD_H
                y_new = y_old + (DY if is_face else 0)
                lay[li].uv.y = 1 - y_new / NEW_H
            if is_face: nface += 1
            else: nbody += 1
        print(f"[uv] {o.name}: {len(o.data.polygons)} polys retargeted")
    img = bpy.data.images["hd_units_sheet"]
    img.filepath = os.path.join(TEX, "hd_units_sheet.png")
    img.reload()
    img.pack()
    assert tuple(img.size) == (1228, NEW_H), f"packed image is {tuple(img.size)}"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
    print(f"[uv] face polys {nface}, body polys {nbody}; image repacked at {tuple(img.size)}; saved")


if __name__ == "__main__":
    rebuild_sheet()
    retarget_uvs()
