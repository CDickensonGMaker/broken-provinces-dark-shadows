"""Stage 1 - goblin_units.blend: duplicate human donor, shrink rig 0.7, mesh race treatment.
Run:  blender -b <human_empire_units.blend> --python s1_build.py
Saves to the goblin blend. NEVER saves over the donor.

Selection is MIRRORED-GEOMETRIC, not dominant-bone: the donor's dominant-bone assignment
is asymmetric (LeftArm 12 verts vs RightArm 19) and would have thinned the two arms by
different amounts. Measured, not assumed.
"""
import bpy, hashlib, struct, math
from mathutils import Vector

OUT = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\horde\goblin_units.blend"
GOB_SCALE = 0.7

def vhash(me): return hashlib.sha1(b"".join(struct.pack("<3f", *v.co) for v in me.vertices)).hexdigest()
def uvhash(me):
    l = me.uv_layers.active
    return hashlib.sha1(b"".join(struct.pack("<2f", *d.uv) for d in l.data)).hexdigest()
def smooth(t): t = max(0.0, min(1.0, t)); return t*t*(3-2*t)

bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
hum_rig  = bpy.data.objects["PSXRig_spearman"]
hum_body = bpy.data.objects["he_spearman_body"]
DONOR_VH, DONOR_UVH = vhash(hum_body.data), uvhash(hum_body.data)
DONOR_CO = [v.co.copy() for v in hum_body.data.vertices]
print("DONOR vhash", DONOR_VH, "uvhash", DONOR_UVH)

rig = hum_rig.copy(); rig.data = hum_rig.data.copy()
rig.name = "PSXRig_goblin"; rig.data.name = "PSXRig_goblin_data"
sc.collection.objects.link(rig)
body = hum_body.copy(); body.data = hum_body.data.copy()
body.name = "gb_spearman_body"; body.data.name = "gb_spearman_body_mesh"
sc.collection.objects.link(body)
body.parent = rig
body.matrix_parent_inverse = hum_body.matrix_parent_inverse.copy()
for m in body.modifiers:
    if m.type == 'ARMATURE': m.object = rig
rig.location = (1.5, 0.0, 0.0)
rig.scale = (GOB_SCALE,)*3
rig.data.pose_position = 'POSE'

me = body.data; V = me.vertices
gname = {g.index: g.name for g in body.vertex_groups}
dom = {v.index: (gname[max(v.groups, key=lambda g: g.weight).group] if v.groups else "") for v in V}
HANDCHAIN = ("Hand",)          # Hand, HandThumb*, HandIndex*
FOOTCHAIN = ("Foot", "Toe")

# ---------- 1a. ARMS: radial 0.85, smooth ramp, hands untouched ----------
ARM_K, ARM_IN, ARM_OUT = 0.85, 0.18, 0.28
def is_hand(i): return any(h in dom[i] for h in HANDCHAIN)
arm_idx = [v.index for v in V if abs(v.co.x) >= ARM_IN and v.co.z > 1.05 and not is_hand(v.index)]
# axis fitted on the LEFT arm only, then mirrored -> exact symmetry
L = [i for i in arm_idx if V[i].co.x > 0]
lo = [V[i].co for i in L if V[i].co.x < 0.30]
hi = [V[i].co for i in L if V[i].co.x > 0.45]
p0 = sum(lo, Vector())/len(lo); p1 = sum(hi, Vector())/len(hi)
AD = (p1 - p0); AD.normalize()
print("ARM axis p0", tuple(round(x,4) for x in p0), "dir", tuple(round(x,4) for x in AD),
      "down-angle deg", round(math.degrees(math.asin(-AD.z)), 2))
n_arm = 0
for i in arm_idx:
    co = V[i].co; s = 1.0 if co.x > 0 else -1.0
    a0 = Vector((p0.x*s, p0.y, p0.z)); ad = Vector((AD.x*s, AD.y, AD.z))
    k = 1.0 - (1.0 - ARM_K) * smooth((abs(co.x) - ARM_IN) / (ARM_OUT - ARM_IN))
    r = co - a0; ax = r.dot(ad); perp = r - ad*ax
    V[i].co = a0 + ad*ax + perp*k
    n_arm += 1
print("ARM verts", n_arm, "(L", len(L), "R", n_arm-len(L), ")")

# ---------- 1b. LEGS: radial 0.85 over the thigh+shin, ankle/foot untouched ----------
LEG_K = 0.85
def is_foot(i): return any(h in dom[i] for h in FOOTCHAIN)
leg_idx = [v.index for v in V if 0.14 < v.co.z < 1.00 and abs(v.co.x) >= 0.02 and not is_foot(v.index)]
cx = sum(abs(V[i].co.x) for i in leg_idx)/len(leg_idx)
cy = sum(V[i].co.y      for i in leg_idx)/len(leg_idx)
print("LEG axis |x|", round(cx,4), "y", round(cy,4))
n_leg = 0
for i in leg_idx:
    co = V[i].co; s = 1.0 if co.x > 0 else -1.0
    # taper off at the crotch (z->1.00) and at the ankle (z->0.14)
    k = 1.0 - (1.0 - LEG_K) * min(smooth((1.00 - co.z)/0.12), smooth((co.z - 0.14)/0.10))
    ax_x, ax_y = s*cx, cy
    V[i].co.x = ax_x + (co.x - ax_x)*k
    V[i].co.y = ax_y + (co.y - ax_y)*k
    n_leg += 1
