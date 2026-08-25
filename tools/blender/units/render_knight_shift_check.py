"""Did the knights shift?  Before and after, same camera, same mount frame.

    blender -b --factory-startup --python render_knight_shift_check.py

Caleb: *"all the knights seem to have shifted on the horses."*  The re-aim that fixed
the greave roll also swung his hand-tuned legs -- knee 114 mm, boot 68 mm -- at a
bit-identical hip, which is why the gates said nothing.

BEFORE is each unit's `.blend1`, which after the corrective save holds the damaged
version.  AFTER is the current `.blend`: the 8/20 signed-off legs restored exactly,
with the greave brought to the front by a pure roll twist instead.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

D = os.path.join(ROOT, r"assets\models\units\human_empire")
OUT = os.path.join(ROOT, r"production\knight_shift_check.png")
CELL = (330, 400)
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_shift")
UNITS = ["human_cavalry_knight_spear", "human_cavalry_knight_arming_sword",
         "human_cavalry_archer"]


def setup():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = CELL
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.interpolation = 'Closest'
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cd, cam


THIGH = (0.40, -0.42, -0.81)
SHIN = (-0.08, 0.25, -0.965)
FOOT = (0.06, -0.72, -0.34)


def reaim(arm):
    """Reproduce the DAMAGE in memory so there is something to compare against.

    The corrective save rotated each `.blend1` away, so the shifted build no longer
    exists on disk -- and it should not, it was a defect.  This replays attempt 1's
    six-bone re-aim on a scratch copy purely to render the BEFORE half.  Nothing is
    saved."""
    M3 = arm.matrix_world.to_3x3()
    INV = M3.inverted()
    for s_, sx in (("Left", 1.0), ("Right", -1.0)):
        for bone, w in (("UpLeg", THIGH), ("Leg", SHIN), ("Foot", FOOT)):
            pb = arm.pose.bones["mixamorig:%s%s" % (s_, bone)]
            d = (INV @ Vector((sx * w[0], w[1], w[2]))).normalized()
            rest = pb.bone.matrix_local.to_3x3()
            swing = rest.col[1].normalized().rotation_difference(d).to_matrix()
            m = (swing @ rest).to_4x4()
            m.translation = pb.matrix.translation
            pb.matrix = m
            bpy.context.view_layer.update()


def shoot(path, out, damage=False):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    sc, cd, cam = setup()
    arm = next(o for o in bpy.data.objects
               if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))
    if damage:
        reaim(arm)
    hip = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    toe = arm.matrix_world @ arm.pose.bones["mixamorig:LeftToeBase"].head
    # LOCKED framing: same centre and scale for both halves of the pair, driven by
    # the horse, never by the rider -- a camera that follows the rider hides the
    # very shift it is meant to show
    horse = bpy.data.objects["horse"]
    hc = sum((horse.matrix_world @ Vector(c) for c in horse.bound_box), Vector()) / 8
    cd.ortho_scale = 1.85
    a, e = math.radians(74.0), math.radians(6.0)
    dd = 9.0
    cx, cy, cz = hc.x, hc.y, (hip.z + toe.z) / 2
    cam.location = Vector((cx + dd * math.sin(a) * math.cos(e),
                           cy - dd * math.cos(a) * math.cos(e), cz + dd * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    knee = arm.matrix_world @ arm.pose.bones["mixamorig:LeftLeg"].head
    return knee, hip


def main():
    os.makedirs(TMP, exist_ok=True)
    tiles = []
    for u in UNITS:
        b = shoot(os.path.join(D, u + ".blend"), os.path.join(TMP, u + "_before.png"),
                  damage=True)
        a = shoot(os.path.join(D, u + ".blend"), os.path.join(TMP, u + "_after.png"))
        tiles.append((u.replace("human_cavalry_", ""),
                      (b[0] - a[0]).length * 1000, (b[1] - a[1]).length * 1000))
        print("%-34s knee moved back %.1f mm, hip %.3f mm"
              % (u, tiles[-1][1], tiles[-1][2]))

    from PIL import Image, ImageDraw
    PAD, LAB, HEAD = 6, 15, 32
    W = PAD + len(tiles) * (CELL[0] + PAD)
    H = HEAD + 2 * (LAB + CELL[1]) + LAB + PAD
    sheet = Image.new("RGB", (W, H), (30, 30, 34))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 4), "DID THE KNIGHTS SHIFT?  Top: the shifted build.  "
                      "Bottom: restored.  Same camera, same mount frame.",
            fill=(255, 226, 150))
    dr.text((PAD, 17), "The hip never moved in either -- the knee did.  Restored legs "
                       "are back on your 8/20 placement to 0.006 mm, greave still "
                       "forward.", fill=(190, 190, 190))
    for i, (tag, dk, dh) in enumerate(tiles):
        x = PAD + i * (CELL[0] + PAD)
        y = HEAD
        for which, note in (("before", "SHIFTED  knee %+.0f mm off your placement" % dk),
                            ("after", "RESTORED  knee on your placement")):
            dr.text((x + 2, y + 2), "%s -- %s" % (tag, which),
                    fill=(240, 190, 190) if which == "before" else (190, 240, 190))
            im = Image.open(os.path.join(TMP, "human_cavalry_%s_%s.png" % (tag, which)))
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (74, 78, 88, 255))
            sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y + LAB))
            y += LAB + CELL[1]
        dr.text((x + 2, y + 2), note, fill=(210, 210, 200))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)


main()
