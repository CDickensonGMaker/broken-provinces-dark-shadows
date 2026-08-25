"""Compose the TEGNAR unit atlas -- BLACK HIDE REWORK, 2026-08-24.

    blender -b --factory-startup --python build_tegnar_sheet.py -- [--apply]

Dry run by default; `--apply` is the only thing that writes.

WHY THIS SHEET WAS REBUILT FROM SCRATCH
---------------------------------------
Caleb, verbatim: *"the Tegner just looks like a bear man which isnt quite what we
want ... its a mix of a frank frazzeta beasty man, waering barbarian helmets and
cloth.  think like ultra ripped black skinned beast man that almost looks like
how the orc does but black and not green."*

The previous sheet painted **fur over the whole body** at L 84.  A pelt hides
every mass that would say "ripped", so no amount of geometry could have rescued
it.  The fur cells are gone.  Every cell below is cut from PAINTED ART on the
read-only masters and value-remapped; nothing here is drawn from nothing.

THE HARD PROBLEM, AND HOW IT IS SOLVED
--------------------------------------
The body gate wants `mean >= 74.1` and `frac-below-L40 <= 20.2 %`, measured by
`unit_lib.sheet_luminance` over the texels the BODY mesh samples (head excluded).
A flat black figure lands at L 25-35 and fails outright.

Frazetta's own answer, read off `crop_ffi_guard.png` (the standing guard in
*Egyptian Queen*, studied before a pixel was written): a near-black figure is
legible because **every muscle crown gets its own lit plane**, the separations
between them are near-black slots, and the value structure is BLOCKS, never a
gradient.  So the hide is painted as a **four-step value ladder**:

  | step  | sRGB            | L     | where it lands                            |
  |-------|-----------------|-------|-------------------------------------------|
  | deep  | (48, 42, 39)    |  43.0 | separation slots: pec split, intercostals |
  | base  | (78, 68, 62)    |  69.7 | general hide, unlit planes                |
  | crown | (128, 112,  98) | 114.4 | trap ridge, delt cap, pec shelf, flexor   |
  | sheen | (176, 158, 138) | 160.4 | 1-2 px along the top edge of each crown   |

at area shares 35 / 30 / 23 / 12 %, which is `0.35*43 + 0.30*70 + 0.23*114 +
0.12*160 = 81.5` -- **the hide alone clears the 74.1 floor**, and because the
deep step sits at L 43 the frac-below-40 comes almost entirely from the ±8
within-band spread rather than from the design.  Both numbers are printed.

The ladder is applied by **AREA RANK, not by threshold**: each pixel's percentile
within the cell decides its band, so the shares above are exact by construction
and cannot drift when the source art changes.  This is the fix for the class of
bug the old composer kept hitting -- a bisected gamma that pinned at its bound
and shipped a cell nowhere near its target.

WHERE THE MUSCLE COMES FROM
---------------------------
`all skin sheets.png` group 1, **HUMAN SKIN** -- TORSO FRONT / TORSO BACK /
ARM & HAND / LEG & FOOT, six value rows.  These are genuinely painted anatomy:
pec shelf, pec split, serratus, rectus blocks, oblique, deltoid cap, forearm
flexor belly.  **Row 3** (y 228-305) is taken because it has the widest painted
range (meanL 75.2, p5 3.1, p95 137.3) and the ladder re-keys the value anyway --
what matters is the modelling, not the source's own key.  Row 6 is darker but
carries less separation.

The ORC uses group 4 of the same painting family in green.  Taking group 1 and
driving it to warm charcoal is exactly *"almost looks like how the orc does but
black and not green"*, in the only place that can deliver it at 44 px.

CLOTH CARRIES THE BRIGHTNESS, HIDE CARRIES THE IDENTITY
-------------------------------------------------------
  * **bone-white linen** `(190,182,166)` L 172 -- `unit skin sheets humans.png`
    set 2 ROUGH LINEN cw0 (meanL 106.7, RGB 117/105/89).  Painted into the arm
    and leg cells as **binding bands**, and its own cell carries the apron.
  * **deep oxblood** `(112,44,38)` L 58 -- set 14 CULTIST WRAPS cw1 (RGB
    61/28/20), a ragged red wrap.  Dark on purpose: on `crop_tss_riders_R.png`
    the cloth carries three near-black riders by HUE and OUTLINE, not by value.
  * **bitumen-black helm** with a bright worn rim -- the HELMETS/HEADS strip.

FACE
----
`other armies textures.png`, ORC & GOBLIN 100-face atlas, cell **row 2 col 6** --
the heaviest brow, broadest jaw and most restrained tusks on the grid.  Driven to
warm charcoal by the same ladder.

**The face cell is cut to the HEAD ISLAND'S OWN ASPECT (0.558 w/h), measured off
the mesh, not to a grid the master does not have.**  This is the defect that got
a face rejected on 8/18 -- a square face painting dropped into a 1.56-aspect cell
is squeezed 2.8x on the model and reads as a mask.  `build_tegnar.py` re-measures
the island and asserts against `atlas["face_island_aspect"]`.

MASTERS ARE READ-ONLY.
"""
import json
import os
import sys

sys.path.insert(0, r"D:\Projects\BP_RTS_Dark_Shadows\tools\blender\pylibs")
from PIL import Image                                            # noqa: E402

SKINS = r"D:\Projects\Asset COllector\all skin sheets.png"
CLOTH = r"D:\Projects\Asset COllector\unit skin sheets humans.png"
OTHER = r"D:\Projects\Asset COllector\other armies textures.png"
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
UNITS = os.path.join(ROOT, r"assets\textures\units")
SHEET = os.path.join(UNITS, "tg_units_sheet.png")
ATLAS_JSON = os.path.join(UNITS, "tg_units_atlas.json")

SIZE = 256

#: The head's FRONT-facing polygon group projects (x, z) with du 0.1227 m and
#: dv 0.2198 m -- measured on `he_spearman_body`, which is the Tegnar's body
#: verbatim.  Any FACE cell must carry this aspect or the painting is squeezed.
FACE_ISLAND_ASPECT = 0.558

#: where the painted face's TOP row lands in the FACE cell, as a fraction of the
#: cell height.  Solved, not chosen: the geometry's eye slot is the gap between
#: the brow shelf's lower lip (z 1.7060) and the muzzle bridge (z 1.6820), centre
#: z 1.6940, which is 0.5746 up the head's front island (z 1.5677..1.7875) and so
#: row (1-0.5746) x 54 = 23.0 from the cell top.  The orc-face painting carries
#: its own eyes 0.41 down its own height.  top = 23.0 - 0.41 x face_rows.
#: `build_tegnar.py` re-derives the mouth line from the rows this build records in
#: the atlas, so the two files cannot drift apart.
FACE_EYE_ROW = 23.0
FACE_PAINT_EYE_FRAC = 0.41

