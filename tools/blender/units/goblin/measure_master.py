"""Independently re-measure the ORC & GOBLIN SKIN grid on the master, by run-detection on
luminance - not by trusting the numbers the previous agent wrote down.
READ-ONLY on the master. Nothing in Asset COllector is ever written."""
import numpy as np
from PIL import Image
import json, os

SRC = r"D:\Projects\Asset COllector\all skin sheets.png"
m = Image.open(SRC).convert("RGB")
a = np.asarray(m).astype(float)
print("master", SRC, m.size)

# The §4 block per the recorded layout sits around x 900-1100, y 50-560. Verify by finding
# the non-black content runs inside that window rather than assuming the edges.
X0, X1, Y0, Y1 = 890, 1110, 30, 580
win = a[Y0:Y1, X0:X1]
lum = win @ np.array([0.299, 0.587, 0.114])

def runs(mask, min_len=6):
    out = []; s = None
    for i, v in enumerate(mask):
        if v and s is None: s = i
        elif not v and s is not None:
            if i - s >= min_len: out.append((s, i))
            s = None
    if s is not None and len(mask) - s >= min_len: out.append((s, len(mask)))
    return out

rowocc = (lum > 18).mean(axis=1)
colocc = (lum > 18).mean(axis=0)
rrows = [(r[0] + Y0, r[1] + Y0) for r in runs(rowocc > 0.20)]
rcols = [(c[0] + X0, c[1] + X0) for c in runs(colocc > 0.20)]
print("\ndetected TONE ROWS (y):")
for i, r in enumerate(rrows, 1):
    print(f"  row {i}: {r}")
print("detected COLUMNS (x):")
for i, c in enumerate(rcols):
    print(f"  col {i}: {c}")

REC_ROWS = [(61,139),(147,222),(230,306),(312,388),(395,470),(477,552)]
REC_COLS = {"TORSO FRONT":(920,974), "TORSO BACK":(975,1029),
            "ARM & HAND":(1034,1056), "LEG & FOOT":(1068,1091)}
print("\nrecorded rows :", REC_ROWS)
print("recorded cols :", REC_COLS)

print("\n=== per-row mean of each column (proves row 6 is the yellowest/lightest) ===")
def skin_px(arr, pct=55):
    f = arr.reshape(-1, 3)
    l = f @ np.array([0.299, 0.587, 0.114])
    return f[l >= np.percentile(l, pct)]
tab = {}
for ri, (y0, y1) in enumerate(REC_ROWS, 1):
    line = f"  row {ri} y[{y0},{y1}]:"
    tab[ri] = {}
    for cn, (x0, x1) in REC_COLS.items():
        cell = a[y0+4:y1-4, x0:x1]
        sm = skin_px(cell).mean(0)
        lum_ = float(sm @ np.array([0.299,0.587,0.114]))
        # hue in degrees
        import colorsys
        h, s, v = colorsys.rgb_to_hsv(*(sm/255.0))
        tab[ri][cn] = dict(mean=[round(float(x),1) for x in sm], lum=round(lum_,1),
                           hue=round(h*360,1), sat=round(s,3))
        line += f"  {cn}={sm.round(1)} L{lum_:.0f} h{h*360:.0f}"
    print(line)

print("\n=== ROW RANKING by lightness and yellowness (hue toward 60 = yellow) ===")
for ri in tab:
    L = np.mean([tab[ri][c]["lum"] for c in REC_COLS])
    Hh = np.mean([tab[ri][c]["hue"] for c in REC_COLS])
    print(f"  row {ri}: mean lum {L:6.1f}   mean hue {Hh:6.1f} deg")

json.dump(tab, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "master_rows.json"), "w"), indent=1)
