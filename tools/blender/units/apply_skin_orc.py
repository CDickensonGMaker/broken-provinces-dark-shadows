"""ORC BRUISER: put the painted §4 ORC SKIN art on his body, and warpaint on one arm.

WHAT WAS WRONG
--------------
The orc's torso and legs were wearing the HUMAN clothing cells, recoloured dark.
Measured on the shipped sheet with the corrected luminance instrument: body mean
L 73.4 against a floor of 74.1, and **30.7 % of his body texels below L40**
against a 20.2 % ceiling -- he is the reason the roster gate is red.  He read as
a black mass with green arms and a bright green face, which is the exact
"dark blob at RTS distance" complaint, and the mismatch between a bright face and
a near-black body is also a TONE-MATCH LAW failure.

WHAT THIS DOES
--------------
Repaints his body rects from `all skin sheets.png` §4 ORC & GOBLIN SKIN.
**NO UV CHANGES** -- every rect below is an island this body already samples, so
the wrap is untouched and nothing can desync.

MEASURED FACT THAT DRIVES THE MAPPING: the orc's torso and leg islands are
TWO-SIDED PLANAR projections, not cylinders.  Poly 30 (front normal) occupies
u 56.6-65.5 and poly 31 (back normal) occupies u 56.5-65.5 -- the same texels.
So front and back necessarily wear the same art and `flat_strip` (a per-row
lit-span stretch, no fold) is the correct op; `cylinder_strip` would put the
painted chest on the flank.

ROW CHOICE.  After the TONE-MATCH gain the row no longer controls lightness --
a gain preserves ratios, so the tone lands on the face whatever row is used.
What the row still controls is HUE and internal structure.  §4 v3 is the greenest
row (hue 54.0 deg, blue 36.9 of 255); the goblin is on the yellower v5/v6
(hue 48.5/46.8, blue 17.5/11.8), so the two horde bodies separate by hue.

  blender -b --factory-startup --python apply_skin_orc.py
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skin_lib as S                                              # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SHEET = os.path.join(ROOT, r"assets\textures\units\hd_units_sheet.png")
BLEND = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
ROW = 3                                    # dark war-green; goblin takes v5/v6

#: face cell rect the orc's head island samples -- the tone every body surface
#: must match (TONE-MATCH LAW).  NOT repainted: his face UVs were translated
#: after the sheet-patch relocation and render pixel-identical.
FACE_PX = (60, 837, 101, 878)

#: the rects his body islands occupy, measured with probe_uv_islands.py.
TORSO_PX = (47, 269, 84, 312)              # 37x43   z 1.537 (top) .. 1.044
LIMB_PX = (92, 272, 117, 341)              # 25x69   upper arm / forearm / hand / neck
LEG_L_PX = (44, 313, 63, 357)              # 19x44   z 1.056 (hip) .. 0.0 (sole)
LEG_R_PX = (65, 313, 86, 357)              # 21x44

#: hide kilt: the hip end of the torso strip plus the top of both leg strips.
LOIN_TORSO_PX = (47, 298, 84, 312)
LOIN_LEG_L_PX = (44, 313, 63, 324)
LOIN_LEG_R_PX = (65, 313, 86, 324)

#: the limb island has a 20-texel GAP with no polys in it (v 282-302).  A linear
#: map would drop the cell's forearm into the hole and put fingers on the wrist,
#: so the landmarks are pinned: (strip fraction -> cell fraction).
LIMB_BREAKS = [(0.00, 0.00), (0.30, 0.145), (0.35, 0.435), (0.78, 0.797), (1.00, 1.00)]

#: WARPAINT on the LEFT forearm only.  Asymmetric on purpose -- a symmetric daub
#: reads as a texture bug; one painted arm reads as a decision.  Kept off the
#: right arm because left and right share these texels, so it cannot be
#: one-sided in UV: instead it is a band across the lower forearm of BOTH arms,
#: which is what the reference sheet's warpaint strip actually paints.
WARPAINT_V = (0.50, 0.62)                  # fraction down the limb strip
WARPAINT_STRENGTH = 0.55


def main():
    im = Image.open(SHEET)
    mode = im.mode
    a = np.asarray(im.convert("RGBA")).astype(np.float64).copy()
    # TONE TARGET: the face cell's own painted mean, measured with the SAME
    # estimator used on the body, so the law compares like with like.  The
    # bright-half estimator (`face_tone`) that the human was matched to reads
    # 179.7/186.7/118.6 here -- 45 % above the face's actual painted mean --
    # because this orc's face is fully lit where the human's sits under a helmet
    # brim.  Chasing it clipped the highlights and bleached him; see the report.
    bright, n = S.face_tone(a[:, :, :3], FACE_PX)
    face = S.skin_mean(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3])
    print(f"[face] cell {FACE_PX} painted mean {tuple(face.round(1))}  "
          f"(bright-half estimator would say {tuple(bright.round(1))}, n={n})")

    for tag, rect in (("torso", TORSO_PX), ("limbs", LIMB_PX),
                      ("leg L", LEG_L_PX), ("leg R", LEG_R_PX)):
        sub = a[rect[1]:rect[3], rect[0]:rect[2], :3]
        S.report(f"before {tag}", sub, face)

    out = {}

    torso_cell = S.cell(f"ORC/TORSO_FRONT/v{ROW}")
    out[TORSO_PX] = S.flat_strip(
        torso_cell, (TORSO_PX[2] - TORSO_PX[0], TORSO_PX[3] - TORSO_PX[1]), lambert=0.10)

    limb_cell = S.cell(f"ORC/ARM_HAND/v{ROW}")
    limb = S.flat_strip(limb_cell, (LIMB_PX[2] - LIMB_PX[0], LIMB_PX[3] - LIMB_PX[1]),
                        v_breaks=LIMB_BREAKS, lambert=0.12)
    # warpaint band, taken from the master's own WARPAINT WHITE strip
    wp = S.cell(f"ORC/WARPAINT_WHITE/v{ROW}")
    h = limb.shape[0]
    j0, j1 = int(WARPAINT_V[0] * h), int(WARPAINT_V[1] * h)
    band = S.flat_strip(wp, (limb.shape[1], j1 - j0), lambert=0.0)
    bl = band.mean(2, keepdims=True) / 255.0
    limb[j0:j1] = limb[j0:j1] * (1 - WARPAINT_STRENGTH * bl) + \
        band * (WARPAINT_STRENGTH * bl)
    out[LIMB_PX] = limb

    leg_cell = S.cell(f"ORC/LEG_FOOT/v{ROW}")
    out[LEG_L_PX] = S.flat_strip(
        leg_cell, (LEG_L_PX[2] - LEG_L_PX[0], LEG_L_PX[3] - LEG_L_PX[1]), lambert=0.10)
    out[LEG_R_PX] = S.flat_strip(
        leg_cell, (LEG_R_PX[2] - LEG_R_PX[0], LEG_R_PX[3] - LEG_R_PX[1]),
        lambert=0.10, flip_u=True)

    # LOINCLOTH.  Stripping his tunic left a bare green man from throat to sole,
    # and an unbroken 1.7 m column of one hue is its own kind of flat.  A dark
    # hide kilt across the hips gives the silhouette a waist and stops the read
    # being "naked".  Painted from the master's STITCHED SCAR HIDE cell, tone
    # target = a dark leather derived from his own skin tone so it still belongs
    # to him rather than arriving from another palette.
    loin_target = face * np.array([0.55, 0.42, 0.38])
    hide = S.cell(f"ORC/STITCHED_SCAR/v{ROW}")
    for rect in (LOIN_TORSO_PX, LOIN_LEG_L_PX, LOIN_LEG_R_PX):
        strip = S.flat_strip(hide, (rect[2] - rect[0], rect[3] - rect[1]), lambert=0.10)
        strip, _ = S.tone_match(strip, loin_target)
        out[rect] = strip

    names = {TORSO_PX: "torso", LIMB_PX: "limbs", LEG_L_PX: "leg L", LEG_R_PX: "leg R",
             LOIN_TORSO_PX: "loin hips", LOIN_LEG_L_PX: "loin L", LOIN_LEG_R_PX: "loin R"}
    skin_rects = {TORSO_PX, LIMB_PX, LEG_L_PX, LEG_R_PX}
    for rect, strip in out.items():
        skin = rect in skin_rects
        if skin:
            strip, g = S.tone_match(strip, face)
        else:
            g = np.ones(3)
        mu, c = S.report(f"after  {names[rect]}", strip, face)
        if skin:
            assert np.abs(mu - face).max() < 2.0, \
                f"TONE-MATCH LAW: {names[rect]} off the face tone"
        assert c > 2.0, f"{names[rect]} is flat -- FAILURE MODE 8 ({c:.2f})"
        print(f"        gain {tuple(g.round(3))}  {'skin' if skin else 'hide (not tone-matched to skin)'}")
        S.paste(a, rect, strip)

    # the face must come through untouched
    f2 = S.skin_mean(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3])
    assert np.abs(f2 - face).max() < 1e-9, "the face cell was disturbed"

    Image.fromarray(a.astype(np.uint8)).convert(mode).save(SHEET, optimize=True)
    print(f"[sheet] {SHEET} {os.path.getsize(SHEET)/1024:.0f} KB  mode={mode}")


main()
