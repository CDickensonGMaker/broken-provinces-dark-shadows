"""THE TEGNAR PERSONALITY LAYER -- the last of the five races.

    blender -b --factory-startup --python build_tegnar_personality.py
    blender -b --factory-startup --python build_tegnar_personality.py -- --apply
    blender -b --factory-startup --python build_tegnar_personality.py -- cav
    blender -b --factory-startup --python build_tegnar_personality.py -- cav --apply

DRY BY DEFAULT.  Without `--apply` every clip is built, every gate is run and the
numbers are printed, and no blend is written.

CALEB'S SPEC, verbatim: the Tegnar are *"very similar to the orcs but much larger
and also excellent with horsemenship"*.  Read as two deliverables:

  FOOT     the orc POWER treatment -- PLANTED FEET in the attacks and a weighty
           retime -- but NOT the orc's hunch and NOT the orc's war cry.  The
           Tegnar carriage is his approved *"ultra ripped"* upright: the rig's 41
           rest bones are bit-identical to the human's and the figure stands bolt
           upright, so THERE IS NO CARRIAGE DELTA AT ALL and the human clip's
           carriage passes through untouched.  That is a deliberate zero, not an
           omission -- `orc_carriage_master.json` is the ORC's hunch and copying
           it here would undo the redirect that made this race what it is.
  MOUNTED  "confident one-handed horsemanship": see `main_cav`.

WHAT IS REUSED FROM THE ORC PASS (build_horde_carriage.py), AND WHAT IS RESCALED
-------------------------------------------------------------------------------
REUSED VERBATIM
  * the PLANT MECHANISM: freeze `Hips` + both leg chains (rotation AND location)
    on ONE measured pose for every frame of the attack.  Foot drift then is zero
    BY CONSTRUCTION rather than by tuning.
  * the PLANT SOURCE RULE: the plant is measured off the STANDING GUARD IDLE, not
    off the swing.  The orc pass paid for this -- scored on the attack it picked a
    deep lunge with the pelvis 200 mm down and froze the orc bent double.
  * the plant SCORE `3*max(toe.z) - hips.z - 0.25*stance_width`: feet down, pelvis
    HIGH, stance open.  "Plant themselves" means rooted, not crouched.
  * the arc gate in the CHEST frame (`Spine2`), tolerance 0.05 mm, and its reason:
    every bone this layer rewrites is at or below the pelvis, so the weapon arm
    rides `Spine2` rigidly and the swing is preserved EXACTLY, not approximately.
  * the differential elbow / prop-overlap / foot-sink instruments.
RESCALED, and why
  * the plant TIE-BREAK inside the qualifying pool.  The orc took the frame with
    the WEAPON HIGHEST because its war-cry beat was built on the plant pose.  The
    Tegnar has no war cry, so the tie-break is the WIDEST STANCE -- the same
    ruling ("rooted") read without the orc's motive.
  * the orc's personality retime was `18 intro frames prepended` for the shout.
    Deleted: the war cry is orc-specific.  What replaces it is a MASS RETIME.
  * the ground-contact and foot-sink thresholds are multiplied by the race scale.
    The orc pass used bare metres on a scaled rig; on a 1.6256x figure a 30 mm
    contact band is 30 mm of a much bigger foot.

THE RETIME NUMBER IS DERIVED, NOT TASTED
----------------------------------------
`MASS_RETIME = sqrt(SCALE) = sqrt(1.6256) = 1.2750`.  Dynamic similarity (the
Froude number): for a figure scaled by s in every dimension moving under gravity,
every timescale goes as sqrt(s).  That is the same law that says a giant reads as
a giant only when he is slowed by the square root of his size, and it is why the
number is not a knob.  At 2.9261 m the Tegnar is 1.6256x a man, so every clip
runs 1.2750x longer.

AND IT IS A PREVIEW RATE FOR LOCOMOTION.  The engine drives a walk cycle from
VELOCITY, so what the engine needs is not the clip length but the pair
(stride, duration).  Both are published per clip in
`production/tegnar_personality_report.json` -> `clips[*].stride_m` and
`implied_speed_mps`, and the required RTS move-speed multiplier falls out of them:

    stride scales by 1.6256, duration scales by 1.2750
    => speed multiplier = 1.6256 / 1.2750 = 1.2750 = sqrt(1.6256)

which SUPERSEDES the flat `1.6256` in 34_tegnar_umen_rider.json's `engine_note`
FOR THE TG_* CLIPS -- that figure was correct for the un-retimed HE_* clips this
config used to name, and using it against a retimed clip skates the feet by 27 %.
The config is updated in the same pass so the two cannot drift apart.

THE POWER WARP.  The attacks additionally get a MONOTONIC, ENDPOINT-EXACT
reparameterisation -- the undead pass's `clumsy_times` shape, whose whole property
is that it changes the speed along his arc and never the arc.  The exponents are
rescaled from clumsy to POWERFUL:

    WIND_EXP 1.55 -> 1.45   gather, then accelerate into the strike
    REC_EXP  1.55 -> 1.30   a controlled settle, not the undead's drag
    WINDUP_SHIFT 0.10       reused: the strike lands 10 % of the clip later

and the undead's OVERSHOOT WOBBLE is deliberately NOT carried over: an arm that
overshoots and rattles back is the undead's clumsy signature, and reusing it here
would blur two races.  Tegnar weight is carried by the plant and by the gather.

IMMUTABLE LIBRARY.  Nothing in `human_empire_units.blend` is opened for writing.
The sources are APPENDED (a read), used, removed, and the human blend is
re-hashed at the end of the run.  Every product is a fresh `TG_*` datablock.
"""
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import tegnar_spec as TS                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_cavalry_umen_rider.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
REPORT = os.path.join(ROOT, r"production\tegnar_personality_report.json")
CONFIG = os.path.join(os.path.dirname(HERE), "configs", "34_tegnar_umen_rider.json")

bpy.context.preferences.filepaths.save_version = 0        # no .blend backups

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in ARGV
CAV_MODE = "cav" in ARGV

RIG = "PSXRig_tegnar"
BODY = "tg_umen_rider_body"
SABRE = "tg_umen_rider_sabre"
SCALE = TS.SCALE                                          # 1.6256

# ------------------------------------------------------------------- bones ---
HIPS = "mixamorig:Hips"
CHEST = "mixamorig:Spine2"
L, R = "mixamorig:Left", "mixamorig:Right"
LEG_CHAIN = [s + n for s in (L, R) for n in ("UpLeg", "Leg", "Foot", "ToeBase", "Toe_End")]
LOWER_BODY = [HIPS] + LEG_CHAIN
FOOT_PROBES = [L + "ToeBase", R + "ToeBase", L + "Foot", R + "Foot"]
VAT_FEET = [L + "Foot", R + "Foot"]                       # bake_bone_vat's stride bones
#: the shouldered-carry arm, exactly as `make_shoulder_clips.WEAPON_ARM` defines it
WEAPON_ARM = [R + "Shoulder", R + "Arm", R + "ForeArm", R + "Hand"] + \
             [R + "Hand" + s for s in ("Thumb1", "Thumb2", "Thumb3",
                                       "Index1", "Index2", "Index3")]
#: the four joints the mounted layer is allowed to sway.  `Spine` is NOT here:
#: mounted_riding_pose.json's `propagated_bones` are Spine / LeftArm / LeftForeArm
#: and those are HIS HAND.  This list is the complement of his, above the pelvis.
SWAY_CHAIN = ["mixamorig:Spine1", CHEST, "mixamorig:Neck", "mixamorig:Head"]

# ---------------------------------------------------------------- the rates ---
MASS_RETIME = round(math.sqrt(SCALE), 4)                  # 1.2750
WINDUP_SHIFT = 0.10        # reused from the undead pass
WIND_EXP = 1.45            # rescaled: gather then accelerate (undead clumsy 1.55)
REC_EXP = 1.30             # rescaled: controlled settle (undead drag 1.55)
#: the strike must pass FASTER than the clip's own mean rate or the warp has made
#: a slow swing rather than a heavy one.  Measured as ds/du at the strike.
SNAP_FLOOR = 1.15

#: (out, human source, kind).  kind: heavy | power | verbatim
RECIPES = [
    ("TG_shoulder_idle",   "HE_shoulder_idle",   "heavy"),
    ("TG_shoulder_march",  "HE_shoulder_march",  "heavy"),
    ("TG_sword_idle",      "HE_sword_idle",      "heavy"),
    ("TG_sword_walk",      "HE_sword_walk",      "heavy"),
    ("TG_sword_run",       "HE_sword_run",       "heavy"),
    ("TG_sword_attack",    "HE_sword_attack",    "power"),
    ("TG_sword_attack_b",  "HE_sword_attack_b",  "power"),
    ("TG_sword_attack_c",  "HE_sword_attack_c",  "power"),
    ("TG_sword_attack_d",  "HE_sword_attack_d",  "power"),
    ("TG_sword_attack_e",  "HE_sword_attack_e",  "power"),
    ("TG_sword_block",     "HE_sword_block",     "heavy"),
    ("TG_sword_death",     "HE_sword_death",     "heavy"),
    ("TG_death_back",      "HE_death_back",      "heavy"),
    ("TG_death_left",      "HE_death_left",      "heavy"),
    ("TG_death_right",     "HE_death_right",     "heavy"),
    ("TG_hit_react",       "HE_hit_react",       "heavy"),
    ("TG_turn_left",       "HE_turn_left",       "heavy"),
    ("TG_turn_right",      "HE_turn_right",      "heavy"),
]
LOOPING = {"TG_shoulder_idle", "TG_shoulder_march", "TG_sword_idle",
           "TG_sword_walk", "TG_sword_run"}
#: THE PLANT DONORS -- his own standing beats, all of them already TG_* clips
#: built earlier in this same run.  Three, not one, and MEASURED WHY: the guard
#: idle has only 19 frames in contact with its own floor and they are one narrow
#: family of stances, and that family drives the 2.49 m blade 14 tri pairs into
#: the body on HE_sword_attack_c, which is 14 more than his own clip.  A search
#: with one donor is not a search.
PLANT_SOURCES = ["TG_sword_idle", "TG_shoulder_idle", "TG_sword_block"]

#: MEASURED 2026-08-25 over all 18 sources: max |scale - 1| = 2.4e-7, i.e. the
#: human library's scale channels are unit to float noise.  So the foot clips key
#: rotation + location only and DO NOT depend on unkeyed pose state -- the law is
#: met by measurement, not by assumption.  The MOUNTED clips DO key scale: the
#: rider's locked pose carries genuine uniform -1 scales (point inversions) on
#: RightArm and both UpLegs and dropping them would lose the pose.
SCALE_CHANNEL_EPS = 1e-5


# =========================================================== small utilities ==
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def fcurves(act):
    for lay in getattr(act, "layers", []):
        for st in lay.strips:
            for cb in getattr(st, "channelbags", []):
                for fc in cb.fcurves:
                    yield fc


