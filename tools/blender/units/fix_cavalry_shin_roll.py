"""Put the greave on the front of the shin WITHOUT moving his legs.

    blender -b --factory-startup --python fix_cavalry_shin_roll.py -- [--apply]

Caleb, 8/22, on the first attempt at this: *"all the knights seem to have shifted on
the horses."*  He was right and the gates were useless -- they watched the HIP, which
never moved, while the knees swung 114 mm and the boots 68 mm.

WHAT WENT WRONG.  Attempt 1 re-aimed all six leg bones with `build_cavalry2.aim()`,
reasoning that this reproduces the one file that was rebuilt after the roll fix.  It
does -- and it also throws away the hand-tuned seated leg placement in the other
seven, which is precisely what the 8/20 record says must not happen.  Measured
against the signed-off `.blend1` of each file:

    knee 114.4 / 116.7 mm      boot 67.9 / 74.3 mm      toe 107.6 / 112.6 mm
    hip, spine, head, both arms: 0.0 mm

A rider whose legs sit 11 cm differently on the barrel READS as having shifted even
with a bit-identical hip.  His eye beat the probe.

WHAT THIS DOES INSTEAD.  The defect was never a limb direction -- it is a bone ROLL:
the old `aim()` built the basis from scratch, which sets roll from the aim direction
and throws the rest roll away, and bone-parented armour rides that roll.  So the
correction is a pure TWIST ABOUT EACH BONE'S OWN AXIS, which by construction leaves
the bone's head and tail exactly where they are.  Every child is then restored to its
saved armature-space matrix, so the inherited spin does not propagate: knee, ankle
and toe do not move by a single micron.  Only the armour turns.

Each file is opened from its `.blend1` -- Blender's previous-version save, which is
the 8/20 signed-off state -- so attempt 1's damage is never read, let alone kept.
"""
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
D = os.path.join(ROOT, r"assets\models\units\human_empire")
APPLY = "--apply" in sys.argv

#: every mounted build except the lance, which was rebuilt on 8/20 after the roll
#: fix and is the reference the others are measured against
STALE = ["human_cavalry_knight_lance_charge", "human_cavalry_knight_spear",
         "human_cavalry_knight_spear_charge", "human_cavalry_knight_horseman_axe",
         "human_cavalry_knight_arming_sword", "human_cavalry_provincial_swords",
         "human_cavalry_archer"]
REFERENCE = "human_cavalry_knight_lance"
CHAIN = ["UpLeg", "Leg", "Foot", "ToeBase", "ToeEnd"]


def rig():
    return next(o for o in bpy.data.objects
                if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))


def armour_on(arm, bone):
    return [o for o in bpy.data.objects
            if o.type == 'MESH' and o.parent is arm and o.parent_type == 'BONE'
            and o.parent_bone == bone
            and any(k in o.name for k in ("greave", "cuisse", "poleyn"))]


def forward_mm(arm, o):
    pb = arm.pose.bones[o.parent_bone]
    head = arm.matrix_world @ pb.head
    axis = ((arm.matrix_world @ pb.tail) - head).normalized()
    c = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    off = (c - head) - axis * (c - head).dot(axis)
    return off.dot(Vector((0, -1, 0))) * 1000          # body front is -Y


def joints(arm):
    out = {}
    for s in ("Left", "Right"):
        for c in CHAIN:
            n = "mixamorig:%s%s" % (s, c)
            if n in arm.pose.bones:
                out[s + c] = (arm.matrix_world @ arm.pose.bones[n].head).copy()
    return out


