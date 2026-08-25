"""Give the other long arms a shouldered grip, DERIVED from Caleb's spear.

    blender -b --factory-startup --python fit_shoulder_grips.py [-- report]

He shouldered the spear by hand and ruled *"all long arm weapons use this same
animation"*.  The animation transfers for free -- it is a pose on a shared rig --
but the GRIP does not: `matrix_basis` encodes where along the shaft the hand sits,
so the halberd wearing the spear's offset is not shouldered, it is carried
horizontally across both shoulders like a yoke.  That is what the first render
showed.

So the grip is derived from his beat instead of guessed.  Two numbers are measured
off his approved spear in HE_shoulder_idle:
  * D -- the shaft's world DIRECTION
  * f -- how far along the weapon the hand sits, as a FRACTION of its length
A fraction, not a distance: a 2.23 m halberd and a 2.72 m spear gripped 0.6 m from
the butt sit differently against the body, but gripped at the same PROPORTION they
read the same.

Left alone: the bow and crossbow, which Caleb placed himself, and every melee
weapon, which is not shouldered at all.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPORT_ONLY = "report" in ARGV

REFERENCE = ("PSXRig_spearman", "he_spearman_spear")     # his approved beat
IDLE = "HE_shoulder_idle"
#: long arms that should be shouldered but were never placed for it
TARGETS = ["he_hooked_polearms_halberd", "he_knight_lance", "he_musketeer_musket"]


def point_axis(obj):
    """Direction the weapon POINTS, measured from its own mesh.

    DO NOT assume a local axis.  The armory models poles along local +Y, but a
    config's `rotation_deg` can be baked into the roster copy's MESH: the
    blueprint spearman's spear runs along local **Z** while the halberd, musket
    and lance run along **Y**.  Trusting +Y measured that spear as 0.03 m long and
    aimed three weapons along world +X -- horizontal, across both shoulders.

    So: the long axis is whichever LOCAL axis has the greatest extent, and the tip
    is the far end along it.  Verified on all four: the narrow/pointed end is at
    max on the spear (spread 0.010 vs 0.028 at the butt), the lance (0.029 vs
    0.036), the halberd's head at max (0.040 vs 0.025) and the musket's muzzle at
    max (0.117 vs the 0.161 buttstock).
    """
    co = [v.co for v in obj.data.vertices]
    ext = [(max(c[i] for c in co) - min(c[i] for c in co), i) for i in range(3)]
    _, i = max(ext)
    local = Vector((0.0, 0.0, 0.0))
    local[i] = 1.0
    d = (obj.matrix_world.to_3x3() @ local).normalized()
    w = [obj.matrix_world @ c for c in co]
    lo = min(w, key=lambda p: p.dot(d))
    hi = max(w, key=lambda p: p.dot(d))
    return d, lo, hi


def pose_to(arm, name):
    act = bpy.data.actions[name]
    arm.animation_data_create()
    arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(act.frame_range[0]))
    bpy.context.view_layer.update()


def palm_of(arm):
    pb = arm.pose.bones["mixamorig:RightHand"]
    return arm.matrix_world @ (pb.matrix @ Vector((0.0, pb.length * 0.5, 0.0)))


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)

    # ---- measure HIS beat ---------------------------------------------------
    ref_arm = bpy.data.objects[REFERENCE[0]]
    ref_w = bpy.data.objects[REFERENCE[1]]
    pose_to(ref_arm, IDLE)
    D, lo, hi = point_axis(ref_w)
    span = (hi - lo).length
    palm = palm_of(ref_arm)
    f = max(0.0, min(1.0, (palm - lo).dot(D) / span))
    shoulder = ref_arm.matrix_world @ ref_arm.pose.bones["mixamorig:RightShoulder"].matrix.translation
    clearance = min((p - shoulder).length for p in
                    [ref_w.matrix_world @ v.co for v in ref_w.data.vertices])
    print("[his spear]  direction (%+.2f,%+.2f,%+.2f)  hand at %.0f%% along a %.2f m shaft"
          % (D.x, D.y, D.z, f * 100, span))
    print("[his spear]  shaft passes %.0f mm from the shoulder" % (clearance * 1000))

    # ---- transfer the RELATIONSHIP, not the offset --------------------------
    rows = []
    for f_ in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f_.endswith(".json"):
            continue
        cfg = L.load_config(os.path.join(CFG_DIR, f_), ROOT)
        if not cfg["name"].startswith("human"):
            continue
        arm = bpy.data.objects.get(cfg["armature"])
        if arm is None:
            continue
        held = ([g["name"] for g in cfg.get("gear_import", [])]
                + [g["name"] for g in cfg.get("gear", [])] + list(cfg.get("weapons", {})))
        for name in held:
            if name not in TARGETS:
                continue
            o = bpy.data.objects.get(name)
            if o is None:
                continue
            pose_to(arm, IDLE)
            p = palm_of(arm)
            a, blo, bhi = point_axis(o)
            length = (bhi - blo).length
            before = math.degrees(a.angle(D))
            grip = blo + a * (length * f)
            rot = a.rotation_difference(D).to_matrix().to_4x4()
            world = (Matrix.Translation(p - grip)
                     @ Matrix.Translation(grip) @ rot @ Matrix.Translation(-grip)) @ o.matrix_world
            if REPORT_ONLY:
                rows.append((name, "%5.1f deg off, %.2f m long" % (before, length), cfg["name"]))
                continue
            L.bone_parent_by_matrix(o, arm, o.parent_bone or "mixamorig:RightHand", world)
            bpy.context.view_layer.update()
            a2, blo2, bhi2 = point_axis(o)
            after = math.degrees(a2.angle(D))
            sh = arm.matrix_world @ arm.pose.bones["mixamorig:RightShoulder"].matrix.translation
            cl = min((q - sh).length for q in [o.matrix_world @ v.co for v in o.data.vertices])
            rows.append((name, "%5.1f -> %4.1f deg   shaft %3.0f mm from the shoulder (his: %.0f)"
                         % (before, after, cl * 1000, clearance * 1000), cfg["name"]))
            b = o.matrix_basis
            cfgp = os.path.join(CFG_DIR, f_)
            d = json.load(open(cfgp))
            d.setdefault("grip", {})[name] = {
                "bone": o.parent_bone,
                "loc": [round(v, 6) for v in b.translation],
                "quat": [round(v, 6) for v in b.to_quaternion()]}
            d["grip_note"] = ("Hand-placed grips are Caleb's and are LOCKED.  This weapon's grip is "
                              "DERIVED from his shouldered spear: same world direction, hand at the "
                              "same FRACTION along the shaft (a fraction, not a distance -- weapons "
                              "differ in length).  fit_grips.py must not overwrite it.")
            json.dump(d, open(cfgp, "w"), indent=1)

    for n, msg, unit in rows:
        print("  %-30s %s" % (n, msg))
    if not REPORT_ONLY:
        for a in bpy.data.objects:
            if a.type == 'ARMATURE' and a.animation_data:
                a.animation_data.action = bpy.data.actions.get(IDLE)
        bpy.context.scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
        print("[saved] %d long arms shouldered from his beat" % len(rows))


main()