def action_fingerprint(act):
    """Bit-level fingerprint of an action's curves.  The immutable-library law is
    only worth something MEASURED after the run, not promised before it."""
    h = hashlib.sha256()
    h.update(act.name.encode())
    for fc in sorted(fcurves(act), key=lambda f: (f.data_path, f.array_index)):
        h.update(("%s|%d|" % (fc.data_path, fc.array_index)).encode())
        for k in fc.keyframe_points:
            h.update(("%.9g,%.9g;" % (k.co.x, k.co.y)).encode())
    return h.hexdigest()


def play(arm, act):
    """Assign an action AND bind an OBJECT slot.  In Blender 5 an action with no
    slot bound evaluates to NOTHING, silently.  `slots[0]` is not always the
    object slot -- pick by `target_id_type`."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act is None:
        return
    slots = [s for s in (getattr(act, "slots", []) or [])
             if getattr(s, "target_id_type", "OBJECT") == 'OBJECT']
    if slots:
        ad.action_slot = slots[0]


def zero_pose(arm):
    """IDENTITY, not "no action".  Clearing `animation_data.action` does not
    clear a pose: the fcurves have already written into the pose bones."""
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))
    bpy.context.view_layer.update()


def set_pose(arm, pose):
    for pb in arm.pose.bones:
        q, loc, sc = pose[pb.name]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q.copy()
        pb.location = loc.copy()
        pb.scale = sc.copy()
    bpy.context.view_layer.update()


def snapshot(arm):
    return {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy(),
                      pb.scale.copy()) for pb in arm.pose.bones}


def sample(arm, act, times, base=None):
    """(quaternion, location, scale) per bone at each (possibly fractional) frame.

    `base` is the pose to start each sample from -- identity for the foot pass,
    the file's own locked riding pose for the mounted pass, where a bone the
    source does not animate must keep HIS value and not fall to rest."""
    out = []
    for t in times:
        if base is None:
            zero_pose(arm)
        else:
            set_pose(arm, base)
        play(arm, act)
        fi = int(math.floor(t))
        bpy.context.scene.frame_set(fi, subframe=float(t - fi))
        bpy.context.view_layer.update()
        out.append(snapshot(arm))
    play(arm, None)
    if base is None:
        zero_pose(arm)
    else:
        set_pose(arm, base)
    return out


def write_action(arm, name, poses, key_scale=False, restore=None):
    """One action; EVERY bone keyed on rotation AND location every frame.  Keying
    only the root is how a clip comes to lean on unkeyed pose state and dies in a
    clean file."""
    for a in list(bpy.data.actions):
        if a.name == name:
            bpy.data.actions.remove(a)          # re-runnable; never skip-if-exists
    play(arm, None)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True                    # zero-user datablocks are not saved
    play(arm, act)
    names = [pb.name for pb in arm.pose.bones]
    for j, pose in enumerate(poses):
        fr = j + 1
        set_pose(arm, pose)
        for bn in names:
            pb = arm.pose.bones[bn]
            pb.keyframe_insert("rotation_quaternion", frame=fr)
            pb.keyframe_insert("location", frame=fr)
            if key_scale:
                pb.keyframe_insert("scale", frame=fr)
    for fc in fcurves(act):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    play(arm, None)
    if restore is not None:
        set_pose(arm, restore)
    else:
        zero_pose(arm)
    return act


# ==================================================================== warps ===
def uniform_times(f0, f1, m):
    return [f0 + (f1 - f0) * (j / float(m - 1)) for j in range(m)]


def power_times(f0, f1, m, p):
    """The undead pass's monotone, endpoint-exact reparameterisation with the
    POWER exponents.  Because it is monotone and hits both endpoints, the POSE
    PATH -- his arc -- is untouched; only the speed along it changes."""
    q = max(0.12, min(0.88, p + WINDUP_SHIFT))
    out = []
    for j in range(m):
        u = j / float(m - 1)
        if u <= q:
            s = p * (u / q) ** WIND_EXP
        else:
            x = (u - q) / (1.0 - q)
            s = p + (1.0 - p) * (1.0 - (1.0 - x) ** REC_EXP)
        out.append(f0 + (f1 - f0) * s)
    return out, q


def strike_of(arm, act):
    """Phase of the fastest weapon-hand frame -- the beat of the swing."""
    play(arm, act)
    f0, f1 = (int(round(v)) for v in act.frame_range)
    pts = []
    for fr in range(f0, f1 + 1):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        pts.append((arm.matrix_world @ arm.pose.bones[R + "Hand"].head).copy())
    play(arm, None)
    zero_pose(arm)
    if len(pts) < 3:
        return 0.5
    spd = [(pts[i] - pts[i - 1]).length for i in range(1, len(pts))]
    i = max(range(len(spd)), key=lambda k: spd[k]) + 1
    return i / float(max(1, f1 - f0))


def snap_factor(times, q):
    """ds/du at the strike, normalised so 1.0 is a uniform retime.  This is what
    makes "powerful" a NUMBER: the gather is slower than uniform and the strike
    passes faster."""
    m = len(times)
    span = times[-1] - times[0]
    if abs(span) < 1e-9:
        return 1.0, 1.0
    j = max(1, min(m - 2, int(round(q * (m - 1)))))
    rate = (times[j + 1] - times[j - 1]) / (2.0 / (m - 1)) / span
    gather = (times[max(1, j // 2)] - times[max(0, j // 2 - 1)]) * (m - 1) / span
    return rate, gather


# =================================================================== probes ===
def probe(arm, act, frames, bones, base=None):
    """World head/tail + local matrix of the named bones, per frame."""
    out = {}
    for f in frames:
        if base is None:
            zero_pose(arm)
        else:
            set_pose(arm, base)
        play(arm, act)
        fi = int(math.floor(f))
        bpy.context.scene.frame_set(fi, subframe=float(f - fi))
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        rec = {b: (mw @ arm.pose.bones[b].head).copy() for b in bones}
        rec["_mat"] = {b: (mw @ arm.pose.bones[b].matrix).copy() for b in bones}
        out[f] = rec
    play(arm, None)
    if base is None:
        zero_pose(arm)
    else:
        set_pose(arm, base)
    return out


def seg_dist(p, a, b):
    ab = b - a
    t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def tri_overlap(obj_a, obj_b, keep_seg=None, drop_radius=0.0):
    """TRUE surface-vs-surface triangle-pair intersection.

    NOT an inside/outside test: these are open-shelled PSX meshes and a signed
    distance on an open shell is meaningless -- the orc pass measured 0.35 m of
    "penetration" on an untouched source clip with exactly that instrument.
    `keep_seg` drops the body triangles hugging the HOLDING ARM, because a weapon
    in a fist intersects the fist and that is not a defect."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for ob, is_b in ((obj_a, False), (obj_b, True)):
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        m = ev.matrix_world
        verts = [m @ v.co for v in me.vertices]
        tris = []
        for p in me.polygons:
            pv = tuple(p.vertices)
            for i in range(1, len(pv) - 1):
                tris.append((pv[0], pv[i], pv[i + 1]))
        if is_b and keep_seg is not None:
            tris = [t for t in tris
                    if seg_dist((verts[t[0]] + verts[t[1]] + verts[t[2]]) / 3.0,
                                keep_seg[0], keep_seg[1]) > drop_radius]
        trees.append(BVHTree.FromPolygons(verts, tris, all_triangles=True))
        ev.to_mesh_clear()
    return len(trees[0].overlap(trees[1]))


def prop_overlap(arm, act, frames, prop, body, base=None):
    """Worst sabre-vs-TORSO triangle-pair count over the sampled frames."""
    mw = arm.matrix_world
    worst, at = 0, None
    rad = 0.16 * mw.to_scale()[0]
    for f in frames:
        if base is None:
            zero_pose(arm)
        else:
            set_pose(arm, base)
        play(arm, act)
        fi = int(math.floor(f))
        bpy.context.scene.frame_set(fi, subframe=float(f - fi))
        bpy.context.view_layer.update()
        fa = prop.parent_bone.replace("Hand", "ForeArm")
        seg = (mw @ arm.pose.bones[fa].head, mw @ arm.pose.bones[prop.parent_bone].head)
        n = tri_overlap(prop, body, seg, rad)
        if n > worst:
            worst, at = n, f
    play(arm, None)
    if base is None:
        zero_pose(arm)
    else:
        set_pose(arm, base)
    return worst, at


def stride_of(arm, act, frames):
    """bake_bone_vat.py's OWN stride formula, so the number this report publishes
    and the number the VAT manifest carries are the same measurement."""
    feet = {b: [] for b in VAT_FEET}
    zero_pose(arm)
    play(arm, act)
    for f in frames:
        bpy.context.scene.frame_set(int(math.floor(f)), subframe=float(f - math.floor(f)))
        bpy.context.view_layer.update()
        for b in feet:
            p = arm.matrix_world @ arm.pose.bones[b].head
            feet[b].append(Vector((p.x, p.y, 0.0)))
    play(arm, None)
    zero_pose(arm)
    return max(max((p - q).length for p in v for q in v) for v in feet.values())


def pelvis_yaw_deg(arm, act, frame):
    """Yaw of the pelvis about world up at one frame, signed, in degrees.  A clip
    that starts the man turned is a clip the engine has to counter-rotate."""
    zero_pose(arm)
    play(arm, act)
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()
    m = (arm.matrix_world @ arm.pose.bones[HIPS].matrix).to_3x3()
    rest = (arm.matrix_world @ arm.pose.bones[HIPS].bone.matrix_local).to_3x3()
    v = (m @ Vector((1, 0, 0))).normalized()
    v0 = (rest @ Vector((1, 0, 0))).normalized()
    v.z = 0.0
    v0.z = 0.0
    if v.length < 1e-6 or v0.length < 1e-6:
        play(arm, None)
        zero_pose(arm)
        return 0.0
    v.normalize()
    v0.normalize()
    ang = math.degrees(math.atan2((v0.cross(v)).z, v0.dot(v)))
    play(arm, None)
    zero_pose(arm)
    return ang


# ============================================================== the sources ===
def append_actions(blend, names):
    """`libraries.load` drags the ARMATURE across exactly as `wm.append` does.
    Sweep the strays and ASSERT the object set is unchanged."""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        miss = [n for n in names if n not in src.actions]
        assert not miss, "%s: missing actions %s" % (blend, miss)
        dst.actions = list(names)
    stray = [o for o in bpy.data.objects if o not in before]
    for o in stray:
        bpy.data.objects.remove(o, do_unlink=True)
    got = {a.name: a for a in bpy.data.actions if a.name in set(names)}
    for a in got.values():
        a.use_fake_user = False                # temporary; removed before save
    return got, [o.name for o in stray]


def assert_unit_scale_channels(acts):
    worst, who = 0.0, None
    for n, a in acts.items():
        for fc in fcurves(a):
            if not fc.data_path.endswith(".scale"):
                continue
            for k in fc.keyframe_points:
                d = abs(k.co.y - 1.0)
                if d > worst:
                    worst, who = d, (n, fc.data_path.split('"')[1])
    assert worst < SCALE_CHANNEL_EPS, (
        "a source carries a REAL scale channel (%s, |scale-1| = %g) -- the foot "
        "clips do not key scale and would drop it" % (who, worst))
    return worst, who


