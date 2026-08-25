"""Lift the lancer onto the seat height Caleb ruled, and change nothing else.

    blender -b --factory-startup --python level_lance_seat.py -- [--apply]

Caleb raised the rider by hand on 8/20 -- *"i moved the man up on the horse to fit
better"* -- and `build_cavalry2.py` carries his number: seat 116 mm, not the 85 mm the
saddle measurement produced.  His number ships.

`human_cavalry_knight_lance` was rebuilt at 17:47 that day, after the bone-roll fix,
and that rebuild took a FRESH saddle measurement instead of his number.  Measured at
the common gait (Idle f0), BUTT against the deforming back:

    knight_lance                        102.87 mm      <- the rebuild's own number
    lance_charge / spear_charge         115.10 mm
    the other five                      115.89 mm

Seven of eight agree to 0.79 mm.  The lancer sits 13.0 mm deeper.  This lifts him back
onto the ruled seat -- it enforces his number, it does not invent one.

A WHOLE-RIDER RIGID LIFT, AND NOTHING ELSE.  The only thing written is the rider
armature's `matrix_basis`, the offset from the horse bone he hangs on.  His weapon,
his armour and the BUTT node are all parented under that armature, so they ride along
untouched: no pose bone is re-posed, no grip is re-solved, the lance's own
`matrix_basis` is asserted bit-identical before and after.
"""
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
D = os.path.join(ROOT, r"assets\models\units\human_empire")
UNIT = os.path.join(D, "human_cavalry_knight_lance.blend")
APPLY = "--apply" in sys.argv
TARGET_MM = 115.89          # the five idle builds; the two charge builds read 115.10
BAND = (115.10, 115.89)     # "within 1 mm of the seven"


def rig():
    return next(o for o in bpy.data.objects
                if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))


def bone_frame(hrig, bone):
    pb = hrig.pose.bones[bone]
    return hrig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))


def saddle_gap_mm(horse, p, band=0.12):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    b = [c for c in co if abs(c.y - p.y) < band]
    return (p.z - max(c.z for c in b)) * 1000 if b else None


def snapshot(arm):
    """Everything that must come through the lift untouched."""
    pose = {pb.name: [round(v, 9) for v in
                      list(pb.matrix_basis.translation)
                      + list(pb.matrix_basis.to_quaternion())
                      + list(pb.matrix_basis.to_scale())]
            for pb in arm.pose.bones}
    kids = {o.name: [round(v, 9) for v in
                     list(o.matrix_basis.translation)
                     + list(o.matrix_basis.to_quaternion())
                     + list(o.matrix_basis.to_scale())]
            for o in bpy.data.objects if o.parent is arm}
    return pose, kids


def idle_f0(hrig):
    act = next(a for a in bpy.data.actions if a.name.split(".")[0] == "Idle")
    hrig.animation_data_create()
    hrig.animation_data.action = act
    if getattr(hrig.animation_data, "action_slot", None) is None and act.slots:
        hrig.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    return act


def main():
    bpy.ops.wm.open_mainfile(filepath=UNIT)
    arm = rig()
    hrig = bpy.data.objects["horse_rig"]
    horse = bpy.data.objects["horse"]
    keep = hrig.animation_data.action if hrig.animation_data else None
    idle_f0(hrig)

    butt = bpy.data.objects["BUTT"]
    before_gap = saddle_gap_mm(horse, butt.matrix_world.translation)
    pose0, kids0 = snapshot(arm)
    world0 = {o.name: o.matrix_world.translation.copy()
              for o in bpy.data.objects if o.parent is arm}
    bones0 = {pb.name: (arm.matrix_world @ pb.head).copy() for pb in arm.pose.bones}
    dz = (TARGET_MM - before_gap) / 1000.0
    print("[seat] lancer reads %.2f mm, the ruled seat is %.2f -- lifting %+.2f mm"
          % (before_gap, TARGET_MM, dz * 1000))

    # THE ONLY WRITE: the rider's offset from the horse bone.
    world = arm.matrix_world.copy()
    arm.matrix_basis = (bone_frame(hrig, arm.parent_bone).inverted()
                        @ (Matrix.Translation((0, 0, dz)) @ world))
    bpy.context.view_layer.update()

    after_gap = saddle_gap_mm(horse, butt.matrix_world.translation)
    pose1, kids1 = snapshot(arm)
    print("[seat] now %.2f mm  (the seven read %.2f .. %.2f)"
          % (after_gap, BAND[0], BAND[1]))
    assert BAND[0] - 1.0 <= after_gap <= BAND[1] + 1.0, \
        "landed at %.2f mm, outside the seven" % after_gap

    # nothing internal re-posed, no grip re-solved
    assert pose0 == pose1, "a pose bone changed -- this was supposed to be rigid"
    assert kids0 == kids1, "a child object's own transform changed -- a grip moved"
    print("[rigid] %d pose bones and %d parented objects bit-identical"
          % (len(pose1), len(kids1)))

    # and everything moved by exactly the lift, in Z only
    worst = 0.0
    for pb in arm.pose.bones:
        d = (arm.matrix_world @ pb.head) - bones0[pb.name] - Vector((0, 0, dz))
        worst = max(worst, d.length)
    for o in bpy.data.objects:
        if o.parent is arm:
            d = o.matrix_world.translation - world0[o.name] - Vector((0, 0, dz))
            worst = max(worst, d.length)
    print("[rigid] worst deviation from a pure %+.2f mm Z lift: %.6f mm"
          % (dz * 1000, worst * 1000))
    assert worst < 1e-5

    hrig.animation_data.action = keep
    bpy.context.scene.frame_set(1)
    if not APPLY:
        print("[dry run]")
        return
    bpy.ops.wm.save_as_mainfile(filepath=UNIT)
    print("[saved]", UNIT)

    # ---- fresh-scene verify -------------------------------------------------
    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(UNIT, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    arm = rig()
    hrig = bpy.data.objects["horse_rig"]
    horse = bpy.data.objects["horse"]
    idle_f0(hrig)
    g = saddle_gap_mm(horse, bpy.data.objects["BUTT"].matrix_world.translation)
    print("[verify] appended into an empty scene: saddle gap %.2f mm" % g)
    assert BAND[0] - 1.0 <= g <= BAND[1] + 1.0
    lance = bpy.data.objects["he_knight_lance"]
    print("[verify] lance grip loc %s (unchanged)"
          % [round(v, 5) for v in lance.matrix_basis.translation])


main()
