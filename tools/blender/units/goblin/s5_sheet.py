"""Stage 5a - build gb_units_sheet.png from the MASTERS (never from hd_units_sheet.png,
which was found today to hold the LIZARD face atlas plus a mis-pasted orc patch).

Content is composited into the pixel rects the goblin UVs sample, overwriting part of the
LIZARD column of the copy - unused by horde units, same trick as the orc build.
Masters in Asset COllector are opened read-only and never written.
"""
from PIL import Image, ImageEnhance
import numpy as np, os

SRC_ARMY = r"D:\Projects\Asset COllector\other armies textures.png"
SRC_SKIN = r"D:\Projects\Asset COllector\all skin sheets.png"
import os as _os
# working sheet only - it lives in the scratchpad. The SHIPPED sheet is the small crop
# built by s6b_compact.py; a 1228x819 copy of a master is ~1.8 MB and breaks the 1 MB law.
DST      = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "_gb_work_sheet.png")

army = Image.open(SRC_ARMY).convert("RGB")
skin = Image.open(SRC_SKIN).convert("RGB")
sheet = army.copy()

# lighter, YELLOWER green than the orc's (84,107,60) so the two bodies separate by hue as
# well as by size
GOB_GREEN = np.array([124.0, 137.0, 68.0])

def recolour(crop, target, chroma_keep=0.22, contrast=1.25):
    """force hue to `target` while keeping the source's light/dark structure"""
    a = np.asarray(crop).astype(float)
    lum = a @ np.array([0.299, 0.587, 0.114])
    m = lum[lum > 8].mean() if (lum > 8).any() else lum.mean() + 1e-6
    g = np.clip(((lum / m - 1.0) * contrast + 1.0), 0.18, 2.1)[..., None]
    out = target[None, None, :] * g
    out = out * (1 - chroma_keep) + (a - lum[..., None] + out.mean(axis=(0,1))) * chroma_keep
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def lift(crop, gain=1.0, gamma=1.0):
    a = np.asarray(crop).astype(float) / 255.0
    a = np.clip(a ** gamma * gain, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))

def desat(crop, k=0.65):
    a = np.asarray(crop).astype(float)
    l = (a @ np.array([0.299, 0.587, 0.114]))[..., None]
    return Image.fromarray(np.clip(a*(1-k) + l*k, 0, 255).astype(np.uint8))

def paste(img, box):
    sheet.paste(img.resize((box[2]-box[0], box[3]-box[1]), Image.LANCZOS), box[:2])

def mean_of(box, img=None):
    a = np.asarray((img or sheet).crop(box)).astype(float).reshape(-1, 3)
    return a.mean(0)

RECTS = {}

# ---------------- 1. SKIN: green arm+hand strip, neck patch, flat swatch --------------
# all skin sheets.png  §4 ORC & GOBLIN SKIN, row 4 (the lightest/yellowest row)
# Cell rects measured with PIL (luminance run-detection on the master), never eyeballed:
#   tone rows y: 1(61,139) 2(147,222) 3(230,306) 4(312,388) 5(395,470) 6(477,552)
#   columns  x: TORSO FRONT(920,974) TORSO BACK(975,1029) ARM & HAND(1034,1056) LEG & FOOT(1068,1091)
# ROW 6 is taken for the goblin - the yellowest of the six (ARM & HAND mean R 87.4 G 70.5
# B 11.2 against row 1's 59.4/54.8/23.7). The orc is being re-pointed to a DARK row, so the
# two horde bodies separate by hue as well as by size.
ROW6 = (477, 552)
SK_ARM  = (1034, ROW6[0]+4, 1056, ROW6[1]-4)    # ARM & HAND - painted forearm, hand, fingers
SK_TORS = ( 920, ROW6[0]+4,  974, ROW6[1]-4)    # TORSO FRONT - painted chest/belly anatomy
SK_LEG  = (1068, ROW6[0]+4, 1091, ROW6[1]-4)    # LEG & FOOT  - painted shin, ankle, foot
# TONE-MATCH LAW: every exposed-skin crop is solved onto ONE reference tone, and the
# comparison is skin-vs-skin. Eye sockets, nostrils, mouth shadow and the black padding
# around each cell are not skin, so they are excluded by a luminance percentile first -
# comparing whole-cell means put the delta 11-12/channel out on the first pass.
def skin_pixels(img, pct=55):
    a = np.asarray(img).astype(float).reshape(-1, 3)
    lum = a @ np.array([0.299, 0.587, 0.114])
    return a[lum >= np.percentile(lum, pct)]
SKIN_REF = None
def tone_to_ref(img, label):
    global SKIN_REF
    m = skin_pixels(img).mean(0)
    if SKIN_REF is None:
        SKIN_REF = m; print(f"  skin reference set from {label}: {m.round(1)}"); return img
    g = SKIN_REF / np.maximum(m, 1e-6)
    print(f"  tone gain {label}: {g.round(4)}")
    return Image.fromarray(np.clip(np.asarray(img).astype(float) * g[None, None, :], 0, 255).astype(np.uint8))

arm_g  = recolour(skin.crop(SK_ARM),  GOB_GREEN, chroma_keep=0.30, contrast=1.30)
flat_g = recolour(skin.crop(SK_TORS), GOB_GREEN, chroma_keep=0.30, contrast=1.10)
leg_g  = recolour(skin.crop(SK_LEG),  GOB_GREEN, chroma_keep=0.30, contrast=1.30)
arm_g  = tone_to_ref(arm_g,  "ARM & HAND r6")     # reference
flat_g = tone_to_ref(flat_g, "TORSO FRONT r6")
leg_g  = tone_to_ref(leg_g,  "LEG & FOOT r6")

