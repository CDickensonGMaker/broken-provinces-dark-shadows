"""Build REVIEW_LINEUP.blend from the shipping source files, and render production/review_lineup.png.

This stage did not exist: the lineup had been assembled by hand through the live MCP bridge,
so it carried its OWN packed copies of every texture and its own mesh data.  When the unit
sheets were level-lifted and the undead torso reshaped, none of it reached the lineup - and
a hand-assembled review file is exactly the artefact that dies at the next rebuild.

Re-runnable from an empty scene.  Sources:
  human_empire\\human_empire_units.blend   he_spearman
  undead_army\\undead_army_units.blend     ud_revenant, ud_skeleton
  horde\\horde_units.blend                 or_bruiser
  lizardmen\\lizardmen_units.blend         lz_spearman
  D:\\Projects\\Asset COllector\\mounts\\bp_mounts.blend   horse, undead_horse

STATUS 2026-08-18: written but NOT RUN by its author.  Scope was narrowed to the mounts
mid-task and the lineup + live-window update were handed to another agent, so this is an
untested stage: verify the appended object names and the framing before trusting it.

Run:  blender -b --factory-startup --python build_review_lineup.py
"""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector

UNITS = r"D:\Projects\BP_RTS_Dark_Shadows\assets\models\units"
MOUNTS = r"D:\Projects\Asset COllector\mounts\bp_mounts.blend"
OUT_BLEND = os.path.join(UNITS, "REVIEW_LINEUP.blend")
OUT_PNG = r"D:\Projects\BP_RTS_Dark_Shadows\production\review_lineup.png"

# rig name in source -> (source blend, x position in the row)
FIGURES = [
    ("PSXRig_spearman", os.path.join(UNITS, "human_empire", "human_empire_units.blend"), 0.0),
    ("PSXRig_revenant", os.path.join(UNITS, "undead_army", "undead_army_units.blend"), 1.5),
    ("PSXRig_skeleton", os.path.join(UNITS, "undead_army", "undead_army_units.blend"), 3.0),
    ("PSXRig_orc",      os.path.join(UNITS, "horde", "horde_units.blend"), 4.5),
    ("PSXRig_lizard",   os.path.join(UNITS, "lizardmen", "lizardmen_units.blend"), 6.0),
]
MOUNT_POS = {"horse_rig": (1.6, 2.6), "undead_horse_rig": (4.2, 2.6)}

bpy.ops.wm.read_factory_settings(use_empty=True)


def append_tree(blend, rig_name):
    """Append a rig and everything parented to it, from `blend`."""
    with bpy.data.libraries.load(blend) as (src, dst):
        names = [n for n in src.objects]
        dst.objects = names
    brought = [o for o in dst.objects if o]
    keep = [o for o in brought if o.name.split(".")[0] == rig_name
            or (o.parent and o.parent.name.split(".")[0] == rig_name)]
    for o in brought:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    for o in keep:
        bpy.context.scene.collection.objects.link(o)
    return keep


placed = {}
for rig_name, blend, x in FIGURES:
    got = append_tree(blend, rig_name)
    rig = next(o for o in got if o.type == 'ARMATURE')
    rig.location = (x, 0.0, 0.0)
    rig.hide_set(True)                       # armatures are viewport furniture in a review
    placed[rig_name] = got
    print(f"[lineup] {rig_name:18s} x={x:4.1f}  objects={[o.name for o in got]}")

with bpy.data.libraries.load(MOUNTS) as (src, dst):
    dst.objects = [n for n in src.objects]
for o in dst.objects:
    if o:
        bpy.context.scene.collection.objects.link(o)
for rn, (x, y) in MOUNT_POS.items():
    rig = bpy.data.objects[rn]
    rig.location = (x, y, 0.0)
    rig.hide_set(True)
    print(f"[lineup] {rn:18s} at ({x}, {y})")

# ---------------------------------------------------------------- stage
bpy.ops.mesh.primitive_plane_add(size=22, location=(3.0, 2.0, 0.0))
ground = bpy.context.object
ground.name = "ground"
gm = bpy.data.materials.new("ground_mat")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.31, 0.33, 1)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
ground.data.materials.append(gm)

light_d = bpy.data.lights.new("Key", 'SUN')
light_d.energy = 3.4
light = bpy.data.objects.new("Key", light_d)
bpy.context.scene.collection.objects.link(light)
light.location = (-3, -6, 9)
light.rotation_euler = (math.radians(46), 0, math.radians(-28))
light.hide_set(True)
fill_d = bpy.data.lights.new("Fill", 'SUN')
fill_d.energy = 1.3
fill = bpy.data.objects.new("Fill", fill_d)
bpy.context.scene.collection.objects.link(fill)
fill.rotation_euler = (math.radians(72), 0, math.radians(150))
fill.hide_set(True)

cam_d = bpy.data.cameras.new("LineupCam")
cam_d.lens = 52
cam = bpy.data.objects.new("LineupCam", cam_d)
bpy.context.scene.collection.objects.link(cam)
cam.location = (-1.2, -8.5, 3.0)
cam.rotation_euler = (Vector((3.6, 1.2, 0.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.hide_set(True)
bpy.context.scene.camera = cam

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1900, 820
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new("flat")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.34, 0.35, 0.37, 1)
sc.world = w

# ---------------------------------------------------------------- gates
bpy.context.view_layer.update()
report = []
for rig_name, _b, x in FIGURES:
    for o in placed[rig_name]:
        if o.type != 'MESH':
            continue
        o.data.calc_loop_triangles()
        co = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
        report.append((o.name, len(o.data.loop_triangles), round(float(co[:, 2].min()), 4),
                       round(float(co[:, 2].max()), 4)))
for nm, tris, z0, z1 in report:
    print(f"[gate] {nm:22s} tris {tris:5d}  z {z0:+.4f}..{z1:+.4f}")
feet = [r for r in report if r[0].endswith("_body")]
for nm, _t, z0, _z1 in feet:
    assert abs(z0) < 0.02, f"{nm} does not stand on z=0 (z min {z0})"
assert not [o for o in bpy.data.objects if ".001" in o.name], \
    f"name collisions: {[o.name for o in bpy.data.objects if '.001' in o.name]}"
for im in bpy.data.images:
    if im.size[0]:
        print(f"[gate] image {im.name:22s} {im.size[0]}x{im.size[1]} packed={im.packed_file is not None}")

bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = None
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
if os.path.exists(OUT_BLEND + "1"):
    os.remove(OUT_BLEND + "1")
print(f"[lineup] saved {OUT_BLEND} ({os.path.getsize(OUT_BLEND)/1024/1024:.1f} MB)")

sc.render.filepath = OUT_PNG
bpy.ops.render.render(write_still=True)
print(f"[lineup] rendered {OUT_PNG}")
