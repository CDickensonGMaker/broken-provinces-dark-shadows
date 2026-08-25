"""THE HORDE CARRIAGE -- Caleb's hand-placed orc posture, as a transferable DELTA.

    His words (2026-08-24, production/orc_carriage_master.json, marked LOCKED):
        "arm and back hunched over pose. have the sword swing stay the same
         but take those poses i made"

WHAT THIS MODULE IS.  `orc_carriage_master.json` is a FULL 41-bone pose snapshot,
not an edit list -- 35 of those 41 bones are simply whatever clip he happened to
be scrubbing.  Copying all 41 onto a swing would import his legs and destroy the
swing.  So the first job is to find WHICH clip and frame he was on, subtract it,
and keep only what his hands actually changed.

MEASURED, not assumed (`extract_horde_carriage.py`, 2026-08-25): his snapshot is
`HE_sword_idle_orc` at **frame 19** -- the global argmin over every action in the
human library, the horde blends and the review scene, at every frame of each
(next best clip is 6 deg worse in mean per-bone angle, and frame 19 is the argmin
within the winning clip).  Subtracting it leaves SIX bones and one translation:

    Spine  19.5 deg | Spine2  36.2 deg          <- "back hunched over"
    LeftArm 106.6 deg | LeftForeArm 88.7 deg
    LeftHand 44.9 deg | LeftHandIndex1 126.9 deg <- "arm" (the SHIELD arm; both
                                                   races carry the shield left
                                                   and the weapon right)
    Hips location  0.0996 rig-units

Every other bone measures 0.000 deg against the clip -- he did not touch them.

THE COMPOSITION LAW.  The delta is applied as a REST-FRAME PRE-MULTIPLY:

    new[b](f) = D[b] @ src[b](f)          D[b] = C[b] @ P19[b]^-1

Three properties, all of which the alternative (post-multiply, i.e. a rotation
in the bone's already-posed frame) loses:

1. `new(19) == C` exactly on the source clip, so his pose is reproduced bit-wise
   rather than to a tolerance.
2. For the 35 bones he never touched, `D[b] == identity` by construction, so the
   source clip passes through UNCHANGED.  The carriage cannot leak into the legs
   even in principle; it is not a filtered bone list that a later edit can widen.
3. A constant pre-multiply is a RIGID rotation of that bone's whole arc in its
   parent's frame -- the swing keeps its shape and its angular sweep, it is only
   re-aimed.  A post-multiply rotates about an axis that travels with the swing
   and DISTORTS the arc, which is the thing his ruling forbids.

CROSS-RACE TRANSFER (the goblin).  A pose-bone quaternion lives in that bone's
own REST frame, and the two rigs' rest frames disagree -- measured orc-vs-goblin:
Head 5.00 deg, LeftUpLeg / RightUpLeg / Spine2 3.00 deg, thumbs ~2.8 deg, and
hand bone LENGTHS up to x1.1717.  Copying the quaternion literally applies a
rotation about a DIFFERENT world axis on the goblin.  So the delta is conjugated
into the goblin's rest frame:

    K[b]   = M_gob[b]^-1 @ M_orc[b]       (rotation parts of bone.matrix_local)
    D_gob  = K[b] @ D_orc[b] @ K[b]^-1
    dloc_gob = K[Hips] @ dloc_orc

which reproduces the same ARMATURE-SPACE rotation on a rig whose rest pose is its
own.  That is "through their rest divergence" -- it is not the same thing as
matching world-space bone directions, which would erase the goblin's own rest
character and is what the brief forbids.

The hips translation is deliberately left in RIG-LOCAL units, so it scales with
the object (orc 1.05 -> 0.1045 m, goblin 0.70 -> 0.0697 m).  A 10 cm shift on a
2.5 m orc is not a 10 cm shift on a 1.2 m goblin.
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
MASTER_JSON = os.path.join(ROOT, "production", "orc_carriage_master.json")
DELTA_JSON = os.path.join(ROOT, "production", "horde_carriage_delta.json")
REVIEW_BLEND = os.path.join(ROOT, "production", "human_review_scene.blend")
ORC_BLEND = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
GOBLIN_BLEND = os.path.join(ROOT, r"assets\models\units\horde\goblin_units.blend")

SOURCE_ACTION = "HE_sword_idle_orc"
SOURCE_FRAME = 19
#: Below this the bone is called UNTOUCHED and its delta is forced to identity --
#: float noise in his snapshot must not become a 0.003 deg twist on every clip.
EDIT_EPS_DEG = 0.05
EDIT_EPS_LOC = 1e-5


# --------------------------------------------------------------- primitives ---
def channelbags(act):
    for lay in getattr(act, "layers", []):
        for st in lay.strips:
            for cb in getattr(st, "channelbags", []):
                yield cb


def action_fcurves(act):
    out = list(getattr(act, "fcurves", []) or [])
    for cb in channelbags(act):
        out.extend(cb.fcurves)
    return out


def play(arm, act):
    """Assign an action AND bind its slot.  In Blender 5 an action assigned with
    no slot bound evaluates to NOTHING -- silently, with no error.

    TRAP (measured 2026-08-25): `act.slots[0]` is NOT always the object slot.
    Several actions in this project's review scene carry a shape-key slot first
    and binding it fails with "This slot (KEKey) is not suitable for this
    data-block type (OB)" -- which, if the exception is swallowed, leaves the
    rig on an action that evaluates to nothing and the pose reads as the rest
    pose.  Pick by `target_id_type`, do not take index 0."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act is None:
        return
    slots = list(getattr(act, "slots", []) or [])
    if not slots:
        return
    want = [s for s in slots if getattr(s, "target_id_type", "OBJECT") == 'OBJECT']
    if not want:
        raise RuntimeError("%s has no OBJECT slot (slots: %s)"
                           % (act.name, [getattr(s, "target_id_type", "?") for s in slots]))
    ad.action_slot = want[0]


