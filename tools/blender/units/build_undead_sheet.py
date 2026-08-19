"""Compose the COMPACT undead unit atlas from the master skin sheets.

Caleb, 2026-08-18: *"we should be using the skin sheet for the skeletons and stuff."*

He is right and it was a measured defect.  The undead bodies took their body texels
from the CLOTHING sheet (`undead specific.png` garment sets) and measured a body-texel
contrast of **2.29:1** against the bone reference's >=5:1 (skeleton-and-gore-craft §7).
Clothing cells cannot produce bone structure; only painted bone can.

This script builds `assets/textures/units/ud_units_sheet.png` as a **256x256** atlas
holding ONLY the cells the two undead bodies actually sample:

  * `all skin sheets.png` §3 UNDEAD BONE & ROT, **colourway ROW 5** (measured: row 5
    has the highest ribcage-front contrast of the six rows, 14.10:1) --
    RIBCAGE FRONT / RIBCAGE BACK / PELVIS / SKULL CAP / LIMB BONES ARM / LIMB BONES LEG
    / AGED IVORY / GREYED BONE / the three ROTTING FLESH cells.
  * `all skin sheets.png` §1 HUMAN SKIN row 5 -- torso front/back, arm+hand, leg+foot,
    for the revenant's *merely dead* (not rotted) flesh.
  * The **approved skull face** and one garment set, taken from the unit's OWN
    `ud_units_sheet.png.orig` and passed through the exact `lift_unit_sheets.py`
    curve, so the face that has already been approved is preserved bit-for-bit.

TWO LAWS ARE LOAD-BEARING HERE, both paid for on 2026-08-18:

1. **Never source pixels from a master to patch a unit copy.**  The unit sheets were
   re-composited, so a master crop lands on the wrong cell -- that is how sheet legend
   text ("41280", "SI") got rendered across the orc's and the skeleton's chests.  The
   face and garment crops therefore come from `<sheet>.orig`, never from
   `undead specific.png`, and this script refuses to run without that `.orig`.
   Cells that are *new art* (the bone and skin cells) legitimately come from the
   `all skin sheets.png` master because they are being placed at coordinates this
   script itself chooses -- there is no pre-existing mapping to disagree with.

2. **The masters in `D:\\Projects\\Asset COllector\\` are read-only.**  Nothing here
   opens them for writing.

Output alongside the PNG: `ud_units_atlas.json`, the cell rect table that
`build_unit.py -- retexture` maps regions onto.  The sheet and the mapping are
generated from one source of truth so they cannot drift apart.

    python build_undead_sheet.py            (plain CPython + Pillow; no Blender)
"""
import json
import os

import numpy as np
from PIL import Image

MASTER = r"D:\Projects\Asset COllector\all skin sheets.png"
UNITS = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units"
SHEET = os.path.join(UNITS, "ud_units_sheet.png")
ORIG = SHEET + ".orig"
ATLAS_JSON = os.path.join(UNITS, "ud_units_atlas.json")

SIZE = 256

#: the curve `lift_unit_sheets.py` applied to the whole undead sheet.  The approved
#: face was judged THROUGH it, so anything lifted out of `.orig` must use it exactly.
ORIG_LIFT, ORIG_GAMMA = 0.10, 0.70

#: Bone cells arrive as pale bone floating on near-black.  Raw, they measure
#: mean ~50 and would drop the body far below the human benchmark (152).  The
#: cavity floor is the contrast lever and it is TIGHT in both directions:
#:   contrast = (p95/255 + .05) / (p5/255 + .05) >= 5   ->  cavity <= L36 at p95 219
#:   "frac of body texels below L40 <= 0.15"            ->  cavity must not be everywhere
#: so the bone is lifted hard into the pale and the cavity is floored just under
#: the gate, giving a KayKit-register value structure (skill §7) instead of a
#: flat fill (FAILURE MODE 7).
#:
#: MEASURED FAILURE, first attempt: a plain lift(0.115, gamma 0.52) took the ribcage
#: cell's dark fraction from 0.52 to 0.08 -- the gamma pulled every rib GAP up into
#: the midtones along with the bone.  The body then measured mean 186.9 and contrast
#: **1.99:1**, i.e. paler than before and no more legible: a pale slab with faint
#: markings, which is exactly the grey-mannequin failure the law exists to stop.
#: A single gamma cannot do this job, because bone and cavity must move in OPPOSITE
#: directions.  Hence the KNEE below.
BONE_KNEE = 0.18          # source level that separates cavity from bone
BONE_CAV = (0.112, 0.140)   # cavity output range -> L 29..36
BONE_BONE_GAMMA = 0.46     # bone above the knee, lifted hard into the pale
ROT_LIFT, ROT_GAMMA = 0.10, 0.62
SKIN_LIFT, SKIN_GAMMA = 0.10, 0.60

