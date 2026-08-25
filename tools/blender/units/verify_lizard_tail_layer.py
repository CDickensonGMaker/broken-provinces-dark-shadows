"""CLEAN-ROOM verification of the lizardman tail-wiggle layer.  Read-only.

    blender -b --factory-startup --python verify_lizard_tail_layer.py

Starts from an EMPTY file and appends everything out of the blends that were
SAVED -- a build script cannot verify its own output.  Writes
`production/lizard_personality_report.json`.

THE SEVEN QUESTIONS, AND WHY EACH INSTRUMENT IS THE ONE IT IS

1. IS THE HUMAN LIBRARY UNTOUCHED?  SHA-256 of `human_empire_units.blend`, plus
   a per-action fingerprint of all 51 of its actions read fresh off disk.  A
   hash alone would not say WHICH clip moved if one ever did.

2. ARE THE DERIVED CLIPS' NON-TAIL CHANNELS BIT-IDENTICAL TO THE SOURCE?  Not
   "close" -- every keyframe's `co`, both handles, both handle TYPES,
   interpolation, easing, amplitude, back and period compared at full float
   precision, plus the fcurve set itself (data path, array index, extrapolation,
   mute).  This is the numeric form of the immutable-library law.

3. IS THE LAYER ACTUALLY ADDITIVE?  A channel diff proves the TABLE matches; it
   does not prove the RIG does.  So every non-tail bone's world head is sampled
   under the source clip and under the derived clip on every frame and the two
   must agree to zero.  Bones disagree far less often than tables do, and the
   one bug this catches -- a tail curve accidentally addressing a spine bone --
   is invisible to a table diff that only looks at what it expects to find.

4. DOES THE LOOP CLOSE?  For every clip whose SOURCE returns to its start pose,
   the four tail bones' quaternions and the tail tip's world position at the
   first and last frame.  A wiggle whose period does not divide the clip pops
   once per loop, which is the most visible failure this layer could have.

5. DOES THE WIGGLE PUT THE TAIL THROUGH ANYTHING?  Overlapping triangle PAIRS
   by BVH, tail against the body and against every bone-parented piece of gear
   that sits within reach of it, on every frame, for all three lizard unit
   families -- and the same measurement under the SOURCE clip as the baseline.
   The number that matters is the DIFFERENCE: `lz_spearman_fiber_belt` already
   cuts the tail at the root (4 pairs, recorded 2026-08-24, fix awaiting Caleb's
   nod) and this layer's job is not to make it worse, not to make it zero.

6. DOES THE RIDER STILL SIT WHERE HE SAT?  The BUTT (Hips bone head) in the
   SEAT marker's normalised frame, source clip vs derived clip, every frame.

7. DOES THE FILE OPEN AT REST?  Clearing an action does not clear a pose.  Every
   pose bone of every armature in every one of the three blends must be at
   identity, and every bone must be in QUATERNION mode -- a bone left in euler
   IGNORES its quaternion channels and the clip is dead on arrival.
"""
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lizard_tail_layer as TL                                      # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
LZ = os.path.join(ROOT, r"assets\models\units\lizardmen\lizardmen_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake.blend")
CAV2 = os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake_spearonly.blend")
OUT = os.path.join(ROOT, r"production\lizard_personality_report.json")

HUMAN_CLIPS = ["HE_shoulder_idle", "HE_shoulder_march", "HE_pole_idle",
               "HE_pole_walk", "HE_pole_run", "HE_polearm_thrust",
               "HE_death_front", "HE_death_back", "HE_death_left",
               "HE_death_right", "HE_hit_react", "HE_turn_left", "HE_turn_right"]
CAV_CLIP = "CAV_BEAT_lizardman_spearman_rider"

FAMILIES = [("spearman", "PSXRig_lizard", "lz_spearman_tail", "lz_spearman_body", "lz_spearman_"),
            ("mistfen", "PSXRig_mistfen", "lz_mistfen_tail", "lz_mistfen_body", "lz_mistfen_"),
            ("sunscale", "PSXRig_sunscale", "lz_sunscale_tail", "lz_sunscale_body", "lz_sunscale_")]

#: a gear piece is tested against the tail when its REST bbox comes within this
#: of the tail's rest bbox.  Testing the browband against the tail is noise.
REACH = 0.30


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def cb_of(act):
    if not len(act.layers) or not len(act.layers[0].strips) or not len(act.slots):
        return None
    return act.layers[0].strips[0].channelbag(act.slots[0])


