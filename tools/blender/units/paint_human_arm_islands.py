"""Paint the human spearman's forearm/hand and neck skin islands into his own sheet copy.

PIL, not bpy.  TRAP PAID FOR 2026-08-18: doing this through `bpy.types.Image.pixels`
requires knowing whether the array is linear or sRGB for THIS image's colour space, and
getting it wrong is silent - the first attempt applied a linear->sRGB read and an
sRGB->linear write and landed the island at (88, 60, 37) against a face skin of
(118, 81, 51), i.e. 25% too dark, with no error anywhere.  PIL bytes are unambiguous.

Tone comes from the FACE CELL (TONE-MATCH LAW), measured, not chosen.
Idempotent: the rects are recomputed from scratch each run.
"""
from PIL import Image
import numpy as np, os

SHEET = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\human_units_sheet.png"
FACE_PX = (49, 591, 76, 622)                  # x0, y0, x1, y1 - the cell this unit samples
ARM_PX  = (40, 700, 136, 744)                 # forearm + hand cylinder strip
NECK_PX = (150, 700, 182, 724)


def cyl(u, floor=0.60, power=0.60):
    return floor + (1.0 - floor) * np.sin(np.pi * np.clip(u, 0, 1)) ** power


im = Image.open(SHEET).convert("RGBA")
a = np.asarray(im).astype(np.float64).copy()

fx0, fy0, fx1, fy1 = FACE_PX
face = a[fy0:fy1, fx0:fx1, :3].reshape(-1, 3)
L = face.mean(1)
sel = (L > np.percentile(L, 55)) & (face[:, 0] > face[:, 2])
base = face[sel].mean(0)
print(f"[skin] face-cell skin base = {tuple(base.round(1))}  (n={int(sel.sum())})")


def put(rect, fn):
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    u = xx / max(w - 1, 1)
    v = 1.0 - yy / max(h - 1, 1)               # v=1 at the top of the rect (elbow / jaw)
    a[y0:y1, x0:x1, :3] = np.clip(fn(u, v), 0, 255)
    a[y0:y1, x0:x1, 3] = 255


def arm(u, v):
    shade = cyl(u, 0.58, 0.60)                                   # u=0.5 = top of the limb
    along = (1.00 - 0.10 * np.clip((0.62 - v) / 0.62, 0, 1)      # forearm tapers to the wrist
                  - 0.14 * np.clip((0.34 - v) / 0.34, 0, 1))     # hand + fingers a shade darker
    wrist = 1.0 - 0.10 * np.exp(-(((v - 0.36) / 0.035) ** 2))
    knuck = 1.0 + 0.08 * np.exp(-(((v - 0.24) / 0.045) ** 2)) * cyl(u, 0.15, 1.2)
    return base[None, None, :] * (shade * along * wrist * knuck)[..., None] * 1.14


def neck(u, v):
    shade = cyl(u, 0.55, 0.70)
    jaw = 1.0 - 0.22 * np.clip((v - 0.62) / 0.38, 0, 1)          # shadow under the jaw
    return base[None, None, :] * (shade * jaw)[..., None] * 1.16


put(ARM_PX, arm)
put(NECK_PX, neck)
Image.fromarray(a.astype(np.uint8)).save(SHEET, optimize=True)

arm_px = a[ARM_PX[1]:ARM_PX[3], ARM_PX[0]:ARM_PX[2], :3].reshape(-1, 3)
d = np.abs(arm_px.mean(0) - base).max()
print(f"[tone] arm island mean {tuple(arm_px.mean(0).round(1))} vs face skin "
      f"{tuple(base.round(1))}  max channel delta {d:.1f}")
print(f"[tone] arm island range {arm_px.min(0).astype(int)} .. {arm_px.max(0).astype(int)}")
assert d < 18, "arm island tone does not match the face cell (TONE-MATCH LAW)"
print(f"[sheet] {os.path.getsize(SHEET)/1024:.0f} KB")