#: (src rect on the named source, dest rect on the atlas), all in PIXELS,
#: PIL top-left origin, inclusive-exclusive like PIL's crop.
#: MASTER rects are §3/§1 **row 5** and were measured, not guessed --
#: content bounding boxes at luminance > 45, not the printed cell borders.
CELLS = {
    # ---- §3 UNDEAD BONE & ROT, row 5 ------------------------------- bone ----
    "RIBCAGE_FRONT": dict(src="master", rect=(652, 402, 694, 469), dst=(2, 2), curve="bone"),
    "RIBCAGE_BACK":  dict(src="master", rect=(706, 398, 738, 472), dst=(48, 2), curve="bone"),
    "PELVIS":        dict(src="master", rect=(746, 410, 776, 468), dst=(84, 2), curve="bone"),
    "SKULL_CAP":     dict(src="master", rect=(781, 413, 813, 460), dst=(118, 2), curve="bone"),
    # Limb cells are cropped to the SHAFT, not to the printed cell.  Measured column
    # means across the arm cell run 5, 18, 55 ... 30, 15: the outer columns are the
    # black backdrop the bone was painted on.  A limb poly's circumference is
    # normalised across the full cell width, so leaving those columns in wraps pure
    # black around the upper arm -- it rendered as a broad dark band through both
    # deltoids and read as a hole rather than as bone.  Keep columns with mean >= 45.
    "ARM_BONE":      dict(src="master", rect=(602, 404, 612, 471), dst=(154, 2), curve="bone"),
    "LEG_BONE":      dict(src="master", rect=(628, 404, 639, 468), dst=(171, 2), curve="bone"),
    "IVORY":         dict(src="master", rect=(495, 400, 529, 471), dst=(189, 2), curve="bone"),
    "GREY_BONE":     dict(src="master", rect=(532, 400, 566, 471), dst=(2, 80), curve="bone"),
    # ---- §3 ROTTING FLESH (EXPOSED), row 5 -------------------------- rot ----
    "ROT_BROWN":     dict(src="master", rect=(820, 402, 849, 468), dst=(40, 80), curve="rot"),
    "ROT_PALE":      dict(src="master", rect=(853, 402, 880, 471), dst=(73, 80), curve="rot"),
    "ROT_PURPLE":    dict(src="master", rect=(886, 402, 909, 471), dst=(104, 80), curve="rot"),
    # ---- §1 HUMAN SKIN, row 5 -- the revenant's merely-dead flesh --- skin ----
    "SKIN_TORSO_F":  dict(src="master", rect=(20, 398, 81, 469), dst=(131, 80), curve="skin"),
    "SKIN_TORSO_B":  dict(src="master", rect=(83, 398, 133, 469), dst=(196, 80), curve="skin"),
    "SKIN_ARM":      dict(src="master", rect=(146, 398, 171, 469), dst=(2, 156), curve="skin"),
    "SKIN_LEG":      dict(src="master", rect=(188, 398, 221, 469), dst=(31, 156), curve="skin"),
    # ---- the unit's OWN approved cells ------------------------------ orig ----
    "FACE":          dict(src="orig", rect=(50, 588, 75, 625), dst=(68, 156), curve="orig"),
    # right edge trimmed to x=88: x 88-93 carries sheet LEGEND TEXT, and legend text
    # rendered across the orc's and skeleton's chests once already.
    "GARMENT":       dict(src="orig", rect=(38, 268, 88, 359), dst=(97, 156), curve="orig"),
}

CURVES = {"bone": None, "rot": (ROT_LIFT, ROT_GAMMA),
          "skin": (SKIN_LIFT, SKIN_GAMMA), "orig": (ORIG_LIFT, ORIG_GAMMA)}


