"""HE_shoulder_idle and HE_shoulder_march, built from Caleb's own posed beat.

    blender -b --factory-startup --python make_shoulder_clips.py

Caleb, 2026-08-19: *"ok shouldered pose made. so you just have him idle like this,
and he can march where he swings his other arm and moves"* and *"all long arm
weapons use this same animation"*.

HIS POSE IS THE SPEC.  Read off his live session: only THREE bones carry it --
RightForeArm 142.1 deg, LeftArm 48.2 deg, RightArm 39.0 deg -- plus a NEW spear
offset.  That last part matters: he moved the weapon from 711 mm out of the palm
(the rifle carry) to 31 mm, so the shouldered carry has its own grip socket, which
is the thing a single per-weapon offset could never express.  The shouldered carry
is now the DEFAULT, so this grip replaces the rifle one on the spear.

THE MARCH IS A SPLICE, not a new animation:
  * the WEAPON ARM is frozen at his pose -- a shouldered pole does not move
  * legs, hips, spine and the FREE arm come from `HE_unarmed_walk`, because that
    clip swings its arms naturally.  Using `HE_pole_walk` would fight him: that is
    a two-handed rifle carry and its left arm is up holding a weapon that is now
    on the man's shoulder.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
POSE_JSON = (r"C:\Users\caleb\AppData\Local\Temp\claude\C--Users-caleb"
             r"\b66ae467-8101-4d5c-af52-bcccd3850239\scratchpad\shoulder_pose.json")
RIG = "PSXRig_spearman"
WALK = "HE_unarmed_walk"

#: the arm that holds the weapon -- frozen at his pose through the whole march
WEAPON_ARM = ["mixamorig:RightShoulder", "mixamorig:RightArm",
              "mixamorig:RightForeArm", "mixamorig:RightHand"]
WEAPON_ARM += ["mixamorig:RightHand" + s for s in
               ("Thumb1", "Thumb2", "Thumb3", "Index1", "Index2", "Index3")]

#: every unit whose weapon is a long arm -- his ruling, one animation for all
LONG_ARM_UNITS = ["spearman", "spearman_armoured", "provincial_spears", "village_levy",
                  "hooked_polearms", "knight", "musketeer", "archer", "crossbowman"]
SPEARS = ["he_spearman_spear", "he_spearman_armoured_spear",
          "he_provincial_spears_spear", "he_village_levy_spear"]


def q(v):
    return Quaternion(v)


def main():
    data = json.load(open(POSE_JSON))
    his = data["pose"]
    spear = data["spear"]

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    arm = bpy.data.objects[RIG]
    arm.animation_data_create()

    # ---- 1. his spear grip becomes the canonical one -----------------------
    for n in SPEARS:
        o = bpy.data.objects.get(n)
        if not o:
            print("  MISSING", n); continue
        o.parent_bone = spear["bone"]
        o.matrix_basis = (Matrix.Translation(Vector(spear["loc"]))
                          @ q(spear["quat"]).to_matrix().to_4x4())
        print("  %-32s <- his shouldered grip (%.0f mm from the hand bone)"
              % (n, Vector(spear["loc"]).length * 1000))

    def apply_his_pose():
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            p = his.get(pb.name)
            if p:
                pb.rotation_quaternion = q(p["q"])
                pb.location = Vector(p["loc"])

    # ---- 2. HE_shoulder_idle: his pose, held --------------------------------
    for nm in ("HE_shoulder_idle", "HE_shoulder_march"):
        if nm in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[nm])
    arm.animation_data.action = None
    apply_his_pose()
    bpy.context.view_layer.update()
    idle = bpy.data.actions.new("HE_shoulder_idle")
    idle.use_fake_user = True
    arm.animation_data.action = idle
    if getattr(arm.animation_data, "action_slot", None) is None and idle.slots:
        arm.animation_data.action_slot = idle.slots[0]
    for f in (1, 40):
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f)
    print("[HE_shoulder_idle] his pose held over 40 frames")

    # ---- 3. HE_shoulder_march: walk everywhere, weapon arm frozen -----------
    walk = bpy.data.actions[WALK]
    arm.animation_data.action = walk
    if getattr(arm.animation_data, "action_slot", None) is None and walk.slots:
        arm.animation_data.action_slot = walk.slots[0]
    f0, f1 = [int(v) for v in walk.frame_range]
    frames = list(range(f0, f1 + 1))
    baked = {}
    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        pose = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy())
                for pb in arm.pose.bones}
        for b in WEAPON_ARM:
            p = his.get(b)
            if p:
                pose[b] = (q(p["q"]), Vector(p["loc"]))
        baked[f] = pose

    arm.animation_data.action = None
    march = bpy.data.actions.new("HE_shoulder_march")
    march.use_fake_user = True
    arm.animation_data.action = march
    if getattr(arm.animation_data, "action_slot", None) is None and march.slots:
        arm.animation_data.action_slot = march.slots[0]
    for f in frames:
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            rq, loc = baked[f][pb.name]
            pb.rotation_quaternion = rq
            pb.location = loc
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    print("[HE_shoulder_march] %d frames: %s legs + free arm, weapon arm frozen at his pose"
          % (len(frames), WALK))

    # the free arm must actually swing, or the splice ate it
    arm.animation_data.action = march
    sw = []
    for f in (f0, (f0 + f1) // 2, f1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        pb = arm.pose.bones["mixamorig:LeftHand"]
        sw.append(arm.matrix_world @ pb.matrix.translation)
    travel = max((a - b).length for a in sw for b in sw)
    print("[check] free hand travels %.0f mm across the cycle" % (travel * 1000))
    assert travel > 0.05, "the free arm is not swinging -- the splice overwrote it"

    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[saved] shoulder idle + march; long-arm units: %s" % ", ".join(LONG_ARM_UNITS))


main()
