"""HUMAN EMPIRE spearman: put the painted BODY-SKINS art on his exposed skin.

WHAT WAS WRONG
--------------
`paint_human_arm_islands.py` filled his forearm/hand and neck islands with
`base_colour * sin(pi*u)^0.6` -- one flat tone times a gradient.  Measured on the
shipped sheet the arm island ran p95/p5 = 1.94:1 with 613 unique colours across
4224 px, i.e. a smooth ramp with no internal structure.  That is exactly
psx-npc-pipeline FAILURE MODE 8, "a texture that is a solid colour plus noise
reads as a grey mannequin".

WHAT THIS DOES
--------------
Re-fills the SAME two rects with the master's painted §1 HUMAN SKIN art:
    ARM_PX  (40,700)-(136,744)   <- HUMAN/ARM_HAND/v<row>   folded cylindrically
    NECK_PX (150,700)-(182,724)  <- HUMAN/TORSO_FRONT/v<row> neck rows, folded

NO UV CHANGES.  That is deliberate and it is the whole reason this is cheap:
`he_spearman_body` is copied into the horde, lizardmen, undead and goblin blends
as a scale reference, so any UV edit here has to be pushed to four other files
(`sync_uv.py`) -- one of which belongs to another agent today.  Repainting texels
under an unchanged wrap improves every copy at once and cannot desync anything.

The tone row is CHOSEN BY MEASUREMENT against this unit's own face cell
(TONE-MATCH LAW), not picked by eye, and the finished strips are gain-matched to
that tone so the delta lands under 1 per channel.

Run:
  blender -b --factory-startup --python tools/blender/units/apply_skin_human.py
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skin_lib as S                                             # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SHEET = os.path.join(ROOT, r"assets\textures\units\human_units_sheet.png")
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OB = "he_spearman_body"

FACE_PX = (49, 591, 76, 622)          # the face cell this unit samples
ARM_PX = (40, 700, 136, 744)          # 96 x 44  forearm+hand cylinder, elbow at top
NECK_PX = (150, 700, 182, 724)        # 32 x 24  neck cylinder, jaw at top

# --- measured on he_spearman_body (probe: 216 arm loops, 32 neck loops) ------
# strip x40 sits +10 deg from +Z (top of the limb), x88 at 165 deg (underside),
# and dy(outboard) is +Y = BACK over x40..88.  So the ring runs
# top -> back -> bottom -> front -> top:  front is at u = 0.75, top at u = 0.
ARM_FRONT_AT, ARM_TOP_AT = 0.75, 0.0
# wrist: forearm loops stop at |x| 0.5362, hand loops start at 0.6446, and the
# island maps v = 1 - (|x|-0.3975)/0.4081 -- so the wrist sits 0.496 down the strip.
ARM_WRIST_F = 0.496
# neck ring: x152 faces +Y (back), x167 faces -Y (front)
NECK_FRONT_AT = 0.53
# the neck spans z 1.5112..1.5599; the torso cell's neck+clavicle is its top 10.5%
NECK_SRC_F = 0.105


def wrist_fraction(cell):
    """Where the hand starts in a painted ARM & HAND cell, by lit width.
    Measured, not assumed: the cell's own wrist has to land on the model's."""
    L = cell.mean(2)
    w = np.array([max(1, int((L[j] > 28).sum())) for j in range(L.shape[0])])
    fore = np.median(w[: int(0.45 * len(w))])
    for j in range(int(0.35 * len(w)), len(w)):
        if w[j] > 1.10 * fore:
            return j / (len(w) - 1.0)
    return 0.55


def pick_row(sheet_rgb, face):
    """The §1 tone row closest to this unit's face cell, by max channel delta."""
    best = None
    for v in range(1, 7):
        mu = S.skin_mean(S.cell(f"HUMAN/ARM_HAND/v{v}"))
        d = float(np.abs(mu - face).max())
        print(f"  row v{v}: ARM_HAND mean {tuple(mu.round(1))}  max delta {d:6.2f}")
        if best is None or d < best[1]:
            best = (v, d)
    return best


