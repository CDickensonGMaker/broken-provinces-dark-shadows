"""Author the shared human animation clips directly on PSXRig.

    blender -b --factory-startup --python author_anims.py [-- verify]

WHY HAND-KEYED AND NOT RETARGETED: all fifteen human units share ONE rig with
identical bone names, so a clip authored once is a datablock every unit can be
assigned -- no retarget, no per-unit bake, and armour is bone-parented so it
follows for free.  At PSX budget a 24-frame cycle with four or five poses reads
better than a dense mocap curve, because the silhouette is doing all the work.

AXES ARE MEASURED, NOT ASSUMED (probe, 2026-08-19, body front is -Y):
  * legs swing on the bone's local X -- +X carries the knee FORWARD
  * arms swing on local Z -- LEFT +Z is forward, RIGHT is mirrored, so right
    arms take the negated angle
  * arms raise/lower on local X -- +X brings the arm DOWN out of the T-pose
  * the spine leans forward on local X
Getting these backwards is silent: the clip still plays, the man just walks
wrong, and no numeric gate can see it.  Each clip is checked at the end by
MEASURING how far the ankles and wrists actually travel.
"""
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
RIG = "PSXRig_spearman"
FPS = 24

L, R = "mixamorig:Left", "mixamorig:Right"
AX_X, AX_Z = Vector((1, 0, 0)), Vector((0, 0, 1))


def q(axis, deg):
    return Quaternion(axis, math.radians(deg))


def qq(*pairs):
    """Compose several local-axis rotations into one quaternion."""
    out = Quaternion((1, 0, 0, 0))
    for axis, deg in pairs:
        out = out @ q(axis, deg)
    return out


#: The rest all clips start from: arms brought DOWN out of the T-pose and a
#: little forward, elbows softened.  A T-posed idle is the single most obvious
#: tell that a game's animation is unfinished.
def base_pose():
    return {
        L + "Arm":      qq((AX_X, 72.0), (AX_Z, 6.0)),
        R + "Arm":      qq((AX_X, 72.0), (AX_Z, -6.0)),
        L + "ForeArm":  qq((AX_X, 12.0), (AX_Z, 14.0)),
        R + "ForeArm":  qq((AX_X, 12.0), (AX_Z, -14.0)),
        L + "Shoulder": q(AX_Z, 2.0),
        R + "Shoulder": q(AX_Z, -2.0),
    }


def merge(*dicts):
    out = {}
    for d in dicts:
        out.update(d)
    return out


# --------------------------------------------------------------- the clips ---
def clip_idle():
    """Weight settles and the chest breathes.  Nothing travels."""
    keys = []
    for f, s in ((1, 0.0), (13, 1.0), (25, 0.0), (37, -1.0), (49, 0.0)):
        keys.append((f, merge(base_pose(), {
            "mixamorig:Spine":  q(AX_X, 1.1 * s),
            "mixamorig:Spine1": q(AX_X, 1.5 * s),
            "mixamorig:Head":   q(AX_X, -1.2 * s),
            L + "Arm": qq((AX_X, 72.0 + 1.8 * s), (AX_Z, 6.0)),
            R + "Arm": qq((AX_X, 72.0 + 1.8 * s), (AX_Z, -6.0)),
            L + "UpLeg": q(AX_Z, 1.0 * s),
            R + "UpLeg": q(AX_Z, -1.0 * s),
        })))
    return "HE_idle", keys, True


def clip_walk():
    """A 24-frame march.  Contact, pass, contact, pass, contact."""
    keys = []
    STRIDE, KNEE, SWING = 24.0, -28.0, 16.0
    for f, ph in ((1, 0.0), (7, 0.25), (13, 0.5), (19, 0.75), (25, 1.0)):
        a = ph * 2.0 * math.pi
        legL = STRIDE * math.cos(a)
        legR = -legL
        kneeL = KNEE * max(0.0, math.sin(a + math.pi * 0.5))
        kneeR = KNEE * max(0.0, math.sin(a - math.pi * 0.5))
        keys.append((f, merge(base_pose(), {
            L + "UpLeg": q(AX_X, legL),
            R + "UpLeg": q(AX_X, legR),
            L + "Leg":   q(AX_X, kneeL),
            R + "Leg":   q(AX_X, kneeR),
            # arms counter-swing the legs; right is mirrored on Z
            L + "Arm": qq((AX_X, 72.0), (AX_Z, 6.0 + SWING * (legR / STRIDE))),
            R + "Arm": qq((AX_X, 72.0), (AX_Z, -6.0 - SWING * (legL / STRIDE))),
            "mixamorig:Spine1": q(AX_X, 3.0),
            "mixamorig:Hips":   q(AX_X, -1.5),
        })))
    return "HE_walk", keys, True


