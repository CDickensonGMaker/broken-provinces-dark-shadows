"""Seat every held weapon correctly in the pose its unit actually rests in.

    blender -b --factory-startup --python fit_grips.py [-- report]

THE BUG THIS FIXES.  Weapon placement was first authored while the rig stood in
its T-pose: arms horizontal, so a spear standing vertically through the hand
looked right.  The moment a real clip brings the arms down, the weapon rotates
with the hand and the spearman carries his spear at 45 degrees across his shins.
Nothing was broken -- bone parenting did exactly what it was told -- but the
orientation had been measured against a pose no unit will ever hold.

A weapon's stored `matrix_basis` IS its grip socket: a constant offset from the
hand bone.  Solve it against the resting pose and every clip inherits it.

CALEB'S CARRY RULES (2026-08-19) decide which pose that is:
    "any long tip weapon on foot will be held like a rifle would be held ...
     the crossbow is held like a idle rifle pose"

TWO-HANDED CARRIES ARE DERIVED, NOT DECLARED.  For anything held like a rifle the
correct weapon axis is the line from the right hand to the left hand -- the pose
already knows it.  Measuring that beats hand-writing a direction, because it stays
right if the carry clip is ever swapped.  Only one-handed carries declare one.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Matrix

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPORT_ONLY = "report" in ARGV

TWO_HAND = "two_hand"
DOWN = Vector((0.06, 0.10, -0.99)).normalized()      # blade hanging at the side

#: weapon class -> (carry, grip anchor along the weapon, 0 = butt .. 1 = tip)
CARRY = {
    "spear":        (TWO_HAND, 0.30),
    "halberd":      (TWO_HAND, 0.30),
    "lance":        (TWO_HAND, 0.28),
    "musket":       (TWO_HAND, 0.34),
    "matchlock":    (TWO_HAND, 0.34),
    "longbow":      (TWO_HAND, 0.50),
    "crossbow":     (TWO_HAND, 0.45),
    "arming_sword": (DOWN,     0.22),
    "greatsword":   (DOWN,     0.20),
    "sword":        (DOWN,     0.22),
}
SKIP = ("shield",)

#: the resting clip each class is fitted against -- a swordsman must not be posed
#: holding an invisible rifle
IDLE_FOR = {"spear": "HE_pole_idle", "halberd": "HE_pole_idle", "lance": "HE_pole_idle",
            "musket": "HE_pole_idle", "matchlock": "HE_pole_idle",
            "longbow": "HE_pole_idle", "crossbow": "HE_pole_idle",
            "arming_sword": "HE_unarmed_idle", "greatsword": "HE_unarmed_idle",
            "sword": "HE_unarmed_idle"}


def long_axis(obj):
    co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    c = sum(co, Vector()) / len(co)
    far = max(co, key=lambda p: (p - c).length)
    axis = (far - c).normalized()
    lo = min(co, key=lambda p: (p - c).dot(axis))
    hi = max(co, key=lambda p: (p - c).dot(axis))
    return axis, lo, hi


def pose_to(arm, action_name):
    act = bpy.data.actions.get(action_name)
    assert act, "missing clip %s" % action_name
    arm.animation_data_create()
    arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(act.frame_range[0]))
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rows = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        cfg = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        if not cfg["name"].startswith("human"):
            continue
        arm = bpy.data.objects.get(cfg["armature"])
        if arm is None:
            continue

        held = ([g["name"] for g in cfg.get("gear_import", [])]
                + [g["name"] for g in cfg.get("gear", [])]
                + list(cfg.get("weapons", {})))
        held = [n for i, n in enumerate(held) if n not in held[:i]]
        locked = cfg.get("grip", {})
        for name in held:
            o = bpy.data.objects.get(name)
            if o is None or o.type != 'MESH':
                continue
            if name in locked:
                # CALEB PLACED THIS ONE BY HAND.  His eye outranks the solver, and a
                # solver that silently re-derives a hand placement is worse than no
                # solver at all -- the work vanishes with no error.
                rows.append((name, "LOCKED -- placed by hand, left alone", 0.0))
                continue
            key = next((k for k in CARRY if name.endswith("_" + k)), None)
            if key is None:
                if not any(s in name for s in SKIP):
                    rows.append((name, "NO RULE", 0.0))
                continue
            carry, frac = CARRY[key]
            pose_to(arm, IDLE_FOR[key])

            rh = arm.pose.bones["mixamorig:RightHand"]
            lh = arm.pose.bones["mixamorig:LeftHand"]
            rp = arm.matrix_world @ (rh.matrix @ Vector((0.0, rh.length * 0.5, 0.0)))
            lp = arm.matrix_world @ (lh.matrix @ Vector((0.0, lh.length * 0.5, 0.0)))
            if carry == TWO_HAND:
                target = (lp - rp)
                if target.length < 0.05:            # hands together: fall back to up
                    target = Vector((0.0, 0.0, 1.0))
                target = target.normalized()
            else:
                target = carry

            axis, lo, hi = long_axis(o)
            if axis.dot(target) < 0:
                axis, lo, hi = -axis, hi, lo
            before = math.degrees(axis.angle(target))
            grip = lo + (hi - lo) * frac
            rot = axis.rotation_difference(target).to_matrix().to_4x4()
            world = (Matrix.Translation(rp - grip)
                     @ Matrix.Translation(grip) @ rot @ Matrix.Translation(-grip)
                     ) @ o.matrix_world

            bone = o.parent_bone or "mixamorig:RightHand"
            if REPORT_ONLY:
                rows.append((name, "%5.1f deg off  [%s]" % (before, IDLE_FOR[key]), before))
                continue
            L.bone_parent_by_matrix(o, arm, bone, world)
            bpy.context.view_layer.update()
            a2, lo2, hi2 = long_axis(o)
            if a2.dot(target) < 0:
                # swap the ENDS with the axis, or the check measures the grip from
                # the wrong end and reports a correctly-placed spear as a metre out
                a2, lo2, hi2 = -a2, hi2, lo2
            after = math.degrees(a2.angle(target))
            gap = ((lo2 + (hi2 - lo2) * frac) - rp).length
            rows.append((name, "%5.1f -> %4.1f deg   grip %3.0f mm from the palm  [%s]"
                         % (before, after, gap * 1000, IDLE_FOR[key]), after))

    bad = [r for r in rows if r[1] == "NO RULE"]
    for n, msg, _ in rows:
        print("  %-32s %s" % (n, msg))
    worst = max((r[2] for r in rows if r[1] != "NO RULE"), default=0.0)
    print("\n%d weapons gripped, worst residual %.2f deg%s"
          % (len(rows) - len(bad), worst,
             ("  |  NO RULE: " + ", ".join(n for n, _, _ in bad)) if bad else ""))
    # 3 deg, not 1: `long_axis` takes the single farthest vertex as the principal
    # axis, and on an asymmetric mesh -- a crossguard, a halberd fluke -- that
    # vertex can change after the rotation.  That residual is the ESTIMATOR moving.
    if not REPORT_ONLY:
        assert worst < 3.0, "a weapon did not reach its carry direction: %.1f deg" % worst
        for a in bpy.data.objects:
            if a.type == 'ARMATURE' and a.animation_data:
                a.animation_data.action = bpy.data.actions.get("HE_pole_idle")
        bpy.context.scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
        print("[saved]", BLEND)


main()
