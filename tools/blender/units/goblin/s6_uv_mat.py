"""Stage 5b - gb_units_mat on gb_units_sheet.png, and repoint every degenerate-UV poly onto
a REAL cylindrical island on the green-skin swatch (TONE-MATCH LAW; the orc/skeleton/lizard
builds did the same rather than inheriting the flat-texel hack).
The human donor's material and UVs are NOT touched.
"""
import bpy, math, hashlib, struct, os
from mathutils import Vector

bpy.context.preferences.filepaths.save_version = 0
W, H = 1228, 819
# s6 works in the WORKING sheet's coordinate frame (1228x819, the donor UV space).
# s6b_compact.py then crops it to the shipped 256x128 sheet and remaps the UVs.
SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_gb_work_sheet.png")
R_SKIN = (186, 699, 214, 727)      # flat green skin swatch, from s5_sheet.py
R_ARM  = (40, 699, 136, 745)

body = bpy.data.objects["gb_spearman_body"]
face = bpy.data.objects["gb_spearman_face"]

# ---------------- ENTRY GUARD (added 2026-08-18 after the ordering repair) ----------------
# This stage assumes the body UVs are still the DONOR's, in the 1228x819 frame. It does not
# remap the body, so re-entering the chain here on a FINISHED unit leaves the body in the
# compact 256x128 frame while the material's image becomes 1228x819 - the two halves of the
# man then read different texels, which is exactly the ordering bug this chain was repaired
# for. s6b_compact.py only notices three stages later, via "a UV fell outside every declared
# rect". Name the failure here, at the stage that causes it.
#
# Measured tell: gb_units_sheet is absent on a fresh s1-s4 run, 1228x819 on a legitimate
# re-run of this stage, and 256x128 only when the UVs have already been compacted.
_cur = bpy.data.images.get("gb_units_sheet")
assert _cur is None or tuple(_cur.size) == (W, H), (
    f"gb_units_sheet is already {tuple(_cur.size)} - the UVs are in the COMPACT frame, so this "
    "stage would produce a mixed-frame unit. The chain is not re-enterable here: restart from "
    "s1_build.py (against the human donor blend) and run s1 s2 s3 s4 s6 s7 s6b in that order.")

# ---------------- material ----------------
img = bpy.data.images.get("gb_units_sheet")
if img is not None:
    # a previously PACKED image ignores the file on disk - unpack and reload or the sheet
    # rebuilt by s5 never reaches the material
    if img.packed_file: img.unpack(method='REMOVE')
    img.filepath = SHEET; img.reload()
else:
    img = bpy.data.images.load(SHEET, check_existing=True)
img.name = "gb_units_sheet"
mat = bpy.data.materials.get("gb_units_mat") or bpy.data.materials.new("gb_units_mat")
mat.use_nodes = True
nt = mat.node_tree
for n in list(nt.nodes):
    if n.type not in ('OUTPUT_MATERIAL',): nt.nodes.remove(n)
out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (-300, 0)
tex  = nt.nodes.new("ShaderNodeTexImage");       tex.location  = (-700, 0)
tex.image = img; tex.interpolation = 'Closest'
bsdf.inputs["Specular IOR Level"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 1.0
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
for ob in (body, face):
    ob.data.materials.clear(); ob.data.materials.append(mat)
print("material", mat.name, "-> image", img.name, img.size[:], "interp", tex.interpolation)

# ---------------- repoint degenerate polys ----------------
def px(u, v): return (u / W, 1.0 - v / H)

def cyl_island(ob, polys, rect, axis='Z', pad=1.0):
    """map each poly by angle-about-axis -> u, height -> v, into `rect` (pixel box)"""
    me = ob.data; uvl = me.uv_layers.active
    co = [me.vertices[i].co for p in polys for i in me.polygons[p].vertices]
    if axis == 'Z':
        ang = lambda c: math.atan2(c.y, c.x); hgt = lambda c: c.z
    else:
        ang = lambda c: math.atan2(c.y, c.z); hgt = lambda c: c.x
    A = [ang(c) for c in co]; Hh = [hgt(c) for c in co]
    a0, a1 = min(A), max(A); h0, h1 = min(Hh), max(Hh)
    da = (a1 - a0) or 1.0; dh = (h1 - h0) or 1.0
    x0, y0, x1, y1 = rect
    x0 += pad; y0 += pad; x1 -= pad; y1 -= pad
    for p in polys:
        for l in me.polygons[p].loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            u = x0 + (x1 - x0) * (ang(c) - a0) / da
            v = y1 - (y1 - y0) * (hgt(c) - h0) / dh
            uvl.data[l].uv = px(u, v)

def degenerates(ob, lim=1.0):
    me = ob.data; uvl = me.uv_layers.active; out = []
    for p in me.polygons:
        us = [uvl.data[l].uv for l in p.loop_indices]
        if (max(u[0] for u in us) - min(u[0] for u in us)) * W < lim and \
           (max(u[1] for u in us) - min(u[1] for u in us)) * H < lim:
            out.append(p.index)
    return out

deg = degenerates(body)
neck = [p for p in deg if body.data.polygons[p].center.z > 1.30]
hand = [p for p in deg if p not in neck]
print("degenerate polys before:", len(deg), " neck ring", len(neck), " hands", len(hand))
if neck: cyl_island(body, neck, R_SKIN, 'Z')
if hand: cyl_island(body, hand, (R_ARM[0], R_ARM[1], R_ARM[0]+22, R_ARM[3]), 'X')
print("degenerate polys after:", len(degenerates(body)))

# nose + ears: cylindrical about Z onto the skin swatch, so no single-texel sampling
cyl_island(face, [p.index for p in face.data.polygons], R_SKIN, 'Z')
print("face-object degenerate polys:", len(degenerates(face)),
      " unique UV coords:", len({(round(d.uv[0],6), round(d.uv[1],6)) for d in face.data.uv_layers.active.data}))

# ---------------- pack + gates ----------------
img.filepath = SHEET
img.pack()
print("image packed:", img.packed_file is not None, " on disk:", os.path.exists(SHEET))

for ob in (body, face):
    me = ob.data; uvl = me.uv_layers.active
    uu = [d.uv[0] for d in uvl.data]; vv = [d.uv[1] for d in uvl.data]
    print(f"{ob.name}: UV bbox px x[{min(uu)*W:.1f},{max(uu)*W:.1f}] y[{(1-max(vv))*H:.1f},{(1-min(vv))*H:.1f}]"
          f"  in-range={all(0<=u<=1 for u in uu) and all(0<=v<=1 for v in vv)}")
def uvhash(me):
    l = me.uv_layers.active
    return hashlib.sha1(b"".join(struct.pack("<2f", *d.uv) for d in l.data)).hexdigest()
print("body UV hash", uvhash(body.data), " face UV hash", uvhash(face.data))
print("human donor material still", [m.name for m in bpy.data.objects["he_spearman_body"].data.materials])
bad = [o.name for o in bpy.data.objects if ".00" in o.name] + \
      [m.name for m in bpy.data.materials if ".00" in m.name] + \
      [i.name for i in bpy.data.images if ".00" in i.name]
print("name collisions:", bad)
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED")
