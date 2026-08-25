"""Mounted attack SWINGS, spliced onto the existing cavalry attack review.

    blender -b --factory-startup --python build_mounted_swings.py

THE RECIPE (Caleb, 2026-08-23) -- law for every clip:
  * lower body (Hips + both leg chains) LOCKED to his hand-placed riding seat
    (production/mounted_riding_pose.json, LOCKED).  The clip supplies nothing there.
  * LEFT arm FROZEN at his rein pose (elbow 125.29 deg) for the whole clip.
  * torso lean + RIGHT arm from the attack source clip.  Spine is a DELTA on his
    27.71 deg base curve (his @ ref^-1 @ clip), never a replace.
  * the weapon rides its already-placed grip -- matrix_basis is untouched.

NOTHING IS DELETED.  Every existing action keeps its fake user; the new actions are
appended under CAV_SWING_* and merely become the ACTIVE action on each rider.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SCENE = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
MOCAP = os.path.join(ROOT, r"production\knight_mocap_review.blend")
POSE = os.path.join(ROOT, r"production\mounted_riding_pose.json")
_A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = _A[0] if _A else SCENE
REPORT = os.path.join(ROOT, r"production\mounted_attack_swings.json")

J = json.load(open(POSE))
WANT_SEAT = Vector(J["seat"]["butt_in_seat_frame_metres"])
HIS = {k: Quaternion(v["rotation_quaternion"])
       for k, v in J["propagated_bones"].items()}
HIS_LOC = {k: Vector(v["location"]) for k, v in J["propagated_bones"].items()}

# tag -> (suffix, source clip, window)   window = (first, last) inclusive
UNITS = [
    dict(tag="knight_lance",        suf="",     rig="PSXRig_knight",
         clip="HE_mocap_spear_thrust", win=(22, 57), weapon="he_knight_lance"),
    dict(tag="knight_lance_charge", suf=".001", rig="PSXRig_knight.001",
         clip=None, win=None, weapon="he_knight_lance.001"),
    dict(tag="knight_spear",        suf=".002", rig="PSXRig_knight.002",
         clip="HE_mocap_spear_thrust", win=(22, 57), weapon="he_knight_spear"),
    dict(tag="knight_spear_charge", suf=".003", rig="PSXRig_knight.003",
         clip=None, win=None, weapon="he_knight_spear.001"),
    dict(tag="knight_arming_sword", suf=".004", rig="PSXRig_knight.004",
         clip="HE_mocap_sword_cut_a", win=(1, 33), weapon="he_knight_arming_sword"),
    dict(tag="knight_horseman_axe", suf=".005", rig="PSXRig_knight.005",
         clip="HE_mocap_sword_cut_b", win=(1, 36), weapon="he_knight_horseman_axe"),
    dict(tag="provincial_swords",   suf=".006", rig="PSXRig_provincial_swords",
         clip="HE_mocap_sword_cut_b", win=(1, 36), weapon="he_provincial_swords_sword"),
]
NEED_CLIPS = sorted({u["clip"] for u in UNITS if u["clip"]})
NFRAMES = 36                                   # scene range; short clips hold

#: THE MOUNTED LICENCE, as a delta -- build_cavalry_attack_review.raise_about_shoulder
#: extended to two axes.  The mocap spear thrust is an ON-FOOT two-handed thrust: put
#: it on a seated rider and the shaft cuts through the horse's NECK (measured: lance
#: 118 mm deep over 25 of 36 frames at 27-40% of the shaft, spear 103 mm over 15
#: frames at the butt) and the lance tip goes 120 mm UNDER the floor.  A rigid
#: rotation of the WHOLE limb about the shoulder -- upper arm, forearm, hand and
#: weapon as one body -- lifts the pole off the animal without touching the swing:
#: elbow bend, wrist and his grip are all preserved exactly.  (elev, yaw) degrees,
#: yaw about world Z, elev about world X, applied at the shoulder.  Swept 19x12 and
#: this is the smallest pair that clears BOTH poles on every frame; see the report.
LICENCE = {"knight_lance": (-10.0, -20.0), "knight_spear": (-10.0, -20.0)}

LOWER_SUF = ("Hips", "UpLeg", "Leg", "Foot", "ToeBase", "Toe_End", "ToeEnd")
LEFT_FROZEN_PREFIX = ("LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand")


def is_lower(short):
    return any(short == k or short.endswith(k) for k in LOWER_SUF)


def is_left_frozen(short):
    return any(short.startswith(p) for p in LEFT_FROZEN_PREFIX)


# ---------------------------------------------------------------------------
def curves(act):
    """{bone: {prop: {index: fcurve}}} for a Blender 5.0 layered action."""
    cb = act.layers[0].strips[0].channelbag(act.slots[0])
    d = {}
    for fc in cb.fcurves:
        dp = fc.data_path
        if '"' not in dp:
            continue
        bone = dp.split('"')[1]
        prop = dp.rsplit(".", 1)[-1]
        d.setdefault(bone, {}).setdefault(prop, {})[fc.array_index] = fc
    return d


def sample(cv, bone, frame):
    """(location, quaternion, scale) of one bone at one frame, from the curves."""
    b = cv.get(bone, {})
    loc = Vector((0, 0, 0))
    q = Quaternion((1, 0, 0, 0))
    sc = Vector((1, 1, 1))
    if "location" in b:
        loc = Vector(tuple(b["location"][i].evaluate(frame) if i in b["location"] else 0.0
                           for i in range(3)))
    if "rotation_quaternion" in b:
        q = Quaternion(tuple(b["rotation_quaternion"][i].evaluate(frame)
                             if i in b["rotation_quaternion"] else (1.0 if i == 0 else 0.0)
                             for i in range(4)))
        if q.magnitude > 1e-8:
            q.normalize()
    if "scale" in b:
        sc = Vector(tuple(b["scale"][i].evaluate(frame) if i in b["scale"] else 1.0
                          for i in range(3)))
    return loc, q, sc


def cont(q, prev):
    """Kill the quaternion double cover before it becomes a 180 deg fcurve detour."""
    if prev is not None and q.dot(prev) < 0.0:
        return Quaternion((-q.w, -q.x, -q.y, -q.z))
    return q


# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.open_mainfile(filepath=SCENE)

    before = set(bpy.data.actions.keys())
    with bpy.data.libraries.load(MOCAP, link=False) as (src, dst):
        dst.actions = [a for a in src.actions if a in NEED_CLIPS]
    for a in bpy.data.actions:
        if a.name not in before:
            a.use_fake_user = True
            print("[append] mocap clip", a.name)
    for n in NEED_CLIPS:
        assert n in bpy.data.actions, "missing mocap clip %s" % n

    report = []
    for U in UNITS:
        tag, suf = U["tag"], U["suf"]
        rig = bpy.data.objects[U["rig"]]
        hrig = bpy.data.objects["horse_rig" + suf]
        seat = bpy.data.objects["SEAT" + suf]
        butt = bpy.data.objects["BUTT" + suf]
        rec = dict(tag=tag, rig=rig.name, source=U["clip"] or "as-built couch",
                   window=list(U["win"]) if U["win"] else None)
        print("\n================ %s ================" % tag)

        for pb in rig.pose.bones:
            assert pb.rotation_mode == 'QUATERNION', "%s %s is %s" % (
                tag, pb.name, pb.rotation_mode)

        base_act = bpy.data.actions["CAV_ATK_%s_rider" % tag]
        base_act.use_fake_user = True
        bcv = curves(base_act)
        BASE = {pb.name: sample(bcv, pb.name, 1.0) for pb in rig.pose.bones}

        clip_cv = curves(bpy.data.actions[U["clip"]]) if U["clip"] else None
        f_ref = float(U["win"][0]) if U["win"] else None
        REF = ({pb.name: sample(clip_cv, pb.name, f_ref)[1] for pb in rig.pose.bones}
               if clip_cv else None)

        # ---- 1. the pose, per frame -----------------------------------------
        n = (U["win"][1] - U["win"][0] + 1) if U["win"] else 1
        POSES = []
        prevq = {}
        for k in range(n):
            fsrc = (U["win"][0] + k) if U["win"] else None
            pose = {}
            for pb in rig.pose.bones:
                name = pb.name
                short = name.split(":")[-1]
                bloc, bq, bsc = BASE[name]
                # RIDING HAND LAW first -- it binds the couched charge variants too,
                # which have no attack clip.  Putting the `clip_cv is None` fallback
                # ahead of it left both charge riders on the build's 99.28 deg solved
                # rein arm instead of his 125.29 deg pose.
                if is_left_frozen(short):
                    if name in HIS:                       # his rein arm, verbatim
                        loc, q, sc = HIS_LOC[name], HIS[name].copy(), Vector((1, 1, 1))
                    else:
                        # LeftShoulder / LeftHand / left fingers.  MEASURED on all
                        # eight shipped human_cavalry_*.blend: identity, every one --
                        # build_cavalry2 never touches the free arm, so that is the
                        # context his rein pose was hand-placed in.  Taking them from
                        # the CAV_ATK base instead (which spliced them from an attack
                        # clip's apex, 14-45 deg) left the SAME frozen pose putting
                        # the rein hand 240 mm apart across riders.
                        loc = Vector((0, 0, 0))
                        q = Quaternion((1, 0, 0, 0))
                        sc = Vector((1, 1, 1))
                elif is_lower(short) or clip_cv is None:
                    loc, q, sc = bloc, bq, bsc
                else:
                    cloc, cq, csc = sample(clip_cv, name, float(fsrc))
                    if short == "Spine":                  # HIS CURVE + the swing delta
                        q = HIS[name] @ (REF[name].inverted() @ cq)
                        loc, sc = HIS_LOC[name], Vector((1, 1, 1))
                    else:
                        loc, q, sc = cloc, cq, csc
                q = cont(q, prevq.get(name))
                prevq[name] = q
                pose[name] = (loc, q, sc)
            POSES.append(pose)

        # ---- 2. his seat: solve the object translation -----------------------
        for pb in rig.pose.bones:                        # frame-0 pose, to read Hips
            l_, q_, s_ = POSES[0][pb.name]
            pb.location, pb.rotation_quaternion, pb.scale = l_, q_, s_
        bpy.context.view_layer.update()
        Ms = seat.matrix_world
        Rs = Ms.to_3x3().normalized().to_4x4()
        Rs.translation = Ms.translation
        before_local = Rs.inverted() @ butt.matrix_world.translation
        target = Ms.translation + Rs.to_3x3() @ WANT_SEAT
        P = rig.matrix_world @ rig.matrix_basis.inverted()
        h_obj = rig.pose.bones["mixamorig:Hips"].head.copy()
        Rb = rig.matrix_basis.to_3x3()
        rig.location = (P.inverted() @ target) - (Rb @ h_obj)
        bpy.context.view_layer.update()
        after_local = Rs.inverted() @ butt.matrix_world.translation
        err = (after_local - WANT_SEAT).length * 1000
        moved = (after_local - before_local).length * 1000
        print("[seat] was %s -> %s   (his %s)  err %.4f mm, moved %.1f mm"
              % ([round(v, 4) for v in before_local], [round(v, 4) for v in after_local],
                 [round(v, 4) for v in WANT_SEAT], err, moved))
        assert err < 1.0, "%s: seat off by %.3f mm" % (tag, err)
        rec.update(seat_before=[round(v, 5) for v in before_local],
                   seat_after=[round(v, 5) for v in after_local],
                   seat_err_mm=round(err, 4), seat_moved_mm=round(moved, 1))

        # ---- 3. write the action --------------------------------------------
        new_name = "CAV_SWING_%s_rider" % tag
        if new_name in bpy.data.actions:                 # a re-run must not be ignored
            bpy.data.actions.remove(bpy.data.actions[new_name])
        rig.animation_data_create()
        rig.animation_data.action = None
        lic = LICENCE.get(tag)
        Rd = None
        if lic:
            Rd = (Matrix.Rotation(math.radians(lic[1]), 4, 'Z')
                  @ Matrix.Rotation(math.radians(lic[0]), 4, 'X'))
            rec["licence_elev_deg"], rec["licence_yaw_deg"] = lic
        prev_arm_q = None
        for k, pose in enumerate(POSES):
            f = k + 1
            for pb in rig.pose.bones:
                l_, q_, s_ = pose[pb.name]
                pb.location, pb.rotation_quaternion, pb.scale = l_, q_, s_
            if Rd is not None:
                bpy.context.view_layer.update()
                pb = rig.pose.bones["mixamorig:RightArm"]
                pivot = rig.matrix_world @ pb.head
                world = rig.matrix_world @ pb.matrix
                new = (Matrix.Translation(pivot) @ Rd
                       @ Matrix.Translation(-pivot)) @ world
                pb.matrix = rig.matrix_world.inverted() @ new
                bpy.context.view_layer.update()
                # pb.matrix decomposes to whichever half of the double cover it
                # likes; two neighbouring frames on opposite halves interpolate
                # the LONG way through near-zero magnitude.
                pb.rotation_quaternion = cont(pb.rotation_quaternion.copy(), prev_arm_q)
                prev_arm_q = pb.rotation_quaternion.copy()
            for pb in rig.pose.bones:
                pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                pb.keyframe_insert("scale", frame=f)
        act = rig.animation_data.action
        act.name = new_name
        act.use_fake_user = True
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        rec["action"] = new_name
        rec["frames"] = n
        print("[action] %s, %d frames, %d curves" % (
            new_name, n, len(act.layers[0].strips[0].channelbag(act.slots[0]).fcurves)))
        report.append(rec)

    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NFRAMES
    sc.render.fps = 30
    sc.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    json.dump(report, open(REPORT, "w"), indent=1)
    print("\n[saved]", OUT)


main()
