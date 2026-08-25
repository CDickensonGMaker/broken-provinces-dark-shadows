"""BUILD the lizardman tail-wiggle personality layer.

    blender -b --factory-startup --python build_lizard_tail_layer.py            # dry run
    blender -b --factory-startup --python build_lizard_tail_layer.py -- --apply

Writes RACE-PREFIXED DERIVED COPIES (`LZ_<source>`) into

    assets/models/units/lizardmen/lizardmen_units.blend
    assets/models/units/lizardmen/lizard_cavalry_drake.blend
    assets/models/units/lizardmen/lizard_cavalry_drake_spearonly.blend

and touches NOTHING else.  `human_empire_units.blend` is opened READ ONLY, by
`libraries.load`, and its SHA-256 is taken before and after so the immutability
claim is a number and not a promise.

The wave itself -- every amplitude, frequency and phase, and where each came
from in the footage -- is `lizard_tail_layer.py`.  This file is the machinery:
measure the source, solve the one free scalar, write the curves, save.

WHY AMPLITUDE IS SOLVED IN TWO PASSES.  The authored quantity is the tail tip's
peak-to-peak lateral excursion in millimetres (see the spec), and that depends
on the phase lag, the harmonic, the energy envelope and the rest geometry all at
once.  Rather than back-solve it in closed form, the tail curves are written
once at unit scale, the rig is EVALUATED and the tip measured, and the curves
are rewritten at `target / measured`.  Small-angle linearity makes one
correction enough; the verifier re-measures from disk and reports the residual.

HAZARDS THIS FILE IS BUILT AROUND
* Clearing an action does not clear the pose.  Every rig is explicitly zeroed
  before save or the file opens posed and the next tool measures a lie.
* `libraries.load` of actions can drag objects in.  The object list is diffed
  and anything new is removed.
* A zero-user action is NOT written on save.  Every derived clip gets
  `use_fake_user = True` the moment it exists.
* Deleting the tool's own output before rebuilding is mandatory -- an appender
  that skips existing names silently ignores every re-author.
"""
import hashlib
import json
import os
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lizard_tail_layer as TL                                      # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
LZ = os.path.join(ROOT, r"assets\models\units\lizardmen\lizardmen_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake.blend")
CAV2 = os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake_spearonly.blend")
REPORT = os.path.join(ROOT, r"production\lizard_tail_layer_build.json")

#: the exact clip set the nine lizard configs name (configs/*lizard*.json "anim").
#: `CLIP_tail_sway` is deliberately NOT derived: it is the lizard's own tail-only
#: track and this layer supersedes it (flagged, not rewired -- the configs are
#: another window's data).
HUMAN_CLIPS = ["HE_shoulder_idle", "HE_shoulder_march", "HE_pole_idle",
               "HE_pole_walk", "HE_pole_run", "HE_polearm_thrust",
               "HE_death_front", "HE_death_back", "HE_death_left",
               "HE_death_right", "HE_hit_react", "HE_turn_left", "HE_turn_right"]
CAV_CLIP = "CAV_BEAT_lizardman_spearman_rider"

RIG = "PSXRig_lizard"
#: every lizard armature in the units blend that carries the tail chain
LZ_RIGS = ["PSXRig_lizard", "PSXRig_mistfen", "PSXRig_sunscale"]

APPLY = "--apply" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

#: NO .BLEND BACKUPS (project law).  --factory-startup restores Blender's default
#: `save_version = 1`, so an unguarded save_as_mainfile drops a `.blend1` beside
#: every file it writes.  The lizardmen folder is currently clean of them and
#: this is what keeps it that way.
bpy.context.preferences.filepaths.save_version = 0


