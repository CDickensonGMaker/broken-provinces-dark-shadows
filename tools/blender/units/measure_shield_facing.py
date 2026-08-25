"""WHICH WAY DOES A SHIELD FACE ON ITS OWN SHIPPING IDLE?

    blender -b --factory-startup --python measure_shield_facing.py

->  production/shield_facing.json  (and a printed table)

WHY THIS EXISTS.  The horde shield renders read as a board held out sideways like
a tray, and the placement numbers all say 0.00 -- plane normal 0.000 deg from his,
hold point 0.00 mm, back face on his own datum.  Both things are true at once,
and the reason is that a grip is a relationship to the HAND: `transfer_shield`
reproduces his shield-to-hand relationship exactly, and then the CLIP rotates the
hand.  Caleb authored his shield placement on `HE_sword_prime`, where the forearm
lies across the body; the horde ships on `CLIP_idle`, where the arms are out.

So the number that matters is not the transfer error -- it is the angle between
the shield's outward normal and the direction the man is FACING, measured on each
figure's own shipping clip.  That is comparable across races and it is the thing
his eye is actually reacting to.

The body faces -Y (`unit_lib.BODY_FRONT_AXIS`, measured, not assumed).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                   # noqa: E402
import horde_shields as HS                                             # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT = os.path.join(ROOT, "production", "shield_facing.json")
FRONT = Vector((0, -1, 0))

CASES = [
    ("human_town_shieldmen", r"assets\models\units\human_empire\human_empire_units.blend",
     "PSXRig_town_shieldmen", "he_town_shieldmen_shield", "HE_shoulder_idle"),
    ("human_sword_shield", r"assets\models\units\human_empire\human_empire_units.blend",
     "PSXRig_sword_shield", "he_sword_shield_shield", "HE_shoulder_idle"),
    ("human_town_shieldmen_on_prime", r"assets\models\units\human_empire\human_empire_units.blend",
     "PSXRig_town_shieldmen", "he_town_shieldmen_shield", "HE_sword_prime"),
    ("orc_bruiser", r"assets\models\units\horde\horde_units.blend",
     "PSXRig_orc", "or_bruiser_shield", "CLIP_idle"),
    ("goblin_spearman", r"assets\models\units\horde\goblin_units.blend",
     "PSXRig_goblin", "gb_spearman_shield", "CLIP_idle"),
]


def settled_frame(arm, act, step=2):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = [int(v) for v in act.frame_range]
    lo, hi = int(f0 + 0.1 * (f1 - f0)), int(f1 - 0.1 * (f1 - f0))
    prev, best = None, (1e18, lo)
    for f in range(lo, max(lo + 1, hi) + 1, step):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        h = [arm.matrix_world @ pb.head for pb in arm.pose.bones]
        if prev is not None:
            best = min(best, (sum((a - b).length for a, b in zip(h, prev)), f - step))
        prev = h
    return best[1]


def main():
    rows = []
    last = None
    for name, blend, armn, shn, clip in CASES:
        p = os.path.join(ROOT, blend)
        if last != p:
            bpy.ops.wm.open_mainfile(filepath=p)
            last = p
        arm = bpy.data.objects.get(armn)
        sh = bpy.data.objects.get(shn)
        act = bpy.data.actions.get(clip)
        if not (arm and sh and act):
            print("  SKIP %s (arm %s shield %s clip %s)"
                  % (name, bool(arm), bool(sh), bool(act)))
            continue
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
        bpy.context.view_layer.update()
        fr = settled_frame(arm, act)
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        # the plane normal is the object's THIN local axis; every shield in this
        # armory family puts it on local Y
        spans = [max(v[i] for v in sh.bound_box) - min(v[i] for v in sh.bound_box)
                 for i in range(3)]
        th = min(range(3), key=lambda i: spans[i])
        n = Vector((0, 0, 0))
        n[th] = 1.0
        nw = (sh.matrix_world.to_3x3().normalized() @ n).normalized()
        # sign it AWAY from the chest
        sp = arm.data.bones.get("mixamorig:Spine1")
        chest = arm.matrix_world @ sp.head_local
        ctr = sh.matrix_world @ Vector([0.5 * (max(v[i] for v in sh.bound_box)
                                               + min(v[i] for v in sh.bound_box))
                                        for i in range(3)])
        if nw.dot(ctr - chest) < 0:
            nw = -nw
        ang = math.degrees(nw.angle(FRONT))
        tilt = math.degrees(math.asin(max(-1.0, min(1.0, nw.z))))
        rows.append(dict(unit=name, clip=clip, frame=fr, shield=shn,
                         normal=list(nw), facing_off_front_deg=ang,
                         normal_pitch_deg=tilt,
                         thin_axis="XYZ"[th], spans=spans))
        print("  %-32s %-18s f%-4d  normal %s   %6.1f deg off FRONT, "
              "pitch %+6.1f deg" % (name, clip, fr,
                                    tuple(round(v, 3) for v in nw), ang, tilt))
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
        if arm.animation_data:
            arm.animation_data.action = None
        bpy.context.view_layer.update()
    with open(OUT, "w") as fh:
        json.dump(dict(
            note="Angle between a shield's OUTWARD plane normal and the direction "
                 "the man faces (-Y), on each figure's own settled shipping-idle "
                 "frame.  0 deg = the face is toward the enemy; 90 deg = it is "
                 "edge-on and reads as a tray.  His own shield on his own "
                 "shipping idle is the standard, and his PRIME GUARD row shows "
                 "what the placement was authored against.",
            rows=rows), fh, indent=1)
    print("wrote", OUT)


main()