def twist(arm, bone, deg):
    """Rotate a bone about its OWN head->tail axis.  Head and tail are fixed points
    of that rotation, so the joint does not move -- only roll changes."""
    pb = arm.pose.bones[bone]
    head = pb.head.copy()
    axis = (pb.tail - head).normalized()
    m = (Matrix.Translation(head)
         @ Matrix.Rotation(math.radians(deg), 4, axis)
         @ Matrix.Translation(-head)) @ pb.matrix
    pb.matrix = m
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(D, REFERENCE + ".blend"))
    arm = rig()
    bpy.context.view_layer.update()
    ref = {}
    for b in arm.pose.bones:
        for o in armour_on(arm, b.name):
            ref[o.name.split(".")[0]] = forward_mm(arm, o)
    print("REFERENCE %s (rebuilt 8/20 17:47 after the roll fix)" % REFERENCE)
    for k in sorted(ref):
        print("   %-24s %+7.1f mm" % (k, ref[k]))

    for f in STALE:
        src = os.path.join(D, f + ".blend1")          # the signed-off state
        dst = os.path.join(D, f + ".blend")
        print("\n================ %s ================" % f)
        print("   opening the SIGNED-OFF .blend1 (%s)"
              % time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(src))))
        bpy.ops.wm.open_mainfile(filepath=src)
        arm = rig()
        bpy.context.view_layer.update()
        j0 = joints(arm)
        hip0 = (arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head).copy()
        loc0 = tuple(arm.location)

        moved = []
        for s in ("Left", "Right"):
            chain = ["mixamorig:%s%s" % (s, c) for c in CHAIN
                     if "mixamorig:%s%s" % (s, c) in arm.pose.bones]
            for i, bone in enumerate(chain):
                pieces = armour_on(arm, bone)
                if not pieces:
                    continue
                o = pieces[0]
                before = forward_mm(arm, o)
                # children must be pinned, or the parent's spin swings them round
                saved = {c: arm.pose.bones[c].matrix.copy() for c in chain[i + 1:]}
                base = arm.pose.bones[bone].matrix.copy()
                best = None
                for k in range(-90, 91):
                    deg = k * 2.0
                    arm.pose.bones[bone].matrix = base
                    bpy.context.view_layer.update()
                    twist(arm, bone, deg)
                    v = forward_mm(arm, o)
                    if best is None or v > best[0]:
                        best = (v, deg)
                for k in range(-8, 9):
                    deg = best[1] + k * 0.25
                    arm.pose.bones[bone].matrix = base
                    bpy.context.view_layer.update()
                    twist(arm, bone, deg)
                    v = forward_mm(arm, o)
                    if v > best[0]:
                        best = (v, deg)
                arm.pose.bones[bone].matrix = base
                bpy.context.view_layer.update()
                twist(arm, bone, best[1])
                for c, m in saved.items():                # un-inherit the spin
                    arm.pose.bones[c].matrix = m
                    bpy.context.view_layer.update()
                after = forward_mm(arm, o)
                moved.append((o.name.split(".")[0], before, after, best[1]))

        if not moved:
            print("   no leg armour on this unit -- restored, nothing else done")
        for name, b, a, deg in moved:
            print("   %-24s %+7.1f -> %+7.1f mm   (twist %+6.2f deg, lance %+7.1f)"
                  % (name, b, a, deg, ref.get(name, 0.0)))
            assert a > 4.0, "%s: %s still %+.1f mm" % (f, name, a)

        # HIS LEGS MUST NOT HAVE MOVED.  This is the gate attempt 1 did not have.
        j1 = joints(arm)
        worst = max(((j1[k] - j0[k]).length * 1000, k) for k in j0)
        hip1 = (arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head).copy()
        print("   [legs] worst joint drift %.5f mm (%s)" % (worst[0], worst[1]))
        print("   [seat] hip drift %.5f mm" % ((hip1 - hip0).length * 1000))
        assert worst[0] < 0.05, "%s: %s moved %.3f mm -- his legs shifted" % (
            f, worst[1], worst[0])
        assert (hip1 - hip0).length < 1e-6
        assert tuple(arm.location) == loc0

        if APPLY:
            bpy.ops.wm.save_as_mainfile(filepath=dst)
            print("   [saved]", dst)
        else:
            print("   [dry run]")


main()
