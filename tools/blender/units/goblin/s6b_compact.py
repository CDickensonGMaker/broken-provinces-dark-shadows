"""Stage 5c - crop the working sheet down to ONLY the cells this unit samples, and remap
every UV onto the small canvas. The other unit sheets are 1.85-2.11 MB full-master copies,
which already blocks GLB export under the 1 MB texture law; this one ships at a few kB.

The remap is a pure TRANSLATION per rect, so texel density is bit-for-bit unchanged.
"""
import bpy, os, hashlib, struct
from PIL import Image

bpy.context.preferences.filepaths.save_version = 0
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_gb_work_sheet.png")
DST  = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\gb_units_sheet.png"
OW, OH = 1228, 819          # working-sheet dims (donor UV coordinate frame)
NW, NH = 256, 128           # shipped sheet

# name: (old rect on the working sheet, new origin on the compact sheet)
LAYOUT = {
    "arms+hands (ARM & HAND r6)":    ((40, 699, 136, 745), (0,   0)),
    "neck (TORSO FRONT r6)":         ((149, 699, 179, 725), (98,  0)),
    "skin swatch (TORSO FRONT r6)":  ((186, 699, 214, 727), (130, 0)),
    "spear shaft (wood)":            ((186, 730, 206, 752), (160, 0)),
    "spear head (iron)":             ((208, 730, 228, 752), (182, 0)),
    "vest (10 Night Howlers red)":   ((46, 269, 86, 313),   (0,  48)),
    "breeches + bare shins/feet":    ((42, 313, 87, 358),   (42, 48)),
    "face (CHILD FACES r1c2)":       ((48, 590, 77, 624),   (89, 48)),
}

# GUARD: this stage is NOT idempotent - it maps 1228x819 pixel coords onto 256x128. Running it
# twice (or running s7_spear after it) leaves half the UVs in the old frame and half in the new.
# The material's current image size is the tell.
_cur = bpy.data.images.get("gb_units_sheet")
assert _cur is None or tuple(_cur.size) == (OW, OH), (
    f"gb_units_sheet is already {tuple(_cur.size)} - UVs are in the compact frame. "
    "Re-run the chain from s6_uv_mat.py (and s7_spear.py) before this stage.")

work = Image.open(WORK).convert("RGB")
out = Image.new("RGB", (NW, NH), (0, 0, 0))
for k, (o, n) in LAYOUT.items():
    out.paste(work.crop(o), n)
# NOTE: the sheet is composited here but NOT written yet. It is saved only after the UV remap
# below has succeeded. Writing first meant a failed remap still left a NEW sheet on disk beside
# UVs that had not moved onto it - a mismatched pair, and the same class of half-applied state
# the ordering bug produced.

# ---------------- remap UVs ----------------
TOL = 0.75
objs = [bpy.data.objects[n] for n in ("gb_spearman_body", "gb_spearman_face", "gb_spearman_spear")]
unassigned = []
for ob in objs:
    uvl = ob.data.uv_layers.active
    for d in uvl.data:
        px = d.uv[0] * OW; py = (1.0 - d.uv[1]) * OH
        hit = None
        for k, (o, n) in LAYOUT.items():
            if o[0]-TOL <= px <= o[2]+TOL and o[1]-TOL <= py <= o[3]+TOL:
                hit = (o, n); break
        if hit is None:
            unassigned.append((ob.name, round(px, 1), round(py, 1))); continue
        o, n = hit
        nx = min(max(px - o[0], 0.0), o[2]-o[0]) + n[0]
        ny = min(max(py - o[1], 0.0), o[3]-o[1]) + n[1]
        d.uv = (nx / NW, 1.0 - ny / NH)
print("loops with no home rect:", len(unassigned), unassigned[:6])
assert not unassigned, "a UV fell outside every declared rect - the layout table is incomplete"

# ---------------- the remap held, so the sheet may now be written ----------------
out.save(DST, optimize=True)
print("WROTE", DST, os.path.getsize(DST), "bytes  (", NW, "x", NH, ")")
for k, (o, n) in LAYOUT.items():
    print(f"  {k:32s} old x[{o[0]},{o[2]}] y[{o[1]},{o[3]}]  ->  new x[{n[0]},{n[0]+o[2]-o[0]}] y[{n[1]},{n[1]+o[3]-o[1]}]")

# ---------------- repoint + pack ----------------
img = bpy.data.images["gb_units_sheet"]
if img.packed_file: img.unpack(method='REMOVE')
img.filepath = DST; img.reload(); img.pack()
print("image", img.name, img.size[:], "packed", img.packed_file is not None, "on disk", os.path.exists(DST))

for ob in objs:
    uu = [d.uv for d in ob.data.uv_layers.active.data]
    print(f"  {ob.name}: UV px x[{min(u[0] for u in uu)*NW:.1f},{max(u[0] for u in uu)*NW:.1f}]"
          f" y[{(1-max(u[1] for u in uu))*NH:.1f},{(1-min(u[1] for u in uu))*NH:.1f}]"
          f" in01={all(0<=u[0]<=1 and 0<=u[1]<=1 for u in uu)}")
def uvhash(me):
    l = me.uv_layers.active
    return hashlib.sha1(b"".join(struct.pack("<2f", *d.uv) for d in l.data)).hexdigest()
for ob in objs: print("  uvhash", ob.name, uvhash(ob.data))
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED")
