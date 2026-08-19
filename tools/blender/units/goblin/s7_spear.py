"""Stage 6 - crude_spear from the horde armory, bone-parented to mixamorig:RightHand.
A spear over the shortbow: the donor is the spearman, the horde roster puts goblin spear
chaff on this body, and a spear reads in a static lineup where a bow does not.

bpy.ops.object.parent_set poll-fails over the MCP bridge (RECIPE §2), so the parent is set
by field + matrix directly - which also works headless and is deterministic.

The GLB ships two flat materials; both are dropped and its polys re-UV'd onto the wood and
iron swatches of gb_units_sheet, so the whole man stays ONE material / ONE image.
"""
import bpy, math, os
from mathutils import Matrix, Vector

bpy.context.preferences.filepaths.save_version = 0
W, H = 1228, 819
R_WOOD = (186, 730, 206, 752)
R_IRON = (208, 730, 228, 752)
GLB = r"D:\Projects\Asset COllector\armory\exports\horde\crude_spear.glb"
TARGET_LEN = 2.05     # metres, absolute. See the note printed at the end.

rig  = bpy.data.objects["PSXRig_goblin"]
body = bpy.data.objects["gb_spearman_body"]
mat  = bpy.data.materials["gb_units_mat"]

for o in [o for o in bpy.data.objects if o.name.startswith("gb_spearman_spear")]:
    bpy.data.objects.remove(o, do_unlink=True)
# purge the orphan mesh too, or the re-import lands as gb_spearman_spear_mesh.001
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for d in list(coll):
        if d.users == 0 and not d.use_fake_user: coll.remove(d)

before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
new = [o for o in bpy.data.objects if o not in before]
spear = next(o for o in new if o.type == 'MESH')
for o in new:
    if o is not spear: bpy.data.objects.remove(o, do_unlink=True)
old_mats = [m.name for m in spear.data.materials]

# Thicken only the SHAFT: at r=0.013 it is a hairline once the man is 1.33 m tall. The head
# (r up to 0.034) and butt are left alone - fattening those turned the point into a blob.
# Length is untouched either way.
SHAFT_FAT, R_FULL, R_NONE = 1.55, 0.016, 0.024
for v in spear.data.vertices:
    r = math.hypot(v.co.x, v.co.z)
    t = min(1.0, max(0.0, (R_NONE - r) / (R_NONE - R_FULL)))
    k = 1.0 + (SHAFT_FAT - 1.0) * (t*t*(3-2*t))
    v.co.x *= k; v.co.z *= k

# ---- re-UV by the GLB's own material split, then collapse to one material ----
me = spear.data
uvl = me.uv_layers.active or me.uv_layers.new(name="UVMap")
iron_slots = {i for i, m in enumerate(me.materials) if m and "iron" in m.name.lower()}
def box_map(polys, rect, pad=1.0):
    co = [me.vertices[v].co for p in polys for v in me.polygons[p].vertices]
    a0, a1 = min(c.y for c in co), max(c.y for c in co)
    b0, b1 = min(math.atan2(c.z, c.x) for c in co), max(math.atan2(c.z, c.x) for c in co)
    da = (a1 - a0) or 1.0; db = (b1 - b0) or 1.0
    x0, y0, x1, y1 = rect[0]+pad, rect[1]+pad, rect[2]-pad, rect[3]-pad
    for p in polys:
        for l in me.polygons[p].loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            u = x0 + (x1-x0) * (math.atan2(c.z, c.x) - b0) / db
            v = y1 - (y1-y0) * (c.y - a0) / da
            uvl.data[l].uv = (u / W, 1.0 - v / H)
iron = [p.index for p in me.polygons if p.material_index in iron_slots]
wood = [p.index for p in me.polygons if p.material_index not in iron_slots]
box_map(iron, R_IRON); box_map(wood, R_WOOD)
me.materials.clear(); me.materials.append(mat)
for p in me.polygons: p.material_index = 0
print("spear polys iron", len(iron), "wood", len(wood), "dropped materials", old_mats)

spear.name = "gb_spearman_spear"; me.name = "gb_spearman_spear_mesh"

# ---- bone-parent by field + matrix (RECIPE §2) ----
BONE = "mixamorig:RightHand"
pb = rig.pose.bones[BONE]
spear.parent = rig; spear.parent_type = 'BONE'; spear.parent_bone = BONE
# glTF spear runs along local +Y with the grip at the origin; rotate +Y -> world +Z, tilt back
k = TARGET_LEN / max(spear.dimensions)
world = (Matrix.Translation(rig.matrix_world @ pb.head)
         @ Matrix.Rotation(math.radians(90), 4, 'X')
         @ Matrix.Rotation(math.radians(-9), 4, 'Z')
         @ Matrix.Scale(k, 4)
         @ Matrix.Translation((0, -0.30, 0)))     # slide the grip up the shaft
bone_mx = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
spear.matrix_basis = bone_mx.inverted() @ world
assert not spear.modifiers, "bone-parented gear must carry no armature modifier (FAILURE MODE 7)"

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = spear.evaluated_get(dg)
pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
zs = [p.z for p in pts]
print("spear world length", round(max(spear.dimensions[i]*abs(spear.matrix_world.to_scale()[i]) for i in range(3)), 3),
      "m   world z", round(min(zs), 3), "->", round(max(zs), 3))
gzs = [ (body.matrix_world @ v.co).z for v in body.data.vertices ]
gh = max(gzs) - min(gzs)
print(f"goblin standing height {gh:.3f} m   spear/height ratio {(max(zs)-min(zs))/gh:.2f}x"
      f"   (human reference: 2.25 m spear on a 1.80 m man = 1.25x)")
print("hand world", tuple(round(x,3) for x in (rig.matrix_world @ pb.head)))
print("tris", sum(len(p.vertices)-2 for p in me.polygons), "materials", [m.name for m in me.materials])
bad = [o.name for o in bpy.data.objects if ".00" in o.name] + \
      [m.name for m in bpy.data.materials if ".00" in m.name] + \
      [i.name for i in bpy.data.images if ".00" in i.name] + \
      [m.name for m in bpy.data.meshes if ".00" in m.name]
print("name collisions:", bad)
for coll in (bpy.data.materials, bpy.data.meshes, bpy.data.images):
    for d in list(coll):
        if d.users == 0 and not d.use_fake_user: coll.remove(d)
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED")
