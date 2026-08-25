"""THE UNDEAD PERSONALITY LAYER -- Caleb's recipe, 2026-08-24, built as DERIVED
copies over an IMMUTABLE human library.

    blender -b --factory-startup --python build_undead_personality.py
    blender -b --factory-startup --python build_undead_personality.py -- cav

HIS RECIPE, in his words:
  1. LOCOMOTION -- "mix zombie animations into how the undead walk ... add the
     undead shambles", "but keep the arms and upper torso like the human
     empires", "slow them down".  So: LEGS AND PELVIS from RECON's zombie
     clips, CARRIAGE from the human clip, whole thing retimed slower.
  2. WEAPONS -- undead "carry their weapons with more weight ... swings and
     attacks a bit more clumsy".  Retime only: laborious windup, dragging
     follow-through, then an overshoot that settles.  THE ARCS STAY HIS.

THE IMMUTABLE-LIBRARY LAW (his amendment, same day: "dont break any of the
animations! the human empire animations should be treated as truth").  Nothing
in `human_empire_units.blend` is opened for writing by this script -- the human
sources are APPENDED (a read), used, and REMOVED again, and the run finishes by
re-hashing the human blend against its hash at the start.  Every product is a
new `UD_*` action inside the undead blend.

WHY NO RETARGET.  Measured, not assumed: RECON's `PSXRig`, BP's
`PSXRig_skeleton/_barrowward/_revenant/_vespera` and BP's human rigs all carry
the SAME 41 bone names and their `matrix_local` rest matrices differ by
EXACTLY 0.  An action binds by bone name, so a zombie clip and a human clip are
sampleable on one rig with no bone map and no bake.

------------------------------------------------------------------ THE SPLICE
Boundary, and who owns what (a hips fight reads as a broken spine, so this is
stated rather than left to emerge):

  ZOMBIE owns the whole pelvis and everything below it -- `Hips` ROTATION AND
  LOCATION, both legs, both feet, both toes.  Taking the pelvis whole is what
  keeps foot contact: the derived feet are the zombie's feet on the zombie's
  pelvis, bit-for-bit, so the splice cannot introduce skate.  Splitting hips
  rotation off to the human would swing the entire leg assembly by the
  difference -- measured 22.2 deg of mean hips rotation between the two walks,
  which on a 0.9 m leg is ~0.34 m of foot displacement.  That is the failure
  this ownership rule exists to prevent.

  HUMAN owns the carriage.  `Neck`, `Head`, both arms, both hands and every
  finger get the human clip's `matrix_basis` VERBATIM.  The three spine joints
  are the ADAPTER: they carry the human's own local channels PLUS an equal
  third each of the correction that puts `Spine2` (the chest) at exactly the
  ARMATURE-SPACE ROTATION it has in the human clip.  So the chest, and
  therefore every bone hanging off it, points where the human's points -- which
  is the strongest available reading of "keep the arms and upper torso like the
  human empires" -- while the lumbar bend is spread over three joints instead
  of kinking one.

  PHASE.  The zombie cycle is sampled with a cyclic offset chosen so its
  left-foot-forward event lands on the human clip's left-foot-forward event.
  Without it the human's arm swing would be ipsilateral to the zombie's legs --
  a man swinging the arm on the same side as the leading leg.

  TRAVEL.  RECON's zombie locomotion clips are ALREADY in place: measured net
  hips drift 0.000 m on `zombie_walk` and `zombie_run`.  So unlike
  `import_recon_anims.strip_root_motion`, which FLATTENS the human clips'
  travelling axis, this script pins NOTHING -- flattening a curve that carries
  the pelvis's fore-aft surge would slide the stance foot by the surge.  The
  zero-drift assumption is ASSERTED per clip, not trusted.

--------------------------------------------------------------- THE DEPSGRAPH
TRAP PAID FOR IN THIS BUILD: an appended armature arrives with
`hide_viewport=True`, which takes it OUT of the depsgraph.  The action assigns,
the slot binds, `fcurve.evaluate()` returns the right numbers -- and every pose
bone reads dead rest.  Un-hide before sampling anything.
"""
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
UD = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\undead_army\undead_cavalry_skeleton.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
RECON = r"C:\Users\caleb\RECONgame\assets\shared\anim_library.blend"
REPORT = os.path.join(ROOT, r"production\undead_personality_report.json")

