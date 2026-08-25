"""THE MOUNTED GATE SET, in one place, for every race.

`build_cavalry2.py` is the human master and its gates are inlined in it.  Three
more races now ride, on three different animals, at two different scales, so the
measurements have to be callable and the thresholds have to be DERIVED from the
human master rather than retyped.  Nothing here re-solves anything Caleb placed.

WHAT IS MEASURED, AND WHY EACH INSTRUMENT IS THE ONE IT IS
----------------------------------------------------------
* **seat**  -- the rider's BUTT (Hips bone HEAD) in the mount's SEAT marker frame,
  compared against `mounted_riding_pose.json`'s `butt_in_seat_frame_metres`
  MULTIPLIED BY THE RACE SCALE.  Caleb: *"that scales with the units sizes"*.
  The marker's world 3x3 carries the mount rig's deliberate object scale, so it
  is NORMALISED before the offset is rotated through it -- an unnormalised frame
  shrinks a metre offset to a quarter of itself (build_cavalry2:300).
* **rein elbow** -- the ANGLE at LeftForeArm.head between the upper arm and the
  forearm.  An angle is scale-invariant, so a 1.6256x figure keeps HIS 125.29 deg
  exactly; that is the whole reason the gate is an angle and not a distance.
* **knee vs barrel** -- BOTH QUANTITIES AT THE SAME STATION, with a proximity
  window.  A barrel half-width taken over the whole animal is the widest ring
  anywhere and the knee is nowhere near it; the unfiltered version of this test
  reports nonsense with total confidence (blender_notes 8/24, tegnar).
* **palm frame** -- `palm_frame.py`'s PCA palm centroid, and the distance to the
  weapon SURFACE by BVH `find_nearest`.  Never nearest-vertex (PSX tessellation
  artefact), never point-to-axis on a curved blade (the bbox centreline is not
  the haft).  His number x the race scale is the target.
* **anatomy** -- head above hips, both feet and both knees below hips, every
  frame.  Copied verbatim from `mounted_swing_tools/verify_beat_attacks.py` so
  the two agree by construction.
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
POSE_FILE = os.path.join(ROOT, r"production\mounted_riding_pose.json")
SEAT_CONTRACT = os.path.join(ROOT, r"production\seat_contract.json")
PALM_MASTER = os.path.join(ROOT, r"production\PALM_GRIPS_MASTER.json")

POSE = json.load(open(POSE_FILE))
assert POSE.get("LOCKED"), "%s is not the locked riding pose" % POSE_FILE
SEAT_OFFSET_1X = Vector(POSE["seat"]["butt_in_seat_frame_metres"])
RIDING_POSE = POSE["propagated_bones"]
HIS_ELBOW = POSE["left_arm_signature"]["elbow_angle_deg"]

#: the seated splay build_cavalry2 measured against the human horse's barrel.
#: The thigh's OUTWARD component is the only one this file is allowed to re-solve,
#: and only when a different animal's barrel demands it -- the legs are build
#: output, never Caleb's hand (mounted_riding_pose.json: "legs ... were NOT edited
#: by Caleb ... they are build_cavalry2.py's THIGH/SHIN/FOOT aim output").
THIGH = (0.40, -0.42, -0.81)
SHIN = (-0.08, 0.25, -0.965)
FOOT = (0.06, -0.72, -0.34)

SEAT_BONE = "Back"
BOTH_HANDS = ("bow", "crossbow", "musket", "matchlock")


# --------------------------------------------------------------- appending ---

def append(blend, names, actions=(), rename_actions=None):
    """Append by name.  Actions get `use_fake_user` immediately: an action with no
    user is DROPPED on save, which is how `tegnar_heavy_horse.blend` came to ship
    with 4 of the 6 clips it was built with."""
    have = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        miss = [n for n in names if n not in src.objects]
        assert not miss, "%s: missing objects %s" % (blend, miss)
        dst.objects = list(names)
        dst.actions = [a for a in actions if a in src.actions]
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    for a in bpy.data.actions:
        a.use_fake_user = True
    new = [n for n in bpy.data.objects.keys() if n not in have]
    return new


def play(rig, action):
    ad = rig.animation_data or rig.animation_data_create()
    ad.action = action
    if hasattr(ad, "action_slot") and ad.action_slot is None and getattr(action, "slots", None):
        ad.action_slot = action.slots[0]


def rest_pose(rig):
    """`animation_data.action = None` DOES NOT RESET A POSE.  The channels keep
    whatever the last evaluated frame wrote, and SEAT is bone-parented to `Back`,
    so a rig left silently posed leaves the seat marker displaced and the rider
    seated onto it comes out with both knees behind his own hips."""
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


# -------------------------------------------------------------------- pose ---

def aim_legs(arm, thigh=THIGH, shin=SHIN, foot=FOOT):
    """build_cavalry2's `aim` VERBATIM -- a SWING, not a re-orientation, so the
    bone's rest ROLL is inherited and bone-parented armour keeps facing the way it
    was built to face.  Caleb caught the alternative on every mounted knight:
    *"you have all the riding knights shin gaurds on the back part of their
    calves not their shins."*"""
    bpy.context.view_layer.update()
    INV = arm.matrix_world.to_3x3().inverted()

    def aim(bone, wdir):
        pb = arm.pose.bones[bone]
        d = (INV @ Vector(wdir)).normalized()
        rest = pb.bone.matrix_local.to_3x3()
        swing = rest.col[1].normalized().rotation_difference(d).to_matrix()
        m = (swing @ rest).to_4x4()
        m.translation = pb.matrix.translation
        pb.matrix = m
        bpy.context.view_layer.update()

    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        aim("mixamorig:%sUpLeg" % side, (sx * thigh[0], thigh[1], thigh[2]))
        aim("mixamorig:%sLeg" % side, (sx * shin[0], shin[1], shin[2]))
        aim("mixamorig:%sFoot" % side, (sx * foot[0], foot[1], foot[2]))


