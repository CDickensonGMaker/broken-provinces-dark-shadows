"""BP units - DEFECT 3: the infantry are too dark (value, not detail).

Measured on the shipped lineup (area-weighted mean luminance of the texels each body
actually samples, sRGB 0-255; see measure_body_luminance.py):

    unit        BODY meanL   frac(L<40)
    human           133.5        0.12     <- Caleb's accepted benchmark
    skeleton         84.5        0.27     63% of the human
    revenant         86.9        0.26     65% of the human
    orc              96.7        0.10     72% of the human
    lizard          139.0        0.03     already above the human - NOT touched

The cause is the source sheets, not the mapping: the undead and horde cells are painted
near-black, so a correct UV lands on a correct-but-lightless texel.  Per Caleb's ruling the
sheet dictates nothing, so this level-lifts the UNIT'S OWN COPY in assets/textures/units.
The masters in `D:\\Projects\\Asset COllector\\` are never written.

Curve:  n' = lift + (1 - lift) * n ** gamma        (n = sRGB 0..1)
  - `lift` puts a floor under the blacks, which is what kills "one dark mass": the
    complaint is that these figures have no light region, and p10 was literally 0.0.
  - `gamma < 1` raises the midtones without clipping the highlights (n=1 maps to 1),
    so the bone/metal reads that already work are preserved.
Alpha is passed through untouched.

Re-runnable: it reads from the pristine master and writes the unit copy, so running it
twice does not double-lift.
"""
from PIL import Image
import numpy as np, os, shutil

UNITS  = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units"
MASTER = r"D:\Projects\Asset COllector"

# unit sheet -> (master it was cut from, lift, gamma)
JOBS = {
    "ud_units_sheet.png": ("undead specific.png",     0.10, 0.70),
    "hd_units_sheet.png": ("other armies textures.png", 0.06, 0.78),
}


def stats(a):
    L = a[..., :3].mean(2)
    return L.mean(), L.std(), float((L < 40).mean())


for name, (masterfile, lift, gamma) in JOBS.items():
    dst = os.path.join(UNITS, name)
    src_master = os.path.join(MASTER, masterfile)
    # Prefer the pristine master as the input so repeated runs are idempotent.  If the
    # master is not the same size as the shipped unit copy the copy was cut/pasted, so we
    # must lift the copy itself - and then we keep a one-time .orig beside it.
    im_dst = Image.open(dst).convert("RGBA")
    src = dst
    if os.path.exists(src_master):
        im_m = Image.open(src_master).convert("RGBA")
        if im_m.size == im_dst.size:
            src = src_master
    if src == dst:
        orig = dst + ".orig"
        if not os.path.exists(orig):
            shutil.copy2(dst, orig)
        src = orig
    a = np.asarray(Image.open(src).convert("RGBA")).astype(np.float64)
    b0 = stats(a)
    n = np.clip(a[..., :3] / 255.0, 0, 1)
    out = a.copy()
    out[..., :3] = 255.0 * (lift + (1.0 - lift) * n ** gamma)
    b1 = stats(out)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst, optimize=True)
    print(f"{name}: src={os.path.basename(src)}  lift={lift} gamma={gamma}")
    print(f"    whole-sheet L  mean {b0[0]:6.1f} -> {b1[0]:6.1f}   sd {b0[1]:5.1f} -> {b1[1]:5.1f}"
          f"   frac<40 {b0[2]:.2f} -> {b1[2]:.2f}   ({os.path.getsize(dst)/1024:.0f} KB)")
