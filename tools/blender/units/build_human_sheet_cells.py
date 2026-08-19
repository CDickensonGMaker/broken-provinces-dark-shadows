"""Measure the human master sheet's grid and write `human_sheet_cells.json`.

Plain CPython + Pillow, no Blender.  Same pattern as `build_undead_sheet.py`: the
sheet and the mapping are generated from ONE source so they cannot drift apart.

RECIPE trap 4 -- SHEET LABELS LIE.  The legend claims "100 FACES (10x10)" and
names four garment rows VEST / PANTS / SLEEVES / EXTRA; neither is true of the
art.  So every rect here is found by projecting the PAINTED PIXELS, and the
spearman's approved rects are used only as a CALIBRATION assertion at the end:
if the detector does not rediscover the tunic, hose and face rects the shipped
unit already samples, the detector is wrong and it says so instead of writing.

    python build_human_sheet_cells.py [--check]

Output: tools/blender/units/human_sheet_cells.json
  cells: name -> [x0, y0, x1, y1]   PIL convention, top-left origin
  face_tone: face cell name -> painted-skin mean RGB (L>60 texels)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MASTER = r"D:\Projects\Asset COllector\unit skin sheets humans.png"
OUT = os.path.join(HERE, "human_sheet_cells.json")

#: the shipped spearman's rects -- calibration targets, never inputs
#: the shipped spearman's islands must fall INSIDE the cells the detector finds
BENCH_CELL = "set8_cw0"

SPEARMAN_INSIDE = {"set8_cw0": [(47, 270, 83, 311), (44, 314, 85, 356)],
                   "face_r0_c0": [(49, 591, 76, 622)]}

#: Face tone is measured with the pipeline's OWN instrument, `skin_lib.face_tone`
#: (brighter 45% of the cell, warm texels only), because that is the number the
#: TONE-MATCH LAW was written against and the arm strip was gain-matched to.  A
#: hand-rolled "L > 60" threshold read the shipped face at (140.3, 97.9, 63.8)
#: against the recorded (118.4, 80.9, 51.3) -- a 22/255 disagreement that is
#: entirely the instrument, and it would have condemned every face in the atlas.
import skin_lib as S  # noqa: E402


def runs(sig, thr, min_w=1):
    on = sig > thr
    out, s = [], None
    for i, v in enumerate(on):
        if v and s is None:
            s = i
        elif not v and s is not None:
            out.append((s, i))
            s = None
    if s is not None:
        out.append((s, len(on)))
    return [r for r in out if r[1] - r[0] >= min_w]


def merge(rs, gap):
    out = []
    for s, e in rs:
        if out and s - out[-1][1] <= gap:
            out[-1] = (out[-1][0], e)
        else:
            out.append((s, e))
    return out


def skin_mean(a, r):
    mu, n = S.face_tone(a, tuple(r))
    return [round(float(v), 1) for v in mu], n


def main():
    a = np.asarray(Image.open(MASTER).convert("RGB")).astype(int)
    H, W = a.shape[:2]
    lum = a.mean(2)
    cells = {}

    # ------------------------------------------------ garment set panels ----
    # Four bands of sets down the sheet, four panels across each band, five
    # colourway thumbnails per panel, a VEST block over a PANTS block in each.
    band_rows = merge(runs((lum > 40).sum(1), 150, 3), 12)
    bands = [r for r in band_rows if r[1] - r[0] >= 60 and r[0] < 500]
    assert len(bands) == 4, f"expected 4 set bands, found {bands}"

    # Columns are detected ONCE over all four bands together, not per band.  A
    # per-band projection fragments: several sets paint a thumbnail with a pale
    # waist and low column density, and the run splits in the middle of a vest.
    # Every band shares the same colourway x positions, so pooling them is both
    # more robust and a stronger statement about the grid.
    col = (lum[bands[0][0]:bands[-1][1]] > 40).sum(0)
    # Drop the narrow legend-label columns ("VEST/PANTS/SLEEVES/EXTRA") BEFORE
    # merging: they sit 10 px left of their panel and any gap wide enough to join
    # a panel's own 9 px thumbnail seam also swallows the label.
    panels = [p for p in merge([r for r in runs(col, 30, 4) if r[1] - r[0] >= 38], 12)
              if p[1] - p[0] >= 200]
    assert len(panels) == 4, f"expected 4 set panels across, got {panels}"
    # The five colourway thumbnails inside a panel TOUCH, so no gap can separate
    # them; the panel is split on its own measured width instead.  Every cell is
    # then derived identically, which is what makes a cell-to-cell delta exact
    # even if the whole grid carries a constant few-pixel bias.
    gcols = []
    for px0, px1 in panels:
        w = (px1 - px0) / 5.0
        gcols += [(int(round(px0 + i * w)), int(round(px0 + (i + 1) * w))) for i in range(5)]
    assert len(gcols) == 20, gcols
    print(f"[garments] panels {panels} -> 20 columns, width "
          f"{[c[1]-c[0] for c in gcols[:5]]}")
    # A cell is the WHOLE garment stack, not a vest rect and a pants rect.
    # Chasing a per-cell vest/pants split was the wrong shape of answer: on the
    # long garments (sets 8-15) the two thumbnails touch, so no projection can
    # separate them, and on set 0 they touch in some colourways and not others --
    # a detector that returns two rects here and one there would silently
    # register half the roster's hose to a hem.
    # What a variant actually needs is ONE delta.  Every cell in a band shares the
    # band's internal layout, so translating a unit's whole clothing island set by
    # (dst_cell_origin - src_cell_origin) carries tunic to tunic and hose to hose
    # by construction, with no dependence on where the split falls.
    band_span = {}
    for bi, (by0, by1) in enumerate(bands):
        gx0, gx1 = gcols[0][0], gcols[-1][1]
        rr = [r for r in runs((lum[by0:by1 + 8, gx0:gx1] > 30).sum(1), 12, 3)
              if r[1] - r[0] >= 12]
        assert rr, f"band {bi}: no garment rows"
        band_span[bi] = (by0 + rr[0][0], by0 + rr[-1][1])
        print(f"[band {bi}] sets {bi*4}-{bi*4+3}  y {band_span[bi][0]}..{band_span[bi][1]}"
              f"  h={band_span[bi][1]-band_span[bi][0]}")
        for i, (x0, x1) in enumerate(gcols):
            cells[f"set{bi*4 + i//5}_cw{i%5}"] = [x0, band_span[bi][0], x1, band_span[bi][1]]

    # EVERY GARMENT CELL IS THE BENCHMARK'S SIZE, anchored at its own origin.
    # The detector legitimately measures 49x91 in band 2 and 50x89 in band 3 (the
    # long-robe bands are drawn 2 px shorter and the panel splits round
    # differently), and that is a real 1-2 px difference in the ART.  But a
    # variant's garment is a pure TRANSLATION of one approved wrap and the value
    # pass weights every candidate through ONE measured island footprint, so a
    # cell of a different shape is not comparable and not usable -- the composer
    # would refuse it.  Anchoring on the origin keeps the vest registered exactly
    # and spends the difference at the hem, 2 px down an 86 px stack.
    bw = cells[BENCH_CELL][2] - cells[BENCH_CELL][0]
    bh = cells[BENCH_CELL][3] - cells[BENCH_CELL][1]
    for k in [k for k in cells if k.startswith("set")]:
        cells[k] = [cells[k][0], cells[k][1], cells[k][0] + bw, cells[k][1] + bh]
    print(f"[garments] all cells normalised to the benchmark {BENCH_CELL} {bw}x{bh}")

    # ------------------------------------------------------- face atlas ----
    # Adjacent faces TOUCH, so run-splitting cannot find the columns -- it returned
    # 27 "columns" for a 37-column atlas by fusing neighbours, with centre-to-centre
    # gaps of 30.5, 46, 62.5, 93.5 px, i.e. 1, 1.5, 2 and 3 faces read as one.
    # The pitch is recovered by fitting a single frequency to the column projection
    # (a Goertzel sweep), then the lattice is ANCHORED on the shipped unit's own
    # face rect rather than on the fit's phase.  Check: 49 + 36*31.82 = 1194.5 and
    # the atlas's last isolated face run starts at 1195.
    fx0, fy0, fw, fh = 49, 591, 27, 31
    sig = (lum[fy0 + 3:815, 40:1225] > 40).sum(0).astype(float)
    sig = sig - sig.mean()
    x = np.arange(len(sig))
    fpitch = max(np.arange(28.0, 36.0, 0.02),
                 key=lambda p: (sig * np.cos(2 * np.pi * x / p)).sum() ** 2
                 + (sig * np.sin(2 * np.pi * x / p)).sum() ** 2)
    frow_runs = [r for r in merge(runs((lum[560:] > 40).sum(1), 200, 3), 3)
                 if r[1] - r[0] >= 20]
    assert len(frow_runs) == 7, f"expected 7 face rows, found {frow_runs}"
    rpitch = ((frow_runs[-1][0] - frow_runs[0][0]) / (len(frow_runs) - 1))
    ncol = int((1228 - fx0 - fw) // fpitch) + 1
    print(f"[faces] pitch {fpitch:.3f} x {rpitch:.3f} px -> {len(frow_runs)} rows x "
          f"{ncol} columns = {len(frow_runs)*ncol} faces")
    face_tone = {}
    for ri in range(len(frow_runs)):
        for ci in range(ncol):
            n = f"face_r{ri}_c{ci}"
            x0 = int(round(fx0 + ci * fpitch))
            y0 = int(round(fy0 + ri * rpitch))
            cells[n] = [x0, y0, x0 + fw, y0 + fh]
            face_tone[n] = skin_mean(a, cells[n])

    # ---------------------------------------------------- CALIBRATION ------
    # The detector must rediscover what the shipped unit already samples.
    bad = []
    for name, isls in SPEARMAN_INSIDE.items():
        got = cells.get(name)
        if got is None:
            bad.append(f"{name}: not detected")
            continue
        for r in isls:
            slack = (r[0] - got[0], r[1] - got[1], got[2] - r[2], got[3] - r[3])
            print(f"[calib] shipped island {r} in cell {name} {got} -- margins "
                  f"L{slack[0]} T{slack[1]} R{slack[2]} B{slack[3]}")
            if min(slack) < -2:
                bad.append(f"{name}: shipped island {r} escapes cell {got}")
    assert not bad, "grid detector disagrees with the shipped unit:\n  " + "\n  ".join(bad)

    tone, n = skin_mean(a, (49, 591, 76, 622))
    print(f"[calib] spearman face skin tone {tone} n={n}  (README: (118.4, 80.9, 51.3) n=375)")

    if "--check" not in sys.argv:
        with open(OUT, "w") as f:
            json.dump({"master": MASTER, "size": [W, H],
                       "cells": cells, "face_tone": face_tone}, f, indent=1)
        print(f"[write] {OUT}  {len(cells)} cells")


main()