# --- measured source rects (PIL top-left, x0,y0,x1,y1) ---------------------- #
SRC = {
    # all skin sheets.png -- group 1 HUMAN SKIN, value row 3
    "TORSO_F":  (SKINS, (36, 228, 85, 305)),
    "TORSO_B":  (SKINS, (87, 228, 134, 305)),
    "ARM":      (SKINS, (146, 228, 170, 305)),
    "LEG":      (SKINS, (186, 228, 215, 305)),
    # the shaggy grey pelt, kept for ONE job only: the yoke's fur fringe
    "PELT":     (SKINS, (312, 639, 360, 772)),
    # unit skin sheets humans.png.  Every rect below is a SUB-crop of a printed
    # cell, chosen by looking at the art at 6x, not by taking the cell whole:
    "LINEN":    (CLOTH, (660, 44, 698, 74)),       # set 2 ROUGH LINEN cw0, mid-body
                                                   # weave ONLY -- the printed cell
                                                   # includes a collar and lacing that
                                                   # read as a shirt, not an apron
    "OXBLOOD":  (CLOTH, (710, 390, 750, 450)),     # set 14 CULTIST WRAPS cw1, the
                                                   # ragged diagonal drape.  (The first
                                                   # rect written here was set13 --
                                                   # MERCHANT COAT, gold embroidery --
                                                   # because the row offsets were taken
                                                   # from the wrong x block.  Caught by
                                                   # LOOKING at the composed sheet.)
    "HELMSRC":  (CLOTH, (91, 504, 115, 522)),      # HELMETS/HEADS strip, CROWN BAND
                                                   # only.  Every helmet on that strip
                                                   # has a nasal and a painted face; the
                                                   # Tegnar helm has neither (brief 5:
                                                   # "the face is fully open on every
                                                   # cover without exception"), so only
                                                   # the riveted dome is taken.
    # other armies textures.png -- ORC & GOBLIN face atlas.
    #
    # THE RECT WAS MIS-REGISTERED BY SEVEN PIXELS AND THAT IS HALF THE DOG FACE.
    # Caleb, 2026-08-24: *"still kinda have a dog face and it looks like they have
    # abs on their face."*  The old rect (1055,527,1092,548) was written from the
    # note "pitch 37.8 x 21.6" rather than from the grid, and it straddled TWO
    # rows: it took the chin of the face above plus the top two-thirds of the one
    # below.  Measured properly -- column means over x 820..1130 and row means
    # over y 500..700, minima are the printed separator lines -- the grid is
    #   columns 826 864 902 940 978 1017 1055 1093   (pitch 38.1)
    #   rows    509 533 557 581 604  628  651  674   (pitch 23.6)
    # so ONE cell is (1055, 533) .. (1093, 557) and that is what is taken now.
    "ORCFACE":  (OTHER, (1055, 533, 1093, 557)),
    # the drake BELLY PLATES: a stack of overlapping horizontal plates with dark
    # lacing lines -- PAINTED LAMELLAR, 16.5 px row pitch, 0.211 dark duty cycle.
    # Recorded as an unused find in `production/blender_notes.md` on 8/24 ("nothing
    # on the roster samples it").  Recoloured it is the Tegnar's banded cuirass,
    # which is the tier ladder's whole construction story.
    "LAMELLAR": (SKINS, (1095, 656, 1144, 741)),
}

#: the four named hide steps and their area shares (see the module docstring).
#:
#: THE SHARES WERE RE-BALANCED AFTER LOOKING AT THE FIRST COMPOSED SHEET, which
#: is exactly what the brief sanctions (*"re-balance the shares if the
#: measurement disagrees; the recipe is arithmetic, not doctrine"*).  At the
#: brief's own 35/30/23/12 the cell measured mean 81.4 and 35 % of the figure sat
#: at L114 or above -- it read warm GREY-BROWN, not black, and Caleb asked for
#: black.  The four STEP VALUES are untouched; only the areas moved, toward the
#: dark end:  0.40*43 + 0.30*69.7 + 0.19*114.4 + 0.11*160.4 = 77.5, still clear of
#: the 74.1 floor, with 70 % of the figure now at or below the base step.
LADDER = [(43.0, 0.40), (69.7, 0.30), (114.4, 0.19), (160.4, 0.11)]
LADDER_SPREAD = 8.0          # L of painted variation kept INSIDE each plateau

#: hue pulls, applied after the value remap, as (target sRGB, strength).
#: `pull_hue` preserves each pixel's luminance, so this is a chroma move only.
HUE = {
    "HIDE":     ((78, 68, 62), 0.92),      # warm charcoal, R > G > B
    "HIDE_DK":  ((62, 54, 49), 0.92),
    "FACE":     ((84, 73, 66), 0.90),
    # the face's OWN planes.  Named separately from the hide because they are
    # painted from FACIAL anatomy and must never inherit a torso cell again.
    "FACE_LIT": ((104, 91, 80), 0.90),     # brow-shelf top, cheekbone plane
    "FACE_DK":  ((44, 38, 35), 0.92),      # the under-brow slot, mask undersides
    "SKULL":    ((72, 63, 57), 0.92),      # cranium, jaw sides, nape
    "HAND":     ((70, 61, 56), 0.92),
    "YOKE":     ((66, 57, 50), 0.86),
    "HELM":     ((52, 47, 44), 0.88),
    "LINEN":    ((190, 182, 166), 0.80),
    "CLOAK":    ((104, 50, 44), 0.94),
    # --- the tier ladder and the intra-regiment variants -------------------- #
    "PLATE":    ((48, 43, 40), 0.90),      # self-forged slab, bitumen black
    "BANDS":    ((60, 53, 48), 0.90),      # the lamellar bands, one step up
    "BONE":     ((206, 198, 180), 0.80),   # the top tier's bone-white accent
    # variant cells.  Same art family, different crop / different tone jitter, so
    # a regiment is not eight identical men.  Every one still lands inside the
    # charcoal band the gates measure -- the jitter is +-6 L, not a repaint.
    "HIDE_B":   ((84, 72, 64), 0.92),
    "HIDE_C":   ((72, 64, 59), 0.92),
    "CLOAK_B":  ((96, 46, 42), 0.94),
    "YOKE_B":   ((70, 61, 54), 0.86),
}

