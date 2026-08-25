"""Does the body SHOW THROUGH the armour?  Measured the way an eye measures it.

    blender -b --factory-startup --python measure_armour_cover.py -- <tag>

Two geometric instruments were tried on this and both failed, for the same
underlying reason: these are PSX shells of a handful of faces each, and every
notion of "inside the armour" assumes a volume they do not have.

  * `closest_point_on_mesh` from the body reported 249 mm of shoulder outside a
    pauldron.  A pauldron is an open CAP: for any vertex below its rim the closest
    point IS the rim and the rim normal points outward, so the entire arm read as
    poking through.
  * Ray-casting inward from each shell face fixed that, then reported a jerkin hem
    as 137 mm -- the legs continuing below the garment, which is not a fit defect.
    Excluding faces that touch an open boundary removed the false reading and left
    fewer than four faces on EVERY piece in the roster.  There is no interior on a
    shell this coarse.

So this stops modelling and looks.  The body renders flat magenta, the armour flat
grey, from several angles and several poses.  Any magenta INSIDE a piece's own
silhouette is body standing in front of armour that is supposed to be covering it --
which is exactly, and only, what Caleb can see.
"""
import json
import os
import sys

import bpy
from mathutils import Vector, Euler
import math

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TAG = A[0] if A else "before"
OUT = os.path.join(ROOT, r"production\armour_cover_%s.json" % TAG)

RES = 320
ANGLES = [(35.0, 10.0), (145.0, 10.0), (250.0, 14.0)]
POSES = [(None, 0), ("HE_shoulder_idle", 1), ("HE_shoulder_march", 12),
         ("HE_sword_attack", 8), ("HE_unarmed_walk", 10)]

MAGENTA = (1.0, 0.0, 1.0, 1.0)
GREY = (0.35, 0.36, 0.40, 1.0)


def setup():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'
    sc.display.shading.color_type = 'OBJECT'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam, cd


def shoot(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    px = list(im.pixels)
    bpy.data.images.remove(im)
    return px


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    sc, cam, cd = setup()
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_cover")
    os.makedirs(tmp, exist_ok=True)

    cfgs = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
            if c["name"].startswith("human"):
                cfgs.append(c)

    report = {}
    for cfg in cfgs:
        unit = cfg["name"].replace("human_", "")
        pieces = [n for n, _ in L.armour_pieces(cfg) if n in bpy.data.objects]
        if not pieces:
            continue
        arm = bpy.data.objects[cfg["armature"]]
        body = bpy.data.objects[cfg["body"]]
        body.color = MAGENTA
        for p in pieces:
            bpy.data.objects[p].color = GREY

        worst = {p: 0.0 for p in pieces}
        for clip, frame in POSES:
            arm.animation_data_create()
            arm.animation_data.action = None
            if clip and clip in bpy.data.actions:
                act = bpy.data.actions[clip]
                arm.animation_data.action = act
                if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
                    arm.animation_data.action_slot = act.slots[0]
                sc.frame_set(frame)
            elif clip:
                continue
            bpy.context.view_layer.update()

            for p in pieces:
                po = bpy.data.objects[p]
                dg = bpy.context.evaluated_depsgraph_get()
                pts = [po.evaluated_get(dg).matrix_world @ Vector(c) for c in po.bound_box]
                ctr = sum(pts, Vector()) / 8.0
                # frame the PIECE, so a small pauldron is judged at pauldron scale
                cd.ortho_scale = max(0.18, max(
                    (max(q[i] for q in pts) - min(q[i] for q in pts)) for i in range(3)) * 2.2)
                for az_d, el_d in ANGLES:
                    az, el = math.radians(az_d), math.radians(el_d)
                    cam.location = ctr + Vector((3 * math.sin(az) * math.cos(el),
                                                 -3 * math.cos(az) * math.cos(el),
                                                 3 * math.sin(el)))
                    cam.rotation_euler = Euler((math.radians(90) - el, 0, az), 'XYZ')

                    for o in bpy.data.objects:
                        if o.type == 'MESH':
                            o.hide_render = True
                    po.hide_render = False
                    a = shoot(sc, os.path.join(tmp, "a.png"))
                    body.hide_render = False
                    b = shoot(sc, os.path.join(tmp, "b.png"))

                    mask = tot = 0
                    for i in range(0, len(a), 4):
                        if a[i + 3] < 0.5:
                            continue
                        tot += 1
                        # magenta where the shell should be showing grey
                        if b[i] > 0.55 and b[i + 1] < 0.35 and b[i + 2] > 0.55:
                            mask += 1
                    if tot:
                        r = mask / float(tot)
                        if r > worst[p]:
                            worst[p] = r
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = False
        arm.animation_data.action = None

        report[unit] = {p: round(worst[p] * 100, 1) for p in pieces}
        bad = sorted([p for p in pieces if worst[p] > 0.005], key=lambda x: -worst[x])
        print("[cover] %-20s %s" % (unit, "  ".join(
            "%s %.0f%%" % (p.split("_", 2)[-1], worst[p] * 100) for p in bad) or "covered"))

    json.dump(report, open(OUT, "w"), indent=1)
    allp = [(u, p, v) for u, d in report.items() for p, v in d.items()]
    print("")
    print("[cover] worst 12 -- %% of each shell's silhouette showing bare body:")
    for u, p, v in sorted(allp, key=lambda x: -x[2])[:12]:
        print("[cover]   %-20s %-26s %5.1f%%" % (u, p, v))
    print("[cover] wrote", OUT)


main()
