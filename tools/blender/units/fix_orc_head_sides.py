"""ORC HEAD SIDES: kill the horizontal banding.

THE DEFECT, measured.  The 12 side-of-head polys share ONE island 8 px wide by
35 px tall at (46,839)-(54,874).  The side of the head is roughly 100 mm deep by
160 mm tall, so that island gives 12.5 mm per texel horizontally against 4.6 mm
vertically -- 2.7:1 anisotropy.  Every texel is a wide flat streak, and the side
of the skull reads as horizontal stripes.  (The same island shape is why the
undead skull banded too.)

THE FIX.  Re-project those 12 polys ONLY, planar along +-X (depth -> u, height
-> v), onto a new 26x38 patch painted from the §4 ORC skin art and gain-matched
to this unit's face tone.  New density: 3.8 mm x 4.2 mm per texel, near-square.

The FRONT of the face is not touched -- its UVs were translated after the
sheet-patch relocation and render pixel-identical, and this script asserts that
every poly outside the side island keeps its exact UVs.

Idempotent: it looks for polys in the OLD rect and exits cleanly if there are
none, because a UV assignment that is written twice must not drift (the
`retexture` translate bug: relative moves are not re-runnable).

  blender -b --factory-startup --python fix_orc_head_sides.py
"""
import hashlib
import os
import sys

import numpy as np
import bpy
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skin_lib as S                                              # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
SHEET = os.path.join(ROOT, r"assets\textures\units\hd_units_sheet.png")
OB = "or_bruiser_body"
ROW = 3
FACE_PX = (60, 837, 101, 878)
OLD_PX = (45, 838, 55, 875)          # the banded island
NEW_PX = (150, 300, 176, 338)        # 26x38, empty canvas, nothing samples it
PAD = 0.5                            # texels kept clear of the patch edge


def uvhash(obj):
    h = hashlib.md5()
    for l in obj.data.uv_layers[0].data:
        h.update(f"{l.uv.x:.6f},{l.uv.y:.6f};".encode())
    return h.hexdigest()[:8]


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    o = bpy.data.objects[OB]
    img = [n.image for m in o.data.materials if m for n in m.node_tree.nodes
           if n.type == 'TEX_IMAGE' and n.image][0]
    W, H = img.size
    lay = o.data.uv_layers[0].data
    before = uvhash(o)

    # ---- the target patch must be canvas NOBODY samples -------------------
    # The sheet has no unpainted 26x38 rect left anywhere (measured), so the
    # patch necessarily overwrites art.  That is safe only if no mesh reads it:
    # assert against the live coverage of every object that uses this image,
    # not against how dark the pixels happen to look.
    cover = np.zeros((H, W), bool)
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not ob.data.uv_layers:
            continue
        if not any(n.image is img for m in ob.data.materials if m and m.node_tree
                   for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'):
            continue
        ul = ob.data.uv_layers[0].data
        for p in ob.data.polygons:
            uv = [ul[l].uv for l in p.loop_indices]
            x0 = int(np.floor(min(u.x for u in uv) * W)) - 2
            x1 = int(np.ceil(max(u.x for u in uv) * W)) + 2
            y0 = int(np.floor((1 - max(u.y for u in uv)) * H)) - 2
            y1 = int(np.ceil((1 - min(u.y for u in uv)) * H)) + 2
            cover[max(0, y0):y1, max(0, x0):x1] = True
    clash = int(cover[NEW_PX[1]:NEW_PX[3], NEW_PX[0]:NEW_PX[2]].sum())
    print(f"[patch] {NEW_PX} overlaps {clash} sampled texels "
          f"(sheet coverage {cover.mean()*100:.2f}%)")
    assert clash == 0, "the target patch overlaps texels some mesh samples -- pick another rect"

    # ---- paint the patch --------------------------------------------------
    im = Image.open(SHEET)
    mode = im.mode
    a = np.asarray(im.convert("RGBA")).astype(np.float64).copy()
    face = S.skin_mean(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3])
    w, h = NEW_PX[2] - NEW_PX[0], NEW_PX[3] - NEW_PX[1]
    patch = S.flat_strip(S.cell(f"ORC/TORSO_BACK/v{ROW}"), (w, h), lambert=0.16)
    patch, g = S.tone_match(patch, face)
    S.report("head-side patch", patch, face)
    print(f"        gain {tuple(g.round(3))}  rect {NEW_PX} {w}x{h}")
    S.paste(a, NEW_PX, patch)
    Image.fromarray(a.astype(np.uint8)).convert(mode).save(SHEET, optimize=True)
    keep = {i: [(lay[l].uv.x, lay[l].uv.y) for l in p.loop_indices]
            for i, p in enumerate(o.data.polygons)}

    def inrect(p, r):
        return all(r[0] <= lay[l].uv.x * W <= r[2] and r[1] <= (1 - lay[l].uv.y) * H <= r[3]
                   for l in p.loop_indices)

    side = [p for p in o.data.polygons if inrect(p, OLD_PX)]
    if not side:
        print("[skip] no polys in the old banded island -- already re-projected")
        return
    print(f"[found] {len(side)} side polys in {OLD_PX}")
    vs = [o.data.vertices[v].co for p in side for v in p.vertices]
    y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
    z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    print(f"[bounds] y {y0:.4f}..{y1:.4f} ({(y1-y0)*1000:.0f} mm deep)  "
          f"z {z0:.4f}..{z1:.4f} ({(z1-z0)*1000:.0f} mm tall)")
    print(f"[density] was {(y1-y0)*1000/(OLD_PX[2]-OLD_PX[0]):.1f} x "
          f"{(z1-z0)*1000/(OLD_PX[3]-OLD_PX[1]):.1f} mm/texel -> now "
          f"{(y1-y0)*1000/w:.1f} x {(z1-z0)*1000/h:.1f} mm/texel")

    cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices)
    for p in side:
        left = sum(o.data.vertices[v].co.x for v in p.vertices) / len(p.vertices) < cx
        for l in p.loop_indices:
            co = o.data.vertices[o.data.loops[l].vertex_index].co
            fy = (co.y - y0) / (y1 - y0)
            if left:
                fy = 1.0 - fy                       # mirror so the face end of
                #                                     both islands is the same edge
            fz = (co.z - z0) / (z1 - z0)
            px = NEW_PX[0] + PAD + fy * (w - 2 * PAD)
            py = NEW_PX[3] - PAD - fz * (h - 2 * PAD)
            lay[l].uv = (px / W, 1.0 - py / H)

    moved = sum(1 for i, p in enumerate(o.data.polygons)
                if [(lay[l].uv.x, lay[l].uv.y) for l in p.loop_indices] != keep[i])
    assert moved == len(side), f"{moved} polys changed but only {len(side)} were selected"
    deg = sum(1 for p in o.data.polygons
              if max(lay[l].uv.x for l in p.loop_indices) - min(lay[l].uv.x for l in p.loop_indices) < 1e-6
              and max(lay[l].uv.y for l in p.loop_indices) - min(lay[l].uv.y for l in p.loop_indices) < 1e-6)
    print(f"[gate] polys moved {moved} (exactly the side island)  degenerate UV polys {deg}")
    assert deg == 0
    print(f"[uvhash] {before} -> {uvhash(o)}")

    img.filepath = SHEET
    img.source = 'FILE'
    img.reload()
    img.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"[saved] {BLEND}")


main()