#: hue wedge each cell must land in, in HLS degrees.  Tegnar own BROWN, BONE and
#: OXBLOOD.  The oxblood cloak is DELIBERATELY outside the brown/ochre wedge --
#: research 4.4 keeps the Tegnar red cool and desaturated so it never collides
#: with the lizardman's orange-rust -- so it gets its own stated band rather than
#: a relaxed global one.
HUE_BAND = {
    "CLOAK": (0.0, 22.0),
    "CLOAK_B": (0.0, 22.0),
    "_default": (12.0, 62.0),
}

#: THE "ABS ON THE FACE" GATE.
#:
#: Caleb, 2026-08-24: *"it looks like they have abs on their face."*  He was
#: right and the cause was mechanical, not aesthetic: `build_tegnar.py` sent the
#: beast-face mask's lit polygons to the **HIDE** cell and its dark ones to
#: **HIDE_DK**, and both of those are crops of `all skin sheets.png`'s TORSO
#: FRONT -- painted rectus blocks, intercostals and a pec split.  The brow shelf
#: was literally wearing an abdomen.
#:
#: A torso painting's signature is HORIZONTAL BANDING: the row-mean luminance
#: curve turns over once per muscle row.  A facial plane's does not.  So the
#: defect is measurable, and it is measured -- `band_profile` counts significant
#: turns in that curve and the standard deviation of the row means.
#:
#: The ceilings below were CALIBRATED, not chosen: the torso cells were measured
#: first and the face ceiling set at half of the lowest torso reading.  A
#: threshold picked before the instrument has been run against a known-bad and a
#: known-good cell is a number that agrees with whatever it is given.
FACE_PLANE_CELLS = ("FACE_LIT", "FACE_DK", "SKULL")

#: cell -> (x, y) top-left on the atlas.  Sizes come from the composed images.
LAYOUT = {
    "HIDE":      (2, 2),
    "HIDE_BACK": (53, 2),
    "HIDE_ARM":  (102, 2),
    "HIDE_LEG":  (128, 2),
    "HIDE_DK":   (159, 2),
    "HAND":      (159, 44),
    "CLOAK":     (185, 2),
    "FACE_DK":   (185, 64),
    "FACE":      (2, 82),
    "FACE_LIT":  (34, 82),
    "YOKE":      (62, 82),
    "HELM":      (108, 82),
    "LINEN":     (144, 82),
    # --- row 3: the tier ladder and the variants ---------------------------- #
    "SKULL":     (2, 140),
    "PLATE":     (36, 140),
    "BANDS":     (78, 140),
    "BONE":      (122, 140),
    "HIDE_B":    (152, 140),
    "HIDE_C":    (204, 140),
    "CLOAK_B":   (2, 194),
    "YOKE_B":    (46, 194),
}


# --------------------------------------------------------------------------- #

def lum(p):
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


def content_bbox(img, thr=22.0, frac=0.30):
    """Shrink a printed rect to the PAINTED CONTENT inside it.

    A row/column counts as content when at least `frac` of it is over `thr`.
    Without this the master's black surround is 30-40 % of the rect, the value
    solver treats it as shadow, and the cell comes out far below target."""
    px = img.load()
    w, h = img.size
    rows = [y for y in range(h)
            if sum(1 for x in range(w) if lum(px[x, y]) > thr) >= frac * w]
    cols = [x for x in range(w)
            if sum(1 for y in range(h) if lum(px[x, y]) > thr) >= frac * h]
    if not rows or not cols:
        return (0, 0, w, h)
    return (cols[0], rows[0], cols[-1] + 1, rows[-1] + 1)


def head_core_bbox(img, frac=0.42):
    """Trim the painted EARS off a face-atlas cell and keep the skull.

    Every face on the ORC & GOBLIN grid has long swept ears that reach almost to
    the printed cell walls, so `content_bbox` returns a rect of aspect ~1.5 -- and
    a 1.5 rect fitted to a 30 px-wide cell is 20 rows tall, which puts the whole
    face in a third of the head island and leaves two thirds of bare crown.  Our
    ears are SEPARATE GEOMETRY (`tg_umen_rider_ears`, 12 t), so the painting's
    ears are not wanted at all.

    The skull is the bright central mass; the ears are thin, dark and outboard.

    WALK OUTWARD FROM THE CENTROID, never inward from the edges.  The first
    version walked in from each side and stopped at the first bright column --
    and column 0 of this cell reads L 31 (the printed separator's highlight),
    which is above any threshold that keeps the cheeks, so the scan never
    started.  It returned a 16 px core out of a 20 px skull, aspect 0.70, and the
    assert below is what caught it.
    Symmetrise on the FARTHER side: the grid centres its faces, and a skull that
    loses a cheek to a shadow is worse than one that keeps a few ear texels.
    Rows are left alone -- the vertical crop is already the grid's own.
    """
    px = img.load()
    w, h = img.size
    cols = [sum(lum(px[x, y]) for y in range(h)) / h for x in range(w)]
    peak = max(cols) or 1.0
    c = int(round(sum(i * v for i, v in enumerate(cols)) / (sum(cols) or 1.0)))
    c = max(1, min(w - 2, c))
    lo = c
    while lo > 0 and cols[lo - 1] >= frac * peak:
        lo -= 1
    hi = c
    while hi < w - 1 and cols[hi + 1] >= frac * peak:
        hi += 1
    r = max(c - lo, hi - c)
    return (max(0, c - r), 0, min(w, c + r + 1), h)


def band_profile(img, min_step=4.0):
    """Measure HORIZONTAL BANDING -- the instrument for "abs on the face".

    A torso painting is a stack of muscle rows, so its row-mean luminance curve
    turns over once per row.  A facial plane -- a brow shelf's lit top, a cheek,
    the underside of a mask -- has no such structure.  Counting significant turns
    in that curve, and the standard deviation of the row means, separates the two
    with no reference to what the cell is *called*.

    Returned per 10 rows so cells of different heights are comparable: a 77-row
    torso cell and an 18-row brow cell cannot be judged on a raw count."""
    px = img.load()
    w, h = img.size
    rows = [sum(lum(px[x, y]) for x in range(w)) / w for y in range(h)]
    d = [rows[i + 1] - rows[i] for i in range(len(rows) - 1)]
    turns = sum(1 for i in range(len(d) - 1)
                if d[i] * d[i + 1] < 0 and abs(d[i]) + abs(d[i + 1]) >= min_step)
    m = sum(rows) / len(rows)
    sd = (sum((r - m) ** 2 for r in rows) / len(rows)) ** 0.5
    return dict(bands_per_10_rows=round(turns * 10.0 / max(1, h), 3),
                row_sd=round(sd, 2), rows=h)