R_ARM  = (40, 699, 136, 745);  paste(arm_g,  R_ARM);  RECTS["arm+hand strip"] = R_ARM
R_NECK = (149, 699, 179, 725); paste(flat_g, R_NECK); RECTS["neck ring"]      = R_NECK
R_SKIN = (186, 699, 214, 727); paste(flat_g, R_SKIN); RECTS["flat skin swatch"] = R_SKIN

# ---------------- 2. FACE: CHILD FACES 5x5 block, orc/goblin column -------------------
# grid measured on the master: cell (r,c) = x[841+78.3c, 887+78.3c] y[715+23r, 738+23r]
# chosen cell r1c2 - clean green, heavy brow, snub nose, tusklets. Ears are MODELLED, so
# only the skull core is cropped (ear fins would double up).
FACE_CELL = (998, 744, 1044, 767)
CORE      = (1008, 744, 1036, 767)          # skull core, ear fins excluded
face_core = recolour(army.crop(CORE), GOB_GREEN, chroma_keep=0.40, contrast=2.10)

face_core = tone_to_ref(face_core, "face cell")
R_FACE = (48, 590, 77, 624)                 # covers the donor face island x[50,75] y[592,622]
tile = Image.new("RGB", (R_FACE[2]-R_FACE[0], R_FACE[3]-R_FACE[1]))
fh = 30                                      # domed forehead is only a thin band; the painted
#   face must sit HIGH in the tile or the eyes land on the jaw once the cranium is inflated
tile.paste(flat_g.resize((tile.width, tile.height - fh), Image.LANCZOS), (0, 0))
tile.paste(face_core.resize((tile.width, fh), Image.LANCZOS), (0, tile.height - fh))
sheet.paste(tile, R_FACE[:2]); RECTS["face + forehead"] = R_FACE

# ---------------- 3. GARMENTS: set 10 NIGHT HOWLERS, red colorway ---------------------
# roster-correct for goblin spear chaff (Gloamwood Goblins); the red vest is the one
# colorway on the whole ORC & GOBLIN column with real internal contrast.
NH_VEST  = (1041, 220, 1070, 259)
NH_PANTS = (1041, 258, 1070, 298)
R_VEST  = (46, 269, 86, 313); paste(lift(army.crop(NH_VEST),  gain=1.75, gamma=0.78), R_VEST)
R_PANTS = (42, 313, 87, 358)
# The leg island maps hip->y315 and foot->y356 (verified: every z=0 foot poly lands on y356).
# The knee (z 0.51 of a 1.02 leg) therefore falls at y~336, so the breeches stop there and
# everything below is bare LEG & FOOT skin - that is where the painted shin/ankle/foot art
# actually gets used, and it puts a second light region low on the figure.
KNEE_Y = 336
paste(lift(army.crop(NH_PANTS), gain=1.28, gamma=0.86), (R_PANTS[0], R_PANTS[1], R_PANTS[2], KNEE_Y))
paste(leg_g, (R_PANTS[0], KNEE_Y, R_PANTS[2], R_PANTS[3]))
RECTS["vest (10 Night Howlers, red)"] = R_VEST
RECTS["breeches (10 Night Howlers)"]      = (R_PANTS[0], R_PANTS[1], R_PANTS[2], KNEE_Y)
RECTS["bare shins+feet (LEG & FOOT r6)"] = (R_PANTS[0], KNEE_Y, R_PANTS[2], R_PANTS[3])

# ---------------- 4. WEAPON swatches, so the spear rides the SAME material -------------
# from the ORC & GOBLIN "BELTS / BRACERS / MISC" and "HELMETS / HEADS" rows of the master
SRC_WOOD = (1198, 424, 1212, 444)    # plain planks of the crude round shield
SRC_IRON = ( 834, 425,  842, 437)    # grey steel helm, cheek plate (no specular hit)
R_WOOD = (186, 730, 206, 752); paste(lift(army.crop(SRC_WOOD), gain=1.95, gamma=0.78), R_WOOD)
R_IRON = (208, 730, 228, 752); paste(desat(lift(army.crop(SRC_IRON), gain=2.35, gamma=0.90)), R_IRON)
RECTS["spear shaft (wood)"] = R_WOOD
RECTS["spear head (iron)"]  = R_IRON

os.makedirs(os.path.dirname(DST), exist_ok=True)
sheet.save(DST)
print("WROTE", DST, os.path.getsize(DST), "bytes")
print()
for k, b in RECTS.items():
    print(f"  {k:32s} x[{b[0]},{b[2]}] y[{b[1]},{b[3]}]  mean RGB {mean_of(b).round(1)}")
print()
face_on_sheet = sheet.crop((R_FACE[0], R_FACE[3]-fh, R_FACE[2], R_FACE[3]))
fref = skin_pixels(face_on_sheet).mean(0)
ok = True
for lab, box in (("arms+hands", R_ARM), ("neck", R_NECK),
                 ("bare shins+feet", (R_PANTS[0], KNEE_Y, R_PANTS[2], R_PANTS[3]))):
    dd = skin_pixels(sheet.crop(box)).mean(0) - fref
    ok &= abs(dd).max() < 2.0
    print(f"TONE-MATCH  {lab:16s} vs face-cell SKIN delta/channel {dd.round(2)}"
          f"  -> {'PASS' if abs(dd).max() < 2.0 else 'FAIL'}")
d = np.zeros(3) if ok else np.array([9.,9.,9.])
shin = (R_PANTS[0], KNEE_Y, R_PANTS[2], R_PANTS[3])
print("value split  arms", mean_of(R_ARM).mean().round(1),
      " vest", mean_of(R_VEST).mean().round(1),
      " breeches", mean_of((R_PANTS[0],R_PANTS[1],R_PANTS[2],KNEE_Y)).mean().round(1),
      " shins", mean_of(shin).mean().round(1))