def clip_thrust():
    """Polearm thrust: settle, wind back, drive, recover.  One-shot."""
    poses = [
        (1,  0.0,  0.0,  0.0),      # frame, wind (deg), drive (deg), lean
        (5, -22.0, 0.0, -4.0),
        (9,   0.0, 46.0, 7.0),
        (12,  0.0, 40.0, 6.0),
        (19,  0.0,  0.0, 0.0),
    ]
    keys = []
    for f, wind, drive, lean in poses:
        s = wind + drive
        keys.append((f, merge(base_pose(), {
            R + "Arm":     qq((AX_X, 72.0 - drive * 0.55), (AX_Z, -6.0 - s * 0.65)),
            R + "ForeArm": qq((AX_X, 12.0 + drive * 0.30), (AX_Z, -14.0 - s * 0.25)),
            L + "Arm":     qq((AX_X, 72.0 - drive * 0.35), (AX_Z, 6.0 + s * 0.45)),
            L + "ForeArm": qq((AX_X, 12.0 + drive * 0.20), (AX_Z, 14.0 + s * 0.20)),
            "mixamorig:Spine1": q(AX_X, lean),
            "mixamorig:Spine":  q(AX_X, lean * 0.5),
            R + "UpLeg": q(AX_X, -drive * 0.18),
            L + "UpLeg": q(AX_X, drive * 0.22),
            L + "Leg":   q(AX_X, -drive * 0.20),
        })))
    return "HE_attack_polearm", keys, False


def clip_swing():
    """Overhead sword cut: raise, chop across, recover.  One-shot."""
    poses = [(1, 0.0, 0.0), (6, -70.0, -12.0), (10, 38.0, 14.0),
             (13, 30.0, 10.0), (20, 0.0, 0.0)]
    keys = []
    for f, arm, lean in poses:
        keys.append((f, merge(base_pose(), {
            R + "Arm":     qq((AX_X, 72.0 + arm), (AX_Z, -6.0 - arm * 0.30)),
            R + "ForeArm": qq((AX_X, 12.0 - min(0.0, arm) * 0.55), (AX_Z, -14.0)),
            L + "Arm":     qq((AX_X, 72.0 + arm * 0.25), (AX_Z, 6.0)),
            "mixamorig:Spine1": q(AX_X, lean),
            "mixamorig:Spine":  q(AX_X, lean * 0.4),
            R + "UpLeg": q(AX_X, -lean * 0.35),
        })))
    return "HE_attack_sword", keys, False


CLIPS = [clip_idle, clip_walk, clip_thrust, clip_swing]


# ------------------------------------------------------------------ author ---
def author(arm, name, keys, loop):
    for a in list(bpy.data.actions):
        if a.name == name:
            bpy.data.actions.remove(a)          # re-runnable
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True                    # every unit shares this datablock
    arm.animation_data.action = act
    # Blender 5 assigns the slot itself when the action is fresh and empty; take
    # whatever it gives us rather than hand-building layers/strips/channelbags.
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]

    touched = set()
    for f, pose in keys:
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        for bone, quat in pose.items():
            pb = arm.pose.bones.get(bone)
            if pb is None:
                raise KeyError("%s: no bone %s" % (name, bone))
            pb.rotation_quaternion = quat
            touched.add(bone)
        for bone in touched:
            arm.pose.bones[bone].keyframe_insert("rotation_quaternion", frame=f)
    act.use_cyclic = loop if hasattr(act, "use_cyclic") else False
    return act, sorted(touched)


def measure(arm, act, keys):
    """Prove the clip MOVES, and by how much -- a clip that keys nothing still
    plays perfectly and looks like a statue."""
    arm.animation_data.action = act
    sc = bpy.context.scene
    trace = {}
    for probe in ("LeftFoot", "RightFoot", "LeftHand", "RightHand"):
        trace[probe] = []
    for f, _ in keys:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for probe in trace:
            pb = arm.pose.bones["mixamorig:" + probe]
            trace[probe].append(arm.matrix_world @ pb.matrix.translation)
    out = {}
    for probe, pts in trace.items():
        out[probe] = max((a - b).length for a in pts for b in pts)
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    arm = bpy.data.objects[RIG]
    bpy.context.scene.render.fps = FPS
    made = []
    for fn in CLIPS:
        name, keys, loop = fn()
        act, bones = author(arm, name, keys, loop)
        m = measure(arm, act, keys)
        span = "  ".join("%s %.0fmm" % (k[:1] + k[4:], v * 1000) for k, v in sorted(m.items()))
        print("[%s] %d keys, %d bones, %d frames | travel: %s"
              % (name, len(keys), len(bones), keys[-1][0], span))
        assert max(m.values()) > 0.02, "%s moves nothing" % name
        made.append(name)
    # leave the rig on the idle, at rest, so the file opens looking sane
    arm.animation_data.action = bpy.data.actions["HE_idle"]
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[saved] %d shared clips: %s" % (len(made), ", ".join(made)))


main()