bpy.context.preferences.filepaths.save_version = 0          # no .blend backups

RIG = "PSXRig_skeleton"
BODY = "ud_skeleton_body"
SWORD = "ud_skeleton_sword"

# ---------------------------------------------------------------- bone sets
HIPS = "mixamorig:Hips"
LOWER = [HIPS,
         "mixamorig:LeftUpLeg", "mixamorig:LeftLeg", "mixamorig:LeftFoot",
         "mixamorig:LeftToeBase", "mixamorig:LeftToe_End",
         "mixamorig:RightUpLeg", "mixamorig:RightLeg", "mixamorig:RightFoot",
         "mixamorig:RightToeBase", "mixamorig:RightToe_End"]
SPINE_CHAIN = ["mixamorig:Spine", "mixamorig:Spine1", "mixamorig:Spine2"]
CHEST = "mixamorig:Spine2"

# ------------------------------------------------------- the retime numbers
WALK_RETIME = 1.50      # his "slow them down" on the shamble
RUN_RETIME = 1.25       # a lumbering charge, not a slow-motion sprint
IDLE_RETIME = 1.25      # heavier stance; keeps the VAT frame count sane
ATTACK_RETIME = 1.40    # the clumsy swing
HOLD_RETIME = 1.35      # primes, blocks, turns -- tempo only

WINDUP_SHIFT = 0.10     # push the strike 10% of the clip later = laborious windup
WIND_EXP = 1.55         # <1 fast start; >1 slow start accelerating into the strike
REC_EXP = 1.55          # dragging follow-through
FOREARM_OVERSHOOT_DEG = 8.0
ARM_OVERSHOOT_DEG = 4.0

#: (out, human source, zombie source, retime, kind)
#: kind: shamble | clumsy | slow | verbatim
RECIPES = [
    # ---- 1. LOCOMOTION: zombie legs, human carriage, slowed -----------------
    ("UD_sword_walk",     "HE_sword_walk",     "zombie_walk", WALK_RETIME, "shamble"),
    ("UD_unarmed_walk",   "HE_unarmed_walk",   "zombie_walk", WALK_RETIME, "shamble"),
    ("UD_sword_run",      "HE_sword_run",      "zombie_run",  RUN_RETIME,  "shamble"),
    ("UD_unarmed_run",    "HE_unarmed_run",    "zombie_run",  RUN_RETIME,  "shamble"),
    # ---- 2. WEAPONS: clumsy weight -- retime + overshoot, arcs untouched ----
    ("UD_sword_attack",   "HE_sword_attack",   None, ATTACK_RETIME, "clumsy"),
    ("UD_sword_attack_b", "HE_sword_attack_b", None, ATTACK_RETIME, "clumsy"),
    ("UD_sword_attack_c", "HE_sword_attack_c", None, ATTACK_RETIME, "clumsy"),
    ("UD_sword_attack_d", "HE_sword_attack_d", None, ATTACK_RETIME, "clumsy"),
    ("UD_sword_attack_e", "HE_sword_attack_e", None, ATTACK_RETIME, "clumsy"),
    ("UD_attack_sword",   "HE_attack_sword",   None, ATTACK_RETIME, "clumsy"),
    # ---- tempo only: a heavier stance, a slower brace ----------------------
    ("UD_sword_idle",     "HE_sword_idle",     None, IDLE_RETIME, "slow"),
    ("UD_unarmed_idle",   "HE_unarmed_idle",   None, IDLE_RETIME, "slow"),
    ("UD_idle",           "HE_idle",           None, IDLE_RETIME, "slow"),
    ("UD_sword_prime",    "HE_sword_prime",    None, HOLD_RETIME, "slow"),
    ("UD_sword_block",    "HE_sword_block",    None, HOLD_RETIME, "slow"),
    ("UD_turn_left",      "HE_turn_left",      None, HOLD_RETIME, "slow"),
    ("UD_turn_right",     "HE_turn_right",     None, HOLD_RETIME, "slow"),
    # ---- death and hit stay as he made them --------------------------------
    # A collapse has no windup to labour over and no follow-through to drag;
    # slowing a death also holds a body upright in the way of the corpse field.
    ("UD_death_front",    "HE_death_front",    None, 1.0, "verbatim"),
    ("UD_death_back",     "HE_death_back",     None, 1.0, "verbatim"),
    ("UD_death_left",     "HE_death_left",     None, 1.0, "verbatim"),
    ("UD_death_right",    "HE_death_right",    None, 1.0, "verbatim"),
    ("UD_sword_death",    "HE_sword_death",    None, 1.0, "verbatim"),
    ("UD_hit_react",      "HE_hit_react",      None, 1.0, "verbatim"),
]