def write_riding_pose(arm):
    """Caleb's seated curve and rein arm, WRITTEN bone-local.  `rotation_mode`
    first: a bone left in euler ignores its quaternion channels outright."""
    for bname, rec in RIDING_POSE.items():
        pb = arm.pose.bones[bname]
        pb.rotation_mode = 'QUATERNION'
        pb.location = Vector(rec["location"])
        pb.rotation_quaternion = Quaternion(rec["rotation_quaternion"])
        pb.scale = Vector(rec["scale"])
    bpy.context.view_layer.update()


def rein_elbow_deg(arm):
    M = arm.matrix_world
    sh = M @ arm.pose.bones["mixamorig:LeftArm"].head
    el = M @ arm.pose.bones["mixamorig:LeftForeArm"].head
    hd = M @ arm.pose.bones["mixamorig:LeftHand"].head
    return math.degrees((sh - el).angle(hd - el))


# -------------------------------------------------------------------- seat ---

def seat_frame(seat):
    """The marker's frame with the mount rig's object scale divided out."""
    R = seat.matrix_world.to_3x3()
    R.normalize()
    return R, seat.matrix_world.translation.copy()


def seat_target(seat, scale):
    R, T = seat_frame(seat)
    return T + R @ (SEAT_OFFSET_1X * scale)


def seat_error_mm(arm, seat, scale):
    R, T = seat_frame(seat)
    h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    return ((R.inverted() @ (h - T)) - SEAT_OFFSET_1X * scale).length * 1000.0


def snap_to_seat(arm, seat, scale):
    """Translate the rider (scale and rotation untouched) so his BUTT lands on
    Caleb's offset from the marker, then BONE-PARENT to the seat bone so the
    mount's own clips carry him for free."""
    bpy.context.view_layer.update()
    want = seat_target(seat, scale)
    have = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    arm.matrix_world = Matrix.Translation(want - have) @ arm.matrix_world
    bpy.context.view_layer.update()
    return want


def bone_parent(arm, rig, bone=SEAT_BONE):
    world = arm.matrix_world.copy()
    pb = rig.pose.bones[bone]
    arm.parent = rig
    arm.parent_type = 'BONE'
    arm.parent_bone = bone
    arm.matrix_parent_inverse = Matrix.Identity(4)
    arm.matrix_basis = ((rig.matrix_world @ pb.matrix
                         @ Matrix.Translation((0, pb.bone.length, 0))).inverted() @ world)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------- gates ---

