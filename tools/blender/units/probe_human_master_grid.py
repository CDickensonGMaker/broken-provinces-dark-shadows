"""Measure the human master sheet's grid in PIXELS -- plain CPython + Pillow, no Blender.

RECIPE trap 4: sheet labels lie, set identity is GRID POSITION.  So the grid is
measured off the ART (painted-column projections), never read off the legend.

  python probe_human_master_grid.py
"""
import numpy as np
from PIL import Image

MASTER = r"D:\Projects\Asset COllector\unit skin sheets humans.png"
a = np.asarray(Image.open(MASTER).convert("RGB")).astype(int)
H, W = a.shape[:2]
lum = a.mean(2)


def runs(sig, thr):
    """Contiguous [start, end) runs where sig > thr."""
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
    return out


print(f"master {W}x{H}")

# --- garment block rows: the four bands of set panels, then the extras row
row_sig = (lum > 40).sum(1)
print("\n=== horizontal bands (rows with >150 painted px)")
for s, e in runs(row_sig, 150):
    print(f"  y {s:4d}..{e:4d}  h={e-s:3d}")

# --- the spearman's own cell, for calibration
print("\n=== calibration: spearman tunic (47,270)-(83,311), hose (44,314)-(62,356)")
for name, r in (("tunic", (47, 270, 83, 311)), ("hoseL", (44, 314, 62, 356)),
                ("hoseR", (66, 314, 85, 356)), ("face", (49, 591, 76, 622))):
    c = a[r[1]:r[3], r[0]:r[2]]
    m = c.reshape(-1, 3)
    m = m[m.mean(1) > 25]
    print(f"  {name:6s} mean {tuple(round(float(v),1) for v in m.mean(0))} n={len(m)}")

# --- set-panel grid.  Four columns of set panels across, four bands down.
print("\n=== garment set panels (column projection inside band y=8..492)")
band = lum[8:492]
col_sig = (band > 40).sum(0)
for s, e in runs(col_sig, 30):
    print(f"  x {s:4d}..{e:4d}  w={e-s:3d}")

# --- face atlas rows/columns
print("\n=== face atlas (y>560)")
fb = lum[560:, :]
fr = (fb > 40).sum(1)
for s, e in runs(fr, 200):
    print(f"  row y {560+s:4d}..{560+e:4d}  h={e-s:3d}")
fc = (lum[588:, :] > 40).sum(0)
cr = runs(fc, 60)
print(f"  {len(cr)} face columns:", [(s, e) for s, e in cr][:40])