LOOPING = {"UD_sword_walk", "UD_unarmed_walk", "UD_sword_run", "UD_unarmed_run",
           "UD_sword_idle", "UD_unarmed_idle", "UD_idle"}


# =========================================================== small utilities
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def assign(arm, act):
    """Blender 5 actions are SLOTTED: the action alone is a silent no-op."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        slots = list(getattr(act, "slots", []) or [])
        if slots:
            ad.action_slot = slots[0]


def fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                for fc in cb.fcurves:
                    yield fc


def zero_pose(arm):
    """Clearing an action does NOT clear the pose."""
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def append_actions(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.actions]
        assert not missing, "%s: missing actions %s" % (blend, missing)
        dst.actions = list(names)
    return {a.name: a for a in dst.actions}


def sample_source(arm, act, times):
    """matrix_basis for every bone plus armature-space chest rotation, at each
    (possibly fractional) source frame."""
    assign(arm, act)
    out = []
    for t in times:
        fi = int(math.floor(t))
        bpy.context.scene.frame_set(fi, subframe=float(t - fi))
        bpy.context.view_layer.update()
        pose = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
        chest = arm.pose.bones[CHEST].matrix.to_quaternion()
        out.append((pose, chest))
    arm.animation_data.action = None
    zero_pose(arm)
    return out


def rig_axes(arm):
    """Forward and up, MEASURED off the rest pose, in ARMATURE space.

    THIS COST A REBUILD.  A pose bone's `head` is in ARMATURE space, and on this
    Mixamo-descended rig armature space is Y-UP / +Z-FORWARD while the armature
    OBJECT carries a quarter turn that makes the world Z-up.  Dotting a pose
    bone against a world axis therefore measures the wrong thing silently: the
    first build's phase datum picked the frame the toe was LOWEST, not the frame
    it was furthest FORWARD, and every number it printed looked plausible.
    Read the axes off the skeleton instead of naming them:
      up      = Head above Hips
      forward = the toe ahead of its own ankle, with the up component removed
    """
    b = arm.data.bones
    up = (b["mixamorig:Head"].head_local - b[HIPS].head_local).normalized()
    f = b["mixamorig:LeftToeBase"].head_local - b["mixamorig:LeftFoot"].head_local
    f = (f - up * f.dot(up)).normalized()
    return f, up


def foot_phase(arm, act, fwd):
    """Cycle phase [0,1) at which the LEFT toe is furthest forward of the hips."""
    assign(arm, act)
    f0, f1 = (int(round(v)) for v in act.frame_range)
    best, bi = -1e9, f0
    for fr in range(f0, f1 + 1):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        d = (arm.pose.bones["mixamorig:LeftToeBase"].head
             - arm.pose.bones[HIPS].head).dot(fwd)
        if d > best:
            best, bi = d, fr
    arm.animation_data.action = None
    zero_pose(arm)
    return (bi - f0) / float(max(1, f1 - f0))


def net_drift(arm, act):
    assign(arm, act)
    f0, f1 = (int(round(v)) for v in act.frame_range)
    p = []
    for fr in (f0, f1):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        p.append(arm.pose.bones[HIPS].head.copy())
    arm.animation_data.action = None
    zero_pose(arm)
    return (p[1] - p[0]).length


def rotate_about_head(arm, bone, q_world):
    """Rotate a pose bone by `q_world` (armature space) about its own head."""
    pb = arm.pose.bones[bone]
    m = pb.matrix.copy()
    piv = m.translation.copy()
    m2 = (Matrix.Translation(piv) @ q_world.to_matrix().to_4x4()
          @ Matrix.Translation(-piv) @ m)
    pb.matrix = m2
    bpy.context.view_layer.update()


def write_action(arm, name, poses, key_scale=False):
    """One action, every bone keyed on location AND rotation_quaternion, every
    frame.  Keying only the root is how a clip comes to depend on unkeyed pose
    state and dies in a clean file."""
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    arm.animation_data.action = None
    zero_pose(arm)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True                # zero-user datablocks are not saved
    assign(arm, act)
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    for j, pose in enumerate(poses):
        fr = j + 1
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.matrix_basis = pose[pb.name]
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=fr)
            pb.keyframe_insert("location", frame=fr)
            if key_scale:
                # The mounted rider clip carries SCALE channels.  matrix_basis
                # already holds the scale, so not keying it would leave the clip
                # depending on unkeyed pose state -- dead in a clean file.
                pb.keyframe_insert("scale", frame=fr)
    arm.animation_data.action = None
    zero_pose(arm)
    return act


# ================================================================ the warps
def uniform_times(f0, f1, m):
    return [f0 + (f1 - f0) * (j / float(m - 1)) for j in range(m)]


def clumsy_times(f0, f1, m, p):
    """Non-uniform reparameterisation.  Monotonic, endpoints exact, so the
    POSE PATH -- his arc -- is untouched; only the speed along it changes."""
    q = min(0.88, p + WINDUP_SHIFT)
    q = max(q, 0.12)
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


def _overshoot_shape():
    """(1-t)e^{-2.5t} sin(2.5 pi t): zero at both ends, one clear overshoot
    lobe, a small undershoot, then settled."""
    def w(t):
        return (1.0 - t) * math.exp(-2.5 * t) * math.sin(2.5 * math.pi * t)
    peak = max(abs(w(i / 400.0)) for i in range(401)) or 1.0
    return w, peak


W_SHAPE, W_PEAK = _overshoot_shape()


# ============================================================ clip builders
def build_shamble(arm, out_name, h_act, z_act, retime, log):
    hf0, hf1 = (int(round(v)) for v in h_act.frame_range)
    zf0, zf1 = (int(round(v)) for v in z_act.frame_range)
    n = hf1 - hf0 + 1
    m = int(round(n * retime))

    drift = net_drift(arm, z_act)
    assert drift < 0.005, ("%s: zombie source %s drifts %.4f m -- it is not an "
                           "in-place clip and would need a root pin"
                           % (out_name, z_act.name, drift))

    fwd, _up = rig_axes(arm)
    ph_h = foot_phase(arm, h_act, fwd)
    ph_z = foot_phase(arm, z_act, fwd)
    phi = (ph_h - ph_z) % 1.0            # shift applied to the zombie's phase

    h_times = uniform_times(hf0, hf1, m)
    z_times = []
    for j in range(m):
        u = j / float(m - 1)
        uz = (u - phi) % 1.0
        z_times.append(zf0 + (zf1 - zf0) * uz)

    h_s = sample_source(arm, h_act, h_times)
    z_s = sample_source(arm, z_act, z_times)

    poses, adapters = [], []
    for j in range(m):
        h_pose, h_chest = h_s[j]
        z_pose, _ = z_s[j]
        zero_pose(arm)
        for b in arm.pose.bones:
            b.rotation_mode = 'QUATERNION'
            b.matrix_basis = (z_pose if b.name in LOWER else h_pose)[b.name]
        bpy.context.view_layer.update()
        # total correction that puts the chest back on the human's world rotation
        cur = arm.pose.bones[CHEST].matrix.to_quaternion()
        A = h_chest @ cur.inverted()
        A.normalize()
        third = Quaternion().slerp(A, 1.0 / 3.0)
        for b in SPINE_CHAIN:
            rotate_about_head(arm, b, third)
        err = math.degrees(arm.pose.bones[CHEST].matrix.to_quaternion()
                           .rotation_difference(h_chest).angle)
        adapters.append((math.degrees(A.angle), err))
        poses.append({b.name: b.matrix_basis.copy() for b in arm.pose.bones})

    write_action(arm, out_name, poses)
    log.update(dict(kind="shamble", human_src=h_act.name, zombie_src=z_act.name,
                    src_frames=n, out_frames=m, retime=retime,
                    human_left_fwd_phase=ph_h,
                    zombie_left_fwd_phase=ph_z,
                    # FULL PRECISION, deliberately.  The verifier rebuilds the
                    # warped sample times from these numbers to prove
                    # provenance; rounding them to 4 places moved the samples
                    # by ~0.006 of a source frame and put a 5e-4 "divergence"
                    # into a clip that is in fact bit-faithful.
                    phase_shift=phi,
                    zombie_net_drift_m=round(drift, 6),
                    forward_axis_armature_space=[round(v, 4) for v in fwd],
                    spine_adapter_deg_max=round(max(a for a, _ in adapters), 3),
                    spine_adapter_deg_mean=round(
                        sum(a for a, _ in adapters) / len(adapters), 3),
                    chest_world_err_deg_max=round(max(e for _, e in adapters), 6)))
    return m


def build_retimed(arm, out_name, h_act, retime, kind, log):
    f0, f1 = (int(round(v)) for v in h_act.frame_range)
    n = f1 - f0 + 1
    m = max(2, int(round(n * retime)))
    strike_phase = q = None
    if kind == "clumsy":
        strike_phase = strike_of(arm, h_act)
        times, q = clumsy_times(f0, f1, m, strike_phase)
    else:
        times = uniform_times(f0, f1, m)

    samples = sample_source(arm, h_act, times)
    poses = [dict(p) for p, _ in samples]

    ov = None
    if kind == "clumsy":
        ov = apply_overshoot(arm, poses, h_act, strike_phase, q, m)

    write_action(arm, out_name, poses)
    log.update(dict(kind=kind, human_src=h_act.name, zombie_src=None,
                    src_frames=n, out_frames=m, retime=retime))
    if kind == "clumsy":
        log.update(dict(strike_phase_src=strike_phase,     # full precision: see above
                        strike_phase_out=q, overshoot=ov))
    return m


def strike_of(arm, act):
    """Phase of the fastest right-hand frame -- the beat of the swing."""
    assign(arm, act)
    f0, f1 = (int(round(v)) for v in act.frame_range)
    pts = []
    for fr in range(f0, f1 + 1):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        pts.append(arm.pose.bones["mixamorig:RightHand"].head.copy())
    arm.animation_data.action = None
    zero_pose(arm)
    if len(pts) < 3:
        return 0.5
    spd = [(pts[i] - pts[i - 1]).length for i in range(1, len(pts))]
    i = max(range(len(spd)), key=lambda k: spd[k]) + 1
    return i / float(max(1, f1 - f0))


def arm_metrics(arm, poses, w_up, w_fwd):
    """Elbow height over the hand, arm extension, hand-behind-chest count."""
    eh, ex, beh = -1e9, 0.0, 0
    W = arm.matrix_world
    for pose in poses:
        for b in arm.pose.bones:
            b.rotation_mode = 'QUATERNION'
            b.matrix_basis = pose[b.name]
        bpy.context.view_layer.update()
        pb = arm.pose.bones
        el = W @ pb["mixamorig:RightForeArm"].head
        ha = W @ pb["mixamorig:RightHand"].head
        sh = W @ pb["mixamorig:RightArm"].head
        ch = W @ pb[CHEST].head
        eh = max(eh, (el - ha).dot(w_up))
        ex = max(ex, (ha - sh).length)
        if (ha - ch).dot(w_fwd) < -0.02:
            beh += 1
    zero_pose(arm)
    return eh, ex, beh


def apply_overshoot(arm, poses, h_act, p, q, m):
    """After the beat, let the weight of the weapon carry the arm PAST the
    finish and settle back.  Applied about the axis the swing itself turned on,
    so it continues his arc rather than inventing a new direction.

    COST THE ELBOW, NOT JUST THE HAND.  The amplitude is not a constant -- it is
    SEARCHED DOWN until the overshot arm does not put the elbow higher, the arm
    straighter, or the hand further behind the chest than HIS OWN CLIP already
    does at the same warped times.  The first build shipped without this and
    `HE_sword_attack_c` came back with the elbow 18 mm above his figure."""
    # swing axis: how RightForeArm turned, in armature space, across the strike
    assign(arm, h_act)
    f0, f1 = (int(round(v)) for v in h_act.frame_range)
    fs = f0 + p * (f1 - f0)
    axes = {}
    for bone in ("mixamorig:RightArm", "mixamorig:RightForeArm"):
        qs = []
        for t in (max(f0, fs - 2.0), min(f1, fs + 2.0)):
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            qs.append(arm.pose.bones[bone].matrix.to_quaternion())
        d = qs[1] @ qs[0].inverted()
        d.normalize()
        ax = Vector(d.axis)
        axes[bone] = ax.normalized() if ax.length > 1e-6 else Vector((0, 0, 1))
    arm.animation_data.action = None
    zero_pose(arm)

    fwd, up = rig_axes(arm)
    R = arm.matrix_world.to_3x3()
    w_up, w_fwd = (R @ up).normalized(), (R @ fwd).normalized()
    base_eh, base_ex, base_beh = arm_metrics(arm, poses, w_up, w_fwd)

    def overshot(scale):
        out = [dict(p) for p in poses]
        peak = 0.0
        for j in range(m):
            u = j / float(m - 1)
            if u <= q:
                continue
            tau = (u - q) / (1.0 - q)
            w = (W_SHAPE(tau) / W_PEAK) * scale
            if abs(w) < 1e-4:
                continue
            peak = max(peak, abs(w))
            zero_pose(arm)
            for b in arm.pose.bones:
                b.rotation_mode = 'QUATERNION'
                b.matrix_basis = out[j][b.name]
            bpy.context.view_layer.update()
            for bone, a_deg in (("mixamorig:RightArm", ARM_OVERSHOOT_DEG),
                                ("mixamorig:RightForeArm", FOREARM_OVERSHOOT_DEG)):
                rotate_about_head(arm, bone,
                                  Quaternion(axes[bone], math.radians(a_deg * w)))
            for b in arm.pose.bones:
                out[j][b.name] = b.matrix_basis.copy()
        zero_pose(arm)
        return out, peak

    chosen, tried = None, []
    for scale in (1.0, 0.85, 0.7, 0.55, 0.4, 0.25, 0.0):
        cand, peak = overshot(scale)
        eh, ex, beh = arm_metrics(arm, cand, w_up, w_fwd)
        tried.append(dict(scale=scale, elbow_over_hand_m=round(eh, 4),
                          extension_m=round(ex, 4), hand_behind=beh))
        if (eh <= base_eh + 0.010 and ex <= base_ex + 0.003 and beh <= base_beh):
            chosen = (scale, cand, peak, eh, ex, beh)
            break
    assert chosen, "overshoot could not be reduced to clear the elbow gate"
    scale, cand, peak, eh, ex, beh = chosen
    for j in range(m):
        poses[j] = cand[j]
    return dict(window_start_phase=round(q, 4),
                arm_deg=round(ARM_OVERSHOOT_DEG * scale, 3),
                forearm_deg=round(FOREARM_OVERSHOOT_DEG * scale, 3),
                amplitude_scale=scale, shape_peak_fraction=round(peak, 4),
                elbow_over_hand_m=round(eh, 4),
                elbow_over_hand_human_m=round(base_eh, 4),
                extension_m=round(ex, 4), extension_human_m=round(base_ex, 4),
                hand_behind_chest_frames=beh,
                search=tried,
                axis_arm=[round(v, 4) for v in axes["mixamorig:RightArm"]],
                axis_forearm=[round(v, 4) for v in axes["mixamorig:RightForeArm"]])


# ==================================================================== driver
def main():
    he_hash_before = sha(HE)
    recon_hash_before = sha(RECON)

    bpy.ops.wm.open_mainfile(filepath=UD)
    objs_before = sorted(o.name for o in bpy.data.objects)

    # THE LAW: delete the tool's own actions before rebuilding, or a re-author
    # is silently ignored.
    for name, *_ in RECIPES:
        if name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[name])

    arm = bpy.data.objects[RIG]
    was_hidden = (arm.hide_viewport, arm.hide_render)
    arm.hide_viewport = False           # or nothing evaluates -- see header
    arm.hide_render = False
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    zero_pose(arm)

    he_names = sorted({r[1] for r in RECIPES})
    z_names = sorted({r[2] for r in RECIPES if r[2]})
    he_acts = append_actions(HE, he_names)
    z_acts = append_actions(RECON, z_names)
    for a in list(he_acts.values()) + list(z_acts.values()):
        a.use_fake_user = False          # temporary; removed before save

    report = {"clips": {}, "config": dict(
        walk_retime=WALK_RETIME, run_retime=RUN_RETIME, idle_retime=IDLE_RETIME,
        attack_retime=ATTACK_RETIME, hold_retime=HOLD_RETIME,
        windup_shift=WINDUP_SHIFT, wind_exp=WIND_EXP, rec_exp=REC_EXP,
        arm_overshoot_deg=ARM_OVERSHOOT_DEG,
        forearm_overshoot_deg=FOREARM_OVERSHOOT_DEG)}

    for out_name, h_name, z_name, retime, kind in RECIPES:
        log = {}
        if kind == "shamble":
            m = build_shamble(arm, out_name, he_acts[h_name], z_acts[z_name],
                              retime, log)
        else:
            m = build_retimed(arm, out_name, he_acts[h_name], retime, kind, log)
        log["looping"] = out_name in LOOPING
        report["clips"][out_name] = log
        print("  %-20s %-8s <- %-20s %s%3d -> %3d frames"
              % (out_name, kind, h_name,
                 ("+ %-13s " % z_name) if z_name else " " * 16,
                 log["src_frames"], m))

    # ---- sweep the temporaries; the export gate reads the blend's OWN set ----
    for a in list(he_acts.values()) + list(z_acts.values()):
        if a.name in bpy.data.actions:
            bpy.data.actions.remove(a)
    strays = sorted(a.name for a in bpy.data.actions
                    if not a.name.startswith("UD_"))
    assert not strays, "source actions left behind in the undead blend: %s" % strays
    objs_after = sorted(o.name for o in bpy.data.objects)
    new_objs = sorted(set(objs_after) - set(objs_before))
    assert not new_objs, "append dragged objects in: %s" % new_objs

    zero_pose(arm)
    arm.animation_data.action = None
    arm.hide_viewport, arm.hide_render = was_hidden      # leave the file as found
    bpy.context.scene.frame_set(1)

    bpy.ops.wm.save_as_mainfile(filepath=UD, compress=True)
    print("[saved] %s  (%d UD_* actions)" % (UD, len(report["clips"])))

    assert sha(HE) == he_hash_before, "THE HUMAN BLEND WAS MODIFIED"
    assert sha(RECON) == recon_hash_before, "THE RECON LIBRARY WAS MODIFIED"
    report["immutable_sources"] = {
        "human_empire_units.blend": he_hash_before[:16] + " unchanged",
        "anim_library.blend": recon_hash_before[:16] + " unchanged"}

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    old = {}
    if os.path.exists(REPORT):
        try:
            old = json.load(open(REPORT))
        except Exception:
            old = {}
    old["build"] = report
    json.dump(old, open(REPORT, "w"), indent=1)
    print("[report]", REPORT)


RIDER_SRC = "CAV_BEAT_undead_skeleton_rider"
RIDER_OUT = "UD_CAV_BEAT_undead_skeleton_rider"


def main_cav():
    """The mounted beat gets the CLUMSY WEIGHT and nothing else.

    The locomotion layer does not apply: a rider's legs are wrapped round a
    barrel, and the shamble lives entirely in the legs.  What does apply is the
    weight of the weapon -- so `CAV_BEAT_*` gets the same non-uniform retime and
    the same elbow-costed overshoot the foot swings get.

    THE SEAT SURVIVES BY CONSTRUCTION, and is measured anyway.  The rider
    armature is BONE-PARENTED to the horse's `Back`, so the mount carries him;
    a reparameterisation of the rider's own channels samples the same poses at
    different times and cannot move his butt off the marker.  The overshoot
    touches only `RightArm`/`RightForeArm`.  Both claims are checked against
    `cavalry_lib.seat_error_mm` over the source and the derived clip.
    """
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cavalry_lib as C

    bpy.ops.wm.open_mainfile(filepath=CAV)
    if RIDER_OUT in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[RIDER_OUT])

    arm = bpy.data.objects[RIG]
    seat = bpy.data.objects["SEAT"]
    scale = arm.scale.x
    arm.hide_viewport = False
    arm.hide_render = False
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()

    src = bpy.data.actions[RIDER_SRC]
    f0, f1 = (int(round(v)) for v in src.frame_range)
    n = f1 - f0 + 1
    m = int(round(n * ATTACK_RETIME))

    def seat_trace(act, times):
        assign(arm, act)
        out = []
        for t in times:
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            out.append(C.seat_error_mm(arm, seat, scale))
        arm.animation_data.action = None
        zero_pose(arm)
        return out

    p = strike_of(arm, src)
    times, q = clumsy_times(f0, f1, m, p)
    base_seat = seat_trace(src, times)

    poses = [dict(pose) for pose, _ in sample_source(arm, src, times)]
    ov = apply_overshoot(arm, poses, src, p, q, m)
    write_action(arm, RIDER_OUT, poses, key_scale=True)

    got_seat = seat_trace(bpy.data.actions[RIDER_OUT],
                          [float(j + 1) for j in range(m)])
    full_src = seat_trace(src, [float(f) for f in range(f0, f1 + 1)])
    worst = max(abs(a - b) for a, b in zip(base_seat, got_seat))

    log = dict(kind="clumsy_mounted", src=RIDER_SRC, src_frames=n, out_frames=m,
               retime=ATTACK_RETIME, strike_phase_src=p, strike_phase_out=q,
               overshoot=ov, scale=scale,
               seat_err_src_max_mm=max(full_src),
               seat_err_out_max_mm=max(got_seat),
               seat_err_vs_source_worst_mm=worst)
    print("  %-34s <- %-30s %3d -> %3d frames" % (RIDER_OUT, RIDER_SRC, n, m))
    print("     seat error: source max %.4f mm  derived max %.4f mm  "
          "worst per-sample difference %.6f mm"
          % (max(full_src), max(got_seat), worst))
    assert worst < 0.05, "the retime moved the rider off the seat by %.4f mm" % worst

    zero_pose(arm)
    arm.animation_data.action = None
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=CAV, compress=True)
    print("[saved]", CAV)

    old = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    old["cavalry"] = log
    json.dump(old, open(REPORT, "w"), indent=1)


if __name__ == "__main__":
    if "cav" in sys.argv:
        main_cav()
    else:
        main()