def zero_pose(arm):
    """Identity, not 'no action'.  Clearing `animation_data.action` does NOT
    clear a pose (blender_notes 2026-08-24) -- the fcurves have already written
    into the pose bones and a later frame_set with no action re-evaluates
    nothing, so the rig keeps standing on the last frame it was sampled at."""
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))
    bpy.context.view_layer.update()


def sample_pose(arm, act, frame):
    """Evaluated matrix_basis of every bone, from a CLEAN start."""
    zero_pose(arm)
    play(arm, act)
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    return {pb.name: (pb.rotation_quaternion.copy(),
                      pb.location.copy(),
                      pb.scale.copy()) for pb in arm.pose.bones}


def qangle(a, b):
    d = math.degrees(a.rotation_difference(b).angle)
    return min(d, 360.0 - d)


def rest_rot(arm_obj):
    """bone.matrix_local's 3x3 rotation, per bone -- the rest frame the pose
    quaternion is expressed in."""
    return {b.name: b.matrix_local.to_3x3().normalized()
            for b in arm_obj.data.bones}


def load_actions(blend, names):
    """libraries.load, then SWEEP.  `bpy.data.libraries.load` drags the ARMATURE
    across exactly as `wm.append` does (blender_notes 2026-08-24) -- switching
    API does not dodge it."""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.actions = [a for a in src.actions if a in names]
    stray = [o for o in bpy.data.objects if o not in before]
    for o in stray:
        bpy.data.objects.remove(o, do_unlink=True)
    return [o.name for o in stray]


# ------------------------------------------------------------- the delta ------
def carriage_delta(arm, master_bones, source_action, frame):
    """D[b] = C[b] @ P(frame)[b]^-1, identity wherever he did not touch."""
    p = sample_pose(arm, source_action, frame)
    delta, report = {}, []
    for bn, rec in master_bones.items():
        if bn not in p:
            raise KeyError("master names a bone this rig has not got: %s" % bn)
        pq, ploc, _ = p[bn]
        cq = Quaternion(rec["rotation_quaternion"])
        ang = qangle(pq, cq)
        d = cq @ pq.inverted()
        dloc = Vector(rec["location"]) - ploc
        if ang < EDIT_EPS_DEG:
            d = Quaternion((1, 0, 0, 0))
            ang = 0.0
        if dloc.length < EDIT_EPS_LOC:
            dloc = Vector((0, 0, 0))
        if ang or dloc.length:
            delta[bn] = (d, dloc)
        report.append((bn, ang, dloc.length))
    zero_pose(arm)
    play(arm, None)
    return delta, report


def transfer_delta(delta, rest_from, rest_to):
    """D_to = K @ D_from @ K^-1 with K = M_to^-1 @ M_from (rotation parts)."""
    out = {}
    for bn, (d, dloc) in delta.items():
        if bn not in rest_to or bn not in rest_from:
            raise KeyError("bone missing from a rest map: %s" % bn)
        K = (rest_to[bn].inverted() @ rest_from[bn])
        kq = K.to_quaternion()
        out[bn] = (kq @ d @ kq.inverted(), K @ dloc)
    return out


