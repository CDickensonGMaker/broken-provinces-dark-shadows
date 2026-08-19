"""Stage 2 - nose wedge + ear fins on a SEPARATE mesh object so the body's
263/262/958/34 fingerprint stays invariant (lizard snout/tail precedent).
Skinned like the lizard snout: armature-modifier child of PSXRig_goblin with a single
vertex group mixamorig:Head at weight 1.0, and the body's object scale (1, 1.13, 1),
so it lives in the same local space the body geometry was authored in.
"""
import bpy, bmesh
from mathutils import Vector

F = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units\horde\goblin_units.blend"
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
rig  = bpy.data.objects["PSXRig_goblin"]
body = bpy.data.objects["gb_spearman_body"]
V = body.data.vertices

# where the inflated skull actually is - measured, not assumed
front = min(V, key=lambda v: v.co.y)
side  = max((v for v in V if v.co.z > 1.70), key=lambda v: v.co.x)
top   = max(V, key=lambda v: v.co.z)
print("measured skull: front", tuple(round(x,4) for x in front.co),
      " side", tuple(round(x,4) for x in side.co), " top", tuple(round(x,4) for x in top.co))

verts, faces = [], []
def add(vs, fs):
    o = len(verts); verts.extend(vs); faces.extend([tuple(o+i for i in f) for f in fs])

# ---------------- NOSE: 6 verts / 6 tris, root ring buried inside the skull ----------------
# root diamond sits 15 mm INSIDE the face surface so its open ring never shows
A = (0.000, -0.100, 1.762)   # bridge top
B = ( 0.046, -0.086, 1.708)  # +x wing
D = (0.000, -0.096, 1.654)   # septum root
C = (-0.046, -0.086, 1.708)  # -x wing
T1 = ( 0.019, -0.207, 1.677) # tip edge, drooping ~15 deg
T2 = (-0.019, -0.207, 1.677)
add([A,B,D,C,T1,T2],
    [(0,1,4), (0,4,5), (0,5,3),        # upper
     (1,2,4), (2,5,4), (2,3,5)])       # lower
NOSE_LEN = abs(T1[1] - ((A[1]+B[1])/2))
NOSE_DROOP_Z = ((A[2]+D[2])/2) - T1[2]

# ---------------- EARS: thin swept-back triangular fin, 6 verts / 6 tris each ----------
# root edge is buried in the skull side (skull half-width measured above)
def ear(s):
    """trapezoidal swept-back fin: 8 verts / 10 tris. Root edge buried in the skull."""
    TH = 0.012*s                                   # sheet thickness
    Rt = ( 0.100*s, -0.030, 1.775)                 # root leading (front-top)
    Rb = ( 0.100*s,  0.048, 1.698)                 # root trailing (back-bottom)
    Tt = ( 0.212*s,  0.062, 1.868)                 # tip leading, above the crown
    Tb = ( 0.198*s,  0.122, 1.762)                 # tip trailing, swept back
    outer = [Rt, Rb, Tb, Tt]
    inner = [(p[0]-TH, p[1], p[2]) for p in outer]
    o = len(verts)
    verts.extend(outer + inner)
    q = lambda a,b,c,d: (o+a, o+b, o+c, o+d)
    faces.extend([
        q(0,1,2,3),          # outer sheet
        q(7,6,5,4),          # inner sheet
        q(3,2,6,7),          # tip edge
        q(0,3,7,4),          # leading (top) rim
        q(1,5,6,2),          # trailing (bottom) rim
    ])
ear(1.0); ear(-1.0)

# s1 scaled the head 1.12 about (0,-0.015,1.600) AFTER these coords were authored - apply the
# same transform so the nose/ears keep their fit to the skull they were measured against.
HP = Vector((0.0, -0.015, 1.600)); HEAD_K = 1.12
verts = [tuple(HP + (Vector(v) - HP) * HEAD_K) for v in verts]

me = bpy.data.meshes.new("gb_spearman_face_mesh")
me.from_pydata([Vector(v) for v in verts], [], faces)
me.validate(); me.update()
obj = bpy.data.objects.new("gb_spearman_face", me)
sc.collection.objects.link(obj)
obj.scale = body.scale.copy()            # (1, 1.13, 1) - same authoring space as the body
obj.parent = rig
obj.matrix_parent_inverse = body.matrix_parent_inverse.copy()
vg = obj.vertex_groups.new(name="mixamorig:Head")
vg.add(range(len(me.vertices)), 1.0, 'REPLACE')
m = obj.modifiers.new("Armature", 'ARMATURE'); m.object = rig
obj.data.materials.append(body.data.materials[0])

# recalc normals outward from the head centre
# UV layer: everything parked on a green-skin patch; stage 4 repoints it precisely
uvl = me.uv_layers.new(name="UVMap")
for d in uvl.data: d.uv = (0.5, 0.5)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free(); me.update()

tris = sum(len(p.vertices)-2 for p in me.polygons)
print("FACE OBJ verts", len(me.vertices), "polys", len(me.polygons), "tris", tris)
print("nose length local", round(NOSE_LEN,4), "-> world m @0.7 =",
      round(NOSE_LEN*1.13*0.7, 4), " droop deg", round(__import__('math').degrees(__import__('math').atan2(NOSE_DROOP_Z, NOSE_LEN)),1))
xs=[v.co.x for v in me.vertices]
print("ear span local", round(max(xs)-min(xs),4), "vs skull width", round(2*side.co.x,4))

# body fingerprint must be untouched by this stage
c = (len(body.data.vertices), len(body.data.polygons), len(body.data.loops), len(body.vertex_groups))
assert c == (263,262,958,34), c
print("BODY fingerprint intact", c)

# no .00x collisions
bad = [o.name for o in bpy.data.objects if ".00" in o.name] + \
      [m.name for m in bpy.data.meshes if ".00" in m.name]
print("name collisions:", bad)
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED")
