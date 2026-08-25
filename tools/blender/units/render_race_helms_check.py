"""Render the three race helmets for Caleb's eye -- BEFORE and AFTER, and the
44 px squint that a helmet is actually judged at.

    blender -b --factory-startup --python render_race_helms_check.py -- [--heads]

RENDERS MUST SHOW THE SHIPPING STATE (memory, 8/18, twice in one session).  So:
every object that is not part of this unit's export set is hidden, the camera
sits slightly BELOW eye height and looks up so the face reads under the rim, and
the sheet is LABELLED with which state each panel depicts.  Workbench SOLID with
MATERIAL colour, view transform Standard -- Blender 5 renders through AgX by
default and it crushes a flat PSX texture by about a stop.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                            # noqa: E402
import arm_horde as A                                           # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT = os.path.join(ROOT, "production")
TMP = os.path.join(OUT, "_helm_shots")

# unit -> (blend, body, armature, helm objects, every object in the export set)
UNITS = {
    "orc": (r"assets\models\units\horde\horde_units.blend", "or_bruiser_body",
            "PSXRig_orc", ["or_bruiser_crude_cap"]),
    "goblin": (r"assets\models\units\horde\goblin_units.blend", "gb_spearman_body",
               "PSXRig_goblin", ["gb_spearman_pot_helm"]),
    "undead_t2": (r"assets\models\units\undead_army\undead_army_units.blend",
                  "ud_skeleton_body", "PSXRig_skeleton", ["ud_skel_t2_open_helm"]),
    "barrowward": (r"assets\models\units\undead_army\undead_army_units.blend",
                   "ud_barrowward_body", "PSXRig_barrowward",
                   ["ud_barrowward_crest_helm"]),
}
PREFIX = {"orc": "or_bruiser", "goblin": "gb_spearman",
          "undead_t2": ("ud_skeleton", "ud_skel_t2"),
          "barrowward": "ud_barrowward"}


def setup():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sh = sc.display.shading
    sh.type = 'SOLID'
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_shadows = False
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.show_object_outline = False
    sc.display.render_aa = '16'
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0.09, 0.09, 0.11)
    for m in bpy.data.materials:                # nearest filtering: PSX assets
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == 'TEX_IMAGE':
                n.interpolation = 'Closest'


def isolate(keep_names):
    for o in bpy.data.objects:
        o.hide_render = o.type != 'MESH' or o.name not in keep_names
        o.select_set(False)


def shoot(objs, az, out, res, head_only, elev=-6.0, pad=1.18):
    """Camera slightly BELOW eye, aimed up, so the face reads under the rim."""
    sc = bpy.context.scene
    pts = []
    for o in objs:
        pts += [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (lo + hi) * 0.5
    if head_only is not None:
        ctr = head_only
    a, e = math.radians(az), math.radians(elev)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam = bpy.data.objects.get("__helmcam")
    if cam is None:
        cam = bpy.data.objects.new("__helmcam", bpy.data.cameras.new("__helmcam"))
        sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.location = ctr + d * 6.0
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    sc.camera = cam
    bpy.context.view_layer.update()
    if head_only is None:
        # frame from the CAMERA-SPACE extents.  Using the world z span alone
        # crops anything wider than it is tall, which a helm always is.
        inv = cam.matrix_world.inverted()
        lx = [inv @ p for p in pts]
        w = max(p.x for p in lx) - min(p.x for p in lx)
        h = max(p.y for p in lx) - min(p.y for p in lx)
        # `ortho_scale` applies to the LARGER pixel dimension (project notes,
        # lesson 8 -- a 420x760 portrait frame at ortho 2.10 shows 1.16 m of
        # width and cuts the hands off a 1.611 m T-pose).
        if res[1] >= res[0]:
            cam.data.ortho_scale = max(h, w * res[1] / res[0]) * pad
        else:
            cam.data.ortho_scale = max(w, h * res[0] / res[1]) * pad
    else:
        cam.data.ortho_scale = 0.46
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    return out


def run_current(tag, state):
    """Shoot the file that is ALREADY OPEN.  The build tool calls this before it
    saves, so a `before` sheet and an `after` sheet are the same code path and a
    render can never depict a state that was never on disk."""
    rel, body_n, arm_n, helms = UNITS[tag]
    setup()
    body = bpy.data.objects[body_n]
    pref = PREFIX[tag]
    prefs = pref if isinstance(pref, tuple) else (pref,)
    keep = {o.name for o in bpy.data.objects
            if o.type == 'MESH' and any(o.name.startswith(p) for p in prefs)}
    keep = {n for n in keep if not n.startswith("ud_skel_t1")}
    isolate(keep)
    objs = [bpy.data.objects[n] for n in sorted(keep)]
    hlo, hhi = A.part_bbox(body, "mixamorig:Head")
    hctr = Vector(((hlo.x + hhi.x) * 0.5, (hlo.y + hhi.y) * 0.5,
                   (hlo.z + hhi.z) * 0.5 + 0.02))
    os.makedirs(TMP, exist_ok=True)
    made = {}
    for vn, az in (("front", 0.0), ("side", 78.0)):
        made[vn] = shoot(objs, az, os.path.join(TMP, f"{tag}_{state}_{vn}.png"),
                         (300, 300), hctr)
    made["full"] = shoot(objs, 30.0, os.path.join(TMP, f"{tag}_{state}_full.png"),
                         (260, 560), None, elev=10.0)
    # the squint strip: the whole figure at the sizes it is judged at
    for px in (96, 64, 44):
        shoot(objs, 30.0, os.path.join(TMP, f"{tag}_{state}_p{px}.png"),
              (max(8, int(px * 260 / 560)), px), None, elev=10.0)
    # the piece ALONE, four ways -- for the modeller, not for Caleb.  A helm read
    # on a head cannot show a hole in its own back.
    hs = [bpy.data.objects[n] for n in helms if n in bpy.data.objects]
    if hs:
        isolate({o.name for o in hs})
        for vn, az, el in (("h0", 0, 0), ("h90", 90, 0), ("h180", 180, 0),
                           ("htop", 20, 60)):
            shoot(hs, az, os.path.join(TMP, f"{tag}_{state}_{vn}.png"),
                  (260, 260), None, elev=el, pad=1.25)
        isolate(keep)
    print(f"  rendered {tag} [{state}] -> {len(made)+7} frames")


def run(tag, state):
    rel = UNITS[tag][0]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, rel))
    run_current(tag, state)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    state = a[0] if a else "after"
    only = a[1] if len(a) > 1 else None
    for t in UNITS:
        if only and t != only:
            continue
        try:
            run(t, state)
        except KeyError as e:
            print(f"  [skip] {t}: {e}")
