"""Two review sheets for the carriage rebake and the personality layers.

    blender -b --factory-startup --python render_horde_carriage_check.py

    production/horde_carriage_check.png      BEFORE / AFTER / HIS OWN POSE
    production/horde_personality_check.png   the war-cry intro and the goblin hop

RENDERS SHOW THE SHIPPING STATE: only the SIGNED figure's objects are visible
(every `*_t1a_*` .. `*_t5c_*` tier variant is hidden), at the RTS three-quarter
angle, with the 44 px squint row under every frame -- an animation that only
reads at full size does not read.  Camera recipe taken verbatim from
`render_anim_strip.py` rather than re-derived.
"""
import math
import os
import re
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(r"D:\Projects\BP_RTS_Dark_Shadows", r"tools\blender\pylibs"))
import horde_carriage as hc          # noqa: E402
import unit_lib as L                 # noqa: E402

CELL, SQUINT = (240, 330), 44
AZ, EL = 38.0, 14.0
TIER = re.compile(r"_t[1-5][a-c]_")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_horde_carriage")
os.makedirs(TMP, exist_ok=True)


def setup(blend, rig_name):
    bpy.ops.wm.open_mainfile(filepath=blend)
    rig = bpy.data.objects[rig_name]
    kids = [o for o in rig.children_recursive if o.type == 'MESH']
    show = {o.name for o in kids if not TIER.search(o.name)}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in show
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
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
    for n in show:
        o = bpy.data.objects[n]
        pts += [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.bound_box]
    need = max(max(p.z for p in pts) - min(p.z for p in pts),
               (max(p.y for p in pts) - min(p.y for p in pts)) * CELL[1] / CELL[0],
               (max(p.x for p in pts) - min(p.x for p in pts)) * CELL[1] / CELL[0])
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = max(2.45, min(4.2, need * 1.14))
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a, e, d = math.radians(AZ), math.radians(EL), 8.0
    cx = rig.location.x
    cam.location = Vector((cx + d * math.sin(a) * math.cos(e),
                           -d * math.cos(a) * math.cos(e), 1.0 + d * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    return rig, sorted(show)


def shoot(rig, act, frames, tag):
    sc = bpy.context.scene
    out = []
    for f in frames:
        hc.zero_pose(rig)
        hc.play(rig, act)
        sc.frame_set(int(f))
        p = os.path.join(TMP, "%s_%04d.png" % (tag, f))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append((f, p))
    return out


def shoot_pose(rig, pose, tag):
    """One frame of a POSE dict (his LOCKED snapshot), no action involved."""
    import json
    from mathutils import Quaternion
    hc.zero_pose(rig)
    hc.play(rig, None)
    for bn, rec in pose.items():
        pb = rig.pose.bones[bn]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion(rec["rotation_quaternion"])
        pb.location = Vector(rec["location"])
    bpy.context.view_layer.update()
    p = os.path.join(TMP, "%s.png" % tag)
    bpy.context.scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return [(-1, p)]


def sheet(rows, out, title):
    from PIL import Image, ImageDraw
    PAD, HDR, LAB = 8, 22, 14
    cols = max(len(r[1]) for r in rows)
    W = PAD + cols * (CELL[0] + PAD)
    rowh = HDR + CELL[1] + LAB + SQUINT + PAD
    H = PAD + 24 + len(rows) * rowh
    im_sheet = Image.new("RGB", (W, H), (34, 34, 38))
    d_ = ImageDraw.Draw(im_sheet)
    d_.text((PAD, PAD), title, fill=(255, 226, 150))
    for r, (label, shots, sub) in enumerate(rows):
        y = PAD + 24 + r * rowh
        d_.rectangle([0, y, W, y + HDR - 4], fill=(56, 56, 68))
        d_.text((PAD, y + 4), label, fill=(255, 226, 150))
        d_.text((PAD + 380, y + 4), sub, fill=(190, 200, 210))
        for c, (f, p) in enumerate(shots):
            x = PAD + c * (CELL[0] + PAD)
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
            flat = Image.alpha_composite(bg, im).convert("RGB")
            im_sheet.paste(flat, (x, y + HDR))
            d_.text((x + 2, y + HDR + CELL[1] + 1),
                    ("HIS POSE" if f < 0 else "f%d" % f), fill=(226, 226, 210))
            sq = flat.resize((int(SQUINT * CELL[0] / CELL[1]), SQUINT), Image.LANCZOS)
            im_sheet.paste(sq, (x + 2, y + HDR + CELL[1] + LAB))
    im_sheet.save(out)
    print("WROTE", out, im_sheet.size)


def spread(act, n):
    lo, hi = int(act.frame_range[0]), int(act.frame_range[1])
    return [int(round(lo + (hi - lo) * i / float(n - 1))) for i in range(n)]


def main():
    import json
    master = json.load(open(hc.MASTER_JSON))

    # ---------------- sheet 1: before / after / his own pose ----------------
    rows = []
    rig, _ = setup(hc.ORC_BLEND, "PSXRig_orc")
    f = spread(bpy.data.actions["CLIP_idle"], 5)
    rows.append(("ORC  BEFORE  CLIP_idle", shoot(rig, bpy.data.actions["CLIP_idle"], f, "o_b"),
                 "the source clip, no carriage"))
    rows.append(("ORC  AFTER   OR_sword_idle",
                 shoot(rig, bpy.data.actions["OR_sword_idle"], f, "o_a"),
                 "his hunch + shield arm, arcs bit-preserved"))
    rows.append(("ORC  HIS OWN LOCKED POSE", shoot_pose(rig, master["bones"], "o_his"),
                 "orc_carriage_master.json, frame 19"))

    rig, _ = setup(hc.GOBLIN_BLEND, "PSXRig_goblin")
    f = spread(bpy.data.actions["CLIP_idle"], 5)
    rows.append(("GOBLIN  BEFORE  CLIP_idle",
                 shoot(rig, bpy.data.actions["CLIP_idle"], f, "g_b"), "the source clip"))
    rows.append(("GOBLIN  AFTER   GB_spear_idle",
                 shoot(rig, bpy.data.actions["GB_spear_idle"], f, "g_a"),
                 "his carriage through the goblin rest divergence"))
    sheet(rows, os.path.join(hc.ROOT, "production", "horde_carriage_check.png"),
          "THE HORDE CARRIAGE -- his hunch + shield arm, rebased under the shipping clips "
          "(44 px squint row under every frame)")

    # ---------------- sheet 2: the personality layers -----------------------
    rows = []
    rig, _ = setup(hc.ORC_BLEND, "PSXRig_orc")
    wc = bpy.data.actions["OR_sword_attack_warcry"]
    rows.append(("ORC  war-cry INTRO  f1-18", shoot(rig, wc, [1, 4, 7, 9, 12, 15, 18], "o_i"),
                 "head back, chest open, arms flare -- then the swing"))
    rows.append(("ORC  the SWING, planted", shoot(rig, wc, spread(wc, 7)[1:], "o_s"),
                 "pelvis + both legs frozen on the measured plant frame"))
    rows.append(("ORC  OR_sword_attack (no intro)",
                 shoot(rig, bpy.data.actions["OR_sword_attack"],
                       spread(bpy.data.actions["OR_sword_attack"], 6), "o_p"),
                 "the carriage rebase alone"))

    rig, _ = setup(hc.GOBLIN_BLEND, "PSXRig_goblin")
    hp = bpy.data.actions["GB_spear_attack_hop"]
    rows.append(("GOBLIN  the HOP, beat f16", shoot(rig, hp, [10, 12, 14, 16, 18, 20, 22], "g_h"),
                 "feet leave the floor on the strike"))
    rows.append(("GOBLIN  GB_spear_attack (flat)",
                 shoot(rig, bpy.data.actions["GB_spear_attack"],
                       [10, 12, 14, 16, 18, 20, 22], "g_f"),
                 "same frames, no hop layer"))
    sheet(rows, os.path.join(hc.ROOT, "production", "horde_personality_check.png"),
          "HORDE PERSONALITY -- orc: planted + war cry (YELL AUDIO IS GAME-SIDE) / "
          "goblin: hop on the attack beat")

    for fn in os.listdir(TMP):
        os.remove(os.path.join(TMP, fn))
    os.rmdir(TMP)
    print("temp frames deleted")


main()
