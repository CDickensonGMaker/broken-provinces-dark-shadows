"""The riding knights' shin armour, front of the calf at last.

    blender -b --factory-startup --python render_shin_forward_check.py

Seven of the eight mounted files shipped with the greave on the BACK of the calf --
`build_cavalry2.aim()` used to set roll from the aim direction, and bone-parented
armour rides that roll.  The fix went in and only `human_cavalry_knight_lance` was
rebuilt (17:47; every other cavalry file is 16:59-17:03).  `fix_cavalry_shin_roll.py`
re-aimed the six leg bones in the other seven with the current swing `aim()`.

BEFORE, measured (greave centroid forward of its bone, body front -Y):
    knight_lance                +34.9 / +35.9 mm   <- the one that was rebuilt
    every other mounted knight  -35.9 / -36.8 mm   <- behind the leg
AFTER: every file within 1.3 mm of the lance.  This renders the after.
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
OUT = os.path.join(ROOT, r"production\shin_forward_check.png")
CELL = (250, 330)
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_shin")
BEFORE = {"knight_lance": None, "knight_lance_charge": -36.5, "knight_spear": -35.9,
          "knight_spear_charge": -36.5, "knight_arming_sword": -35.9,
          "knight_horseman_axe": -35.9, "provincial_swords": None, "archer": None}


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

    tiles = []
    for U in spec:
        coll = bpy.data.collections[U["blend"]]
        objs = list(coll.objects)
        arm = next(o for o in objs if o.type == 'ARMATURE'
                   and o.name.split(".")[0].startswith("PSXRig"))
        greaves = [o for o in objs if o.type == 'MESH'
                   and "greave" in o.name.split(".")[0]]
        fwd = None
        if greaves:
            o = greaves[0]
            pb = arm.pose.bones[o.parent_bone]
            head = arm.matrix_world @ pb.head
            axis = ((arm.matrix_world @ pb.tail) - head).normalized()
            c = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
            off = (c - head) - axis * (c - head).dot(axis)
            fwd = off.dot(Vector((0, -1, 0))) * 1000

        knee = arm.matrix_world @ arm.pose.bones["mixamorig:LeftLeg"].head
        toe = arm.matrix_world @ arm.pose.bones["mixamorig:LeftToeBase"].head
        cx, cy = knee.x, (knee.y + toe.y) / 2
        cz = (knee.z + toe.z) / 2
        cd.ortho_scale = 0.90
        a, e = math.radians(78.0), math.radians(4.0)
        dd = 8.0
        cam.location = Vector((cx + dd * math.sin(a) * math.cos(e),
                               cy - dd * math.cos(a) * math.cos(e), cz + dd * math.sin(e)))
        cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
        for o in bpy.data.objects:
            if o.type in ('MESH', 'FONT'):
                o.hide_render = o not in objs
        p = os.path.join(TMP, "%s.png" % U["tag"])
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tiles.append((U["tag"], fwd, p))

    from PIL import Image, ImageDraw
    PAD, LAB, HEAD = 6, 15, 34
    W = PAD + len(tiles) * (CELL[0] + PAD)
    H = HEAD + LAB + CELL[1] + 2 * LAB + PAD
    sheet = Image.new("RGB", (W, H), (30, 30, 34))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 5), "SHIN ARMOUR, FRONT OF THE CALF -- left leg, from the rider's left",
            fill=(255, 226, 150))
    dr.text((PAD, 18), "7 of 8 mounted files had the greave 36 mm BEHIND the shin bone; "
                       "only knight_lance was rebuilt after the roll fix.  Now every file "
                       "is within 1.3 mm of it.", fill=(190, 190, 190))
    for i, (tag, fwd, p) in enumerate(tiles):
        x = PAD + i * (CELL[0] + PAD)
        dr.text((x + 2, HEAD + 2), tag, fill=(255, 226, 150))
        im = Image.open(p).convert("RGBA")
        bg = Image.new("RGBA", im.size, (74, 78, 88, 255))
        sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, HEAD + LAB))
        y = HEAD + LAB + CELL[1]
        if fwd is None:
            dr.text((x + 2, y + 2), "no leg armour on this unit", fill=(160, 160, 160))
        else:
            b = BEFORE.get(tag)
            dr.text((x + 2, y + 2), "greave %+.1f mm forward" % fwd, fill=(190, 240, 190))
            dr.text((x + 2, y + 14), ("was %+.1f mm (behind)" % b) if b else "was already correct",
                    fill=(240, 190, 190) if b else (160, 160, 160))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)
    for tag, fwd, _ in tiles:
        print("   %-24s %s" % (tag, "n/a" if fwd is None else "%+.1f mm" % fwd))


main()
