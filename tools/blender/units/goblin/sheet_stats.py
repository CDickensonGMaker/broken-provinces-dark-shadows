"""Region statistics on the SHIPPED sheet, in plain sRGB bytes (which is what image.pixels
returns for an 8-bit image - the 2.2-power 'correction' I first applied was wrong).
Reports mean, RMS contrast, dark-pixel fraction (the padding tell) and the tone delta."""
import numpy as np, colorsys, os, json
from PIL import Image

DST = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\gb_units_sheet.png"
a = np.asarray(Image.open(DST).convert("RGB")).astype(float)
print("shipped sheet", a.shape, os.path.getsize(DST), "bytes")

RECTS = {
    "arms+hands": (0,0,96,46), "neck": (98,0,128,26), "skin swatch": (130,0,158,28),
    "spear shaft": (160,0,180,22), "spear head": (182,0,202,22),
    "vest": (0,48,40,92), "breeches+shins": (42,48,87,93), "face": (89,48,118,82),
}
LW = np.array([0.299, 0.587, 0.114])

def stats(sub):
    f = sub.reshape(-1, 3)
    l = f @ LW
    m = f.mean(0)
    h, s, v = colorsys.rgb_to_hsv(*(m/255.0))
    return dict(n=len(f), mean=m, lum=l.mean(), std=l.std(),
                rms=l.std()/max(l.mean(),1e-6), p5=np.percentile(l,5), p95=np.percentile(l,95),
                dark=float((l < 25).mean()), hue=h*360, sat=s)

print(f"\n{'region':16s} {'n':>5s} {'meanRGB':>18s} {'lum':>6s} {'std':>6s} {'RMSc':>6s} "
      f"{'p5':>6s} {'p95':>6s} {'dark<25':>8s} {'hue':>6s} {'sat':>5s}")
S = {}
for k, r in RECTS.items():
    st = stats(a[r[1]:r[3], r[0]:r[2]]); S[k] = st
    print(f"{k:16s} {st['n']:5d} {str(st['mean'].round(1)):>18s} {st['lum']:6.1f} {st['std']:6.1f} "
          f"{st['rms']:6.3f} {st['p5']:6.1f} {st['p95']:6.1f} {st['dark']*100:7.1f}% {st['hue']:6.1f} {st['sat']:5.2f}")

# ---- where is the dark in the arms island? column profile ----
print("\n=== arms island column profile (dark fraction per column) ===")
arm = a[0:46, 0:96]
l = arm @ LW
prof = (l < 25).mean(axis=0)
print("  ", " ".join(f"{int(p*99):02d}" for p in prof))
runs = []
s = None
for i, p in enumerate(prof):
    if p > 0.5 and s is None: s = i
    elif p <= 0.5 and s is not None: runs.append((s, i)); s = None
if s is not None: runs.append((s, len(prof)))
print("   columns >50% dark:", runs)

print("\n=== breeches+shins island column/row profile ===")
bs = a[48:93, 42:87]
lb = bs @ LW
print("   row dark-fraction (top=hip .. bottom=foot):")
print("   ", " ".join(f"{int((lb[i]<25).mean()*99):02d}" for i in range(lb.shape[0])))

# ---- TONE-MATCH: skin-pixel means, face vs each exposed-skin region ----
def skin_mean(sub, pct=55):
    f = sub.reshape(-1, 3); l = f @ LW
    return f[l >= np.percentile(l, pct)].mean(0)
# face tile: painted face occupies the BOTTOM 30 rows of the face rect (s5: fh=30)
fr = RECTS["face"]
face_paint = a[fr[3]-30:fr[3], fr[0]:fr[2]]
fref = skin_mean(face_paint)
print(f"\n=== TONE-MATCH vs face-cell skin (ref {fref.round(2)}) ===")
# Knee line: s5 splits the leg island at working-sheet y=336 inside old rect y[313,358],
# which lands at compact y = 48 + (336-313) = 71. Confirmed independently by the row
# dark-fraction profile, which drops from 99% to 0% between rows 22 and 23 (y 70->71).
KNEE = 71
shin = a[KNEE:93, 42:87]       # bare shin + foot, below the knee line
worst = 0.0
for lab, sub in (("arms+hands", a[0:46, 0:96]), ("neck", a[0:26, 98:128]),
                 ("skin swatch", a[0:28, 130:158]), ("bare shins+feet", shin)):
    d = skin_mean(sub) - fref
    worst = max(worst, float(np.abs(d).max()))
    print(f"  {lab:16s} delta/channel {d.round(2)}  max |d| {np.abs(d).max():.2f} "
          f"-> {'PASS' if np.abs(d).max() < 2.0 else 'FAIL'}")
print(f"  WORST |delta| across exposed skin = {worst:.2f} / 255 per channel")

# ---- BEFORE/AFTER contrast: what a flat-fill + noise body would have measured ----
print("\n=== CONTRAST: painted skin cells vs the flat-fill counterfactual ===")
GOB_GREEN = np.array([124.0, 137.0, 68.0])
rng = np.random.default_rng(0)
for label, sub in (("arms+hands", a[0:46, 0:96]), ("bare shins+feet", shin),
                   ("face", face_paint)):
    l = (sub.reshape(-1,3) @ LW)
    for nse, nm in ((0, "flat fill, no noise"), (6, "flat fill + +-6 noise")):
        flat = np.clip(GOB_GREEN[None,:] + rng.normal(0, nse, (len(l),3)), 0, 255) @ LW
        pass
    flat0 = np.full(len(l), float(GOB_GREEN @ LW))
    flatn = np.clip(GOB_GREEN[None,:] + rng.normal(0, 6, (len(l),3)), 0, 255) @ LW
    print(f"  {label:16s} painted std {l.std():6.2f} (RMS {l.std()/l.mean():.3f}, "
          f"p5-p95 span {np.percentile(l,95)-np.percentile(l,5):5.1f})   "
          f"| flat fill std {flat0.std():.2f}  | flat+noise std {flatn.std():.2f}")

json.dump({k: {kk: (float(vv) if not isinstance(vv, np.ndarray) else [round(float(x),2) for x in vv])
               for kk, vv in v.items()} for k, v in S.items()},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sheet_stats.json"), "w"), indent=1)
