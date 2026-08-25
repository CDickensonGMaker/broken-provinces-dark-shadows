"""Verify the attack review FROM DISK, and render the contact sheet.

    blender -b --factory-startup --python render_cavalry_attack_check.py

A build script cannot judge its own output -- it holds a live datablock graph the
.blend may not reproduce (the mounts rebuild learned this the expensive way: an
in-session Run of 0.69% reloaded as a 0.7 m horse lying across X).  So this opens
an EMPTY file, appends the saved review the way a consumer would, re-measures every
gate against the reloaded data, and only then renders.

Two views per unit: front, and the weapon side -- chosen by measuring which side of
the rider the weapon actually sits on, because the archer's bow is in his LEFT hand
and everyone else's blade is in his right.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

SRC = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
REPORT = os.path.join(ROOT, r"production\cavalry_attack_review.json")
OUT = os.path.join(ROOT, r"production\cavalry_attack_check.png")
CELL = (300, 420)
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_cav_atk")


def long_axis_local(o):
    d = o.dimensions
    i = max(range(3), key=lambda k: d[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), d[i]


def main():
    spec = json.load(open(REPORT))
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.collections = list(src.collections)
    for c in bpy.data.collections:
        if c.name not in [x.name for x in bpy.context.scene.collection.children]:
            bpy.context.scene.collection.children.link(c)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # PSX assets smear under linear filtering and read as broken -- nearest, always
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.interpolation = 'Closest'

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.display.shading.show_shadows = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = CELL
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    os.makedirs(TMP, exist_ok=True)
    rows, fails = [], []
    for U in spec:
        coll = bpy.data.collections[U["blend"]]
        objs = list(coll.objects)
        arm = next(o for o in objs if o.type == 'ARMATURE'
                   and o.name.split(".")[0].startswith("PSXRig"))
        hrig = next(o for o in objs if o.type == 'ARMATURE'
                    and o.name.split(".")[0] == "horse_rig")
        w = next(o for o in objs if o.name.split(".")[0] == U["weapon"])
        bone = w.parent_bone
        side = "Right" if "Right" in bone else "Left"

        # ---- re-measure, from the reloaded data -----------------------------
        hand = arm.matrix_world @ arm.pose.bones[bone].head
        co = [w.matrix_world @ v.co for v in w.data.vertices]
        ax, alen = long_axis_local(w)
        adir = (w.matrix_world.to_3x3() @ ax).normalized()
        c0 = sum(co, Vector()) / len(co)
        d = hand - c0
        shaft = ((d - adir * d.dot(adir)).length) * 1000
        near = min((hand - c).length for c in co) * 1000
        got = shaft if U["gate"] == "shaft" else near

        el = arm.matrix_world @ arm.pose.bones["mixamorig:%sForeArm" % side].head
        hd = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
        shp = arm.matrix_world @ arm.pose.bones["mixamorig:%sArm" % side].head
        hips = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
        head = arm.matrix_world @ arm.pose.bones["mixamorig:Head"].head
        elbow = math.degrees((shp - el).normalized().angle((hd - el).normalized()))
        ext = (shp - hd).length / (arm.pose.bones["mixamorig:%sArm" % side].length
                                   + arm.pose.bones["mixamorig:%sForeArm" % side].length)
        pb = hrig.pose.bones[arm.parent_bone]
        seat = ((hrig.matrix_world @ pb.matrix
                 @ __import__("mathutils").Matrix.Translation((0, pb.bone.length, 0)))
                .inverted() @ hips)
        r = dict(tag=U["tag"], gate=U["gate"], built_mm=U["gate_mm"], reload_mm=round(got, 1),
                 tol_mm=U["gate_tol_mm"], elbow_deg=round(elbow, 1), ext=round(ext, 3),
                 raise_deg=U["raise_deg"], clip=U["clip"], frame=U["frame"],
                 mount="%s f%s" % (U["mount_clip"], U["mount_frame"]),
                 seat_drift_mm=U["seat_drift_mm"],
                 seat_reload=[round(v, 5) for v in seat],
                 head_above_hips=bool(head.z > hips.z),
                 grip_source=U["grip_source"])
        if abs(got - U["gate_mm"]) > 0.6:
            fails.append("%s: gate re-read %.1f mm vs %.1f in-session" % (U["tag"], got, U["gate_mm"]))
        if got > U["gate_tol_mm"]:
            fails.append("%s: %s %.0f mm over tolerance %.0f" % (U["tag"], U["gate"], got, U["gate_tol_mm"]))
        if not r["head_above_hips"]:
            fails.append("%s: head is not above the hips" % U["tag"])
        rows.append(r)

        # ---- two views ------------------------------------------------------
        wc = sum(co, Vector()) / len(co)
        wside = -1.0 if wc.x < hips.x else 1.0
        for view, az in (("front", 0.0), ("weapon side", 90.0 * wside)):
            pts = []
            for o in objs:
                if o.type != 'MESH':
                    continue
                pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
            cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
            cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
            cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2
            need = max(max(p.z for p in pts) - min(p.z for p in pts),
                       (max(p.x for p in pts) - min(p.x for p in pts)) * CELL[1] / CELL[0],
                       (max(p.y for p in pts) - min(p.y for p in pts)) * CELL[1] / CELL[0])
            cd.ortho_scale = need * 1.08
            a, e = math.radians(az), math.radians(10.0)
            dd = 14.0
            cam.location = Vector((cx + dd * math.sin(a) * math.cos(e),
                                   cy - dd * math.cos(a) * math.cos(e),
                                   cz + dd * math.sin(e)))
            cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
            for o in bpy.data.objects:
                if o.type in ('MESH', 'FONT'):
                    o.hide_render = o not in objs
            sc.render.filepath = os.path.join(TMP, "%s_%s.png" % (U["tag"], view.split()[0]))
            bpy.ops.render.render(write_still=True)

    from PIL import Image, ImageDraw
    PAD, LAB, HEAD = 6, 15, 30
    W = PAD + len(rows) * (CELL[0] + PAD)
    H = HEAD + 2 * (LAB + CELL[1]) + LAB + PAD
    sheet = Image.new("RGB", (W, H), (30, 30, 34))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 6), "CAVALRY AT THE ATTACK BEAT -- weapon placement check.  "
                      "Top row: front.  Bottom row: weapon side.", fill=(255, 226, 150))
    dr.text((PAD, 18), "Rider upper body only is posed; the seated legs and the "
                       "31 mm you raised him are untouched.", fill=(190, 190, 190))
    # his eye has to land on the one rider that was moved
    dr.text((PAD + 620, 18), "CHECK THIS: knight_lance was sitting 13.0 mm DEEPER than "
                             "the other seven -- lifted onto your 116 mm seat. "
                             "Veto on sight.", fill=(255, 170, 120))
    for i, r in enumerate(rows):
        x = PAD + i * (CELL[0] + PAD)
        y = HEAD
        dr.text((x + 2, y + 2), r["tag"] + ("   <-- LIFTED 13.0 mm"
                                            if r["tag"] == "knight_lance" else ""),
                fill=(255, 170, 120) if r["tag"] == "knight_lance" else (255, 226, 150))
        for view in ("front", "weapon"):
            p = os.path.join(TMP, "%s_%s.png" % (r["tag"], view))
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (74, 78, 88, 255))
            sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y + LAB))
            y += LAB + CELL[1]
            if view == "front":
                dr.text((x + 2, y + 2), "weapon side", fill=(190, 190, 190))
        dr.text((x + 2, y + 2), "%s f%s | %s %s mm | elbow %s deg"
                % (r["clip"], r["frame"], r["gate"], r["reload_mm"], r["elbow_deg"]),
                fill=(210, 210, 200))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)
    json.dump(rows, open(os.path.join(ROOT, r"production\cavalry_attack_verify.json"), "w"),
              indent=1)
    print("\n%-22s %-8s %8s %8s %6s %7s %6s %7s" %
          ("unit", "gate", "built", "reload", "tol", "elbow", "ext", "raise"))
    for r in rows:
        print("%-22s %-8s %8.1f %8.1f %6.0f %7.1f %6.2f %7.1f"
              % (r["tag"], r["gate"], r["built_mm"], r["reload_mm"], r["tol_mm"],
                 r["elbow_deg"], r["ext"], r["raise_deg"]))
    print("\nFAILS:", len(fails))
    for f in fails:
        print("  ", f)


main()