def eval_coords(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return co


def knee_vs_barrel(arm, mount, win=0.16, scale=1.0, min_n=5, max_win=0.60):
    """THE CALIBRATED GATE.  Both numbers at the knee's OWN station, inside a
    proximity window -- an unwindowed half-width is the widest ring anywhere and
    the knee is nowhere near it.

    THE WINDOW HAS TO ADAPT, AND IT HAS TO SAY SO.  A fixed 0.16 m box is right
    on the horse (n = 4-28) and finds **ZERO vertices on the fen-drake**, whose
    rings are sparse at knee height because it is 31 % shorter and 2.4x longer.
    A window that returns nothing is not a pass and it is not a fail; it is no
    measurement.  So it opens in 0.04 m steps until it holds `min_n` vertices and
    the window it settled on is REPORTED with the number, because a clearance is
    meaningless without the station it was taken over."""
    bpy.context.view_layer.update()
    hco = eval_coords(mount)
    cx = 0.5 * (max(c.x for c in hco) + min(c.x for c in hco))
    out = {}
    for side in ("Left", "Right"):
        j = arm.matrix_world @ arm.pose.bones["mixamorig:%sLeg" % side].head
        w = win * scale
        near = []
        while w <= max_win * scale:
            near = [c for c in hco if abs(c.y - j.y) < w and abs(c.z - j.z) < w]
            if len(near) >= min_n:
                break
            w += 0.04 * scale
        if not near:
            out[side] = dict(knee=abs(j.x - cx), half=None, clear_mm=None, n=0,
                             y=j.y, z=j.z, window=round(w, 3))
            continue
        half = max(abs(c.x - cx) for c in near)
        out[side] = dict(knee=abs(j.x - cx), half=half,
                         clear_mm=(abs(j.x - cx) - half) * 1000.0, n=len(near),
                         y=j.y, z=j.z, window=round(w, 3))
    return out


def anatomy_bad_frames(arm, rig, action, mount_action=None, mount_rig=None):
    """head above hips; both feet and both knees below hips.  Every frame."""
    play(arm, action)
    if mount_action is not None and mount_rig is not None:
        play(mount_rig, mount_action)
    f0, f1 = [int(v) for v in action.frame_range]
    bad = []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        M = arm.matrix_world
        g = lambda b: M @ arm.pose.bones["mixamorig:" + b].head
        hips, head = g("Hips"), g("Head")
        lf, rf, lk, rk = g("LeftFoot"), g("RightFoot"), g("LeftLeg"), g("RightLeg")
        if not (head.z > hips.z and lf.z < hips.z and rf.z < hips.z
                and lk.z < hips.z and rk.z < hips.z):
            bad.append(f)
    return bad


def palm_bone_for(weapon):
    """THE PALM BONE IS NOT ALWAYS THE WEAPON'S PARENT BONE (found 2026-08-25).

    A shield is FOREARM-mounted -- `lz_spearman_pavise` is bone-parented to
    `mixamorig:LeftForeArm` -- but the hold point it is placed by lives in the
    HAND, which is why `rematch_race_grips.RACE` names `mixamorig:LeftHand` for
    it.  Feeding the parent bone to `palm_frame()` builds a "palm frame" out of a
    FOREARM vertex cloud: measured on the lizard that is 7 verts whose centroid
    sits 90.4 mm from the bone midpoint against the hand's 22.04 mm, and the
    pavise's published stand-off came out 166.97 mm where his own re-match and
    the clean-room gate both read 76.96 mm.  Nothing had moved; the two numbers
    were taken from two different bones.

    So: the parent bone if it IS a hand, otherwise that side's hand."""
    b = weapon.parent_bone or ""
    if b.endswith("Hand"):
        return b
    for side in ("Left", "Right"):
        if side in b:
            return "mixamorig:%sHand" % side
    return b


def palm_report(body, arm, weapon, bone="mixamorig:RightHand", haft=False):
    """Palm centroid, the weapon's station on its own haft, and the palm-to-
    surface stand-off.  `haft` is OPT-IN -- see palm_frame.long_axis."""
    import palm_frame as PF
    c, F, diag = PF.palm_frame(body, arm, bone)
    f, resid = PF.station(weapon, c, haft)
    return dict(
        palm_centroid=[round(v, 6) for v in c],
        f=round(f, 6),
        resid_mm=round(resid.length * 1000.0, 3),
        palm_to_surface_mm=round(PF.surface_mm(weapon, c), 3),
        bonemid_to_surface_mm=round(PF.surface_mm(weapon, Vector(diag["bone_mid"])), 3),
        bone_mid_to_centroid_mm=round(diag["bone_mid_to_centroid_mm"], 3),
        frame_vs_bone_deg=[round(v, 3) for v in diag["frame_vs_bone_deg"]],
        n_palm_verts=diag["n_verts"],
    )


def shin_forward_mm(arm, obj):
    """Bone-parented leg armour inherits the bone's ROLL, so re-aiming a limb can
    spin a greave round the calf without moving it a millimetre.  Rider and mount
    both face -Y, so a greave must sit FORWARD of the bone it hangs on."""
    pb = arm.pose.bones[obj.parent_bone]
    head = arm.matrix_world @ pb.head
    axis = ((arm.matrix_world @ pb.tail) - head).normalized()
    c = sum((obj.matrix_world @ v.co for v in obj.data.vertices), Vector()) \
        / len(obj.data.vertices)
    off = (c - head) - axis * (c - head).dot(axis)
    return off.dot(Vector((0, -1, 0))) * 1000.0


def ride_report(arm, seat, mount, mount_rig, clips, scale):
    """Seat error and the saddle-surface gap across every gait the mount owns."""
    out = {}
    for label, name in clips.items():
        act = bpy.data.actions.get(name)
        if act is None:
            continue
        play(mount_rig, act)
        f0, f1 = [int(v) for v in act.frame_range]
        err, gap = [], []
        for f in range(f0, f1 + 1, max(1, (f1 - f0) // 8)):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            err.append(seat_error_mm(arm, seat, scale))
            h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
            band = [c for c in eval_coords(mount) if abs(c.y - h.y) < 0.18 * scale]
            if band:
                gap.append(h.z - max(c.z for c in band))
        out[label] = dict(seat_err_max_mm=round(max(err), 5),
                          gap_min=round(min(gap), 4) if gap else None,
                          gap_max=round(max(gap), 4) if gap else None,
                          flex_mm=round((max(gap) - min(gap)) * 1000, 1) if gap else None)
    rest_pose(mount_rig)
    bpy.context.scene.frame_set(1)
    return out