print("LEG verts", n_leg, "(L", sum(1 for i in leg_idx if V[i].co.x>0), ")")

# ---------- 2. CRANIUM: inflate above the brow, biased BACK(+Y) and UP(+Z) ----------
BROW_Z, TOP_Z = 1.615, 1.720   # full inflation ABOVE the brow line, 1.0 at the jaw
PIV = Vector((0.0, -0.020, 1.640))
X_GAIN, Y_GAIN, Z_GAIN, BACK_BIAS, UP_BIAS = 0.40, 0.30, 0.35, 0.030, 0.018
n_cr = 0; mx_cr = 0.0
for v in V:
    if v.co.z <= BROW_Z: continue
    w = smooth((v.co.z - BROW_Z) / (TOP_Z - BROW_Z)); old = v.co.copy()
    v.co.x = v.co.x * (1 + X_GAIN*w)
    v.co.y = PIV.y + (v.co.y - PIV.y)*(1 + Y_GAIN*w) + BACK_BIAS*w
    v.co.z = PIV.z + (v.co.z - PIV.z)*(1 + Z_GAIN*w) + UP_BIAS*w
    n_cr += 1; mx_cr = max(mx_cr, (v.co-old).length)
print("CRANIUM verts", n_cr, "max move mm", round(mx_cr*1000, 1))

# ---------- 2b. HEAD SCALE: 1.12 about the neck joint - the WC3/goblin "head sunk into the
# shoulders" read. Absolute head size then lands near the human's despite the 0.7 armature.
HEAD_K, HEAD_PIV_Z = 1.12, 1.600
hp = Vector((0.0, -0.015, HEAD_PIV_Z))
n_hd = 0
for v in V:
    if v.co.z <= 1.545: continue
    w = smooth((v.co.z - 1.545) / (HEAD_PIV_Z - 1.545))   # 0 at the neck base, 1 at the jaw
    k = 1.0 + (HEAD_K - 1.0) * w
    v.co = hp + (v.co - hp) * k
    n_hd += 1
print("HEAD SCALE verts", n_hd, "k", HEAD_K)

# ---------- 3. JAW: narrow + receding, so the inflated cranium dominates the face ----------
JAW_LO, JAW_HI, JAW_NARROW, JAW_BACK = 1.600, 1.690, 0.88, 0.020
n_jaw = 0; mx_jaw = 0.0
for v in V:
    if not (JAW_LO < v.co.z < JAW_HI): continue
    w = smooth((JAW_HI - v.co.z) / (JAW_HI - JAW_LO)) * smooth((v.co.z - 1.585) / 0.030)
    if w <= 0: continue
    old = v.co.copy()
    v.co.x *= (1.0 - (1.0 - JAW_NARROW) * w)
    if v.co.y < -0.02:                      # front of the face only - recede the chin
        v.co.y += JAW_BACK * w * min(1.0, (-0.02 - v.co.y) / 0.06)
    n_jaw += 1; mx_jaw = max(mx_jaw, (v.co - old).length)
print("JAW verts", n_jaw, "max move mm", round(mx_jaw*1000, 1))

# ---------- gates ----------
counts = (len(me.vertices), len(me.polygons), len(me.loops), len(body.vertex_groups))
assert counts == (263, 262, 958, 34), f"FINGERPRINT BROKEN {counts}"
assert uvhash(me) == DONOR_UVH, "UVs moved during a vertex-only pass - BUG"
# symmetry gate: every vert must have a mirror partner within 0.1 mm
pos = {(round(v.co.x,5), round(v.co.y,5), round(v.co.z,5)) for v in V}
asym = 0
for v in V:
    if abs(v.co.x) < 1e-5: continue
    if not any(abs(-v.co.x-p[0])<1e-4 and abs(v.co.y-p[1])<1e-4 and abs(v.co.z-p[2])<1e-4 for p in pos):
        asym += 1
print("SYMMETRY: verts with no mirror partner =", asym)
dpos = {(round(c.x,5), round(c.y,5), round(c.z,5)) for c in DONOR_CO}
dasym = sum(1 for c in DONOR_CO if abs(c.x) >= 1e-5 and not any(
    abs(-c.x-p[0])<1e-4 and abs(c.y-p[1])<1e-4 and abs(c.z-p[2])<1e-4 for p in dpos))
print("SYMMETRY baseline (donor, untouched) =", dasym)
moved = sum(1 for i, v in enumerate(V) if (v.co-DONOR_CO[i]).length > 1e-6)
mxm   = max((v.co-DONOR_CO[i]).length for i, v in enumerate(V))
tris  = sum(len(p.vertices)-2 for p in me.polygons)
print(f"GATE counts {counts} tris {tris}  moved {moved}/263 max {round(mxm*1000,1)} mm")
print("GOBLIN vhash", vhash(me), "uvhash", uvhash(me))
xs=[v.co.x for v in V]; zs=[v.co.z for v in V]
print("model X span", round(max(xs)-min(xs),4), "Z", round(min(zs),4), round(max(zs),4))
print("standing height @", GOB_SCALE, "=", round((max(zs)-min(zs))*GOB_SCALE, 4), "m")
# shoulder/arm width report
print("arm max |x| now", round(max(abs(x) for x in xs),4))

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("SAVED", OUT)