# ================================================================ foot build ===
def pick_plant(arm, act, sc):
    """The most-planted frame of the GUARD IDLE: both feet down, pelvis HIGH,
    stance open -- then, inside the qualifying pool, the WIDEST stance.

    THE CONTACT FILTER IS NOT DECORATION.  The orc's score is
    `3*max(toe.z) - hips.z - 0.25*width`, and on THIS idle it is almost flat: the
    best sixth spans 0.0076 of score and 15 mm of stance width, so the tie-break
    decides everything.  Run without a contact filter the tie-break picked frame
    13, whose LOWEST foot probe sits 60 mm above the clip's own ground datum --
    a figure that plants itself in the air, and the sink gate could not see it
    because 60 mm is a positive number.  Candidates are now restricted to frames
    actually IN CONTACT (lowest probe within 15 mm x rig scale of the clip's own
    floor) before the score is applied at all."""
    f0, f1 = (int(round(v)) for v in act.frame_range)
    frames = list(range(f0, f1 + 1))
    tr = probe(arm, act, frames, FOOT_PROBES + [HIPS])
    datum = min(min(tr[f][b].z for b in FOOT_PROBES) for f in frames)
    band = datum + 0.015 * sc
    cand = [f for f in frames if min(tr[f][b].z for b in FOOT_PROBES) <= band]
    assert cand, "no frame of %s has a foot on its own floor" % act.name
    rows = []
    for f in cand:
        rec = tr[f]
        hi = max(rec[L + "ToeBase"].z, rec[R + "ToeBase"].z)
        width = (rec[L + "Foot"] - rec[R + "Foot"]).length
        rows.append((3.0 * hi - rec[HIPS].z - 0.25 * width, f, width,
                     min(rec[b].z for b in FOOT_PROBES)))
    rows.sort()
    return rows, dict(frames_scanned=len(frames), in_contact=len(cand),
                      ground_datum_z=round(datum, 5),
                      contact_band_z=round(band, 5),
                      stance_score_range=[round(rows[0][0], 5), round(rows[-1][0], 5)])


#: the floor the whole TG_* set stands on.  The human library scatters +-14 mm
#: about it (march -0.0143, walk +0.0083, run -0.0087, measured on this rig), so
#: zero is the middle of his own clips and not an invented number.
GROUND_DATUM_Z = 0.0


