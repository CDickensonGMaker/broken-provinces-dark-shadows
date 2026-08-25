"""His eye on the undead personality layer: the shamble against the human walk,
and the clumsy swing against his swing.

    blender -b --factory-startup --python render_undead_personality_check.py

BOTH ROWS ARE THE SAME FIGURE.  The undead skeleton plays the human clip in one
row and the derived clip in the other, sampled at the SAME cycle phases, so the
only thing that differs between the two pictures is the ANIMATION -- not the
body, not the camera, not the light.  Comparing a shamble on a skeleton against
a walk on a human would have confounded the two.

Camera, cell size and the 44 px squint row are taken verbatim from
`render_anim_strip.py` (RTS three-quarter, azimuth 38 / elevation 14) so this
sheet is directly comparable with every animation sheet already on disk.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                                    # noqa: E402

UD = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OUT = os.path.join(ROOT, r"production\undead_personality_check.png")

RIG, BODY, SWORD = "PSXRig_skeleton", "ud_skeleton_body", "ud_skeleton_sword"
CELL, SHOTS, SQUINT = (250, 340), 8, 44
AZ, EL = 38.0, 14.0

#: (label, action name, where it comes from)
ROWS = [
    ("HUMAN EMPIRE  HE_sword_walk   (his clip, unchanged)", "HE_sword_walk", HE),
    ("UNDEAD  UD_sword_walk   legs+pelvis from zombie_walk, carriage his, x1.50",
     "UD_sword_walk", UD),
    ("HUMAN EMPIRE  HE_sword_attack   (his clip, unchanged)", "HE_sword_attack", HE),
    ("UNDEAD  UD_sword_attack   clumsy retime x1.40 + overshoot, HIS ARC",
     "UD_sword_attack", UD),
]


def main():
    bpy.ops.wm.open_mainfile(filepath=UD)
    keep = {BODY, SWORD}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
            o.hide_viewport = o.name not in keep
    arm = bpy.data.objects[RIG]
    arm.hide_viewport = arm.hide_render = False     # or nothing evaluates
    arm.data.pose_position = 'POSE'
    arm.animation_data_create()
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)

    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.actions = [n for _, n, b in ROWS if b == HE]
    bpy.context.view_layer.update()

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = CELL

    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in keep:
        o = bpy.data.objects[n]
        pts += [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.bound_box]
    need = max(max(p.z for p in pts) - min(p.z for p in pts),
               (max(p.y for p in pts) - min(p.y for p in pts)) * CELL[1] / CELL[0],
               (max(p.x for p in pts) - min(p.x for p in pts)) * CELL[1] / CELL[0])
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = max(2.45, min(3.6, need * 1.12))
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cx = arm.location.x
    a, e = math.radians(AZ), math.radians(EL)
    d = 8.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(e),
                           -d * math.cos(a) * math.cos(e), 1.0 + d * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')

    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_ud_personality")
    os.makedirs(tmp, exist_ok=True)
    rows = []
    for label, name, _ in ROWS:
        act = bpy.data.actions[name]
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
        f0, f1 = [int(round(v)) for v in act.frame_range]
        shots = []
        for i in range(SHOTS):
            u = i / float(SHOTS - 1)
            f = int(round(f0 + (f1 - f0) * u))
            sc.frame_set(f)
            p = os.path.join(tmp, "%s_%03d.png" % (name, f))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            shots.append((u, f, p))
        rows.append((label, name, f0, f1, shots))
        arm.animation_data.action = None

    from PIL import Image, ImageDraw
    PAD, HDR, LAB = 8, 22, 14
    W = PAD + SHOTS * (CELL[0] + PAD)
    rowh = HDR + CELL[1] + LAB + SQUINT + PAD
    H = PAD + len(rows) * rowh + 26
    sheet = Image.new("RGB", (W, H), (34, 34, 38))
    dd = ImageDraw.Draw(sheet)
    dd.text((PAD, 6), "UNDEAD PERSONALITY LAYER -- same figure, same camera, "
                      "same cycle phases; only the CLIP differs.  Bottom strip of "
                      "each row is the 44 px read.", fill=(255, 226, 150))
    for r, (label, nm, f0, f1, shots) in enumerate(rows):
        y = 26 + PAD + r * rowh
        dd.rectangle([0, y, W, y + HDR - 4],
                     fill=(56, 56, 68) if r % 2 == 0 else (44, 60, 52))
        dd.text((PAD, y + 4), "%s    %d frames @ %d fps"
                % (label, f1 - f0 + 1, sc.render.fps), fill=(255, 226, 150))
        for c, (u, f, p) in enumerate(shots):
            x = PAD + c * (CELL[0] + PAD)
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
            flat = Image.alpha_composite(bg, im).convert("RGB")
            sheet.paste(flat, (x, y + HDR))
            dd.text((x + 2, y + HDR + CELL[1] + 1), "phase %.2f  f%d" % (u, f),
                    fill=(226, 226, 210))
            sq = flat.resize((int(SQUINT * CELL[0] / CELL[1]), SQUINT), Image.LANCZOS)
            sheet.paste(sq, (x + 2, y + HDR + CELL[1] + LAB))
    sheet.save(OUT)
    for _, _, _, _, shots in rows:                  # his disk runs near full
        for _, _, p in shots:
            os.remove(p)
    print("WROTE", OUT, sheet.size)


main()
