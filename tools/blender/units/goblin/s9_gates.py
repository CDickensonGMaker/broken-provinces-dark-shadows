"""Final acceptance gates + per-index vertex comparison vs the human donor.
Prints JSON at the end for the README. Does not modify the file except to purge orphans.
"""
import bpy, hashlib, struct, json, os, math
from mathutils import Vector

bpy.context.preferences.filepaths.save_version = 0
W, H = 1228, 819
SHEET = r"D:\Projects\BP_RTS_Dark_Shadows\assets\textures\units\gb_units_sheet.png"
sc = bpy.context.scene
R = {}
fail = []

def vhash(me): return hashlib.sha1(b"".join(struct.pack("<3f", *v.co) for v in me.vertices)).hexdigest()
def uvhash(me):
    l = me.uv_layers.active
    return hashlib.sha1(b"".join(struct.pack("<2f", *d.uv) for d in l.data)).hexdigest()

body = bpy.data.objects["gb_spearman_body"]
face = bpy.data.objects["gb_spearman_face"]
spear = bpy.data.objects["gb_spearman_spear"]
rig  = bpy.data.objects["PSXRig_goblin"]
hum  = bpy.data.objects["he_spearman_body"]

# ---- 1. fingerprint ----
counts = (len(body.data.vertices), len(body.data.polygons), len(body.data.loops), len(body.vertex_groups))
R["fingerprint"] = {"verts": counts[0], "polys": counts[1], "loops": counts[2], "vgroups": counts[3]}
if counts != (263, 262, 958, 34): fail.append(f"fingerprint {counts}")

# ---- 2. per-index vertex comparison vs the donor (NEVER by span - FAILURE MODE 2) ----
d = [(body.data.vertices[i].co - hum.data.vertices[i].co).length for i in range(263)]
moved = sum(1 for x in d if x > 1e-6)
R["vs_donor"] = {"moved": moved, "of": 263, "max_mm": round(max(d)*1000, 1),
                 "mean_moved_mm": round(sum(x for x in d if x > 1e-6)/max(moved,1)*1000, 1)}
bands = {}
for i, x in enumerate(d):
    z = hum.data.vertices[i].co.z
    k = "head z>1.60" if z > 1.60 else "torso 1.02-1.60" if z > 1.02 else "legs z<1.02"
    if abs(hum.data.vertices[i].co.x) > 0.20 and z > 1.05: k = "arms |x|>0.20"
    b = bands.setdefault(k, [0, 0, 0.0])
    b[0] += 1; b[1] += 1 if x > 1e-6 else 0; b[2] = max(b[2], x*1000)
R["vs_donor"]["by_band"] = {k: {"verts": v[0], "moved": v[1], "max_mm": round(v[2],1)} for k, v in bands.items()}

# ---- 3. hashes ----
R["hashes"] = {"gb_body_v": vhash(body.data), "gb_body_uv": uvhash(body.data),
               "gb_face_v": vhash(face.data), "gb_face_uv": uvhash(face.data),
               "he_body_v(donor, must be unchanged)": vhash(hum.data)}
if vhash(hum.data) != "5038056055b392cf9dea6c8ac0e7936b01a37c46":
    fail.append("HUMAN DONOR MESH WAS MODIFIED")

# ---- 4. weights / orphans ----
bones = {b.name for b in rig.data.bones}
wr = {}
for ob in (body, face):
    sums = [sum(g.weight for g in v.groups) for v in ob.data.vertices]
    orph = [g.name for g in ob.vertex_groups if g.name not in bones]
    unw = sum(1 for v in ob.data.vertices if not v.groups)
    wr[ob.name] = {"min": round(min(sums), 6), "max": round(max(sums), 6),
                   "unweighted": unw, "orphan_groups": orph}
    if abs(min(sums)-1) > 1e-4 or abs(max(sums)-1) > 1e-4 or unw or orph:
        fail.append(f"weights {ob.name} {wr[ob.name]}")
R["weights"] = wr

# ---- 5. tris / materials / image ----
tri = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons)
R["tris"] = {"body": tri(body), "face(nose+ears)": tri(face), "spear": tri(spear),
             "whole man": tri(body)+tri(face)+tri(spear)}