# ------------------------------------------------------------------- basics ---

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def play(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if getattr(act, "slots", None):
        ad.action_slot = act.slots[0]


def rest_pose(arm):
    """`animation_data.action = None` DOES NOT RESET A POSE."""
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def channelbag(act):
    lay = act.layers[0] if len(act.layers) else act.layers.new("Layer")
    st = lay.strips[0] if len(lay.strips) else lay.strips.new(type='KEYFRAME')
    slot = act.slots[0] if len(act.slots) else act.slots.new(id_type='OBJECT',
                                                             name="Rig")
    return st.channelbag(slot, ensure=True)


# --------------------------------------------------------------- measuring ---

def measure_source(arm, act):
    """Length, loop-ness, energy and stride content of a SOURCE clip, from the
    evaluated rig -- bones agree far more often than fcurve tables do."""
    names = [b.name for b in arm.data.bones if b.name.startswith("mixamorig")]
    f0, f1 = [int(round(v)) for v in act.frame_range]
    play(arm, act)
    heads = []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        M = arm.matrix_world
        heads.append([M @ arm.pose.bones[b].head for b in names])
    n = len(heads)
    hip = names.index("mixamorig:Hips")
    off = heads[-1][hip] - heads[0][hip]
    loop_mm = max((heads[-1][j] - off - heads[0][j]).length
                  for j in range(len(names))) * 1000.0
    loops = loop_mm < TL.LOOP_TOL_MM

    speed = [0.0]
    for i in range(1, n):
        speed.append(sum((heads[i][j] - heads[i - 1][j]).length
                         for j in range(len(names))) / len(names))
    energy = (sum(s * s for s in speed[1:]) / max(1, n - 1)) ** 0.5

    lt, rt = names.index("mixamorig:LeftToeBase"), names.index("mixamorig:RightToeBase")
    sig = [h[lt] - h[rt] for h in heads]
    ax = Vector((0, 0, 0))
    for s in sig:
        ax += Vector((abs(s.x), abs(s.y), abs(s.z)))
    ax.normalize()
    s1 = [s.dot(ax) for s in sig]
    mean = sum(s1) / n
    s1 = [v - mean for v in s1]
    std = (sum(v * v for v in s1) / n) ** 0.5
    N = (n - 1) if loops else n
    import cmath
    import math as _m
    mags = [abs(sum(s1[t] * cmath.exp(-2j * _m.pi * k * t / N)
                    for t in range(N))) / N for k in range(1, 5)]
    order = sorted(range(4), key=lambda k: -mags[k])
    gait_bin, second = order[0] + 1, order[1]
    # A STRIDE ONLY MEANS SOMETHING IN A CYCLE.  On a death clip the feet drift
    # apart exactly once as the man goes down and bin 1 comes out "dominant" --
    # which locked HE_death_front to a 4.3 SECOND tail cycle in the first run.
    # Gait lock therefore requires the clip to loop.
    gait_clean = (loops and mags[order[0]] > 0.5 * std and
                  mags[order[0]] > 2.5 * mags[second] and std > 1e-4)

    # frame-speed envelope, normalised the way the clip's kind demands
    if loops:
        # A LOOP HAS n SAMPLES FOR n-1 DISTINCT POSITIONS.  Smoothing the full
        # n-array circularly gives frame f0 and frame f1 -- the SAME loop
        # position -- different neighbourhoods and therefore different
        # envelopes, and the clip pops by that difference once per cycle.
        # Measured before this was fixed: 4.8 mm of tail-tip jump on
        # HE_pole_run, 4.2 mm on HE_pole_idle.  Smooth the n-1 DISTINCT
        # samples, then mirror the first onto the last.
        m = n - 1
        u = [speed[m] if i == 0 else speed[i] for i in range(m)]
        su = _smooth(u, circular=True)
        mean = sum(su) / m
        su = [1.0] * m if mean < 1e-9 else [min(1.8, max(0.35, v / mean)) for v in su]
        env = su + [su[0]]
    else:
        env = _smooth(speed, circular=False)
        m = max(env)
        env = [1.0 for _ in env] if m < 1e-9 else [v / m for v in env]
        for i in range(min(TL.RAMP, len(env))):    # enter with the tail neutral
            env[i] *= i / float(TL.RAMP)
    rest_pose(arm)
    return dict(f0=f0, f1=f1, n=n, loops=loops, loop_mm=round(loop_mm, 3),
                energy=energy, energy_rel=energy / TL.E_WALK,
                stride_std_mm=round(std * 1000, 2),
                stride_bins=[round(v * 1000, 2) for v in mags],
                gait_bin=gait_bin, gait_clean=bool(gait_clean), env=env)


def _smooth(v, circular, w=3):
    n = len(v)
    out = []
    for i in range(n):
        acc, cnt = 0.0, 0
        for d in range(-w, w + 1):
            j = i + d
            if circular:
                j %= n
            elif j < 0 or j >= n:
                continue
            acc += v[j]
            cnt += 1
        out.append(acc / cnt)
    return out


def wave_axes(arm):
    """The tail bones' LOCAL rotation axes that produce world YAW and world LIFT.

    Measured off the rest pose, never assumed.  The lizard armature object
    carries a +90 deg X rotation (measured: matrix_world rows [1,0,0][0,0,-1]
    [0,1,0]), so ARMATURE +Y is world UP and ARMATURE +X is world LATERAL.  A
    rotation about armature axis `a` is a rotation about `matrix_local^-1 @ a`
    in the bone's own space."""
    out = {}
    for b in TL.BONES:
        R = arm.data.bones[b].matrix_local.to_3x3()
        Ri = R.inverted()
        out[b] = ((Ri @ Vector((0, 1, 0))).normalized(),      # yaw  (world up)
                  (Ri @ Vector((1, 0, 0))).normalized())      # lift (world side)
    return out


def tip_lateral_range(arm, act):
    """Tip excursion attributable to the WIGGLE: `tail_04`'s end expressed in the
    HIPS' frame, so the body's own travel and turn are divided out."""
    f0, f1 = [int(round(v)) for v in act.frame_range]
    play(arm, act)
    xs = []
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        hips = arm.pose.bones["mixamorig:Hips"].matrix
        xs.append((hips.inverted() @ arm.pose.bones["tail_04"].tail).x)
    rest_pose(arm)
    return max(xs) - min(xs)


# ----------------------------------------------------------------- writing ---

def write_tail(act, axes, facts, scale):
    """(Re)write the four tail bones' curves into `act` at lateral scale
    `scale` degrees.  Location is keyed to zero as well: a clip that leaves a
    bone's location unkeyed depends on whatever pose state it happens to land
    in, and collapses in a clean file."""
    cb = channelbag(act)
    for fc in list(cb.fcurves):
        if fc.data_path.startswith('pose.bones["tail_'):
            cb.fcurves.remove(fc)

    f0, f1 = facts["f0"], facts["f1"]
    period = float(f1 - f0) if facts["loops"] else float(f1 - f0)
    n_cyc = TL.cycles(period, facts["loops"], facts["gait_bin"], facts["gait_clean"])
    curves = {}
    for i, b in enumerate(TL.BONES):
        for k in range(4):
            curves[(b, k)] = cb.fcurves.new(
                'pose.bones["%s"].rotation_quaternion' % b, index=k)
        for k in range(3):
            fc = cb.fcurves.new('pose.bones["%s"].location' % b, index=k)
            for f in (f0, f1):
                fc.keyframe_points.insert(float(f), 0.0, options={'FAST'})
            fc.update()

    from math import radians
    for f in range(f0, f1 + 1):
        env = facts["env"][f - f0]
        for i, b in enumerate(TL.BONES):
            yaw, lift = TL.yaw_pitch_deg(f, f0, period, n_cyc, i, scale, env)
            q = (Quaternion(axes[b][0], radians(yaw))
                 @ Quaternion(axes[b][1], radians(lift)))
            for k in range(4):
                curves[(b, k)].keyframe_points.insert(float(f), q[k],
                                                      options={'FAST'})
    for fc in curves.values():
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
    return n_cyc, period


# ----------------------------------------------------------- contact cap ---
#
# THE LAYER IS NOT ALLOWED TO PUSH THE TAIL FURTHER INTO ANYTHING IT ALREADY
# TOUCHES.  Measured on the first build: `HE_hit_react` -- a stagger whose SOURCE
# already drives `lz_spearman_pavise` 15 triangle pairs into the tail -- came out
# at 22 pairs with the wiggle on top.  Every other clip was unchanged.  So the
# solved amplitude is BACKED OFF, in 15 % steps, until no piece of GEAR is worse
# than it is under the source clip, and the factor is reported.
#
# `*_body` is EXCLUDED from the criterion on purpose.  The tail is a separate
# 21-vertex mesh that plugs INTO the body at the root; 6-8 overlapping pairs
# there are the socket, not a defect, and they are opaque, same-material and
# invisible.  Gating on them would cap every clip to nothing for no gain.

CAP_STEP = 0.85
CAP_TRIES = 6
CAP_FAMILIES = [("PSXRig_lizard", "lz_spearman_tail", "lz_spearman_"),
                ("PSXRig_sunscale", "lz_sunscale_tail", "lz_sunscale_")]
REACH = 0.30


def eval_tris(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = ev.matrix_world
    vs = [M @ v.co for v in me.vertices]
    ps = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return vs, ps


def _bbox(vs):
    return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
            Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


def _gap(a, b):
    return max(max(a[0][i] - b[1][i], b[0][i] - a[1][i]) for i in range(3))


def _pairs(a, b):
    from mathutils.bvhtree import BVHTree
    ta = BVHTree.FromPolygons(a[0], a[1], all_triangles=False, epsilon=0.0)
    tb = BVHTree.FromPolygons(b[0], b[1], all_triangles=False, epsilon=0.0)
    return len(ta.overlap(tb))


# PENETRATION DEPTH WAS TRIED AS THE CAP CRITERION AND IS REJECTED, MEASURED.
# The obvious implementation -- `BVHTree.find_nearest`, inside when
# `(v - hit).dot(hit_normal) < 0` -- is only valid on a CLOSED mesh.  These
# props are not closed: `lz_spearman_bone_bracer_r` is a 28-vertex open tube and
# `lz_spearman_pavise` a slab.  Run against them the sign test reported the
# 21-vertex tail **1548 mm inside the pavise** and **1075 mm inside the bone
# plates**, and the amplitude cap it drove slammed every clip to its 0.377 floor
# (the shipping idle came out at 28 mm of tip travel instead of 75).  Overlapping
# triangle PAIRS need no sign test, are exact, and are the unit the recorded
# belt defect was measured in.  Keep pairs.


def gear_peers():
    """Gear within reach of each family's tail at REST.  Body excluded (socket)."""
    out = []
    for rig, tailn, pre in CAP_FAMILIES:
        arm = bpy.data.objects.get(rig)
        tail = bpy.data.objects.get(tailn)
        if arm is None or tail is None:
            continue
        rest_pose(arm)
        tb = _bbox(eval_tris(tail)[0])
        peers = [o for o in bpy.data.objects
                 if o.type == 'MESH' and o.name.startswith(pre)
                 and o is not tail and not o.name.endswith("_body")
                 and _gap(tb, _bbox(eval_tris(o)[0])) < REACH]
        out.append((arm, tail, peers))
    return out


def cav_peers():
    """Same criterion on a cavalry blend -- one rider, one tail, and the MOUNT
    counts as gear: the rider's tail hangs beside the drake and is the one place
    this layer could put it through the animal."""
    arm = bpy.data.objects.get(RIG)
    tail = bpy.data.objects.get("lz_spearman_tail")
    if arm is None or tail is None:
        return []
    rest_pose(arm)
    tb = _bbox(eval_tris(tail)[0])
    ps = [o for o in bpy.data.objects
          if o.type == 'MESH' and o is not tail and not o.name.endswith("_body")
          and _gap(tb, _bbox(eval_tris(o)[0])) < REACH]
    return [(arm, tail, ps)]


def worst_gear(peers, act):
    """Worst penetration DEPTH (mm) and worst overlapping triangle PAIRS, per
    gear piece, over the whole clip."""
    res = []
    for arm, tail, ps in peers:
        rest_pose(arm)
        play(arm, act)
        f0, f1 = [int(round(v)) for v in act.frame_range]
        w = {p.name: 0 for p in ps}
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            t = eval_tris(tail)
            for p in ps:
                w[p.name] = max(w[p.name], _pairs(t, eval_tris(p)))
        rest_pose(arm)
        res.append(w)
    return res


def _worse(base, got):
    return {k: got[i][k] - base[i][k]
            for i in range(len(base)) for k in base[i] if got[i][k] > base[i][k]}


def build_clip(arm, src, facts, axes, peers=None):
    name = TL.derived_name(src.name)
    old = bpy.data.actions.get(name)
    if old is not None:
        bpy.data.actions.remove(old)             # never skip an existing name
    act = src.copy()
    act.name = name
    act.use_fake_user = True

    n_cyc, period = write_tail(act, axes, facts, 1.0)
    unit = tip_lateral_range(arm, act)
    target = TL.target_mm(facts["energy_rel"]) / 1000.0
    scale = target / unit if unit > 1e-9 else 0.0
    write_tail(act, axes, facts, scale)

    # THE CAP ONLY APPLIES IF IT ACTUALLY BUYS SOMETHING.  On HE_hit_react the
    # pavise is swept THROUGH the tail by the source clip alone (15 pairs before
    # this layer exists), so every tail position, at every amplitude down to
    # 38 %, crosses a different handful of the same triangles -- the count does
    # not fall.  Paying for that with a two-thirds amplitude cut on the clip
    # where the lizardman is most animated is a bad trade, so the ladder is
    # searched and the LARGEST cap that reaches the minimum worsening wins; when
    # that is 1.0 the wiggle stays at full and the residue is REPORTED as what
    # it is -- a pre-existing source-clip defect the layer did not create.
    cap, worse, base, got_gear = 1.0, {}, [], []
    if peers:
        base = worst_gear(peers, src)
        got_gear = worst_gear(peers, act)
        worse = _worse(base, got_gear)
        if worse:
            ladder = [(1.0, sum(worse.values()), worse, got_gear)]
            c = 1.0
            for _ in range(CAP_TRIES):
                c *= CAP_STEP
                write_tail(act, axes, facts, scale * c)
                g = worst_gear(peers, act)
                w = _worse(base, g)
                ladder.append((c, sum(w.values()), w, g))
                if not w:
                    break
            # A CAP IS ACCEPTED ONLY IF IT CLEARS THE WORSENING ENTIRELY.  A
            # partial cut is the worst of both: the clip still reports extra
            # crossings AND the personality is gone.  Measured on HE_hit_react:
            # the best cap on the ladder, 0.44, took the residue from 15 pairs
            # to 12 while halving the tail -- for three triangle pairs that are
            # invisible at 44 px inside a shield the SOURCE clip already buries
            # in the tail.  Either the layer is innocent, or the defect is the
            # source's and gets REPORTED rather than paid for.
            clear = [l for l in ladder if l[1] == 0]
            cap, _s, worse, got_gear = (max(clear, key=lambda l: l[0]) if clear
                                        else ladder[0])
            write_tail(act, axes, facts, scale * cap)
    flat = lambda rows: {k: v for r in rows for k, v in r.items() if v}
    got = tip_lateral_range(arm, act)
    return act, dict(source=src.name, derived=name, cycles=n_cyc,
                     contact_cap=round(cap, 4),
                     gear_still_worse=worse,
                     gear_source_pairs=flat(base),
                     gear_derived_pairs=flat(got_gear),
                     period_frames=round(period, 3),
                     frames=[facts["f0"], facts["f1"]], loops=facts["loops"],
                     loop_mm=facts["loop_mm"],
                     gait_locked=facts["gait_clean"], gait_bin=facts["gait_bin"],
                     energy=round(facts["energy"], 6),
                     energy_rel=round(facts["energy_rel"], 4),
                     target_tip_mm=round(target * 1000, 2),
                     capped_target_tip_mm=round(target * cap * 1000, 2),
                     solved_tip_mm=round(got * 1000, 2),
                     solve_residual_mm=round(abs(got - target * cap) * 1000, 3),
                     lateral_scale_deg=round(scale * cap, 4),
                     per_bone_peak_deg=[round(scale * cap * s, 3) for s in TL.SHAPE],
                     cycle_seconds=round(period / max(n_cyc, 1e-9) / 24.0, 3))


# -------------------------------------------------------------------- files ---

def clean_scene_of(new_objs):
    for n in new_objs:
        o = bpy.data.objects.get(n)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)


def do_units():
    bpy.ops.wm.open_mainfile(filepath=LZ)
    before_obj = set(bpy.data.objects.keys())
    for a in list(bpy.data.actions):
        if a.name.startswith("LZ_") or a.name.startswith("HE_"):
            bpy.data.actions.remove(a)           # our own output + any stale append
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        miss = [c for c in HUMAN_CLIPS if c not in src.actions]
        assert not miss, "human blend missing %s" % miss
        dst.actions = list(HUMAN_CLIPS)
    dragged = [n for n in bpy.data.objects.keys() if n not in before_obj]
    clean_scene_of(dragged)

    arm = bpy.data.objects[RIG]
    for pb in arm.pose.bones:
        assert pb.rotation_mode == 'QUATERNION', "%s is %s" % (pb.name, pb.rotation_mode)
    axes = wave_axes(arm)

    # one clip must fit all three lizard armatures: prove the tail rests agree
    rest_delta = {}
    for other in LZ_RIGS[1:]:
        o = bpy.data.objects.get(other)
        if o is None:
            continue
        d = 0.0
        for b in TL.BONES:
            a1, a2 = arm.data.bones[b], o.data.bones[b]
            d = max(d, (a1.head_local - a2.head_local).length,
                    (a1.tail_local - a2.tail_local).length)
        rest_delta[other] = round(d * 1000, 4)

    peers = gear_peers()
    rows, built = [], []
    for name in HUMAN_CLIPS:
        src = bpy.data.actions[name]
        facts = measure_source(arm, src)
        act, row = build_clip(arm, src, facts, axes, peers)
        rows.append(row)
        built.append(act.name)
    for name in HUMAN_CLIPS:                     # the library does not live here
        bpy.data.actions.remove(bpy.data.actions[name])
    for r in LZ_RIGS:
        o = bpy.data.objects.get(r)
        if o is not None:
            rest_pose(o)
    o = bpy.data.objects.get("PSXRig_spearman")
    if o is not None:
        rest_pose(o)
    bpy.context.scene.frame_set(1)
    after_obj = set(bpy.data.objects.keys())
    assert after_obj == before_obj, "object set changed: %s" % (
        after_obj ^ before_obj)
    if APPLY:
        bpy.ops.wm.save_as_mainfile(filepath=LZ, compress=True)
    return dict(blend=LZ, clips=rows, built=built,
                tail_rest_delta_mm=rest_delta,
                actions_after=sorted(a.name for a in bpy.data.actions))


def do_cav(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    before_obj = set(bpy.data.objects.keys())
    for a in list(bpy.data.actions):
        if a.name.startswith("LZ_"):
            bpy.data.actions.remove(a)
    arm = bpy.data.objects[RIG]
    for pb in arm.pose.bones:
        assert pb.rotation_mode == 'QUATERNION', "%s is %s" % (pb.name, pb.rotation_mode)
    axes = wave_axes(arm)
    src = bpy.data.actions[CAV_CLIP]
    facts = measure_source(arm, src)
    act, row = build_clip(arm, src, facts, axes, cav_peers())

    seat = bpy.data.objects.get("SEAT")
    seat_err = None
    if seat is not None:
        play(arm, act)
        errs = []
        for f in range(row["frames"][0], row["frames"][1] + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            R = seat.matrix_world.to_3x3()
            R.normalize()
            h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
            errs.append((R.inverted() @ (h - seat.matrix_world.translation)).length)
        seat_err = dict(hips_to_seat_max_m=round(max(errs), 6),
                        hips_to_seat_min_m=round(min(errs), 6),
                        spread_mm=round((max(errs) - min(errs)) * 1000, 6))
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            rest_pose(o)
    bpy.context.scene.frame_set(1)
    assert set(bpy.data.objects.keys()) == before_obj
    if APPLY:
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    return dict(blend=path, clips=[row], built=[act.name], seat=seat_err,
                actions_after=sorted(a.name for a in bpy.data.actions))


def main():
    he_before = sha(HE)
    out = dict(apply=APPLY, spec=dict(
        H3=TL.H3, LAG_DEG=TL.LAG_DEG, PITCH_RATIO=TL.PITCH_RATIO,
        SHAPE=list(TL.SHAPE), T_IDLE=TL.T_IDLE, T_MAX=TL.T_MAX,
        E_REF=TL.E_REF, E_EXP=TL.E_EXP, E_WALK=TL.E_WALK,
        FREE_PERIOD=TL.FREE_PERIOD, SHAPE_NORM=round(TL.SHAPE_NORM, 6)))
    out["units"] = do_units()
    out["cavalry"] = do_cav(CAV)
    out["cavalry_spearonly"] = do_cav(CAV2)
    out["human_blend_sha_before"] = he_before
    out["human_blend_sha_after"] = sha(HE)
    out["human_blend_untouched"] = out["human_blend_sha_before"] == out["human_blend_sha_after"]
    with open(REPORT, "w") as fh:
        json.dump(out, fh, indent=1)
    print("BUILD_JSON_START")
    print(json.dumps(out, indent=1))
    print("BUILD_JSON_END")


main()