def load_delta(path=DELTA_JSON):
    d = json.load(open(path))
    orc = {bn: (Quaternion(v["quat"]), Vector(v["loc"]))
           for bn, v in d["delta"].items()}
    rest = {bn: Matrix([v[0:3], v[3:6], v[6:9]]) for bn, v in d["orc_rest_3x3"].items()}
    return d, orc, rest


def dump_delta(path, delta, rest, extra):
    out = dict(extra)
    out["delta"] = {bn: dict(quat=[round(v, 12) for v in d],
                             loc=[round(v, 12) for v in l],
                             angle_deg=round(math.degrees(min(d.angle, 2 * math.pi - d.angle)), 6),
                             loc_len=round(l.length, 9))
                    for bn, (d, l) in sorted(delta.items())}
    out["orc_rest_3x3"] = {bn: [round(x, 12) for r in m for x in r]
                           for bn, m in sorted(rest.items())}
    json.dump(out, open(path, "w"), indent=1)
    return path


# ------------------------------------------------------------ clip rebake -----
def action_fingerprint(act):
    """Bit-level fingerprint of an action's curves.  The IMMUTABLE-LIBRARY LAW
    is only worth anything if it is MEASURED after the run, not promised."""
    import hashlib
    h = hashlib.sha256()
    h.update(act.name.encode())
    for fc in sorted(action_fcurves(act), key=lambda f: (f.data_path, f.array_index)):
        h.update(("%s|%d|" % (fc.data_path, fc.array_index)).encode())
        for k in fc.keyframe_points:
            h.update(("%.9g,%.9g;" % (k.co.x, k.co.y)).encode())
    return h.hexdigest()


def animated_bones(act):
    out = set()
    for fc in action_fcurves(act):
        if fc.data_path.startswith('pose.bones["'):
            out.add(fc.data_path.split('"')[1])
    return out


def bake_clip(arm, src, name, delta, frames=None, pose_hook=None, keep_source_range=True,
              hold=None):
    """Dense-bake `src` through `delta` into a NEW action called `name`.

    Dense is exact here and measured to be so: every source clip in the two
    horde blends and both staged race idles carries one key per frame already
    (median == frame count), so sampling at integer frames loses nothing.

    `pose_hook(f_out, f_src, pose_dict)` may rewrite the sampled pose -- that is
    where the personality layers live."""
    for a in list(bpy.data.actions):
        if a.name == name:
            bpy.data.actions.remove(a)      # re-runnable; never skip-if-exists
    lo, hi = (int(src.frame_range[0]), int(src.frame_range[1]))
    src_frames = list(range(lo, hi + 1)) if frames is None else list(frames)

    samples = []
    for f in src_frames:
        samples.append(sample_pose(arm, src, f))

    zero_pose(arm)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    play(arm, act)

    names = [pb.name for pb in arm.pose.bones]
    for i, pose in enumerate(samples):
        fout = lo + i if keep_source_range else 1 + i
        newpose = {}
        for bn in names:
            q, loc, sc = pose[bn]
            if hold and bn in hold:
                # ABSOLUTE HOLD: the bone is put where he put it, every frame,
                # instead of being offset from wherever the clip had it.
                q, loc = hold[bn][0].copy(), hold[bn][1].copy()
            else:
                d = delta.get(bn)
                if d is not None:
                    dq, dloc = d
                    q = dq @ q
                    loc = loc + dloc
            newpose[bn] = [q.copy(), loc.copy(), sc.copy()]
        if pose_hook is not None:
            pose_hook(fout, src_frames[i], newpose)
        for bn in names:
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion, pb.location, pb.scale = newpose[bn]
        for bn in names:
            pb = arm.pose.bones[bn]
            # LAW: key location on EVERY bone the source animates, not just the
            # root -- a clip that leans on unkeyed pose state dies in a clean file.
            pb.keyframe_insert("rotation_quaternion", frame=fout)
            pb.keyframe_insert("location", frame=fout)
    for fc in action_fcurves(act):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    zero_pose(arm)
    play(arm, None)
    return act


def world_points(arm, act, frame, bones):
    zero_pose(arm)
    play(arm, act)
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    return {b: (mw @ arm.pose.bones[b].head).copy() for b in bones}
