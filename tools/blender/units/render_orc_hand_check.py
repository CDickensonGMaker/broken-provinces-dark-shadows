"""The FINGER FIX, at the frames that used to smear.  ->  production/orc_hand_check.png

    blender -b --factory-startup --python render_orc_hand_check.py

The numbers are the gate (edge 337 went 2.427x against the human's 1.096x, and now
reads 0.995x against the human's 0.995x), but a number cannot show a hand.  So this
puts the orc's right and left hands beside the HUMAN'S SAME HANDS on the SAME CLIP
at the SAME FRAME, camera framed on the fist, orthographic and at matched scale.

Both figures are appended from their own shipping blends into an empty file, so
this renders what is on disk and not what a build script left in memory.
"""
import os
import sys

import bpy
from mathutils import Vector

# NOT decoration: Pillow lives in tools/blender/pylibs and it is `unit_lib` that
# puts that directory on sys.path (Blender's own extension `.local` garbage-
# collects anything pip put there).  Without this import the sheet build dies on
# `No module named 'PIL'`.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                            # noqa: E402,F401

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HD = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_orc_hand")
OUT = os.path.join(ROOT, "production", "orc_hand_check.png")

#: (clip, source blend, frame, bone, caption) -- the frames the harness named as
#: the worst differential on a finger edge BEFORE the fix.
SHOTS = [
    ("CLIP_idle", HD, 34, "mixamorig:RightHand",
     "CLIP_idle f34 -- edge 337 (Index1-Index2) was 2.427x vs the human's 1.096x"),
    ("HE_sword_idle", HE, 55, "mixamorig:LeftHand",
     "HE_sword_idle f55 -- edge 294 (Thumb2-Index1) was 2.521x vs 1.132x"),
    ("HE_sword_idle", HE, 154, "mixamorig:LeftHand",
     "HE_sword_idle f154 -- edge 282 (Index3-Index2) was 2.686x vs 1.350x"),
]
#: HALF-WIDTH of the ortho field around the hand bone, metres.  0.075 was tried
#: first and the forearm alone filled the frame -- at that field you cannot see
#: whether a finger is attached to a hand, which is the entire point of the sheet.
#: 0.19 shows hand, fingers, wrist and the weapon they hold.
PAD = 0.19


def load(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(names)
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    return {o.name: o for o in dst.objects}


def load_action(blend, name):
    if name in bpy.data.actions:
        return bpy.data.actions[name]
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.actions = [name]
    return dst.actions[0]


def assign(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    slots = list(getattr(act, "slots", []) or [])
    if getattr(ad, "action_slot", None) is None and slots:
        ad.action_slot = slots[0]


def setup():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_shadows = 'STUDIO', 'TEXTURE', False
    sh.show_cavity = True
    sc.render.film_transparent = False
    sc.render.resolution_x = sc.render.resolution_y = 420
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.16, 0.16, 0.17)
    cam_d = bpy.data.cameras.new("c")
    cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def frame_on(cam, target, ortho):
    """Look at `target` from the front-right, matched scale for every shot."""
    cam.data.ortho_scale = ortho
    d = Vector((-0.62, -0.72, 0.31)).normalized()
    cam.location = target + d * 3.0
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')


def shoot(path, cam, target, ortho):
    frame_on(cam, target, ortho)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def main():
    os.makedirs(TMP, exist_ok=True)
    from PIL import Image, ImageDraw
    tiles = []
    for clip, src, frame, bone, caption in SHOTS:
        cam = setup()
        o = load(HD, ["PSXRig_orc", "or_bruiser_body", "or_bruiser_choppa"])
        h = load(HE, ["PSXRig_spearman", "he_spearman_body"])
        arm, harm = o["PSXRig_orc"], h["PSXRig_spearman"]
        act = load_action(src, clip)
        assign(arm, act)
        assign(harm, act)
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()

        row = []
        for tag, a in (("HUMAN", harm), ("ORC", arm)):
            pb = a.pose.bones[bone]
            mid = (a.matrix_world @ pb.head + a.matrix_world @ pb.tail) * 0.5
            # the orc is 1.05x, so a fixed ortho scale would render him larger;
            # divide it out so the two hands are compared at the SAME size
            s = a.matrix_world.to_scale()[0]
            p = shoot(os.path.join(TMP, f"{tag}_{clip}_{frame}.png"), cam, mid,
                      PAD * 2 * s)
            row.append((tag, p))
        tiles.append((caption, bone, row))

    W, H = 420, 420
    pad, head, gut = 14, 42, 10
    sheet = Image.new("RGB", (pad * 2 + W * 2 + gut, head + len(tiles) * (H + 34) + 60),
                      (34, 34, 37))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 8), "BROKEN PROVINCES -- ORC FINGER BIND FIX (2026-08-24), the frames "
                     "that used to smear", fill=(245, 238, 210))
    d.text((pad, 23), "Human spearman LEFT, orc bruiser RIGHT.  Same clip, same frame, "
                      "same camera, orc's 1.05 rig scale divided out so the hands are "
                      "the same size.", fill=(160, 166, 178))
    y = head
    for caption, bone, row in tiles:
        d.text((pad, y), f"{caption}   [{bone.replace('mixamorig:','')}]",
               fill=(238, 216, 162))
        y += 16
        for i, (tag, p) in enumerate(row):
            im = Image.open(p).convert("RGB").resize((W, H), Image.NEAREST)
            sheet.paste(im, (pad + i * (W + gut), y))
            d.text((pad + i * (W + gut) + 6, y + 4), tag, fill=(245, 238, 210))
        y += H + 18
    d.text((pad, y), "GATE: edge 337 now 0.995x against the human's 0.995x on the same "
                     "edge (delta +0.000).  Edges failing the harness rule went 28 -> 6, "
                     "and all 6 survivors are", fill=(160, 166, 178))
    d.text((pad, y + 13), "ARM edges (LeftArm/LeftForeArm, RightForeArm/RightArm), not "
                          "finger edges.  NO VERTEX MOVED: vhash bc91f049 and uvhash "
                          "36b2bb0b are bit-identical to 8/18.", fill=(160, 166, 178))
    sheet.save(OUT)
    print(f"wrote {OUT} {sheet.size}")
    for _, _, row in tiles:
        for _, p in row:
            os.remove(p)
    try:
        os.rmdir(TMP)
    except OSError:
        pass


main()