def value_ladder(img, ladder=LADDER, spread=LADDER_SPREAD):
    """Remap painted luminance onto N plateaus BY AREA RANK.

    Each pixel's percentile inside the cell decides its band, so the requested
    area shares are exact by construction and cannot drift with the source art.
    Inside a band the pixel keeps `spread` L of its own painted variation, so the
    cell reads as value BLOCKS with texture, not as a posterised topographic map.

    This replaces the bisected-gamma solver the old composer used.  That solver
    pinned at its own bound three times in one build and shipped a cell 30 L off
    its target while reporting a "solved" gamma -- a number that looked like an
    answer and was not."""
    px = img.load()
    w, h = img.size
    vals = sorted(lum(px[x, y]) for y in range(h) for x in range(w))
    n = len(vals)
    # cumulative share -> band index, and each band's percentile span
    edges, acc = [], 0.0
    for _, share in ladder:
        edges.append((acc, acc + share))
        acc += share
    assert abs(acc - 1.0) < 1e-6, f"ladder shares sum to {acc}, not 1.0"

    import bisect
    out = Image.new("RGB", (w, h))
    dst = out.load()
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            l0 = lum(p)
            pct = bisect.bisect_left(vals, l0) / n
            b = min(len(ladder) - 1,
                    max(0, next((i for i, (a, z) in enumerate(edges) if pct < z),
                                len(ladder) - 1)))
            a, z = edges[b]
            t = (pct - a) / max(1e-9, z - a)
            l1 = ladder[b][0] + (t - 0.5) * spread
            # keep the pixel's own hue: scale it to the new luminance.  A pixel
            # at literal black has no hue to keep, so give it the flat step.
            if l0 < 1.0:
                dst[x, y] = (int(l1), int(l1 * 0.88), int(l1 * 0.80))
            else:
                k = l1 / l0
                dst[x, y] = tuple(max(0, min(255, int(round(c * k)))) for c in p)
    return out


def pull_hue(img, rgb, f):
    """Pull every pixel a fraction `f` toward a hue, PRESERVING its luminance.

    Blending straight toward a flat colour is what flattens painted surface into
    the grey mannequin; re-normalising to the pixel's original L keeps every
    value relationship the paint had."""
    src = img.load()
    out = Image.new("RGB", img.size)
    dst = out.load()
    w, h = img.size
    lr = lum(rgb) or 1.0
    for y in range(h):
        for x in range(w):
            p = src[x, y]
            l0 = lum(p)
            tgt = tuple(c * (l0 / lr) for c in rgb)
            m = tuple(p[i] * (1 - f) + tgt[i] * f for i in range(3))
            lm = lum(m) or 1.0
            k = l0 / lm
            dst[x, y] = tuple(max(0, min(255, int(round(c * k)))) for c in m)
    return out


def band_map(img, out_lo, out_hi, p_lo=0.02, p_hi=0.98):
    """Linearly remap a cell's [p2, p98] luminance range onto a STATED band.

    Used for the CLOTH and HELM cells, whose job is a named absolute value with
    a controlled floor -- not the block structure the hide ladder delivers.

    A plain multiply was tried first and is the wrong instrument: keying the
    linen cell to a mean of 172 left `p5 2.0 / frac<L40 0.165` (the master's
    black surround, still inside the content crop) and blew p95 to 254.9.  On the
    apron that prints as black holes along the hem and a clipped white face.  A
    band map fixes both ends by construction, and the realised band is printed."""
    px = img.load()
    w, h = img.size
    vals = sorted(lum(px[x, y]) for y in range(h) for x in range(w))
    a = vals[int(len(vals) * p_lo)]
    b = vals[min(len(vals) - 1, int(len(vals) * p_hi))]
    if b - a < 1.0:
        b = a + 1.0
    out = Image.new("RGB", (w, h))
    dst = out.load()
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            l0 = lum(p)
            t = min(1.0, max(0.0, (l0 - a) / (b - a)))
            l1 = out_lo + t * (out_hi - out_lo)
            if l0 < 1.0:
                dst[x, y] = (int(l1), int(l1 * 0.90), int(l1 * 0.83))
            else:
                k = l1 / l0
                dst[x, y] = tuple(max(0, min(255, int(round(c * k)))) for c in p)
    return out, (a, b)


def rim_boost(img, pct=0.80, boost=2.6):
    """Push only the brightest `1-pct` of a cell further up: the worn bright rim
    on a bitumen-black helm.  Lifting the whole cell to rim value would make a
    pale slab; lifting only the top tail turns the rims into the bands of light
    that ARE the read at 44 px."""
    px = img.load()
    w, h = img.size
    vals = sorted(lum(px[x, y]) for y in range(h) for x in range(w))
    knee = vals[int(len(vals) * pct)]
    out = Image.new("RGB", (w, h))
    dst = out.load()
    n = 0
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            l0 = lum(p)
            if l0 >= knee and l0 > 1:
                k = 1.0 + (boost - 1.0) * min(1.0, (l0 - knee) / max(1.0, 255.0 - knee))
                dst[x, y] = tuple(min(255, int(round(c * k))) for c in p)
                n += 1
            else:
                dst[x, y] = p
    return out, n, knee


def paint_bands(img, bands, rgb, jitter=0.16):
    """Lay bone-white linen BINDING bands across a limb cell.

    `bands` are (v0, v1) as fractions of the cell HEIGHT.  Two per forearm and
    two per shin: cheap, and they are what makes a black limb read AS a limb
    rather than as a stick (brief 5).  The band keeps a little of the hide's own
    value variation underneath so it does not read as a printed sticker."""
    out = img.copy()
    px = out.load()
    w, h = out.size
    lr = lum(rgb) or 1.0
    n = 0
    for (a, b) in bands:
        y0, y1 = int(a * h), max(int(a * h) + 1, int(b * h))
        for y in range(max(0, y0), min(h, y1)):
            for x in range(w):
                p = px[x, y]
                if lum(p) < 3:                     # keep the backdrop black
                    continue
                # modulate the linen by the hide's own local value so the weave
                # keeps some life, but stay near the stated bone-white
                mod = 1.0 - jitter + 2 * jitter * min(1.0, lum(p) / 160.0)
                px[x, y] = tuple(max(0, min(255, int(round(c * mod)))) for c in rgb)
                n += 1
    return out, n


