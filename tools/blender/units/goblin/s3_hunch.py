"""Stage 3 - the scuttle hunch, authored by RECIPE §3a method B:
    pose the bones -> bake the DEFORMED mesh into mesh data -> Apply Pose as Rest Pose.
A rest-bone rotation alone adds only +1.7 deg and wrecks gaze (measured, orc gate).

Traps avoided:
  * rotation_mode is left on QUATERNION. Setting it to 'XYZ' silently makes every Mixamo
    quaternion channel a no-op on exactly the bones you posed.
  * local X pitch only; bone rolls untouched.
"""
import bpy, math, hashlib, struct
from mathutils import Quaternion, Vector

bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
rig  = bpy.data.objects["PSXRig_goblin"]
MESHES = [bpy.data.objects["gb_spearman_body"], bpy.data.objects["gb_spearman_face"]]

# deeper than the orc's 18 deg cumulative
HUNCH = {
    "mixamorig:Spine":      9.0,
    "mixamorig:Spine1":     7.0,
    "mixamorig:Spine2":     5.0,
    "mixamorig:Neck":     -11.0,   # counter-rotation keeps gaze level
    "mixamorig:Head":      -7.0,
    "mixamorig:LeftShoulder":  6.0,
    "mixamorig:RightShoulder": 6.0,
    "mixamorig:LeftLeg":       5.0,   # knee pre-bend, skulking gait
    "mixamorig:RightLeg":      5.0,
    "mixamorig:LeftUpLeg":    -3.0,   # hips counter so the feet stay under him
    "mixamorig:RightUpLeg":   -3.0,
}
print("cumulative spine pitch =", sum(HUNCH[b] for b in
      ("mixamorig:Spine","mixamorig:Spine1","mixamorig:Spine2")), "deg")

for o in bpy.data.objects:
    o.hide_set(False); o.hide_viewport = False; o.hide_render = False
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='OBJECT')
for o in bpy.context.selected_objects: o.select_set(False)
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='POSE')

for name, deg in HUNCH.items():
    pb = rig.pose.bones[name]
    assert pb.rotation_mode == 'QUATERNION', f"{name} rotation_mode is {pb.rotation_mode} - Mixamo quats would no-op"
    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(deg))
bpy.context.view_layer.update()

# ---- bake the deformed mesh into mesh data ----
dg = bpy.context.evaluated_depsgraph_get()
for ob in MESHES:
    ev = ob.evaluated_get(dg)
    co = [v.co.copy() for v in ev.data.vertices]
    assert len(co) == len(ob.data.vertices), "evaluated vert count differs - modifier stack is not deform-only"
    mx = 0.0
    for i, v in enumerate(ob.data.vertices):
        mx = max(mx, (co[i] - v.co).length); v.co = co[i]
    ob.data.update()
    print("BAKED", ob.name, "max vert displacement mm", round(mx*1000, 1))

# ---- Apply Pose as Rest Pose ----
win = bpy.context.window_manager.windows[0]
area = next(a for a in win.screen.areas if a.type in ('VIEW_3D','PROPERTIES','OUTLINER'))
with bpy.context.temp_override(window=win, area=area, active_object=rig,
                               selected_objects=[rig], object=rig):
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='OBJECT')

# ---- verify the pose really is identity now, and rest carries the hunch ----
worst = 0.0
for pb in rig.pose.bones:
    q = pb.rotation_quaternion
    worst = max(worst, abs(1.0 - abs(q.w)))
print("pose channels now identity: max |1-|w|| =", round(worst, 8))
assert worst < 1e-5, "pose was not consumed by armature_apply"

def bone_pitch(a, b):
    d = (rig.data.bones[b].head_local - rig.data.bones[a].head_local)
    return math.degrees(math.atan2(-d.y, d.z))
print("REST hips->neck pitch (deg, +=forward lean):",
      round(bone_pitch("mixamorig:Hips", "mixamorig:Neck"), 2))
print("REST neck->head-top pitch:",
      round(bone_pitch("mixamorig:Neck", "mixamorig:HeadTop_End"), 2))

body = MESHES[0]
counts = (len(body.data.vertices), len(body.data.polygons), len(body.data.loops), len(body.vertex_groups))
assert counts == (263, 262, 958, 34), counts
def vhash(me): return hashlib.sha1(b"".join(struct.pack("<3f", *v.co) for v in me.vertices)).hexdigest()
print("GATE counts", counts, "vhash", vhash(body.data))
zs = [v.co.z for v in body.data.vertices]
print("baked model Z", round(min(zs),4), round(max(zs),4),
      "-> standing height @0.7 =", round((max(zs)-min(zs))*0.7, 4), "m")
# weights untouched?
sums = [sum(g.weight for g in v.groups) for v in body.data.vertices]
print("weights min/max", round(min(sums),4), round(max(sums),4),
      "unweighted", sum(1 for v in body.data.vertices if not v.groups))
bpy.ops.wm.save_mainfile(compress=True)
print("SAVED")