mats = sorted({m.name for o in (body, face, spear) for m in o.data.materials})
imgs = [(i.name, i.size[0], i.size[1], bool(i.packed_file), os.path.exists(bpy.path.abspath(i.filepath)))
        for i in bpy.data.images if i.name != "Render Result"]
R["materials"] = mats
R["images"] = imgs
if mats != ["gb_units_mat"]: fail.append(f"more than one goblin material: {mats}")
for n, w, h, packed, ondisk in imgs:
    if n == "gb_units_sheet" and not (packed and ondisk): fail.append("sheet not packed AND on disk")
R["sheet_bytes_on_disk"] = os.path.getsize(SHEET)

# ---- 6. degenerate UVs / UV range ----
def degen(ob):
    uvl = ob.data.uv_layers.active; n = 0
    for p in ob.data.polygons:
        us = [uvl.data[l].uv for l in p.loop_indices]
        if (max(u[0] for u in us)-min(u[0] for u in us))*W < 1 and \
           (max(u[1] for u in us)-min(u[1] for u in us))*H < 1: n += 1
    return n
R["degenerate_uv_polys"] = {o.name: degen(o) for o in (body, face, spear)}
if any(R["degenerate_uv_polys"].values()): fail.append("degenerate UV polys remain")
uu = [d.uv for o in (body, face, spear) for d in o.data.uv_layers.active.data]
R["uv_in_0_1"] = all(0 <= u[0] <= 1 and 0 <= u[1] <= 1 for u in uu)
if not R["uv_in_0_1"]: fail.append("UVs outside 0-1")

# ---- 7. names / rig / scale ----
bad = [o.name for o in bpy.data.objects if ".00" in o.name] + \
      [m.name for m in bpy.data.meshes if ".00" in m.name] + \
      [m.name for m in bpy.data.materials if ".00" in m.name] + \
      [i.name for i in bpy.data.images if ".00" in i.name] + \
      [a.name for a in bpy.data.actions if ".00" in a.name]
R["name_collisions"] = bad
if bad: fail.append(f"name collisions {bad}")
R["rig"] = {"bones": len(rig.data.bones), "pose_position": rig.data.pose_position,
            "object_scale": [round(s, 4) for s in rig.scale],
            "colon_naming": all(":" in b.name for b in rig.data.bones),
            "pose_identity": max(abs(1-abs(pb.rotation_quaternion.w)) for pb in rig.pose.bones) < 1e-5}
if tuple(round(s,4) for s in rig.scale) != (0.7, 0.7, 0.7): fail.append("armature scale is not 0.7")
if len(rig.data.bones) != 41: fail.append("bone count != 41")

# ---- 8. spear parenting ----
R["spear"] = {"parent": spear.parent.name, "parent_type": spear.parent_type,
              "parent_bone": spear.parent_bone, "modifiers": [m.type for m in spear.modifiers]}
if spear.modifiers: fail.append("spear has modifiers (FAILURE MODE 7)")

# ---- 9. heights, evaluated ----
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def evz(objs):
    zs = []
    for o in objs:
        ev = o.evaluated_get(dg)
        zs += [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
    return min(zs), max(zs)
g0, g1 = evz([body, face]); h0, h1 = evz([hum])
s0, s1 = evz([spear])
R["heights_m"] = {"goblin": round(g1-g0, 4), "human_donor": round(h1-h0, 4),
                  "goblin/human": round((g1-g0)/(h1-h0), 4),
                  "spear_z_extent": round(s1-s0, 3),
                  "spear/goblin_height": round((s1-s0)/(g1-g0), 2)}

# ---- 10. no loose/stray geometry ----
loose = [o.name for o in sc.objects if o.type == 'MESH' and
         not o.name.startswith(("gb_", "he_", "or_"))]
R["stray_meshes"] = loose
R["objects"] = sorted(o.name for o in sc.objects)
R["actions"] = sorted(a.name for a in bpy.data.actions)

for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures):
    n = [d.name for d in coll if d.users == 0 and not d.use_fake_user]
    for d in list(coll):
        if d.users == 0 and not d.use_fake_user: coll.remove(d)
    if n: print("purged orphans:", n)

print(json.dumps(R, indent=1))
print("\nFAILURES:", fail if fail else "NONE - all gates pass")
bpy.ops.wm.save_mainfile(compress=True)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gates.json"), "w").write(json.dumps(R, indent=1))