def stats(img, label, quiet=False):
    px = img.load()
    w, h = img.size
    vs = sorted(lum(px[x, y]) for y in range(h) for x in range(w))
    n = len(vs)
    p5, p95 = vs[n // 20], vs[n - n // 20 - 1]
    con = (p95 / 255 + 0.05) / (p5 / 255 + 0.05)
    dark = sum(1 for v in vs if v < 40) / n
    if not quiet:
        print(f"  {label:11s} {w:3d}x{h:3d}  meanL {sum(vs)/n:6.1f} p5 {p5:5.1f} "
              f"p95 {p95:6.1f} spread {p95-p5:6.1f} contrast {con:5.2f}:1 "
              f"frac<L40 {dark:.3f}")
    return dict(mean=sum(vs) / n, p5=p5, p95=p95, spread=p95 - p5,
                contrast=con, frac_dark=dark)


def ladder_audit(img, label):
    """Report the REALISED area share and mean of each of the four hide steps.

    The design is arithmetic (0.35*43 + 0.30*70 + 0.23*114 + 0.12*160 = 81.5) so
    it has to be checked as arithmetic.  A plateau that drifted would move the
    gate silently."""
    px = img.load()
    w, h = img.size
    vs = [lum(px[x, y]) for y in range(h) for x in range(w)]
    cuts = [(s - LADDER_SPREAD, s + LADDER_SPREAD) for s, _ in LADDER]
    names = ("deep", "base", "crown", "sheen")
    print(f"  {label} ladder audit:")
    tot = 0.0
    for nm, (lo, hi), (step, want) in zip(names, cuts, LADDER):
        sel = [v for v in vs if lo - 0.6 <= v <= hi + 0.6]
        got = len(sel) / len(vs)
        tot += got
        print(f"    {nm:6s} target L{step:6.1f} share {want:.2f}  ->  "
              f"realised share {got:.3f}  mean {sum(sel)/max(1,len(sel)):6.1f}  "
              f"n {len(sel)}")
    print(f"    accounted {tot:.3f} of the cell; arithmetic mean of the design = "
          f"{sum(s*w2 for (s, w2) in LADDER):.1f}")


# --------------------------------------------------------------------------- #

def main(apply):
    imgs = {}
    for k, (path, rect) in SRC.items():
        if path not in imgs:
            imgs[path] = Image.open(path).convert("RGB")
            print(f"master {os.path.basename(path)} {imgs[path].size}")

    print("--- source cells, cropped to PAINTED CONTENT (never the printed rect)")
    raw = {}
    for k, (path, rect) in SRC.items():
        c = imgs[path].crop(rect)
        bb = content_bbox(c)
        raw[k] = c.crop(bb)
        s = stats(raw[k], k, quiet=True)
        print(f"  {k:9s} printed {rect} -> content +{bb[0]},+{bb[1]} "
              f"{bb[2]-bb[0]}x{bb[3]-bb[1]} of {c.width}x{c.height}   "
              f"meanL {s['mean']:.1f} p5 {s['p5']:.1f} p95 {s['p95']:.1f}")

    cells = {}
    print("--- HIDE: four-step value ladder by AREA RANK, then warm-charcoal hue")

    def hide(name, base, hue_key="HIDE"):
        return pull_hue(value_ladder(base), *HUE[hue_key])

    cells["HIDE"] = hide("HIDE", raw["TORSO_F"])
    cells["HIDE_BACK"] = hide("HIDE_BACK", raw["TORSO_B"])

    # ARM: the flexor belly is the painted crown; the bindings go over it.
    # Two bands per forearm, placed on the LOWER half of the cell -- the arm
    # island projects with the shoulder at one end and the wrist at the other,
    # and the wrist end is the low-v end (`axes ["z","x"]`, `flip_v` on the
    # right).  Verified against the render, not assumed.
    arm = hide("HIDE_ARM", raw["ARM"])
    arm, narm = paint_bands(arm, [(0.60, 0.665), (0.72, 0.785)], HUE["LINEN"][0])
    cells["HIDE_ARM"] = arm

    leg = hide("HIDE_LEG", raw["LEG"])
    leg, nleg = paint_bands(leg, [(0.66, 0.72), (0.78, 0.84)], HUE["LINEN"][0])
    cells["HIDE_LEG"] = leg
    print(f"  bone-white bindings: {narm} px on the arm cell, {nleg} px on the leg cell")

    # neck / ear interior: one step down, so the neck is a shadow the jaw sits on
    dk = pull_hue(value_ladder(raw["TORSO_F"].crop((0, 0, raw["TORSO_F"].width, 40)),
                               ladder=[(38.0, 0.35), (58.0, 0.30),
                                       (92.0, 0.23), (128.0, 0.12)]),
                  *HUE["HIDE_DK"])
    cells["HIDE_DK"] = dk.resize((24, 40), Image.NEAREST)

    hand = hide("HAND", raw["ARM"].crop((0, raw["ARM"].height - 24,
                                         raw["ARM"].width, raw["ARM"].height)),
                "HAND")
    cells["HAND"] = hand.resize((22, 22), Image.NEAREST)

    # ---- FACE -------------------------------------------------------------- #
    # Cut to the HEAD ISLAND'S OWN ASPECT (0.558 w/h).  The painted face content
    # is roughly square, so it occupies the middle ~60 % of the cell and hide
    # fills the crown above and the jaw below -- which is anatomically what the
    # head's front facet spans (chin to crown, 0.2198 m over 0.1227 m of width).
    core = head_core_bbox(raw["ORCFACE"])
    face_src = raw["ORCFACE"].crop(core)
    print(f"  ORCFACE content {raw['ORCFACE'].width}x{raw['ORCFACE'].height} "
          f"-> head core {core} = {face_src.width}x{face_src.height} "
          f"(aspect {face_src.width/face_src.height:.3f}); the painted EARS are "
          f"trimmed because ours are separate geometry")
    assert 0.78 <= face_src.width / face_src.height <= 1.30, (
        f"the head core came out at aspect {face_src.width/face_src.height:.2f} -- "
        f"that is not a skull, the ear trim has taken the wrong columns")
    of = pull_hue(value_ladder(face_src), *HUE["FACE"])
    FW = 30
    FH = int(round(FW / FACE_ISLAND_ASPECT))            # 54
    # The crown above and the jaw below get a plain VERTICAL VALUE RAMP, not a
    # crop of the torso cell.  The first version filled them with a scaled HIDE
    # crop and the pec-and-sternum pattern under the chin read as a SECOND FACE
    # on the jaw -- visible the moment the sheet was looked at, invisible in every
    # number.  Dark at the crown (it lives under the helm), base through the
    # cheeks, dark again under the jaw where the shadow belongs.
    face = Image.new("RGB", (FW, FH))
    fpx = face.load()
    for y in range(FH):
        t = y / (FH - 1.0)
        l = (52.0 if t < 0.14 else
             52.0 + (74.0 - 52.0) * min(1.0, (t - 0.14) / 0.26) if t < 0.40 else
             74.0 if t < 0.74 else
             74.0 - (74.0 - 44.0) * min(1.0, (t - 0.74) / 0.26))
        base = HUE["HIDE"][0]
        k = l / (lum(base) or 1.0)
        row = tuple(max(0, min(255, int(round(c * k)))) for c in base)
        for x in range(FW):
            fpx[x, y] = row
    # THE PAINTING KEEPS ITS OWN ASPECT.  THIS IS THE OTHER HALF OF THE DOG FACE.
    #
    # The old code pasted the source into a fixed 0.62 x FH band -- 30 x 33 px --
    # whatever shape the source was.  The source was 37 x 21 (the whole printed
    # grid cell, mis-registered, see SRC), so the face was stretched
    #     (33.5/21) / (30/37) = 1.97x VERTICALLY.
    # A face at twice its height is a long face.  It is the same defect class the
    # RECON VC/NVA atlas was rejected for on 8/18 ("face squeezed to wrong cell
    # aspect"), arriving from the opposite direction.
    #
    # Now the content's own aspect is preserved and the realised stretch is
    # printed and ASSERTED.  The paste is CENTRED on the cell row where the
    # geometry's eye slot lands, not at a fixed 0.16.
    src_a = of.width / of.height
    fw2 = FW
    fh2 = int(round(FW / src_a))
    if fh2 > int(FH * 0.72):                       # never let it fill the crown
        fh2 = int(FH * 0.72)
        fw2 = int(round(fh2 * src_a))
    stretch = (fh2 / of.height) / (fw2 / of.width)
    top = int(round(FACE_EYE_ROW - FACE_PAINT_EYE_FRAC * fh2))
    top = max(0, min(FH - fh2, top))
    face.paste(of.resize((fw2, fh2), Image.NEAREST), ((FW - fw2) // 2, top))
    cells["FACE"] = face
    FACE_PAINT_ROWS = (top, top + fh2)
    print(f"  FACE cell {FW}x{FH} = aspect {FW/FH:.3f} against the measured head "
          f"island aspect {FACE_ISLAND_ASPECT:.3f}  (the 8/18 squeeze defect)")
    print(f"  FACE painting {of.width}x{of.height} -> {fw2}x{fh2} at rows "
          f"{FACE_PAINT_ROWS[0]}..{FACE_PAINT_ROWS[1]} of {FH}: realised stretch "
          f"{stretch:.3f}x (the 8/24 build shipped 1.97x -- a long face)")
    assert abs(FW / FH - FACE_ISLAND_ASPECT) < 0.03
    assert 0.92 <= stretch <= 1.08, (
        f"the face painting is stretched {stretch:.2f}x -- that is a dog face, "
        f"and it is the defect Caleb named on 2026-08-24")

    # ---- THE FACE'S OWN PLANES --------------------------------------------- #
    # These three cells exist because Caleb said *"it looks like they have abs on
    # their face"*.  They replace the HIDE / HIDE_DK torso crops the beast-face
    # mask and the cranium used to sample.  Every one is cut from the FACE
    # painting itself, so the shapes on them are facial anatomy by construction,
    # and each is then band-mapped onto the SAME four-step values the hide uses
    # (43.0 / 69.7 / 114.4 / 160.4) -- the brief's step values are untouched, only
    # the shapes changed, which is exactly what he asked for.
    #
    # FACE_LIT -- the brow shelf's top plane and the cheekbone plane.  Taken from
    # the painting's own BROW BAND (its top quarter): a broad lit ridge with a
    # little vertical grain and no muscle rows.  Keyed between the hide's base and
    # sheen steps so a shelf is lighter on top than underneath, which is the whole
    # Frazetta trick (`crop_ffi_guard.png`) and what makes a black face read.
    brow_src = face_src.crop((0, 0, face_src.width,
                              max(3, int(face_src.height * 0.30))))
    lit, litband = band_map(pull_hue(brow_src.resize((26, 18), Image.LANCZOS),
                                     *HUE["FACE_LIT"]), 78.0, 168.0)
    cells["FACE_LIT"] = lit

    # FACE_DK -- the under-brow slot, the mask's undersides and its buried inner
    # shell.  Taken from the painting's own EYE-SOCKET band, which is the darkest
    # facial anatomy there is, and pinned near the hide's deep step.  At 44 px the
    # eye IS this shadow (brief section 2), so it must be a slot, not a pattern.
    soc_src = face_src.crop((0, int(face_src.height * 0.28),
                             face_src.width,
                             int(face_src.height * 0.58)))
    dk, dkband = band_map(pull_hue(soc_src.resize((14, 12), Image.LANCZOS),
                                   *HUE["FACE_DK"]), 26.0, 58.0)
    cells["FACE_DK"] = dk

    # SKULL -- the cranium, the jaw sides and the nape.  The old spec sent the
    # WHOLE head into the FACE cell, so the back of the skull wore a smeared copy
    # of the painted face AND the head island was normalised over the whole head's
    # bounding box while `face_subrect` computed its register against the FRONT
    # facet's -- the painting and the mask were out of register by 0.0614/0.0811,
    # i.e. 24 %.  Splitting the island fixes both at once.
    skull_src = face_src.crop((0, 0, max(3, int(face_src.width * 0.22)),
                               face_src.height))
    sk, skband = band_map(pull_hue(skull_src.resize((32, 34), Image.LANCZOS),
                                   *HUE["SKULL"]), 44.0, 96.0)
    cells["SKULL"] = sk
    print(f"  FACE_LIT band [{litband[0]:.0f},{litband[1]:.0f}]->L78..168   "
          f"FACE_DK [{dkband[0]:.0f},{dkband[1]:.0f}]->L26..58   "
          f"SKULL [{skband[0]:.0f},{skband[1]:.0f}]->L44..96")

    # ---- THE TIER LADDER'S OWN CELLS --------------------------------------- #
    # PLATE: the self-forged oversize slab.  Bitumen black with a worn bright rim,
    # the same value recipe as the helm (`crop_nsr_head.png`) because it comes off
    # the same forge -- and DELIBERATELY well made: clean edges, matched pairs.
    # That is the disciplined-state identity and the whole separation from the
    # orc's mis-fitted looted scrap.
    pl, plband = band_map(pull_hue(raw["HELMSRC"].resize((40, 44), Image.LANCZOS),
                                   *HUE["PLATE"]), 26.0, 88.0)
    pl, nprim, pknee = rim_boost(pl, pct=0.78, boost=3.2)
    cells["PLATE"] = pl
    # BANDS: horizontal lamellar, from the drake belly-plate painting.  This is
    # the ONE place horizontal banding is correct on this race -- it is armour
    # construction, on the torso, where research 4.3 puts it.
    bd, bdband = band_map(pull_hue(raw["LAMELLAR"].resize((42, 48), Image.LANCZOS),
                                   *HUE["BANDS"]), 34.0, 104.0)
    bd, nbrim, bknee = rim_boost(bd, pct=0.80, boost=2.9)
    cells["BANDS"] = bd
    bn, bnband = band_map(pull_hue(raw["LINEN"].resize((28, 30), Image.LANCZOS),
                                   *HUE["BONE"]), 146.0, 236.0)
    cells["BONE"] = bn
    print(f"  PLATE band [{plband[0]:.0f},{plband[1]:.0f}]->L26..88 rim on {nprim} px"
          f"   BANDS [{bdband[0]:.0f},{bdband[1]:.0f}]->L34..104 rim on {nbrim} px"
          f"   BONE [{bnband[0]:.0f},{bnband[1]:.0f}]->L146..236")

    # ---- VARIANT CELLS ------------------------------------------------------ #
    # Caleb: *"every unit type gets 2-3 intra-regiment look variants so its not
    # visually too boring."*  A variant may NOT move the figure out of the
    # charcoal band the body gate measures, so the hide variants are the SAME
    # ladder re-keyed by +-6 L and a different source row, never a repaint --
    # and `sheet_luminance`'s mean is asserted against the base cell's below.
    cells["HIDE_B"] = pull_hue(
        value_ladder(raw["TORSO_F"],
                     ladder=[(s + d, w) for (s, w), d in
                             zip(LADDER, (+0.0, +2.3, +7.6, +11.6))]), *HUE["HIDE_B"])
    cells["HIDE_C"] = pull_hue(
        value_ladder(raw["TORSO_F"],
                     ladder=[(s + d, w) for (s, w), d in
                             zip(LADDER, (+1.0, -2.7, -6.4, -10.4))]), *HUE["HIDE_C"])
    clb, clbband = band_map(pull_hue(raw["OXBLOOD"].transpose(Image.ROTATE_90)
                                     .resize((40, 60), Image.LANCZOS),
                                     *HUE["CLOAK_B"]), 18.0, 78.0)
    cells["CLOAK_B"] = clb
    cells["YOKE_B"] = pull_hue(
        value_ladder(raw["PELT"].transpose(Image.FLIP_LEFT_RIGHT)
                     .crop((0, 20, raw["PELT"].width, raw["PELT"].height - 10))
                     .resize((44, 40), Image.NEAREST),
                     ladder=[(44.0, 0.32), (70.0, 0.30),
                             (106.0, 0.26), (150.0, 0.12)]), *HUE["YOKE_B"])

    # ---- YOKE: hide-and-fur shoulder yoke ---------------------------------- #
    # This is the ONE place fur survives (brief 3.3 / 5): a ragged fringed lower
    # edge on a hard yoke.  Value sits BETWEEN the hide base and its crown so the
    # yoke is a value break on the shoulder, not a second black mass.
    cells["YOKE"] = pull_hue(
        value_ladder(raw["PELT"].resize((44, 40), Image.NEAREST),
                     ladder=[(46.0, 0.32), (72.0, 0.30),
                             (108.0, 0.26), (152.0, 0.12)]), *HUE["YOKE"])

    # ---- HELM: bitumen black with a worn bright rim ------------------------- #
    # `crop_nsr_head.png` -- the *Never Sound Retreat* helm, the value version of
    # the same design: bitumen black lacquer with hard white specular rims.  The
    # rim is the whole read at 44 px, so it is a boosted TAIL, never a lift of
    # the cell (which would give a pale slab).
    hm, hband = band_map(pull_hue(raw["HELMSRC"].resize((34, 40), Image.NEAREST),
                                  *HUE["HELM"]), 30.0, 96.0)
    hm, nrim, knee = rim_boost(hm, pct=0.74, boost=3.1)
    cells["HELM"] = hm
    print(f"  HELM: band-mapped [{hband[0]:.0f},{hband[1]:.0f}] -> L30..96, rim "
          f"boost on {nrim} px above L{knee:.1f}")

    # ---- CLOTH -------------------------------------------------------------- #
    ln, lband = band_map(pull_hue(raw["LINEN"].resize((40, 46), Image.LANCZOS),
                                  *HUE["LINEN"]), 122.0, 224.0)
    cells["LINEN"] = ln
    cl, cband = band_map(pull_hue(raw["OXBLOOD"].resize((40, 60), Image.LANCZOS),
                                  *HUE["CLOAK"]), 22.0, 86.0)
    cells["CLOAK"] = cl
    print(f"  LINEN band-mapped [{lband[0]:.0f},{lband[1]:.0f}] -> L122..224 "
          f"(bone-white)   CLOAK [{cband[0]:.0f},{cband[1]:.0f}] -> L22..86 "
          f"(deep oxblood)")

    print("--- composed cells")
    st = {k: stats(cells[k], k) for k in sorted(cells)}
    ladder_audit(cells["HIDE"], "HIDE")

    # ---- THE "ABS ON THE FACE" GATE, calibrated then applied ---------------- #
    print('--- horizontal-banding profile ("abs on their face", Caleb 2026-08-24)')
    bp = {k: band_profile(cells[k]) for k in sorted(cells)}
    torso = ("HIDE", "HIDE_BACK", "HIDE_ARM", "HIDE_LEG", "HIDE_DK")
    for k in sorted(cells):
        tag = ("TORSO (banding is CORRECT here)" if k in torso else
               "FACE PLANE (banding is the DEFECT)" if k in FACE_PLANE_CELLS else
               "BANDS (armour construction, banding is the POINT)" if k == "BANDS"
               else "")
        print(f"  {k:11s} bands/10rows {bp[k]['bands_per_10_rows']:5.2f}  "
              f"row_sd {bp[k]['row_sd']:6.2f}  {tag}")
    worst_torso = min(bp[k]["row_sd"] for k in torso)
    ceil_sd = round(worst_torso * 0.5, 2)
    print(f"  calibration: the QUIETEST torso cell has a row-mean SD of "
          f"{worst_torso:.2f} L, so a face plane must sit under half of it "
          f"({ceil_sd:.2f} L).  A threshold chosen before the instrument had been "
          f"run against a known-bad cell would agree with whatever it was given.")
    print("  THE GATE IS ROW-MEAN SD, NOT THE TURN COUNT.  The first version "
          "gated the turn count and convicted FACE_DK at 1.67 turns/10 rows -- a "
          "12-row cell, where the count is quantised in 0.83 steps and TWO gentle "
          "turns across 4.4 L of row spread is a gradient, not an abdomen.  A "
          "band is only a defect if it has AMPLITUDE, so amplitude is what is "
          "measured; the turn count is reported beside it as context.")
    for k in FACE_PLANE_CELLS:
        assert bp[k]["row_sd"] <= ceil_sd, (
            f"{k} has a row-mean SD of {bp[k]['row_sd']:.2f} L against a ceiling of "
            f"{ceil_sd:.2f} -- that is torso anatomy on a face plane, which is the "
            f"defect Caleb named on 2026-08-24")

    # ---- THE VARIANTS MUST NOT MOVE THE FIGURE OUT OF THE CHARCOAL BAND ----- #
    print("--- variant tone jitter, against the base cell it replaces")
    for var, base in (("HIDE_B", "HIDE"), ("HIDE_C", "HIDE"),
                      ("CLOAK_B", "CLOAK"), ("YOKE_B", "YOKE")):
        d = st[var]["mean"] - st[base]["mean"]
        print(f"  {var:8s} mean {st[var]['mean']:6.1f} vs {base} "
              f"{st[base]['mean']:6.1f}  delta {d:+5.1f} L")
        assert abs(d) <= 9.0, (
            f"{var} is {d:+.1f} L off {base} -- a variant is a tone jitter inside "
            f"the charcoal band, not a repaint, and the linen share carries the "
            f"mean for the gates")
        if var.startswith("HIDE"):
            assert st[var]["mean"] >= 74.1 and st[var]["frac_dark"] <= 0.202, (
                f"{var} would fail the body gate on its own")

    # ---- HUE IS A MEASURED CONTRACT ---------------------------------------- #
    print("--- hue check (Tegnar own warm charcoal, bone-white and oxblood)")
    import colorsys
    hue_meas = {}
    for k in sorted(cells):
        px = cells[k].load()
        w, h = cells[k].size
        n = hs = ss = 0.0, 0.0, 0.0
        n = 0; hs = 0.0; ss = 0.0; rr = 0.0; gg = 0.0; bb = 0.0
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                if lum((r, g, b)) < 18:
                    continue
                hh, ll, sat = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
                hs += hh * 360.0; ss += sat; rr += r; gg += g; bb += b; n += 1
        if not n:
            print(f"  {k:11s} (too dark to have a meaningful hue)")
            continue
        lo, hi = HUE_BAND.get(k, HUE_BAND["_default"])
        hue_meas[k] = round(hs / n, 2)
        print(f"  {k:11s} hue {hs/n:5.1f} deg (band {lo:.0f}-{hi:.0f})  "
              f"sat {ss/n:.3f}  mean RGB ({rr/n:.0f},{gg/n:.0f},{bb/n:.0f})  "
              f"R-B {(rr-bb)/n:+6.1f}")
        assert (rr - bb) / n > 6.0, f"{k} is not WARM (R-B {(rr-bb)/n:+.1f})"
        assert (rr / n) >= (gg / n) >= (bb / n) - 0.5, (
            f"{k} mean is not R>=G>=B ({rr/n:.0f},{gg/n:.0f},{bb/n:.0f}) -- the hide "
            f"must never read neutral grey, blue-black or olive")
        assert lo <= hs / n <= hi, f"{k} hue {hs/n:.1f} deg outside its band {lo}-{hi}"

    # the whole point of the design, checked as arithmetic
    print("--- THE GATE ARITHMETIC (the mesh-sampled figure is measured by "
          "build_tegnar.py; this is the sheet's own contribution)")
    print(f"    HIDE cell mean {st['HIDE']['mean']:.1f}  frac<L40 "
          f"{st['HIDE']['frac_dark']:.3f}  spread {st['HIDE']['spread']:.1f}")
    print(f"    body gate needs mean >= 74.1, frac<L40 <= 0.202, spread >= 60")
    assert st["HIDE"]["mean"] >= 74.1, "the hide cell alone must clear the floor"
    assert st["HIDE"]["frac_dark"] <= 0.202
    assert st["HIDE"]["spread"] >= 60

    # ---- lay the atlas out -------------------------------------------------- #
    sheet = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    rects = {}
    for name, (x, y) in LAYOUT.items():
        c = cells[name]
        assert x + c.width <= SIZE and y + c.height <= SIZE, f"{name} runs off the atlas"
        sheet.paste(c, (x, y))
        rects[name] = [x, y, x + c.width, y + c.height]
    for a in rects:
        for b in rects:
            if a >= b:
                continue
            ax0, ay0, ax1, ay1 = rects[a]
            bx0, by0, bx1, by1 = rects[b]
            assert ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0, \
                f"atlas cells {a} and {b} OVERLAP"
    for k in sorted(rects):
        print(f"  placed {k:11s} {rects[k]}")

    atlas = {
        "image": "tg_units_sheet.png", "size": [SIZE, SIZE], "cells": rects,
        "sources": {k: [os.path.basename(p), list(r)] for k, (p, r) in SRC.items()},
        "ladder": [[s, w] for s, w in LADDER],
        "ladder_spread": LADDER_SPREAD,
        "face_island_aspect": FACE_ISLAND_ASPECT,
        # the FACE cell's painted band, RECORDED so build_tegnar.py derives the
        # mouth and eye lines from where the paint actually landed instead of from
        # a 0.16/0.62 pair copied between two files that can drift apart.
        "face_paint_rows": list(FACE_PAINT_ROWS),
        "face_paint_stretch": round(stretch, 4),
        "cell_stats": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in st.items()},
        "cell_hue_deg": hue_meas,
        "cell_banding": {k: [bp[k]["bands_per_10_rows"], bp[k]["row_sd"]]
                         for k in sorted(bp)},
        "face_plane_cells": list(FACE_PLANE_CELLS),
        "banding_ceiling_row_sd": ceil_sd,
        "note": "FACE FIX + TIER LADDER + VARIANTS 2026-08-24 (his 'dog face' / "
                "'abs on their face'). see tools/blender/units/tegnar/build_tegnar_sheet.py",
    }

    if apply:
        sheet.save(SHEET, format="PNG")
        with open(ATLAS_JSON, "w") as f:
            json.dump(atlas, f, indent=1)
        sz = os.path.getsize(SHEET)
        print(f"=== wrote {SHEET}  {sz:,} B  ({sz/1e6:.3f} MB)")
        assert sz <= 1_000_000, "texture budget law: no embedded image over 1 MB"
        print(f"=== wrote {ATLAS_JSON}")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
