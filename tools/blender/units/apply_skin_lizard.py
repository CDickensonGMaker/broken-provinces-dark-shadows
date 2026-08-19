"""LIZARDMAN SPEARMAN: scale hide from §2 LIZARD MEN SCALE HIDE.

WHAT WAS WRONG.  His body wore recoloured human clothing cells -- smooth, with
no scale structure at all.  A lizardman whose hide has no rows reads as a green
man, and 15.1 % of his body texels sat below L40 (ceiling 20.2 %) with a mean of
88.6 -- passable but structureless.  Structure, not brightness, was the defect
(the same conclusion the undead pass reached about the ribcage).

WHAT THIS DOES.  Repaints his existing islands -- **no UV changes** -- with:

  DORSAL SCALES   back, flanks, arms, legs, snout top and sides
  BELLY PLATES    throat/chest/abdomen, snout underside, tail underside
  TAIL STRIP      tail top and sides

The belly plates are the point of the exercise: they are what makes a snout and
a tail read in profile, which is the silhouette an RTS actually shows.

COLOURWAY: **v6, the olive/earth family.**  Chosen by measurement, not taste --
his approved head cell sits at (113.3, 104.4, 81.3), and v6 is the §2 row whose
hue is nearest it, so the TONE-MATCH gain barely has to bend the palette
(gain ~1.8, versus ~2.2 with a blue shift for the teal v3).  The head was just
fixed and is not touched.

COUNTERSHADING.  Dorsal is matched to 0.88x the face tone and belly to 1.12x, so
the two read as top and underside of one animal rather than as two materials.
Both are reported against the face tone so the spread is visible, and the
area-weighted body still lands on it.

MEASURED LAYOUTS THAT DRIVE THIS (probe_uv_islands / probe_island_layout):
  * torso island: u 11-17 is the FLANK (poly 32, left-facing normal), u 17-30
    carries front AND back on the same texels (poly 30 front, poly 31 back) --
    a two-sided planar projection, so `flat_strip`, never a cylinder fold.
  * tail: a genuine 5-column x 4-row cylinder.  Column normals put the underside
    at u 225-234 (and the odd split-off island at u 176-186), the sides at
    234-239 and the top at 239-248.
  * snout: three horizontal bands -- sides v 830-852, top v 854-872, underside
    v 874-892, plus a 20x10 nose patch at (489,835).

  blender -b --factory-startup --python apply_skin_lizard.py
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skin_lib as S                                              # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SHEET = os.path.join(ROOT, r"assets\textures\units\lz_units_sheet.png")
ROW = 6
FACE_PX = (340, 829, 400, 892)          # approved head island -- READ ONLY
DORSAL_F, BELLY_F = 0.88, 1.12          # countershading around the face tone

#: (rect, cell, which tone) -- every rect is an island this body already samples.
JOBS = [
    ((11, 828,  17, 902), "DORSAL_SCALES", "d", "torso flank"),
    ((17, 828,  31, 902), "BELLY_PLATES",  "b", "torso front/back"),
    ((58, 828,  99, 902), "DORSAL_SCALES", "d", "legs + feet"),
    ((106, 828, 158, 903), "DORSAL_SCALES", "d", "arms + hands + neck"),
    # snout
    ((403, 829, 486, 853), "DORSAL_SCALES", "d", "snout sides"),
    ((403, 853, 486, 873), "DORSAL_SCALES", "d", "snout top"),
    ((403, 873, 486, 893), "BELLY_PLATES",  "b", "snout underside"),
    ((488, 834, 508, 846), "BELLY_PLATES",  "b", "snout front"),
    # tail: 5 columns around the tube, 4 segments along it
    ((225, 828, 234, 903), "BELLY_PLATES",  "b", "tail underside"),
    ((176, 828, 187, 867), "BELLY_PLATES",  "b", "tail underside (split island)"),
    ((234, 828, 239, 903), "TAIL_STRIP",    "d", "tail sides"),
    ((239, 828, 249, 903), "TAIL_STRIP",    "d", "tail top"),
]


def main():
    im = Image.open(SHEET)
    mode = im.mode
    a = np.asarray(im.convert("RGBA")).astype(np.float64).copy()
    face = S.skin_mean(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3])
    print(f"[face] head cell {FACE_PX} painted mean {tuple(face.round(1))}  "
          f"contrast {S.contrast(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3]):.2f}")
    print(f"[row]  §2 colourway v{ROW} (olive/earth), nearest in hue to the head cell")

    before = {}
    for rect, _, _, tag in JOBS:
        before[tag] = S.report(f"before {tag:28s}", a[rect[1]:rect[3], rect[0]:rect[2], :3], face)

    for rect, cellname, which, tag in JOBS:
        src = S.cell(f"LIZARD/{cellname}/v{ROW}")
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        strip = S.flat_strip(src, (w, h), lambert=0.10 if which == "d" else 0.06)
        target = face * (DORSAL_F if which == "d" else BELLY_F)
        strip, g = S.tone_match(strip, target)
        mu, c = S.report(f"after  {tag:28s}", strip, face)
        assert np.abs(mu - target).max() < 2.0, f"{tag}: off its countershade target"
        assert c > 2.0, f"{tag} is flat -- FAILURE MODE 8 ({c:.2f})"
        assert c >= before[tag][1] - 0.6, \
            f"{tag}: contrast fell {before[tag][1]:.2f} -> {c:.2f}"
        print(f"        {cellname:14s} gain {tuple(g.round(3))}  rect {rect} {w}x{h}")
        S.paste(a, rect, strip)

    f2 = S.skin_mean(a[FACE_PX[1]:FACE_PX[3], FACE_PX[0]:FACE_PX[2], :3])
    assert np.abs(f2 - face).max() < 1e-9, "the approved head cell was disturbed"
    print(f"[face] untouched, still {tuple(f2.round(1))}")

    Image.fromarray(a.astype(np.uint8)).convert(mode).save(SHEET, optimize=True)
    print(f"[sheet] {SHEET} {os.path.getsize(SHEET)/1024:.0f} KB  mode={mode}")


main()