def level_plant(arm, frozen, sc, datum=GROUND_DATUM_Z):
    """Slide the FROZEN stance down onto the floor.

    A plant is a stance held for the whole clip, so if the donor beat was itself
    standing off the floor the attacking figure HOVERS for every frame of it --
    and the sink gate reads a positive number and passes.  Measured here: the
    block brace that wins the plant search stands 52 mm up in this rig's world,
    which put the attacking Tegnar 68 mm in the air while his own walk cycle
    touches +8 mm.

    A pure `Hips` TRANSLATION moves the entire figure rigidly, so it cannot change
    any blade-vs-body relationship the plant search just measured -- which is why
    it is applied AFTER the search and the search does not have to be redone.

    WORLD up -> ARMATURE space -> HIPS bone space, the goblin hop's own recipe:
    this rig carries a quarter turn on the object, so feeding world Z straight
    into the bone frame moves the man sideways."""
    rest = arm.data.bones[HIPS].matrix_local.to_3x3()
    arm_up = (arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
    up_local = (rest.inverted() @ arm_up).normalized()
    hist = []
    for _ in range(4):
        zero_pose(arm)
        for b in LOWER_BODY:
            pb = arm.pose.bones[b]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = frozen[b][0].copy()
            pb.location = frozen[b][1].copy()
            pb.scale = frozen[b][2].copy()
        bpy.context.view_layer.update()
        low = min((arm.matrix_world @ arm.pose.bones[b].head).z for b in FOOT_PROBES)
        hist.append(round(low, 6))
        dz = datum - low
        if abs(dz) < 1e-5:
            break
        q, loc, s = frozen[HIPS]
        frozen[HIPS] = (q, loc + up_local * (dz / sc), s)
    zero_pose(arm)
    assert abs(hist[-1] - datum) < 1e-4, "plant levelling did not converge: %s" % hist
    return dict(datum=datum, lowest_foot_z_before=hist[0],
                lowest_foot_z_after=hist[-1], iterations=len(hist),
                drop_m=round(hist[0] - hist[-1], 6))


def yaw_now(arm, bone=HIPS):
    """Yaw of a bone about WORLD UP, against its own rest direction, degrees."""
    m = (arm.matrix_world @ arm.pose.bones[bone].matrix).to_3x3()
    r = (arm.matrix_world @ arm.pose.bones[bone].bone.matrix_local).to_3x3()
    v, v0 = (m @ Vector((1, 0, 0))), (r @ Vector((1, 0, 0)))
    v.z = v0.z = 0.0
    if v.length < 1e-6 or v0.length < 1e-6:
        return 0.0
    v.normalize()
    v0.normalize()
    return math.degrees(math.atan2(v0.cross(v).z, v0.dot(v)))


def aim_plant(arm, frozen, src, f0):
    """Turn the FROZEN stance back onto the SOURCE CLIP'S OWN FACING.

    MEASURED DEFECT, 2026-08-25.  Freezing `Hips` freezes its ROTATION too, so a
    planted clip inherits the DONOR's pelvis yaw and the whole man -- pelvis,
    chest, arms, blade -- turns with it.  The five attacks came out at -67.7 deg
    against their own sources' -54.4 / -54.4 / -46.6 / -38.8 / -11.5: up to
    **56 degrees** of facing change, and the CHEST followed to within 0.3 deg, so
    it was the whole figure that turned and not just the pelvis.  Every
    non-planted clip reads 0.000 deg of drift, so idle -> attack would have
    snapped 13 deg and `attack_e` 56 deg.  That is the "everyone faces backwards"
    failure class arriving through the back door.

    A yaw about world up through the hips' own head is a RIGID rotation of the
    whole figure, so it cannot change any prop-vs-body count or any foot HEIGHT
    already measured -- only the direction he faces."""
    arm_up = (arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
    zero_pose(arm)
    play(arm, src)
    bpy.context.scene.frame_set(int(math.floor(f0)),
                                subframe=float(f0 - math.floor(f0)))
    bpy.context.view_layer.update()
    want = yaw_now(arm)
    play(arm, None)

    hist = []
    for _ in range(4):
        zero_pose(arm)
        for b in LOWER_BODY:
            pb = arm.pose.bones[b]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = frozen[b][0].copy()
            pb.location = frozen[b][1].copy()
            pb.scale = frozen[b][2].copy()
        bpy.context.view_layer.update()
        got = yaw_now(arm)
        hist.append(round(got, 6))
        d = want - got
        if abs(d) < 1e-4:
            break
        pb = arm.pose.bones[HIPS]
        m = pb.matrix.copy()
        piv = m.translation.copy()
        pb.matrix = (Matrix.Translation(piv)
                     @ Matrix.Rotation(math.radians(d), 4, arm_up)
                     @ Matrix.Translation(-piv) @ m)
        bpy.context.view_layer.update()
        frozen[HIPS] = (pb.rotation_quaternion.copy(), pb.location.copy(),
                        pb.scale.copy())
    zero_pose(arm)
    assert abs(hist[-1] - want) < 0.01, "plant re-aim did not converge: %s" % hist
    return dict(source_yaw_deg=round(want, 4), donor_yaw_deg=hist[0],
                final_yaw_deg=hist[-1],
                turned_deg=round(hist[-1] - hist[0], 4), iterations=len(hist))


def power_plan(arm, src):
    """(out frame count, warped source sample times, strike phase out, in).
    ONE definition, used by the plant search, the bake and the gates, so all
    three are talking about the same frames."""
    f0, f1 = (int(round(v)) for v in src.frame_range)
    m = max(2, int(round((f1 - f0 + 1) * MASS_RETIME)))
    p = strike_of(arm, src)
    times, q = power_times(f0, f1, m, p)
    return m, times, q, p


def blade_conflict(arm, body, sabre, src, times, sc, plant=None):
    """Worst sabre-vs-TORSO triangle-pair count over a coarse sample of `src`,
    optionally with the lower body frozen on a candidate plant."""
    worst = 0
    rad = 0.16 * sc
    for t in times:
        zero_pose(arm)
        play(arm, src)
        fi = int(math.floor(t))
        bpy.context.scene.frame_set(fi, subframe=float(t - fi))
        bpy.context.view_layer.update()
        if plant is not None:
            play(arm, None)
            for b in LOWER_BODY:
                pb = arm.pose.bones[b]
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = plant[b][0].copy()
                pb.location = plant[b][1].copy()
                pb.scale = plant[b][2].copy()
            bpy.context.view_layer.update()
        mw = arm.matrix_world
        seg = (mw @ arm.pose.bones[R + "ForeArm"].head,
               mw @ arm.pose.bones[R + "Hand"].head)
        worst = max(worst, tri_overlap(sabre, body, seg, rad))
    play(arm, None)
    zero_pose(arm)
    return worst


def solve_plant(arm, body, sabre, plant_acts, attacks, sc):
    """Pick the plant that is ROOTED **and does not drive his own blade into his
    own body**.

    Stage 1 is the orc's stance score over the frames actually in contact.
    Stage 2 is the fix this figure needed: the first contact-filtered pick
    (frame 136, stance 1.664 m) put the sabre 21 tri pairs into the torso on
    HE_sword_attack_b against the source clip's 13, and 29 against 24 on _d.
    Freezing the pelvis re-aims the whole upper body, and on a 2.49 m blade that
    is enough to bury it in a thigh the source clip had swung clear.  So every
    candidate is scored against ALL FIVE attacks with the real instrument, and a
    candidate that adds intersection anywhere is rejected before it can become a
    clip.  Among the survivors the WIDEST stance wins -- "plant themselves"."""
    sources, cands, seen = {}, [], set()
    for act in plant_acts:
        rows, slog = pick_plant(arm, act, sc)
        sources[act.name] = slog
        for score, f, width, low in rows:
            pose = sample(arm, act, [float(f)])[0]
            key = tuple(round(v, 5) for b in LOWER_BODY
                        for v in list(pose[b][0]) + list(pose[b][1]))
            if key in seen:                     # a static idle is ONE stance, not 51
                continue
            seen.add(key)
            cands.append(dict(score=score, source=act.name, frame=f,
                              width=width, low=low,
                              pose={b: (pose[b][0].copy(), pose[b][1].copy(),
                                        pose[b][2].copy()) for b in LOWER_BODY}))
    #: WIDEST FIRST.  "Plant themselves" means a spread base, and the span is
    #: measured ankle-to-ankle in 3D, so a foot-forward guard scores as spread --
    #: which it is.
    cands.sort(key=lambda c: -c["width"])
    out = {}
    for n, src in sorted(attacks.items()):
        # THE SEARCH MUST SAMPLE WHERE THE GATE SAMPLES.  The first version tested
        # 8 uniform frames of the source while the gate tested every 16th frame of
        # the WARPED derived clip, so the search declared a stance clear and the
        # gate then found 22 tri pairs on a frame the search never looked at.  A
        # search whose instrument is coarser than the gate's is not a search.
        _m, t, _q, _p = power_plan(arm, src)
        t = t[::max(1, len(t) // 16)]
        base = blade_conflict(arm, body, sabre, src, t, sc)
        picked, tried = None, []
        for c in cands:
            got = blade_conflict(arm, body, sabre, src, t, sc, c["pose"])
            tried.append(dict(source=c["source"], frame=c["frame"],
                              stance_span_m=round(c["width"], 5),
                              blade_vs_torso=got, source_blade_vs_torso=base))
            if got <= base:
                picked = tried[-1]
                break
        assert picked, ("no standing stance in %s clears the blade on %s "
                        "(source %d tri pairs, best candidate %d)"
                        % (list(sources), n, base,
                           min(x["blade_vs_torso"] for x in tried)))
        low = next(c["low"] for c in cands
                   if c["source"] == picked["source"] and c["frame"] == picked["frame"])
        out[n] = dict(picked, ground_datum_z=sources[picked["source"]]["ground_datum_z"],
                      lowest_foot_z=round(low, 5),
                      candidates_tried=len(tried),
                      candidates_available=len(cands),
                      rejected=[x for x in tried if x["blade_vs_torso"] > base][:3],
                      sources=sources)
        print("      plant for %-18s -> %-18s f%-4d span %.4f m  blade %d/%d "
              "(tried %d of %d, widest first)"
              % (n, picked["source"], picked["frame"], picked["stance_span_m"],
                 picked["blade_vs_torso"], base, len(tried), len(cands)))
    return out


def build_foot():
    he_before = sha(HE)
    bpy.ops.wm.open_mainfile(filepath=TG)
    objs_before = sorted(o.name for o in bpy.data.objects)

    for name, *_ in RECIPES:
        if name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[name])

    arm = bpy.data.objects[RIG]
    body = bpy.data.objects[BODY]
    sabre = bpy.data.objects[SABRE]
    was_hidden = (arm.hide_viewport, arm.hide_render)
    arm.hide_viewport = False                  # or nothing evaluates -- depsgraph
    arm.hide_render = False
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    zero_pose(arm)

    sc = round(arm.matrix_world.to_scale()[0], 4)
    assert abs(sc - SCALE) < 1e-4, "rig scale %s != tegnar_spec %s" % (sc, SCALE)
    mw = arm.matrix_world
    assert (mw @ arm.pose.bones["mixamorig:Head"].head).z > \
           (mw @ arm.pose.bones[HIPS].head).z, "world up is not +Z on this rig"
    sabre_basis = dict(loc=[float(v) for v in sabre.location],
                       quat=[float(v) for v in sabre.rotation_quaternion],
                       scale=[float(v) for v in sabre.scale],
                       bone=sabre.parent_bone,
                       parent_inverse_identity=(sabre.matrix_parent_inverse
                                                == Matrix.Identity(4)),
                       rotation_mode=sabre.rotation_mode)

    src_names = sorted({r[1] for r in RECIPES})
    he_acts, strays = append_actions(HE, src_names)
    assert not strays or all(o not in objs_before for o in strays), strays
    scale_worst, scale_who = assert_unit_scale_channels(he_acts)
    fp_before = {n: action_fingerprint(he_acts[n]) for n in src_names}

    report = dict(
        race="tegnar", blend=TG, rig=RIG, armature_scale=sc,
        stature_m=TS.TEGNAR_H,
        spec=dict(mass_retime=MASS_RETIME,
                  mass_retime_derivation="sqrt(armature_scale) = sqrt(%.4f); "
                                         "dynamic similarity, every timescale of a "
                                         "figure scaled by s goes as sqrt(s)" % sc,
                  windup_shift=WINDUP_SHIFT, wind_exp=WIND_EXP, rec_exp=REC_EXP,
                  snap_floor=SNAP_FLOOR,
                  carriage_delta="NONE, deliberately: the Tegnar carriage is his "
                                 "approved upright 'ultra ripped' build and the 41 "
                                 "rest bones are bit-identical to the human's.  The "
                                 "orc hunch (orc_carriage_master.json) is "
                                 "orc-specific and is NOT transferred.",
                  war_cry="NOT transferred -- orc-specific personality.",
                  overshoot="NOT transferred -- undead-specific (clumsy) "
                            "personality; Tegnar weight is the plant + the gather.",
                  source_scale_channels_max_abs_dev=scale_worst,
                  source_scale_channels_worst=list(scale_who) if scale_who else None),
        sabre_basis_before=sabre_basis, clips={}, gates=[])

    # ---- pass 1: the plain mass retime, so the plant source exists ----------
    made = {}
    order = [r for r in RECIPES if r[2] != "power"] + [r for r in RECIPES if r[2] == "power"]
    plant = plant_log = None

    for out_name, src_name, kind in order:
        src = he_acts[src_name]
        f0, f1 = (int(round(v)) for v in src.frame_range)
        n = f1 - f0 + 1
        m = max(2, int(round(n * MASS_RETIME)))
        log = dict(kind=kind, human_src=src_name, src_frames=n, out_frames=m,
                   retime=MASS_RETIME, looping=out_name in LOOPING)

        if kind == "power":
            if plant is None:
                attacks = {r[1]: he_acts[r[1]] for r in RECIPES if r[2] == "power"}
                plant = solve_plant(
                    arm, body, sabre, [bpy.data.actions[n] for n in PLANT_SOURCES],
                    attacks, sc)
            plant_log = plant[src_name]
            plant_pose = sample(arm, bpy.data.actions[plant_log["source"]],
                                [float(plant_log["frame"])])[0]
            frozen = {b: (plant_pose[b][0].copy(), plant_pose[b][1].copy(),
                          plant_pose[b][2].copy()) for b in LOWER_BODY}
            m, times, q, p = power_plan(arm, src)
            # AIM FIRST, THEN LEVEL.  The re-aim is a yaw about world up, which
            # leaves every foot HEIGHT untouched, so the order only matters in
            # that levelling must be the last word on z.
            plant_log = dict(plant_log,
                             aim=aim_plant(arm, frozen, src, times[0]),
                             levelling=level_plant(arm, frozen, sc))
            log["out_frames"] = m
            rate, gather = snap_factor(times, q)
            log.update(strike_phase_src=p, strike_phase_out=q,
                       snap_ds_du_at_strike=round(rate, 4),
                       gather_ds_du=round(gather, 4),
                       realtime_strike_factor=round(rate / MASS_RETIME, 4))
        else:
            times = uniform_times(f0, f1, m)
            q = None

        poses = sample(arm, src, times)
        if kind == "power":
            for pose in poses:
                for b in LOWER_BODY:
                    pose[b] = (frozen[b][0].copy(), frozen[b][1].copy(),
                               frozen[b][2].copy())
            log["planted_bones"] = list(LOWER_BODY)
            log["plant"] = plant_log

        act = write_action(arm, out_name, poses)
        made[out_name] = (src, act, times, kind)
        report["clips"][out_name] = log
        print("  %-20s %-8s <- %-20s %3d -> %3d frames" % (out_name, kind, src_name, n, m))

    # ---- gates -------------------------------------------------------------
    for out_name, (src, act, times, kind) in sorted(made.items()):
        log = report["clips"][out_name]
        report["gates"].extend(
            foot_gates(arm, body, sabre, src, act, times, kind, out_name, log, sc))

    fp_after = {n: action_fingerprint(he_acts[n]) for n in src_names}
    report["fingerprints"] = {n: dict(before=fp_before[n][:16], after=fp_after[n][:16],
                                      unchanged=fp_before[n] == fp_after[n])
                              for n in src_names}
    for n in src_names:
        assert fp_before[n] == fp_after[n], "SOURCE ACTION MUTATED: %s" % n

    # ---- sweep the temporaries --------------------------------------------
    for a in list(he_acts.values()):
        if a.name in bpy.data.actions:
            bpy.data.actions.remove(a)
    strays_left = sorted(a.name for a in bpy.data.actions if not a.name.startswith("TG_"))
    assert not strays_left, "source actions left in the tegnar blend: %s" % strays_left
    stale = sorted(a.name for a in bpy.data.actions
                   if a.name.startswith("TG_") and a.name not in made)
    for n in stale:                             # LAW: delete the tool's OWN actions
        bpy.data.actions[n].use_fake_user = False
        bpy.data.actions.remove(bpy.data.actions[n])
    report["swept_stale_TG_actions"] = stale
    objs_after = sorted(o.name for o in bpy.data.objects)
    assert objs_after == objs_before, "append changed the object set: %s" % (
        sorted(set(objs_after) ^ set(objs_before)))

    sabre_after = dict(loc=[float(v) for v in sabre.location],
                       quat=[float(v) for v in sabre.rotation_quaternion],
                       scale=[float(v) for v in sabre.scale],
                       bone=sabre.parent_bone,
                       parent_inverse_identity=(sabre.matrix_parent_inverse
                                                == Matrix.Identity(4)),
                       rotation_mode=sabre.rotation_mode)
    report["gates"].append(dict(
        clip="(file)", gate="his LOCKED sabre basis bit-unchanged",
        **{"pass": sabre_after == sabre_basis},
        value=json.dumps(sabre_after),
        note="tegnar_war_sabre_grip.json is master data; the clips must not "
             "disturb the bone-parented weapon basis.  Compared field by field "
             "against the same read taken before any action was written."))

    zero_pose(arm)
    play(arm, None)
    arm.hide_viewport, arm.hide_render = was_hidden
    bpy.context.scene.frame_set(1)

    summarise(report)
    if APPLY:
        bpy.ops.wm.save_as_mainfile(filepath=TG, compress=True)
        b1 = TG + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print("[saved] %s  (%d TG_* actions)" % (TG, len(report["clips"])))
    else:
        print("[dry] not saved")

    assert sha(HE) == he_before, "THE HUMAN BLEND WAS MODIFIED"
    report["immutable_sources"] = {"human_empire_units.blend": he_before[:16] + " unchanged"}
    merge_report("build", report)
    return report


def foot_gates(arm, body, sabre, src, act, times, kind, name, log, sc):
    rows = []

    def row(gate, ok, value, note=""):
        rows.append(dict(clip=name, gate=gate, **{"pass": bool(ok)},
                         value=value, note=note))

    df = [float(i + 1) for i in range(len(times))]
    rewritten = set(LOWER_BODY) if kind == "power" else set()

    # --- A. the warp itself -------------------------------------------------
    f0, f1 = (float(src.frame_range[0]), float(src.frame_range[1]))
    mono = all(times[i + 1] >= times[i] - 1e-9 for i in range(len(times) - 1))
    ends = max(abs(times[0] - f0), abs(times[-1] - f1))
    row("warp: monotone and endpoint-exact", mono and ends < 1e-6,
        "monotone=%s  endpoint err %.3e frames" % (mono, ends),
        "a monotone endpoint-exact reparameterisation changes the SPEED along "
        "his arc and cannot change the arc")
    if kind == "power":
        row("power: strike passes faster than uniform",
            log["snap_ds_du_at_strike"] >= SNAP_FLOOR,
            "ds/du at strike %.4f (floor %.2f); gather %.4f; real-time factor "
            "%.4f x the human's" % (log["snap_ds_du_at_strike"], SNAP_FLOOR,
                                    log["gather_ds_du"], log["realtime_strike_factor"]),
            "'weighty' must not mean 'slow everywhere': the gather is slower "
            "than uniform and the strike is faster, which is what mass does")

    # --- B. the arc, in the frame it is authored in -------------------------
    # Every bone this layer rewrites is AT or BELOW the pelvis, so the weapon arm
    # rides Spine2 rigidly and the swing in the CHEST frame is preserved exactly.
    # A world-space or pelvis-frame comparison would measure the plant, not the arc.
    hd = probe(arm, act, df, [HIPS, CHEST, R + "Hand", L + "Hand"])
    hs = probe(arm, src, times, [HIPS, CHEST, R + "Hand", L + "Hand"])
    worst = 0.0
    for i in range(len(df)):
        a = hd[df[i]]["_mat"][CHEST].inverted() @ hd[df[i]][R + "Hand"]
        b = hs[times[i]]["_mat"][CHEST].inverted() @ hs[times[i]][R + "Hand"]
        worst = max(worst, (a - b).length * 1000.0)
    row("arc: weapon hand in the CHEST frame", worst < 0.05,
        "max %.6f mm" % worst,
        "exact invariant: nothing at or above Spine2 is touched, so the whole "
        "weapon arm rides the chest rigidly.  Tolerance 0.05 mm.")

    # --- C. feet ------------------------------------------------------------
    probes = FOOT_PROBES + [HIPS, "mixamorig:Head", "mixamorig:Neck",
                            L + "Leg", R + "Leg", L + "ForeArm", R + "ForeArm",
                            L + "Hand", R + "Hand", L + "Arm", R + "Arm", CHEST]
    td = probe(arm, act, df, probes)
    ts = probe(arm, src, times, probes)
    ground_band = 0.03 * sc

    def drift(t, frames):
        d = 0.0
        for i in range(1, len(frames)):
            for b in (L + "ToeBase", R + "ToeBase"):
                a0, a1 = t[frames[i - 1]][b], t[frames[i]][b]
                if a0.z < ground_band and a1.z < ground_band:
                    d = max(d, (a1 - a0).length * 1000.0)
        return d
    dd, ds = drift(td, df), drift(ts, times)
    if kind == "power":
        row("planted feet: max drift/frame", dd < 0.001,
            "%.6f mm (source %.3f mm)" % (dd, ds),
            "the pelvis and both leg chains are frozen on the MEASURED plant "
            "frame, so this is zero BY CONSTRUCTION, not by tuning")
    else:
        row("foot drift: no worse than source", dd <= ds + 1.0,
            "%.3f mm/frame (source %.3f)" % (dd, ds),
            "differential -- the source is mocap and its own footwork is not "
            "this task's to fix; a retime may not ADD skate.  Contact band "
            "%.4f m = 0.03 x rig scale." % ground_band)

    sink = min(min(td[f][b].z for b in FOOT_PROBES) for f in df)
    sinks = min(min(ts[f][b].z for b in FOOT_PROBES) for f in times)
    row("foot sink below ground", sink > -0.04 * sc,
        "%.4f m (source %.4f m, floor %.4f)" % (sink, sinks, -0.04 * sc),
        "law -0.04 m, scaled by the rig")
    if kind == "power":
        # THE FLOAT GATE.  A frozen stance 60 mm above the floor passes the sink
        # gate with a positive number and reads as a man planting himself in the
        # air.  This is the row that would have caught it.
        lev = log["plant"]["levelling"]
        row("planted stance stands ON the floor", abs(sink - lev["datum"]) <= 0.002,
            "lowest foot %.5f m vs datum %.4f (donor stood at %.4f, dropped "
            "%.4f m)" % (sink, lev["datum"], lev["lowest_foot_z_before"],
                         lev["drop_m"]),
            "the plant is a FROZEN stance, so if it floats it floats for the "
            "whole clip -- and the sink gate reads a positive number and PASSES.  "
            "This is the row that catches it.")

    # --- D. anatomy ---------------------------------------------------------
    bad = []
    for f in df:
        hip = td[f][HIPS].z
        if td[f]["mixamorig:Head"].z <= hip:
            bad.append(("head below hips", f))
        for b in (L + "Foot", R + "Foot", L + "Leg", R + "Leg"):
            if td[f][b].z >= hip:
                bad.append(("%s above hips" % b.split(":")[-1], f))
    bads = []
    for f in times:
        hip = ts[f][HIPS].z
        if ts[f]["mixamorig:Head"].z <= hip:
            bads.append(f)
        for b in (L + "Foot", R + "Foot", L + "Leg", R + "Leg"):
            if ts[f][b].z >= hip:
                bads.append(f)
    row("anatomy: head up, knees and feet down", len(bad) <= len(bads),
        "%d bad frames (source %d)" % (len(bad), len(bads)), str(bad[:4]))

    # --- E. the elbow, differentially against the source --------------------
    def elbow_clear(t, frames):
        worst_ = None
        for f in frames:
            for fa in (L + "ForeArm", R + "ForeArm"):
                d = seg_dist(t[f][fa], t[f][HIPS], t[f]["mixamorig:Neck"])
                if worst_ is None or d < worst_[0]:
                    worst_ = (d, f, fa)
        return worst_
    ed, es = elbow_clear(td, df), elbow_clear(ts, times)
    tol = max(0.005 * sc, 0.10 * es[0])
    row("elbow: torso-axis clearance vs source", ed[0] >= es[0] - tol,
        "min %.4f m at f%d %s (source %.4f m)"
        % (ed[0], ed[1], ed[2].split(":")[-1], es[0]),
        "differential, tolerance %.4f m = max(5 mm x rig scale, 10 %% of source)" % tol)

    for fa in (L + "ForeArm", R + "ForeArm"):
        hb = fa.replace("ForeArm", "Hand")
        def above(t, frames):
            n = 0
            for f in frames:
                up = t[f]["_mat"][CHEST].to_3x3().col[1].normalized()
                if (t[f][fa] - t[f][hb]).dot(up) > 0.10 * sc:
                    n += 1
            return n
        hi, hs_ = above(td, df), above(ts, times)
        row("elbow above hand (chest frame): %s" % fa.split(":")[-1],
            hi <= hs_ + max(2, int(0.05 * len(df))),
            "%d of %d frames (source %d of %d)" % (hi, len(df), hs_, len(times)),
            "measured along the CHEST's own up axis, not world Z: a world-Z read "
            "of an untouched arm on a pitched torso measures the lean.  An arm "
            "at rest has its elbow above its hand and that is not a defect, "
            "which is why this is differential.")

    ext = max((td[f][R + "Hand"] - td[f][R + "Arm"]).length for f in df)
    exts = max((ts[f][R + "Hand"] - ts[f][R + "Arm"]).length for f in times)
    reach = 0.558763 * sc
    row("arm extension < 0.97 of reach", ext <= max(0.97 * reach, exts + 1e-6),
        "%.4f m = %.4f of reach %.4f m (source %.4f m)"
        % (ext, ext / reach, reach, exts),
        "reach = his mounted signature 0.558763 m x the race scale; above 0.97 "
        "an arm locks out and reads as a mannequin.  Differential ceiling: the "
        "human source's own extension, because his clip is master data.")

    # --- F. the sabre against the torso ------------------------------------
    step = max(1, len(df) // 16)
    wd, atd = prop_overlap(arm, act, df[::step], sabre, body)
    ws, _ = prop_overlap(arm, src, times[::step], sabre, body)
    # PUBLISHED, not just gated: the mounted pass needs the SHOULDERED carry's
    # own accepted number as its ceiling, and a gate string is not data.
    log["sabre_vs_torso_max"] = wd
    log["sabre_vs_torso_source"] = ws
    row("sabre vs TORSO: no new intersection", wd <= ws,
        "max %d tri pairs at f%s (source %d)" % (wd, atd, ws),
        "BVHTree.overlap with the holding arm's own geometry excluded, every "
        "%d frames.  Differential: his 2.49 m blade already grazes the body on "
        "his own clip and that is his placement, not this layer's defect." % step)

    # --- G. loop continuity -------------------------------------------------
    if log["looping"]:
        pd = probe(arm, act, [df[0], df[-1]], [HIPS])
        seam_d = 0.0
        pa = sample(arm, act, [df[0], df[-1]])
        for bn in pa[0]:
            a0, a1 = pa[0][bn][0], pa[1][bn][0]
            d = math.degrees(a0.rotation_difference(a1).angle)
            seam_d = max(seam_d, min(d, 360 - d))
        ps = sample(arm, src, [times[0], times[-1]])
        seam_s = 0.0
        for bn in ps[0]:
            a0, a1 = ps[0][bn][0], ps[1][bn][0]
            d = math.degrees(a0.rotation_difference(a1).angle)
            seam_s = max(seam_s, min(d, 360 - d))
        row("loop seam: worst bone, last vs first", seam_d <= seam_s + 0.01,
            "%.5f deg (source %.5f deg)" % (seam_d, seam_s),
            "the VAT drops a looping clip's last frame, so the seam is the join")
        log["loop_seam_deg"] = round(seam_d, 5)

    # --- H. stride, and the engine number ----------------------------------
    if any(k in name.lower() for k in ("walk", "run", "march")):
        st = stride_of(arm, act, df)
        sts = stride_of(arm, src, times)
        dur = (len(df) - 1) / float(bpy.context.scene.render.fps)
        # BOTH numbers are taken on the TEGNAR rig, so both already carry the
        # 1.6256 object scale.  The first version of this row divided the derived
        # figure by the scale and compared it to a source figure that had not
        # been divided, and reported -38.48 % on a clip whose stride is
        # bit-identical to its source.  Two rows now, each against the right datum:
        #   (1) a UNIFORM RETIME MUST NOT MOVE THE STRIDE AT ALL -- same poses,
        #       different times;
        #   (2) stride / armature_scale must equal the HUMAN's own published
        #       figure for the same clip (unit_lib.HUMAN_STRIDE_MM), which is what
        #       makes the engine multiplier derivable.
        human_mm = {"HE_sword_walk": 864.2, "HE_unarmed_walk": 954.8,
                    "HE_pole_walk": 1065.4, "HE_twohand_walk": 890.9}
        log["stride_m"] = round(st, 5)
        log["source_stride_m_on_this_rig"] = round(sts, 5)
        log["stride_over_scale_m"] = round(st / sc, 5)
        log["duration_s"] = round(dur, 5)
        log["implied_speed_mps"] = round(st / dur, 5) if dur > 0 else None
        log["engine_speed_multiplier_vs_human"] = round(SCALE / MASS_RETIME, 5)
        row("stride unchanged by the retime", abs(st - sts) <= 0.002,
            "%.5f m (source on this rig %.5f m, delta %.5f mm)"
            % (st, sts, (st - sts) * 1000.0),
            "a uniform reparameterisation samples the SAME poses at different "
            "times, so the geometry of the stride cannot move; only its DURATION "
            "does (x %.4f)." % MASS_RETIME)
        ref = human_mm.get(log["human_src"])
        if ref is not None:
            row("stride / armature_scale == the human's published figure",
                abs(st / sc - ref / 1000.0) <= 0.03 * ref / 1000.0,
                "%.5f / %.4f = %.5f m vs unit_lib %.4f m (%.2f %%)"
                % (st, sc, st / sc, ref / 1000.0,
                   100.0 * (st / sc - ref / 1000.0) / (ref / 1000.0)),
                "unit_lib.HUMAN_STRIDE_MM is the reference.  Stride x %.4f and "
                "duration x %.4f, so the RTS move-speed multiplier for the TG_* "
                "clips is %.4f = sqrt(scale) -- NOT the flat %.4f, which was "
                "right only for the un-retimed HE_* clips this config used to name."
                % (SCALE, MASS_RETIME, SCALE / MASS_RETIME, SCALE))

    # --- I. FACING.  The clip may not turn the man away from his own source. ---
    zero_pose(arm)
    play(arm, act)
    bpy.context.scene.frame_set(int(df[0]))
    bpy.context.view_layer.update()
    yd, cd = yaw_now(arm, HIPS), yaw_now(arm, CHEST)
    play(arm, None)
    zero_pose(arm)
    play(arm, src)
    bpy.context.scene.frame_set(int(math.floor(times[0])),
                                subframe=float(times[0] - math.floor(times[0])))
    bpy.context.view_layer.update()
    ys, cs = yaw_now(arm, HIPS), yaw_now(arm, CHEST)
    play(arm, None)
    zero_pose(arm)
    log["pelvis_yaw_deg_frame0"] = round(yd, 4)
    log["source_pelvis_yaw_deg_frame0"] = round(ys, 4)
    log["chest_yaw_deg_frame0"] = round(cd, 4)
    row("facing: frame-0 yaw matches the source clip",
        abs(yd - ys) <= 0.05 and abs(cd - cs) <= 2.0,
        "hips %+.4f vs %+.4f (d %+.4f), chest %+.4f vs %+.4f (d %+.4f) deg"
        % (yd, ys, yd - ys, cd, cs, cd - cs),
        "freezing Hips freezes its YAW, so a plant inherits the DONOR's facing "
        "and turns the whole man -- measured at up to 56 deg before `aim_plant` "
        "turned each frozen stance back onto its own source's frame-0 heading.  "
        "Every unplanted clip is 0.0000 by construction.  THE HIPS ROW IS THE "
        "SOLVED ONE (0.05 deg); the chest is allowed 2 deg because the plant also "
        "replaces the pelvis PITCH and ROLL -- which is the entire point of a "
        "plant -- and a tilted pelvis moves the chest's PROJECTED yaw a little "
        "even when the heading is exact.  Worst measured: 0.70 deg on attack_d.")
    return rows


# ============================================================== mounted build ==
RIDER_BEAT_SRC = "CAV_BEAT_tegnar_umen_rider_rider"
RIDER_BEAT_OUT = "TG_CAV_BEAT_tegnar_umen_rider_rider"
CARRY_SHOULDERED = "TG_cav_carry"
CARRY_READY = "TG_cav_carry_b"
SWAY_SRC = "HE_sword_idle"
SHOULDER_SRC = "HE_shoulder_idle"


def main_cav():
    """CONFIDENT ONE-HANDED HORSEMANSHIP -- built ONLY in the bones he did not place.

    HIS BONES, from mounted_riding_pose.json's `propagated_bones`, are
    `Spine`, `LeftArm`, `LeftForeArm`: the seated curve and the REIN ARM.  This
    layer never writes them -- every clip carries his exact stored values on
    those three bones on every frame, so the rein-elbow gate reads his 125.2854
    deg by construction and the free hand RIDES.  `Hips` and both leg chains are
    the seat contract and are equally untouched, which makes the seat error
    identical to the file's own on every frame of every carry.

    WHAT IS AUTHORED, and from what:
      * TG_cav_carry    the sabre SHOULDERED.  The right-arm chain is
                        `HE_shoulder_idle`'s -- Caleb's own signed shouldered
                        carry, measured static (0.00 deg of motion across all 40
                        frames), and already the SHIPPING FOOT IDLE of this very
                        figure with this very sabre.  Nothing is invented.
      * TG_cav_carry_b  the sabre carried LOW.  The right-arm chain is the frame
                        of `HE_sword_idle` that MEASURES best against a gate set:
                        hand lowest, elbow inside 90-150 deg, and ZERO triangle
                        intersection against the horse and against his own body.
                        A search over his own clip, not a pose off my thumb.
      * the sway        `Spine1 / Spine2 / Neck / Head` carry the DEVIATION of
                        `HE_sword_idle` from that clip's own mean, applied as a
                        rest-frame PRE-MULTIPLY on his seated values.  Deviation,
                        not absolute, is what makes it subtle by construction: the
                        clip's mean pose IS his pose exactly, so the layer adds a
                        breath and a look and cannot re-aim his torso.
      * TG_CAV_BEAT_*   his strike beat under the same POWER WARP the foot
                        attacks get.  A reparameterisation samples the same poses
                        at different times and cannot move the butt off the seat;
                        that is measured anyway.

    THE POSE IN THE FILE IS NOT TOUCHED.  Two agents wiped a locked riding pose
    on other races yesterday by calling a `zero_pose` helper before saving.  Here
    the entire pose is snapshotted at open and written back verbatim before the
    save, and the as-opened gate is re-run from disk afterwards.
    """
    sys.path.insert(0, os.path.dirname(HERE))
    import cavalry_lib as C                                          # noqa: E402

    he_before = sha(HE)
    bpy.ops.wm.open_mainfile(filepath=CAV)
    objs_before = sorted(o.name for o in bpy.data.objects)

    arm = bpy.data.objects[RIG]
    mrig = arm.parent
    seat = bpy.data.objects["SEAT"]
    body = bpy.data.objects[BODY]
    sabre = bpy.data.objects[SABRE]
    horse = max((o for o in bpy.data.objects if o.type == 'MESH' and o.parent == mrig),
                key=lambda o: len(o.data.vertices))
    was_hidden = (arm.hide_viewport, arm.hide_render)
    arm.hide_viewport = False
    arm.hide_render = False
    arm.data.pose_position = 'POSE'
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # THE FILE'S OWN POSE, taken before anything else happens.
    HIS = snapshot(arm)
    his_action = arm.animation_data.action if arm.animation_data else None
    sc = round(arm.matrix_world.to_scale()[0], 4)
    sabre_basis = dict(loc=[float(v) for v in sabre.location],
                       quat=[float(v) for v in sabre.rotation_quaternion],
                       scale=[float(v) for v in sabre.scale], bone=sabre.parent_bone,
                       parent_inverse_identity=(sabre.matrix_parent_inverse
                                                == Matrix.Identity(4)))
    open_gate = {b: round(max(abs(x - y) for x, y in
                              zip(HIS[b][0], r["rotation_quaternion"])), 8)
                 for b, r in C.RIDING_POSE.items() if b in HIS}
    open_elbow = round(C.rein_elbow_deg(arm), 4)
    open_seat = round(C.seat_error_mm(arm, seat, sc), 6)
    print("[cav] as opened: worst |dq| vs his pose %s, rein elbow %.4f, seat %.5f mm"
          % (open_gate, open_elbow, open_seat))
    assert max(open_gate.values()) <= 1e-4, (
        "the file does NOT carry his locked riding pose -- refusing to build on "
        "top of a wiped pose: %s" % open_gate)

    for n in (RIDER_BEAT_OUT, CARRY_SHOULDERED, CARRY_READY):
        if n in bpy.data.actions:
            bpy.data.actions[n].use_fake_user = False
            bpy.data.actions.remove(bpy.data.actions[n])

    beat = bpy.data.actions[RIDER_BEAT_SRC]
    beat_fp_before = action_fingerprint(beat)

    he_acts, strays = append_actions(HE, [SWAY_SRC, SHOULDER_SRC])
    report = dict(blend=CAV, rig=RIG, mount=horse.name, mount_rig=mrig.name,
                  rider_world_scale=sc,
                  his_bones=sorted(C.RIDING_POSE.keys()),
                  as_opened=dict(worst_quat_delta=open_gate,
                                 rein_elbow_deg=open_elbow,
                                 seat_err_mm=open_seat,
                                 rider_action=his_action.name if his_action else None),
                  clips={}, gates=[])

    # ---- the sway signal: deviation of HE_sword_idle from its own mean -----
    sway_act = he_acts[SWAY_SRC]
    sf0, sf1 = (int(round(v)) for v in sway_act.frame_range)
    n_src = sf1 - sf0 + 1
    m = max(2, int(round(n_src * MASS_RETIME)))
    sway_times = uniform_times(sf0, sf1, m)
    sway_poses = sample(arm, sway_act, sway_times)
    mean = {}
    for b in SWAY_CHAIN:
        ref = sway_poses[0][b][0]
        acc = [0.0, 0.0, 0.0, 0.0]
        for p in sway_poses:
            q = p[b][0]
            s = 1.0 if q.dot(ref) >= 0 else -1.0
            for i in range(4):
                acc[i] += s * q[i]
        qm = Quaternion(acc)
        qm.normalize()
        mean[b] = qm
    dev = [{b: (p[b][0] @ mean[b].inverted()) for b in SWAY_CHAIN} for p in sway_poses]
    dev_deg = {b: round(max(min(math.degrees(d[b].angle),
                                360 - math.degrees(d[b].angle)) for d in dev), 4)
               for b in SWAY_CHAIN}
    print("[cav] sway amplitude (deg off the clip mean): %s" % dev_deg)

    # ---- the two carries ---------------------------------------------------
    shoulder_pose = sample(arm, he_acts[SHOULDER_SRC], [1.0])[0]
    low_frame, low_log = pick_low_carry(arm, he_acts[SWAY_SRC], HIS, body, horse,
                                        sabre, sc, dev)
    low_pose = sample(arm, he_acts[SWAY_SRC], [float(low_frame)])[0]

    # THE SHOULDERED CARRY'S CEILING IS ITS OWN FOOT CLIP, NOT ZERO.  A weapon
    # RESTING ON A SHOULDER intersects the shoulder -- that is what shouldering
    # is, it is the shipping foot idle of this figure with this sabre, and the
    # foot pass measures it (TG_shoulder_march: 55 tri pairs, source 55).  A gate
    # that demands zero there convicts his own approved idle.
    foot = {}
    if os.path.exists(REPORT):
        try:
            foot = (json.load(open(REPORT)).get("build") or {}).get("clips") or {}
        except Exception:                                             # noqa: BLE001
            foot = {}
    shoulder_ceiling = max(
        [foot.get(n, {}).get("sabre_vs_torso_max", -1)
         for n in ("TG_shoulder_idle", "TG_shoulder_march")] + [-1])
    assert shoulder_ceiling >= 0, (
        "run the FOOT pass first: the shouldered carry's blade-vs-torso ceiling "
        "is the foot clip's own measured number and it lives in %s" % REPORT)
    report["shouldered_ceiling_from_foot_pass"] = shoulder_ceiling

    for out_name, arm_pose, note in (
            (CARRY_SHOULDERED, shoulder_pose,
             "sabre SHOULDERED -- his own HE_shoulder_idle right arm, static"),
            (CARRY_READY, low_pose,
             "sabre carried LOW -- HE_sword_idle frame %d, picked by measurement"
             % low_frame)):
        poses = []
        for j in range(m):
            p = {b: (HIS[b][0].copy(), HIS[b][1].copy(), HIS[b][2].copy())
                 for b in HIS}
            for b in WEAPON_ARM:
                p[b] = (arm_pose[b][0].copy(), arm_pose[b][1].copy(),
                        arm_pose[b][2].copy())
            for b in SWAY_CHAIN:
                p[b] = (dev[j][b] @ HIS[b][0], HIS[b][1].copy(), HIS[b][2].copy())
            poses.append(p)
        act = write_action(arm, out_name, poses, key_scale=True, restore=HIS)
        report["clips"][out_name] = dict(
            kind="mounted carry", note=note, out_frames=m,
            src_arm=SHOULDER_SRC if out_name == CARRY_SHOULDERED else
                    "%s@%d" % (SWAY_SRC, low_frame),
            sway_src=SWAY_SRC, sway_retime=MASS_RETIME,
            sway_amplitude_deg=dev_deg, looping=True,
            arm_bones=list(WEAPON_ARM), sway_bones=list(SWAY_CHAIN),
            his_bones_untouched=sorted(C.RIDING_POSE.keys()),
            shouldered=(out_name == CARRY_SHOULDERED),
            horse_ceiling=0,
            torso_ceiling=(shoulder_ceiling if out_name == CARRY_SHOULDERED else 0),
            arm_chain_max_dq=max(
                max(abs(x - y) for x, y in zip(poses[0][b][0], arm_pose[b][0]))
                for b in WEAPON_ARM))
        if out_name == CARRY_READY:
            report["clips"][out_name]["low_carry_search"] = low_log
        print("  %-22s %d frames  <- %s" % (out_name, m, note))

    # ---- the beat, power-warped -------------------------------------------
    bf0, bf1 = (int(round(v)) for v in beat.frame_range)
    bn_ = bf1 - bf0 + 1
    bm = max(2, int(round(bn_ * MASS_RETIME)))
    p = strike_of_mounted(arm, beat, HIS)
    btimes, bq = power_times(bf0, bf1, bm, p)
    rate, gather = snap_factor(btimes, bq)
    # THE STRIKE BEAT'S CEILING IS THE SOURCE BEAT ITSELF.  His mounted swing
    # already sweeps the 2.49 m blade across the animal -- measured on
    # CAV_BEAT_tegnar_umen_rider_rider at the SAME warped times, so the two
    # numbers are the same measurement of the same poses.
    src_h = src_b = 0
    for t in btimes[::max(1, len(btimes) // 16)]:
        set_pose(arm, HIS)
        play(arm, beat)
        fi = int(math.floor(t))
        bpy.context.scene.frame_set(fi, subframe=float(t - fi))
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        seg = (mw @ arm.pose.bones[R + "ForeArm"].head,
               mw @ arm.pose.bones[R + "Hand"].head)
        src_h = max(src_h, tri_overlap(sabre, horse))
        src_b = max(src_b, tri_overlap(sabre, body, seg, 0.16 * sc))
    play(arm, None)
    set_pose(arm, HIS)

    bposes = sample(arm, beat, btimes, base=HIS)
    bact = write_action(arm, RIDER_BEAT_OUT, bposes, key_scale=True, restore=HIS)
    report["clips"][RIDER_BEAT_OUT] = dict(
        horse_ceiling=src_h, torso_ceiling=src_b,
        kind="mounted strike, power warp", src=RIDER_BEAT_SRC,
        src_frames=bn_, out_frames=bm, retime=MASS_RETIME,
        strike_phase_src=p, strike_phase_out=bq,
        snap_ds_du_at_strike=round(rate, 4), gather_ds_du=round(gather, 4),
        realtime_strike_factor=round(rate / MASS_RETIME, 4), looping=False,
        note="a reparameterisation samples the SAME poses at different times, so "
             "it cannot move the rider off the seat; measured anyway")
    print("  %-22s %d -> %d frames  strike %.4f -> %.4f  snap %.4f"
          % (RIDER_BEAT_OUT, bn_, bm, p, bq, rate))

    # ---- gates -------------------------------------------------------------
    for out_name in (CARRY_SHOULDERED, CARRY_READY, RIDER_BEAT_OUT):
        act = bpy.data.actions[out_name]
        report["gates"].extend(cav_gates(arm, mrig, seat, body, horse, sabre, act,
                                         out_name, HIS, sc, C,
                                         report["clips"][out_name]))

    assert action_fingerprint(beat) == beat_fp_before, "CAV_BEAT SOURCE MUTATED"
    report["beat_source_fingerprint"] = dict(before=beat_fp_before[:16],
                                             after=action_fingerprint(beat)[:16],
                                             unchanged=True)

    for a in list(he_acts.values()):
        if a.name in bpy.data.actions:
            bpy.data.actions.remove(a)
    left = sorted(a.name for a in bpy.data.actions)
    objs_after = sorted(o.name for o in bpy.data.objects)
    assert objs_after == objs_before, "append changed the object set: %s" % (
        sorted(set(objs_after) ^ set(objs_before)))
    report["actions_in_file"] = left

    # ---- PUT THE FILE BACK EXACTLY AS IT WAS FOUND, then save --------------
    play(arm, his_action)
    set_pose(arm, HIS)
    arm.hide_viewport, arm.hide_render = was_hidden
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    back = {b: round(max(abs(x - y) for x, y in
                         zip(arm.pose.bones[b].rotation_quaternion,
                             r["rotation_quaternion"])), 8)
            for b, r in C.RIDING_POSE.items() if b in arm.pose.bones}
    report["gates"].append(dict(
        clip="(file)", gate="his riding pose restored before save",
        **{"pass": max(back.values()) <= 1e-4},
        value=json.dumps(back),
        note="worst per-bone |dq| against mounted_riding_pose.json; the file is "
             "saved with the pose it was opened with, never with a zeroed pose"))
    sabre_after = dict(loc=[float(v) for v in sabre.location],
                       quat=[float(v) for v in sabre.rotation_quaternion],
                       scale=[float(v) for v in sabre.scale], bone=sabre.parent_bone,
                       parent_inverse_identity=(sabre.matrix_parent_inverse
                                                == Matrix.Identity(4)))
    report["gates"].append(dict(
        clip="(file)", gate="his LOCKED sabre basis bit-unchanged",
        **{"pass": sabre_after == sabre_basis}, value=json.dumps(sabre_after),
        note="matrix is truth; the stale mm fields in the grip json are a "
             "recorded trap and are not read"))

    summarise(report)
    if APPLY:
        bpy.ops.wm.save_as_mainfile(filepath=CAV, compress=True)
        b1 = CAV + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print("[saved]", CAV)
    else:
        print("[dry] not saved")
    assert sha(HE) == he_before, "THE HUMAN BLEND WAS MODIFIED"
    merge_report("cavalry", report)
    return report


def strike_of_mounted(arm, act, base):
    play(arm, act)
    f0, f1 = (int(round(v)) for v in act.frame_range)
    pts = []
    for fr in range(f0, f1 + 1):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        pts.append((arm.matrix_world @ arm.pose.bones[R + "Hand"].head).copy())
    play(arm, None)
    set_pose(arm, base)
    spd = [(pts[i] - pts[i - 1]).length for i in range(1, len(pts))]
    i = max(range(len(spd)), key=lambda k: spd[k]) + 1
    return i / float(max(1, f1 - f0))


def pick_low_carry(arm, act, HIS, body, horse, sabre, sc, dev):
    """Search HIS OWN GUARD IDLE for a low one-handed carry that clears the horse.

    Scored, in order: it must CLEAR -- zero triangle intersection with the animal
    and with his own torso -- the elbow must sit in the natural 90-150 deg band
    and not above the hand in the chest frame, the arm must not lock out, and
    among what survives the HAND LOWEST wins.  A carry chosen this way is a frame
    of his clip, measured; the alternative is a pose off my thumb, which is what
    the elbow law exists to stop.

    THE SEARCH CARRIES THE SWAY.  The first version tested the static pose only
    and passed frame 124; the finished clip then put 31 tri pairs of blade into
    the horse at frame 127, because `Spine1/Spine2` sway rotates the CHEST and
    the whole arm rides it.  Every survivor is re-tested at the sway extremes
    before it can win."""
    f0, f1 = (int(round(v)) for v in act.frame_range)
    frames = list(range(f0, f1 + 1, 3))
    rad = 0.16 * sc
    m = len(dev)
    #: the gate samples every `m // 16` frames.  This samples every `m // 32`,
    #: which for m = 231 is every 7 against the gate's 14 -- a STRICT SUPERSET,
    #: so the gate cannot find a frame the search never looked at.  It found one
    #: the first time (f141, 4 tri pairs of blade in the horse) because a
    #: 10-sample sweep is not a superset of a 16-sample one.
    sway_idx = list(range(0, m, max(1, m // 32)))

    def compose(arm_pose, k=None):
        p = {b: (HIS[b][0].copy(), HIS[b][1].copy(), HIS[b][2].copy()) for b in HIS}
        for b in WEAPON_ARM:
            p[b] = (arm_pose[b][0].copy(), arm_pose[b][1].copy(),
                    arm_pose[b][2].copy())
        if k is not None:
            for b in SWAY_CHAIN:
                p[b] = (dev[k][b] @ HIS[b][0], HIS[b][1].copy(), HIS[b][2].copy())
        return p

    tried = []
    for fr in frames:
        pose = sample(arm, act, [float(fr)])[0]
        set_pose(arm, compose(pose))
        mw = arm.matrix_world
        sh = mw @ arm.pose.bones[R + "Arm"].head
        el = mw @ arm.pose.bones[R + "ForeArm"].head
        ha = mw @ arm.pose.bones[R + "Hand"].head
        ang = math.degrees((sh - el).angle(ha - el))
        up = (mw @ arm.pose.bones[CHEST].matrix).to_3x3().col[1].normalized()
        rec = dict(frame=fr, elbow_deg=round(ang, 2),
                   elbow_over_hand_m=round((el - ha).dot(up), 4),
                   extension_frac=round((ha - sh).length / (0.558763 * sc), 4),
                   hand_z=round(ha.z, 4),
                   sabre_vs_body=tri_overlap(sabre, body, (el, ha), rad),
                   sabre_vs_horse=tri_overlap(sabre, horse))
        rec["static_ok"] = bool(
            rec["sabre_vs_body"] == 0 and rec["sabre_vs_horse"] == 0
            and 90.0 <= ang <= 150.0 and rec["elbow_over_hand_m"] <= 0.10 * sc
            and rec["extension_frac"] <= 0.97)
        tried.append((rec, pose))
    order = sorted((t for t in tried if t[0]["static_ok"]),
                   key=lambda t: t[0]["hand_z"])
    picked = None
    for rec, pose in order:
        worst_h = worst_b = 0
        for k in sway_idx:
            set_pose(arm, compose(pose, k))
            mw = arm.matrix_world
            el = mw @ arm.pose.bones[R + "ForeArm"].head
            ha = mw @ arm.pose.bones[R + "Hand"].head
            worst_h = max(worst_h, tri_overlap(sabre, horse))
            worst_b = max(worst_b, tri_overlap(sabre, body, (el, ha), rad))
        rec["sway_sabre_vs_horse"] = worst_h
        rec["sway_sabre_vs_body"] = worst_b
        if worst_h == 0 and worst_b == 0:
            picked = rec
            break
    set_pose(arm, HIS)
    assert picked, ("no frame of %s gives a low carry that clears the animal "
                    "through the sway -- static survivors: %s"
                    % (act.name, [t[0] for t in order][:6]))
    return picked["frame"], dict(
        candidates=len(tried), static_survivors=len(order), step=3,
        sway_samples=len(sway_idx), picked=picked,
        rejected_for_sway=[r for r, _ in order
                           if r.get("sway_sabre_vs_horse", 0)
                           or r.get("sway_sabre_vs_body", 0)][:4],
        rejected_examples=[r for r, _ in tried if not r["static_ok"]][:4])


def cav_gates(arm, mrig, seat, body, horse, sabre, act, name, HIS, sc, C, log):
    rows = []

    def row(gate, ok, value, note=""):
        rows.append(dict(clip=name, gate=gate, **{"pass": bool(ok)},
                         value=value, note=note))

    f0, f1 = (int(round(v)) for v in act.frame_range)
    df = list(range(f0, f1 + 1))
    step = max(1, len(df) // 16)

    seat_err, elbow, anat, hisdelta = [], [], [], 0.0
    for f in df:
        set_pose(arm, HIS)
        play(arm, act)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        seat_err.append(C.seat_error_mm(arm, seat, sc))
        elbow.append(C.rein_elbow_deg(arm))
        for b, r in C.RIDING_POSE.items():
            hisdelta = max(hisdelta, max(abs(x - y) for x, y in
                                         zip(arm.pose.bones[b].rotation_quaternion,
                                             r["rotation_quaternion"])))
        M = arm.matrix_world
        g = lambda b: M @ arm.pose.bones["mixamorig:" + b].head
        hips, head = g("Hips"), g("Head")
        if not (head.z > hips.z and g("LeftFoot").z < hips.z and g("RightFoot").z < hips.z
                and g("LeftLeg").z < hips.z and g("RightLeg").z < hips.z):
            anat.append(f)
    play(arm, None)
    set_pose(arm, HIS)

    row("HIS bones untouched on every frame", hisdelta <= 1e-6,
        "worst |dq| %.3e over %d frames" % (hisdelta, len(df)),
        "Spine / LeftArm / LeftForeArm are mounted_riding_pose.json's "
        "`propagated_bones` -- his hand.  The layer writes only the bones he did "
        "NOT place.")
    row("rein elbow = his 125.2854 deg", max(abs(e - C.HIS_ELBOW) for e in elbow) <= 0.05,
        "%.4f .. %.4f deg" % (min(elbow), max(elbow)),
        "an angle is scale-invariant, so a 1.6256x figure keeps his number exactly")
    row("seat error", max(seat_err) < 1.0,
        "max %.6f mm (file as opened %.6f)" % (max(seat_err), seat_err[0]),
        "Hips and both leg chains are never written, so the BUTT cannot drift; "
        "law < 1.0 mm")
    row("anatomy: head up, knees and feet below hips", not anat,
        "%d bad frames %s" % (len(anat), anat[:4]))

    # torso: how far does the sway move his chest off his own placement?
    pitch = []
    for f in df[::step]:
        set_pose(arm, HIS)
        play(arm, act)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        v = (arm.matrix_world @ arm.pose.bones[CHEST].matrix).to_3x3().col[1]
        pitch.append(v.normalized())
    set_pose(arm, HIS)
    play(arm, None)
    bpy.context.view_layer.update()
    ref = (arm.matrix_world @ arm.pose.bones[CHEST].matrix).to_3x3().col[1].normalized()
    worst_chest = max(math.degrees(ref.angle(v)) for v in pitch)
    row("chest stays on his seated placement (<= 8 deg)", worst_chest <= 8.0,
        "max %.4f deg off the file's own chest direction" % worst_chest,
        "the sway is a DEVIATION from the source clip's own mean, so the mean "
        "pose is his exactly; this measures the breath, and 8 deg is the ceiling "
        "for 'subtle'")

    # the sabre against the animal and against him
    worst_h, worst_b, at = 0, 0, None
    for f in df[::step]:
        set_pose(arm, HIS)
        play(arm, act)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        seg = (mw @ arm.pose.bones[R + "ForeArm"].head,
               mw @ arm.pose.bones[R + "Hand"].head)
        nh = tri_overlap(sabre, horse)
        nb = tri_overlap(sabre, body, seg, 0.16 * sc)
        if nh > worst_h:
            worst_h, at = nh, f
        worst_b = max(worst_b, nb)
    play(arm, None)
    set_pose(arm, HIS)
    h_ceil = log.get("horse_ceiling", 0)
    b_ceil = log.get("torso_ceiling", 0)
    row("sabre vs the ANIMAL: no new intersection", worst_h <= h_ceil,
        "max %d tri pairs%s (ceiling %d)"
        % (worst_h, (" at f%d" % at) if at else "", h_ceil),
        "a 2.49 m blade on a 2.24 m horse.  A CARRY must be clean (ceiling 0); "
        "the STRIKE's ceiling is his own source beat at the same warped times, "
        "because the sweep across the animal is his choreography, not this "
        "layer's defect.  Sampled every %d frames." % step)
    row("sabre vs his own TORSO: no new intersection", worst_b <= b_ceil,
        "max %d tri pairs (ceiling %d)" % (worst_b, b_ceil),
        "holding-arm geometry excluded within 0.16 x scale of the elbow-to-hand "
        "segment.  A SHOULDERED blade rests ON the shoulder -- its ceiling is "
        "the same carry's own foot clip, which is this figure's shipping idle; "
        "a gate demanding zero there convicts his own approved pose.")

    # the elbow law on the carry arm
    over, ang, ext = [], [], []
    for f in df[::step]:
        set_pose(arm, HIS)
        play(arm, act)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        sh = mw @ arm.pose.bones[R + "Arm"].head
        el = mw @ arm.pose.bones[R + "ForeArm"].head
        ha = mw @ arm.pose.bones[R + "Hand"].head
        up = (mw @ arm.pose.bones[CHEST].matrix).to_3x3().col[1].normalized()
        over.append((el - ha).dot(up))
        ang.append(math.degrees((sh - el).angle(ha - el)))
        ext.append((ha - sh).length)
    play(arm, None)
    set_pose(arm, HIS)
    reach = 0.558763 * sc
    if log.get("kind") == "mounted carry":
        row("carry elbow: not above the hand (chest frame)", max(over) <= 0.10 * sc,
            "max %.4f m (ceiling %.4f)" % (max(over), 0.10 * sc))
        if log.get("shouldered"):
            # A SHOULDERED ARM IS FOLDED, and that is the pose, not a defect.
            # The 90-150 band is written for a REACHING arm; his own signed
            # shouldered carry measures 45.6 deg and is the shipping foot idle.
            # What is gated instead is that the arm chain is HIS, bit for bit.
            row("shouldered arm chain is the donor's, bit for bit",
                log.get("arm_chain_max_dq", 0.0) <= 1e-9,
                "worst |dq| %.3e over %d bones vs %s"
                % (log.get("arm_chain_max_dq", 0.0), len(WEAPON_ARM),
                   log.get("src_arm")),
                "elbow reads %.2f deg, which is the fold of his own shouldered "
                "carry -- the 90-150 band is for a reaching arm" % min(ang))
        else:
            row("carry elbow: bend inside 90-150 deg",
                90.0 <= min(ang) and max(ang) <= 150.0,
                "%.2f .. %.2f deg" % (min(ang), max(ang)))
    row("sabre arm extension < 0.97 of reach", max(ext) <= 0.97 * reach,
        "max %.4f m = %.4f of reach %.4f m" % (max(ext), max(ext) / reach, reach))

    if log.get("looping"):
        pa = sample(arm, act, [float(f0), float(f1)], base=HIS)
        seam = 0.0
        for bn in pa[0]:
            d = math.degrees(pa[0][bn][0].rotation_difference(pa[1][bn][0]).angle)
            seam = max(seam, min(d, 360 - d))
        row("loop seam: worst bone, last vs first", seam <= 0.15,
            "%.5f deg" % seam,
            "inherited from HE_sword_idle's own 0.088 deg seam through a "
            "deviation composition, which preserves it")
        log["loop_seam_deg"] = round(seam, 5)
    return rows


# =================================================================== output ===
def summarise(report):
    bad = [g for g in report["gates"] if not g["pass"]]
    print("\nGATES: %d rows, %d FAIL" % (len(report["gates"]), len(bad)))
    for g in report["gates"]:
        print("   %-4s %-26s %-46s %s" % ("PASS" if g["pass"] else "FAIL",
                                          g["clip"], g["gate"], g["value"]))
    report["gate_summary"] = dict(rows=len(report["gates"]), fails=len(bad),
                                  failing=[(g["clip"], g["gate"], g["value"])
                                           for g in bad])


def merge_report(key, report):
    old = {}
    if os.path.exists(REPORT):
        try:
            old = json.load(open(REPORT))
        except Exception:                                             # noqa: BLE001
            old = {}
    old["tool"] = "tools/blender/units/tegnar/build_tegnar_personality.py"
    old["ruling"] = ("Caleb 2026-08-25: Tegnar are 'very similar to the orcs but "
                     "much larger and also excellent with horsemenship' -- the orc "
                     "POWER treatment without the orc hunch or war cry, and "
                     "confident one-handed horsemanship mounted.")
    old[key] = report
    tot = dict(rows=0, fails=0)
    for k in ("build", "cavalry"):
        r = old.get(k)
        if isinstance(r, dict) and "gate_summary" in r:
            tot["rows"] += r["gate_summary"]["rows"]
            tot["fails"] += r["gate_summary"]["fails"]
    old["summary"] = tot
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    json.dump(old, open(REPORT, "w"), indent=1)
    print("[report]", REPORT)


if __name__ == "__main__":
    if CAV_MODE:
        main_cav()
    else:
        build_foot()