def fingerprint(act):
    """Every fcurve, every keyframe, every handle -- at full precision."""
    cb = cb_of(act)
    if cb is None:
        return {}
    out = {}
    for fc in cb.fcurves:
        kps = []
        for k in fc.keyframe_points:
            kps.append((k.co[0], k.co[1], k.handle_left[0], k.handle_left[1],
                        k.handle_right[0], k.handle_right[1],
                        k.handle_left_type, k.handle_right_type,
                        k.interpolation, k.easing, k.amplitude, k.back,
                        k.period, k.type))
        out["%s[%d]" % (fc.data_path, fc.array_index)] = dict(
            extrapolation=fc.extrapolation, mute=fc.mute,
            modifiers=[m.type for m in fc.modifiers], keys=kps)
    return out


def play(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if getattr(act, "slots", None):
        ad.action_slot = act.slots[0]


def clear(arm):
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def eval_tris(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    M = ev.matrix_world
    vs = [M @ v.co for v in me.vertices]
    ps = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return vs, ps


def bbox(vs):
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return lo, hi


def gap(a, b):
    (l1, h1), (l2, h2) = a, b
    d = 0.0
    for i in range(3):
        d = max(d, l1[i] - h2[i], l2[i] - h1[i])
    return d


def overlap_pairs(a, b):
    va, pa = a
    vb, pb = b
    ta = BVHTree.FromPolygons(va, pa, all_triangles=False, epsilon=0.0)
    tb = BVHTree.FromPolygons(vb, pb, all_triangles=False, epsilon=0.0)
    return len(ta.overlap(tb))


# ---------------------------------------------------------------- 1 and 2 ----

def check_library():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.actions = list(src.actions)
    fp = {a.name: fingerprint(a) for a in bpy.data.actions}
    return sha(HE), fp


def check_channels(lib_fp):
    """Source vs derived, table for table.  The derived clip must be the source
    PLUS the tail curves and nothing else, and the shared curves must be equal
    bit for bit."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(LZ, link=False) as (src, dst):
        dst.actions = [TL.derived_name(c) for c in HUMAN_CLIPS]
    rows = {}
    for c in HUMAN_CLIPS:
        d = bpy.data.actions[TL.derived_name(c)]
        dfp, sfp = fingerprint(d), lib_fp[c]
        tail = {k for k in dfp if k.startswith('pose.bones["tail_')}
        shared = set(dfp) - tail
        missing = sorted(set(sfp) - shared)
        extra = sorted(shared - set(sfp))
        bad = [k for k in sorted(set(sfp) & shared) if dfp[k] != sfp[k]]
        rows[c] = dict(derived=d.name,
                       source_curves=len(sfp), derived_curves=len(dfp),
                       tail_curves=len(tail), missing=missing, extra=extra,
                       non_tail_channels_bit_identical=(not bad and not missing
                                                        and not extra),
                       differing=bad[:8],
                       tail_bones_keyed=sorted({k.split('"')[1] for k in tail}))
        # NOTE: use_fake_user is deliberately NOT checked here.  `libraries.load`
        # clears it on append, so reading it in this scratch scene reports False
        # for clips that carry it correctly in the file.  The authoritative check
        # is `units_file.fake_user_off`, read by OPENING the blend.
    return rows


# ------------------------------------------------------------------ 3,4,5 ----

def check_units():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = []
    for _, rig, tail, body, pre in FAMILIES:
        names += [rig, tail, body]
    with bpy.data.libraries.load(LZ, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if any(
            n.startswith(p) for _, _, _, _, p in FAMILIES) or n in names]
        dst.actions = [TL.derived_name(c) for c in HUMAN_CLIPS]
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.actions = list(HUMAN_CLIPS)
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()

    out = dict(rig={}, clips={}, contact={})
    # 7: rig hygiene
    for _, rig, _, _, _ in FAMILIES:
        arm = bpy.data.objects[rig]
        out["rig"][rig] = dict(
            n_bones=len(arm.data.bones),
            non_quaternion=[pb.name for pb in arm.pose.bones
                            if pb.rotation_mode != 'QUATERNION'],
            tail_chain=[b.name for b in arm.data.bones if b.name.startswith("tail")],
            tail_lengths_m=[round(arm.data.bones[b].length, 5) for b in TL.BONES])

    arm = bpy.data.objects["PSXRig_lizard"]
    other = [b.name for b in arm.data.bones if not b.name.startswith("tail")]

    # which gear each family tests against the tail
    contact_set = {}
    for fam, rig, tailn, bodyn, pre in FAMILIES:
        a = bpy.data.objects[rig]
        clear(a)
        t = eval_tris(bpy.data.objects[tailn])
        tb = bbox(t[0])
        picks = []
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith(pre) or o.name == tailn:
                continue
            vs, ps = eval_tris(o)
            g = gap(tb, bbox(vs))
            if g < REACH:
                picks.append((o.name, round(g, 4)))
        contact_set[fam] = sorted(picks, key=lambda r: r[1])
    out["contact_set"] = contact_set

    for c in HUMAN_CLIPS:
        srcA = bpy.data.actions[c]
        drvA = bpy.data.actions[TL.derived_name(c)]
        f0, f1 = [int(round(v)) for v in drvA.frame_range]

        # 3: additivity -- non-tail bones must not move at all
        pos = {}
        for tag, act in (("src", srcA), ("drv", drvA)):
            clear(arm)
            play(arm, act)
            rec = []
            for f in range(f0, f1 + 1):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                rec.append([arm.pose.bones[b].head.copy() for b in other])
            pos[tag] = rec
        drift = max((pos["src"][i][j] - pos["drv"][i][j]).length
                    for i in range(len(pos["src"])) for j in range(len(other)))

        # tail excursion, hips frame and world
        clear(arm)
        play(arm, drvA)
        loc, wld, quats = [], [], []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            hips = arm.pose.bones["mixamorig:Hips"].matrix
            loc.append(hips.inverted() @ arm.pose.bones["tail_04"].tail)
            wld.append(arm.matrix_world @ arm.pose.bones["tail_04"].tail)
            quats.append([arm.pose.bones[b].rotation_quaternion.copy()
                          for b in TL.BONES])

        # 4: loop closure -- only meaningful where the SOURCE loops
        clear(arm)
        play(arm, srcA)
        sp = []
        for f in (f0, f1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            sp.append([arm.pose.bones[b].head.copy() for b in other])
        hip = other.index("mixamorig:Hips")
        off = sp[1][hip] - sp[0][hip]
        src_loop_mm = max((sp[1][j] - off - sp[0][j]).length
                          for j in range(len(other))) * 1000.0
        loops = src_loop_mm < TL.LOOP_TOL_MM
        qd = max(math.degrees(2.0 * math.acos(
            min(1.0, abs(quats[0][i].dot(quats[-1][i])))))
            for i in range(4))
        tipd = (wld[0] - wld[-1]).length * 1000.0

        out["clips"][c] = dict(
            derived=drvA.name, frames=[f0, f1],
            source_loops=loops, source_loop_mm=round(src_loop_mm, 3),
            non_tail_bone_drift_mm=round(drift * 1000, 9),
            loop_tail_quat_deg=round(qd, 6),
            loop_tail_tip_mm=round(tipd, 6),
            tip_excursion_hips_mm=round(
                (max(v.x for v in loc) - min(v.x for v in loc)) * 1000, 2),
            tip_lift_hips_mm=round(
                (max(v.y for v in loc) - min(v.y for v in loc)) * 1000, 2),
            tip_excursion_world_mm=round(
                (max(v.x for v in wld) - min(v.x for v in wld)) * 1000, 2),
            max_tail_bone_deg=round(max(
                math.degrees(2.0 * math.acos(min(1.0, abs(q.w))))
                for fr in quats for q in fr), 3))

    # 5: contact, every family, every clip, every frame -- source vs derived
    for fam, rig, tailn, bodyn, pre in FAMILIES:
        a = bpy.data.objects[rig]
        tailo = bpy.data.objects[tailn]
        peers = [bpy.data.objects[n] for n, _ in contact_set[fam]]
        clear(a)
        base = {}
        t = eval_tris(tailo)
        for p in peers:
            base[p.name] = overlap_pairs(t, eval_tris(p))
        fam_rows = {"rest_pairs": base}
        for c in HUMAN_CLIPS:
            worst = {}
            for tag, act in (("src", bpy.data.actions[c]),
                             ("drv", bpy.data.actions[TL.derived_name(c)])):
                clear(a)
                play(a, act)
                f0, f1 = [int(round(v)) for v in act.frame_range]
                w = {p.name: 0 for p in peers}
                for f in range(f0, f1 + 1):
                    bpy.context.scene.frame_set(f)
                    bpy.context.view_layer.update()
                    t = eval_tris(tailo)
                    for p in peers:
                        w[p.name] = max(w[p.name], overlap_pairs(t, eval_tris(p)))
                worst[tag] = w
            fam_rows[c] = dict(
                source_worst=worst["src"], derived_worst=worst["drv"],
                worsened={k: worst["drv"][k] - worst["src"][k]
                          for k in worst["src"] if worst["drv"][k] > worst["src"][k]})
            clear(a)
        out["contact"][fam] = fam_rows
    for _, rig, _, _, _ in FAMILIES:
        clear(bpy.data.objects[rig])
    return out


# -------------------------------------------------------------------- 6,7 ----

def check_cav(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = bpy.data.objects["PSXRig_lizard"]
    seat = bpy.data.objects.get("SEAT")
    src = bpy.data.actions[CAV_CLIP]
    drv = bpy.data.actions[TL.derived_name(CAV_CLIP)]
    f0, f1 = [int(round(v)) for v in drv.frame_range]

    rows = {}
    for tag, act in (("src", src), ("drv", drv)):
        clear(arm)
        play(arm, act)
        errs, heads = [], []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
            heads.append(h)
            if seat is not None:
                R = seat.matrix_world.to_3x3()
                R.normalize()
                errs.append(R.inverted() @ (h - seat.matrix_world.translation))
        rows[tag] = dict(
            butt_in_seat_frame_first=[round(v, 6) for v in errs[0]] if errs else None,
            butt_in_seat_frame_span_mm=round(max(
                (errs[i] - errs[0]).length for i in range(len(errs))) * 1000, 6)
            if errs else None,
            hips_world_span_mm=round(max((h - heads[0]).length for h in heads) * 1000, 6))
    contract = json.load(open(os.path.join(
        ROOT, r"production\mounted_riding_pose.json")))
    want = Vector(contract["seat"]["butt_in_seat_frame_metres"])
    for tag in rows:
        got = Vector(rows[tag]["butt_in_seat_frame_first"])
        rows[tag]["seat_err_vs_locked_master_mm"] = round((got - want).length * 1000, 6)
    rows["locked_master_metres"] = [round(v, 9) for v in want]

    # tail vs the mount and the rider's own gear
    clear(arm)
    tailo = bpy.data.objects["lz_spearman_tail"]
    t = eval_tris(tailo)
    tb = bbox(t[0])
    peers = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o is tailo:
            continue
        g = gap(tb, bbox(eval_tris(o)[0]))
        if g < REACH:
            peers.append((o, round(g, 4)))
    contact = {"reach_set": [(o.name, g) for o, g in peers]}
    for tag, act in (("src", src), ("drv", drv)):
        clear(arm)
        play(arm, act)
        w = {o.name: 0 for o, _ in peers}
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            t = eval_tris(tailo)
            for o, _ in peers:
                w[o.name] = max(w[o.name], overlap_pairs(t, eval_tris(o)))
        contact[tag] = w
    clear(arm)

    # 7: does the file open at rest?
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    rest = {}
    for o in bpy.data.objects:
        if o.type != 'ARMATURE':
            continue
        rest[o.name] = dict(
            worst_basis_offset=round(max(
                max(abs(v) for v in (pb.matrix_basis - Matrix.Identity(4))[i])
                for pb in o.pose.bones for i in range(4)), 9),
            non_quaternion=[pb.name for pb in o.pose.bones
                            if pb.rotation_mode != 'QUATERNION'])
    return dict(seat=rows, contact=contact, opens_at_rest=rest,
                actions=sorted(a.name for a in bpy.data.actions),
                fake_user=bpy.data.actions[TL.derived_name(CAV_CLIP)].use_fake_user)


def units_open_at_rest():
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=LZ)
    rest = {}
    for o in bpy.data.objects:
        if o.type != 'ARMATURE':
            continue
        rest[o.name] = dict(
            worst_basis_offset=round(max(
                max(abs(v) for v in (pb.matrix_basis - Matrix.Identity(4))[i])
                for pb in o.pose.bones for i in range(4)), 9),
            non_quaternion=[pb.name for pb in o.pose.bones
                            if pb.rotation_mode != 'QUATERNION'])
    return dict(armatures=rest,
                actions=sorted(a.name for a in bpy.data.actions),
                objects=len(bpy.data.objects),
                fake_user_off=[a.name for a in bpy.data.actions
                               if a.name.startswith("LZ_") and not a.use_fake_user])


def main():
    rep = dict(spec=dict(H3=TL.H3, LAG_DEG=TL.LAG_DEG, PITCH_RATIO=TL.PITCH_RATIO,
                         SHAPE=list(TL.SHAPE), T_IDLE=TL.T_IDLE, T_MAX=TL.T_MAX,
                         FREE_PERIOD=TL.FREE_PERIOD))
    he_sha, lib_fp = check_library()
    rep["human_library"] = dict(sha256=he_sha, n_actions=len(lib_fp))
    rep["channel_diff"] = check_channels(lib_fp)
    rep["units"] = check_units()
    rep["units_file"] = units_open_at_rest()
    rep["cavalry"] = check_cav(CAV)
    rep["cavalry_spearonly"] = check_cav(CAV2)
    rep["human_library_sha_after_all_checks"] = sha(HE)
    rep["human_library_untouched"] = rep["human_library_sha_after_all_checks"] == he_sha
    with open(OUT, "w") as fh:
        json.dump(rep, fh, indent=1)
    print("WROTE", OUT)


main()