def apply_curve(a, params):
    """`params` None  -> the BONE KNEE (below).
       `params` (lift, gamma) -> n' = lift + (1-lift) * n**gamma, the house curve
       from `lift_unit_sheets.py`: a floor under the blacks plus a midtone raise
       that leaves white at white.

    THE BONE KNEE.  Bone reads by VALUE STRUCTURE -- pale shaft, dark score line,
    knobby joint (skeleton-and-gore-craft section 7).  So the two populations in a
    ribcage cell are driven APART, not together:

        source < BONE_KNEE   ->  compressed into BONE_CAV, a narrow dark band
        source >= BONE_KNEE  ->  gamma-lifted from BONE_CAV[1] up to full white

    The cavity band sits just under L40 on purpose.  That is the only place it can
    sit: contrast >= 5:1 at p95 ~220 needs the 5th percentile at or below L34, and
    the "frac below L40" complaint that started the lift work needs the dark to be
    a minority of the FIGURE.  Cavity dark, cavity small, bone bright.

    Luminance drives the split but the scale is applied per channel, so the bone
    keeps its ivory/greyed hue instead of turning into a grey ramp."""
    out = a.astype(np.float64).copy()
    n = np.clip(out[..., :3] / 255.0, 0, 1)
    if params is not None:
        lift, gamma = params
        out[..., :3] = 255.0 * (lift + (1.0 - lift) * n ** gamma)
        return np.clip(out, 0, 255)
    y = (n @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    lo, hi = BONE_CAV
    dark = lo + (hi - lo) * np.clip(y / BONE_KNEE, 0, 1)
    t = np.clip((y - BONE_KNEE) / (1.0 - BONE_KNEE), 0, 1)
    bright = hi + (1.0 - hi) * t ** BONE_BONE_GAMMA
    target = np.where(y < BONE_KNEE, dark, bright)
    # Scale each channel about the pixel's own luminance so hue survives.  Pure
    # black has no hue to preserve and would divide by zero, so below y=0.02 the
    # output is the neutral cavity tone directly -- that is where the floor lives.
    scaled = 255.0 * n * (target / np.maximum(y, 1e-6))
    out[..., :3] = np.where(y < 0.02, 255.0 * target, scaled)
    return np.clip(out, 0, 255)


def lum(a):
    x = a[..., :3].astype(np.float64)
    return x @ np.array([0.2126, 0.7152, 0.0722])


def main():
    assert os.path.exists(ORIG), (
        f"{ORIG} missing.  A unit sheet's provenance is its OWN .orig, never the "
        f"Asset COllector master -- restoring from a master shifted every cell and "
        f"painted sheet legend text across the orc's and skeleton's chests on "
        f"2026-08-18.  Recover it from the packed image inside REVIEW_LINEUP.blend.")

    master = np.asarray(Image.open(MASTER).convert("RGBA")).astype(np.float64)
    orig = np.asarray(Image.open(ORIG).convert("RGBA")).astype(np.float64)
    srcs = {"master": master, "orig": orig}

    atlas = np.zeros((SIZE, SIZE, 4), np.float64)
    atlas[..., 3] = 255.0
    table = {}
    for name, c in CELLS.items():
        x0, y0, x1, y1 = c["rect"]
        crop = srcs[c["src"]][y0:y1, x0:x1]
        crop = apply_curve(crop, CURVES[c["curve"]])
        dx, dy = c["dst"]
        h, w = crop.shape[:2]
        assert dx + w <= SIZE and dy + h <= SIZE, f"{name} overflows the atlas"
        assert not atlas[dy:dy + h, dx:dx + w, :3].any(), f"{name} overlaps a placed cell"
        atlas[dy:dy + h, dx:dx + w] = crop
        table[name] = [dx, dy, dx + w, dy + h]
        L = lum(crop)
        print(f"  {name:14s} {w:3d}x{h:<3d} -> {table[name]}  "
              f"meanL {L.mean():5.1f}  p5 {np.percentile(L, 5):5.1f}  "
              f"p95 {np.percentile(L, 95):5.1f}  frac<40 {float((L < 40).mean()):.2f}")

    Image.fromarray(atlas.astype(np.uint8)).save(SHEET, optimize=True)
    with open(ATLAS_JSON, "w") as f:
        json.dump(dict(image="ud_units_sheet.png", size=[SIZE, SIZE], cells=table,
                       source_row=5, note="see build_undead_sheet.py"), f, indent=1)
    print(f"\n  wrote {SHEET}  {SIZE}x{SIZE}  {os.path.getsize(SHEET)/1024:.1f} KB")
    print(f"  wrote {ATLAS_JSON}")

    face = lum(apply_curve(orig[588:625, 50:75], (ORIG_LIFT, ORIG_GAMMA)))
    print(f"  FACE cell mean L {face.mean():.1f} -- the tone-match anchor")


if __name__ == "__main__":
    main()