def main():
    im = Image.open(SHEET)
    mode = im.mode
    a = np.asarray(im.convert("RGBA")).astype(np.float64).copy()
    face, n = S.face_tone(a[:, :, :3], FACE_PX)
    print(f"[face] cell {FACE_PX} skin tone {tuple(face.round(1))} (n={n})")

    before_arm = a[ARM_PX[1]:ARM_PX[3], ARM_PX[0]:ARM_PX[2], :3].copy()
    S.report("before arm island", before_arm, face)
    print(f"[before] unique colours in the arm island: "
          f"{len(np.unique(before_arm.reshape(-1,3).astype(np.uint8), axis=0))}")

    row, delta = pick_row(a[:, :, :3], face)
    print(f"[row] §1 HUMAN SKIN row v{row} chosen (max channel delta {delta:.2f})")

    arm_cell = S.cell(f"HUMAN/ARM_HAND/v{row}")
    src_wrist = wrist_fraction(arm_cell)
    print(f"[arm] cell {S.cell_rect(f'HUMAN/ARM_HAND/v{row}')} "
          f"{arm_cell.shape[1]}x{arm_cell.shape[0]}, wrist at {src_wrist:.3f} of the cell "
          f"-> {ARM_WRIST_F:.3f} of the strip")
    arm = S.cylinder_strip(
        arm_cell, (ARM_PX[2] - ARM_PX[0], ARM_PX[3] - ARM_PX[1]),
        v_breaks=[(0.0, 0.0), (src_wrist, ARM_WRIST_F), (1.0, 1.0)],
        lambert=0.14, front_at=ARM_FRONT_AT, top_at=ARM_TOP_AT)
    arm, g = S.tone_match(arm, face)
    print(f"[arm] tone gain {tuple(g.round(3))}")
    S.report("after arm island", arm, face)

    torso = S.cell(f"HUMAN/TORSO_FRONT/v{row}")
    neck = S.cylinder_strip(
        torso, (NECK_PX[2] - NECK_PX[0], NECK_PX[3] - NECK_PX[1]),
        v_breaks=[(0.0, 0.0), (NECK_SRC_F, 1.0)],
        lambert=0.12, front_at=NECK_FRONT_AT, top_at=NECK_FRONT_AT)
    neck, gn = S.tone_match(neck, face)
    S.report("after neck island", neck, face)

    S.paste(a, ARM_PX, arm)
    S.paste(a, NECK_PX, neck)

    assert np.abs(S.skin_mean(arm) - face).max() < 2.0, "TONE-MATCH LAW: arm off the face tone"
    assert np.abs(S.skin_mean(neck) - face).max() < 2.0, "TONE-MATCH LAW: neck off the face tone"
    assert S.contrast(arm) > 2.4, "arm island is still flat -- FAILURE MODE 8"

    out = Image.fromarray(a.astype(np.uint8)).convert(mode)
    out.save(SHEET, optimize=True)
    print(f"[sheet] {SHEET} {os.path.getsize(SHEET)/1024:.0f} KB  mode={mode}")

    # ---- repack into the blend; the packed image is what renders -----------
    import bpy
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    img = bpy.data.images["human_units_sheet"]
    img.filepath = SHEET
    img.source = 'FILE'
    img.reload()
    img.pack()
    assert tuple(img.size) == (1228, 819), f"packed image is {tuple(img.size)}"
    body = bpy.data.objects[OB]
    lay = body.data.uv_layers[0].data
    deg = sum(1 for p in body.data.polygons
              if max(lay[l].uv.x for l in p.loop_indices) - min(lay[l].uv.x for l in p.loop_indices) < 1e-6
              and max(lay[l].uv.y for l in p.loop_indices) - min(lay[l].uv.y for l in p.loop_indices) < 1e-6)
    print(f"[gate] degenerate UV polys {deg}")
    assert deg == 0
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"[saved] {BLEND}")


main()
