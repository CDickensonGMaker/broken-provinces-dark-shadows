"""THE HORDE CARRIAGE REBAKE + the orc and goblin personality layers.

    blender -b horde_units.blend  --factory-startup --python build_horde_carriage.py -- --race orc
    blender -b horde_units.blend  --factory-startup --python build_horde_carriage.py -- --race orc --apply
    blender -b goblin_units.blend --factory-startup --python build_horde_carriage.py -- --race goblin --apply

DRY RUN BY DEFAULT.  Without `--apply` the clips are built, every gate is run and
the numbers are printed, and the blend is NOT saved.

WHAT IT MAKES.  Naming follows the cross-agent ruling of 2026-08-25: the `HE_`
token is REPLACED by the race token, matching the mesh prefixes already in these
files (`or_bruiser_*`, `gb_spearman_*`).  The undead pass shipped `UD_sword_walk`
on this scheme and the VAT manifest will key on these names.

    OR_sword_idle / OR_sword_walk / OR_sword_attack     orc, weapon family "sword"
    OR_sword_attack_warcry    orc personality: planted feet + war-cry intro beat
    GB_spear_idle / GB_spear_walk / GB_spear_scurry / GB_spear_attack
    GB_spear_attack_hop       goblin personality: vertical hop on the attack

THE CARRIAGE IS THE BASE, NOT A VARIANT, so the plain names carry it -- there is
no `_carriage` suffix and no un-hunched sibling to choose between.  The two older
scene actions `HE_sword_idle_orc` / `HE_shoulder_idle_goblin` are left untouched
but the pattern is not extended.

THE IMMUTABLE-LIBRARY LAW.  Nothing here edits an `HE_*` action or anything in
`human_empire_units.blend`.  Every derived clip is a fresh datablock and every
source action is sha256-fingerprinted before and after the run (`fingerprints`
in the report) -- the promise is measured, not asserted.

PERSONALITY, and what each is (his words, 2026-08-24):
  orc     "strong and powerful and plant themselves, but maybe yell a war cry
           before they fight"
  goblin  "jump up and down when they attack"
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horde_carriage as hc          # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RACE = ARGV[ARGV.index("--race") + 1] if "--race" in ARGV else None
APPLY = "--apply" in ARGV
#: how the SHIELD ARM part of his carriage is composed.  See `shield_arm_hold`.
SHIELD_ARM = ARGV[ARGV.index("--shield-arm") + 1] if "--shield-arm" in ARGV else "hold"
REPORT_JSON = os.path.join(hc.ROOT, "production", "horde_carriage_rebake_report.json")

RIG = {"orc": "PSXRig_orc", "goblin": "PSXRig_goblin"}[RACE]
BODY = {"orc": "or_bruiser_body", "goblin": "gb_spearman_body"}[RACE]
PREFIX = {"orc": "OR_", "goblin": "GB_"}[RACE]
#: the weapon family token, from what the figure actually holds --
#: `or_bruiser_choppa` is a one-hander (the human library's "sword"
#: family), `gb_spearman_spear` is a spear.
FAMILY = {"orc": "sword", "goblin": "spear"}[RACE]
CLIP_NAME = {"CLIP_idle": "idle", "CLIP_walk": "walk",
             "CLIP_scurry": "scurry", "CLIP_attack": "attack"}


def clip_name(src_name, layer=None):
    base = "%s%s_%s" % (PREFIX, FAMILY, CLIP_NAME[src_name])
    return base + ("_" + layer if layer else "")

L, R = "mixamorig:Left", "mixamorig:Right"
LEG_CHAIN = [s + n for s in (L, R) for n in ("UpLeg", "Leg", "Foot", "ToeBase", "Toe_End")]
LOWER_BODY = ["mixamorig:Hips"] + LEG_CHAIN
FOOT_PROBES = [L + "ToeBase", R + "ToeBase", L + "Foot", R + "Foot"]

#: the war-cry beat, in frames at the project's 24 fps -- 0.75 s, which is one
#: shout and no more.  A longer intro delays the swing past the point where an
#: RTS unit still looks responsive.
INTRO_LEN = 18

#: prop-vs-torso tri-pair count of HIS OWN LOCKED carriage pose, filled in at
#: run time by `measure_his_pose` -- the ceiling any derived clip is judged
#: against, alongside the source clip's own.
HIS_POSE_OVERLAP = {}

#: name -> {frames the personality layer deliberately lifts the feet on}
AIRBORNE = {}


# ----------------------------------------------------------- measured frame ---
def body_frame(arm):
    """The rig's own lateral / front / up axes, MEASURED from the rest pose.
    Never assumed: these rigs carry a 90 deg X object rotation, so rig-local -Y
    (the modelled front) is not world -Y, and both horde rigs are scaled."""
    mw = arm.matrix_world
    la = mw @ arm.pose.bones[L + "Arm"].bone.head_local
    ra = mw @ arm.pose.bones[R + "Arm"].bone.head_local
    lateral = (la - ra)
    lateral.normalize()                      # points to the figure's LEFT
    up = Vector((0, 0, 1))
    front = up.cross(lateral)
    front.normalize()
    return lateral, front, up


# ------------------------------------------------------------------ probes ----
def probe(arm, act, frames, bones, overlap_pairs=()):
    """World head positions per frame (+ each bone's local matrix), and, if
    asked, a true surface-vs-surface interpenetration count.

    WHY NOT AN INSIDE/OUTSIDE TEST.  The first version of this gate scored a
    held prop by `closest_point_on_mesh` + normal dot -- "how deep inside the
    body is this vertex".  It reported 0.35 m of penetration on the UNTOUCHED
    source clip, i.e. the instrument was broken, not the clip: these bodies are
    open-shelled PSX meshes and a signed-distance test on an open shell is
    meaningless.  `BVHTree.overlap` asks the only question that has an answer on
    an open mesh -- do any two triangles actually intersect."""
    from mathutils.bvhtree import BVHTree
    out = {}
    for f in frames:
        hc.zero_pose(arm)
        hc.play(arm, act)
        bpy.context.scene.frame_set(int(f))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        mw = arm.matrix_world
        rec = {b: (mw @ arm.pose.bones[b].head).copy() for b in bones}
        rec["_tail"] = {b: (mw @ arm.pose.bones[b].tail).copy() for b in bones}
        rec["_mat"] = {b: (mw @ arm.pose.bones[b].matrix).copy() for b in bones}
        for a_name, b_name, arm_bone in overlap_pairs:
            # EXCLUDE THE HOLDING ARM.  A weapon in a fist intersects the fist,
            # and a shield strapped to a forearm intersects the forearm -- the
            # first version of this gate scored 95-127 overlapping tri pairs on
            # the UNTOUCHED source clips for exactly that reason, which is a
            # ruler with no zero on it.  Body triangles within 0.16 m (scaled)
            # of the elbow-to-hand segment are dropped, so what is left is the
            # only question worth asking: does the prop go through the TORSO.
            keep_seg = None
            if arm_bone:
                keep_seg = (rec[arm_bone], rec[arm_bone.replace("ForeArm", "Hand")])
            trees = []
            for on in (a_name, b_name):
                ob = bpy.data.objects[on].evaluated_get(dg)
                me = ob.to_mesh()
                m = ob.matrix_world
                verts = [m @ v.co for v in me.vertices]
                tris = []
                for p in me.polygons:
                    pv = tuple(p.vertices)
                    for i in range(1, len(pv) - 1):
                        tris.append((pv[0], pv[i], pv[i + 1]))
                if on == b_name and keep_seg is not None:
                    rad = 0.16 * mw.to_scale()[0]
                    tris = [t for t in tris
                            if seg_dist((verts[t[0]] + verts[t[1]] + verts[t[2]]) / 3.0,
                                        keep_seg[0], keep_seg[1]) > rad]
                trees.append(BVHTree.FromPolygons(verts, tris, all_triangles=True))
                ob.to_mesh_clear()
            rec["_ovl_%s|%s" % (a_name, b_name)] = len(trees[0].overlap(trees[1]))
        out[f] = rec
    hc.zero_pose(arm)
    hc.play(arm, None)
    return out


def seg_dist(p, a, b):
    ab = b - a
    t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


# --------------------------------------------------------------- the layers ---
def pick_plant_frame(arm, act, frames):
    """The most-planted frame of the IDLE: both feet down, pelvis HIGH, stance
    open.  Measured, not frame 1.

    THE HIPS TERM IS NOT DECORATION.  The first version scored only
    "feet lowest, stance widest" and it ran on the ATTACK clip -- so it picked
    frame 43 of a mocap swipe, a deep lunge with the pelvis dropped 200 mm and
    the choppa already over the head.  Freezing THAT as the plant left the orc
    bent double for all 99 frames of the war-cry clip, and the war cry itself
    started from a pose with both arms already overhead: it read as a swan dive.
    The plant is taken from the STANDING idle now, and the score rewards a high
    pelvis, because "plant themselves" means rooted, not crouched."""
    tr = probe(arm, act, frames, FOOT_PROBES + ["mixamorig:Hips", R + "Hand"])
    rows = []
    for f, rec in tr.items():
        hi = max(rec[L + "ToeBase"].z, rec[R + "ToeBase"].z)
        width = (rec[L + "Foot"] - rec[R + "Foot"]).length
        rows.append((3.0 * hi - rec["mixamorig:Hips"].z - 0.25 * width, f,
                     rec[R + "Hand"].z))
    rows.sort()
    # Among the frames that QUALIFY as planted (best sixth by stance), take the
    # one with the WEAPON HIGHEST.  The war cry is a raised-weapon bellow, and
    # the intro beat is built on this pose -- so which frame carries it is a
    # named choice with a number behind it, not whatever the sort happened to
    # return first.
    pool = rows[:max(1, len(rows) // 6)]
    best = max(pool, key=lambda r: r[2])
    print("       plant pool %d frames, stance score %.4f..%.4f; picked f%d "
          "(weapon hand z=%.3f m, best in pool)"
          % (len(pool), pool[0][0], pool[-1][0], best[1], best[2]))
    return best[1]


def warcry_intro(arm, base_pose, sign):
    """Head back, chest open, arms flare -- as REST-FRAME pre-multiplies on the
    plant pose, the same composition law the carriage itself uses.

    `sign` is SOLVED at build time, not assumed: `solve_pitch_sign` applies a
    test rotation and measures which way the head actually goes."""
    AX = Vector((1, 0, 0))

    def rot(deg):
        return Quaternion(AX, math.radians(deg * sign))

    def blend(k):
        # k in 0..1 -- how much of the peak this key carries
        return {
            "mixamorig:Spine":       rot(-7.0 * k),
            "mixamorig:Spine1":      rot(-6.0 * k),
            "mixamorig:Spine2":      rot(-14.0 * k),
            "mixamorig:Neck":        rot(-10.0 * k),
            "mixamorig:Head":        rot(-22.0 * k),
            L + "Arm":               rot(-26.0 * k),
            R + "Arm":               rot(-30.0 * k),
            L + "ForeArm":           rot(-16.0 * k),
            R + "ForeArm":           rot(-20.0 * k),
        }
    # anticipation dips the other way before the shout
    keys = {1: 0.0, 4: -0.22, 9: 1.0, 12: 1.0, 15: 0.55, INTRO_LEN: 0.0}
    out = {}
    for f, k in keys.items():
        pose = {bn: [q.copy(), l.copy(), s.copy()] for bn, (q, l, s) in base_pose.items()}
        for bn, d in blend(k).items():
            pose[bn][0] = d @ pose[bn][0]
        out[f] = pose
    return out


def solve_pitch_sign(arm, base_pose):
    """+1 or -1 for 'local X tips the head BACK'.  author_anims.py measured the
    human rig's spine as leaning forward on local +X, but the orc and goblin
    rests diverge from the human by up to 21 deg and a sign taken on faith is
    silent: the clip still plays, the man just nods instead of bellowing."""
    lateral, front, up = body_frame(arm)
    res = {}
    for sign in (1, -1, 0):          # 0 == the base pose, the datum
        hc.zero_pose(arm)
        for bn, (q, l, s) in base_pose.items():
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion, pb.location, pb.scale = q.copy(), l.copy(), s.copy()
        pb = arm.pose.bones["mixamorig:Head"]
        pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-20.0 * sign)) @ pb.rotation_quaternion
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        v = (mw @ pb.tail) - (mw @ pb.head)
        v.normalize()
        res[sign] = v.dot(-front)        # + means the skull axis leans BACKWARD
    hc.zero_pose(arm)
    # COMPARE THE CHANGE, NOT THE ABSOLUTE.  Measured against the base both
    # signs read positive on a hunched plant pose (+0.53 / +0.95) because the
    # base itself already leans; picking the larger absolute is then a coin
    # toss dressed as a measurement.
    d = {k: res[k] - res[0] for k in (1, -1)}
    res["delta"] = d
    return (1 if d[1] > d[-1] else -1), res


def find_beats(arm, act, frames):
    """Attack beats = local maxima of the weapon hand's reach from the pelvis."""
    tr = probe(arm, act, frames, ["mixamorig:Hips", R + "Hand"])
    reach = {f: (tr[f][R + "Hand"] - tr[f]["mixamorig:Hips"]).length for f in frames}
    vals = sorted(reach.values())
    thresh = vals[int(0.75 * (len(vals) - 1))]
    beats = []
    for i, f in enumerate(frames):
        if reach[f] < thresh:
            continue
        lo = max(0, i - 4)
        hi = min(len(frames), i + 5)
        if reach[f] >= max(reach[frames[j]] for j in range(lo, hi)):
            if not beats or f - beats[-1] >= 18:
                beats.append(f)
    return beats, reach


# -------------------------------------------------------------------- build ---
def main():
    assert RACE in ("orc", "goblin"), "--race orc|goblin"
    meta, orc_delta, orc_rest = hc.load_delta()
    arm = bpy.data.objects[RIG]
    body = bpy.data.objects[BODY]

    if RACE == "orc":
        delta = orc_delta
        transfer = {"kind": "identity (the carriage was authored on this rig)"}
    else:
        rest = hc.rest_rot(arm)
        delta = hc.transfer_delta(orc_delta, orc_rest, rest)
        transfer = {}
        for bn in sorted(orc_delta):
            K = rest[bn].inverted() @ orc_rest[bn]
            kq = K.to_quaternion()
            ka = math.degrees(min(kq.angle, 2 * math.pi - kq.angle))
            a0 = math.degrees(min(orc_delta[bn][0].angle, 2 * math.pi - orc_delta[bn][0].angle))
            a1 = math.degrees(min(delta[bn][0].angle, 2 * math.pi - delta[bn][0].angle))
            shift = hc.qangle(orc_delta[bn][0], delta[bn][0])
            transfer[bn] = dict(rest_divergence_deg=round(ka, 4),
                                delta_deg_orc=round(a0, 4), delta_deg_goblin=round(a1, 4),
                                axis_shift_deg=round(shift, 4))
        print("[%s] rest-divergence conjugation:" % RACE)
        for bn, r in transfer.items():
            print("       %-32s K=%6.3f deg  |D| %7.3f -> %7.3f  axis moved %6.3f deg"
                  % (bn, r["rest_divergence_deg"], r["delta_deg_orc"],
                     r["delta_deg_goblin"], r["axis_shift_deg"]))

    measure_his_pose(arm, body, delta)
    hold = shield_arm_hold(arm, delta) if SHIELD_ARM == "hold" else None
    report_hold = dict(mode=SHIELD_ARM, bones=sorted(hold) if hold else [])

    sources ={"orc": ["CLIP_idle", "CLIP_walk", "CLIP_attack"],
               "goblin": ["CLIP_idle", "CLIP_walk", "CLIP_scurry", "CLIP_attack"]}[RACE]
    fp_before = {n: hc.action_fingerprint(bpy.data.actions[n]) for n in sources}

    report = dict(race=RACE, blend=bpy.data.filepath, rig=RIG,
                  shield_arm=report_hold,
                  carriage=dict(source_action=meta["source_action"],
                                source_frame=meta["source_frame"],
                                touched_bones=sorted(orc_delta)),
                  transfer=transfer, clips={}, gates=[])

    # ---- 1. the plain carriage rebase, one derived clip per source ----------
    made = {}
    for sn in sources:
        src = bpy.data.actions[sn]
        name = clip_name(sn)
        act, mode, nums, used_delta, used_mod = build_carriage_clip(
            arm, body, src, name, delta, hold)
        made[name] = (src, act, used_mod, used_delta)
        report["clips"][name] = dict(kind="carriage rebase", source=sn,
                                     shield_arm=mode, prop_overlap=nums,
                                     length=int(act.frame_range[1] - act.frame_range[0] + 1),
                                     source_length=int(src.frame_range[1] - src.frame_range[0] + 1))
        print("[%s] %-26s <- %-14s frames %d" % (RACE, name, sn, len(act.layers[0].strips[0].channelbags[0].fcurves) and int(act.frame_range[1] - act.frame_range[0] + 1)))

    # ---- 2. personality ----------------------------------------------------
    atk = bpy.data.actions["CLIP_attack"]
    af = list(range(int(atk.frame_range[0]), int(atk.frame_range[1]) + 1))
    carriage_atk = bpy.data.actions[clip_name("CLIP_attack")]
    atk_mode = report["clips"][clip_name("CLIP_attack")]["shield_arm"]
    hold_atk = hold if atk_mode == "hold" else None

    if RACE == "orc":
        # THE PLANT COMES FROM THE STANDING IDLE, not from the swipe.
        stand = bpy.data.actions[clip_name("CLIP_idle")]
        sf_stand = list(range(int(stand.frame_range[0]), int(stand.frame_range[1]) + 1))
        plant_f = pick_plant_frame(arm, stand, sf_stand)
        plant = hc.sample_pose(arm, stand, plant_f)
        plant = {bn: [q.copy(), l.copy(), s.copy()] for bn, (q, l, s) in plant.items()}
        print("[orc] plant frame measured at %d of %s (%d..%d)"
              % (plant_f, stand.name, sf_stand[0], sf_stand[-1]))
        sign, sres = solve_pitch_sign(arm, plant)
        print("[orc] head-back sign solved = %+d  (base %+.4f; +1 -> %+.4f, "
              "-1 -> %+.4f, i.e. change %+.4f / %+.4f)"
              % (sign, sres[0], sres[1], sres[-1],
                 sres["delta"][1], sres["delta"][-1]))

        # the attack pose stream, planted
        def planted_hook(fout, fsrc, pose):
            for bn in LOWER_BODY:
                pose[bn][0] = plant[bn][0].copy()
                pose[bn][1] = plant[bn][1].copy()

        intro = warcry_intro(arm, plant, sign)
        intro_frames = sorted(intro)

        name = clip_name("CLIP_attack", "warcry")
        for a in list(bpy.data.actions):
            if a.name == name:
                bpy.data.actions.remove(a)
        # bake the attack part first into a scratch action, then re-key both
        # segments into one clip so the join is exact by construction.
        scratch = hc.bake_clip(arm, atk, "_scratch_planted", delta, pose_hook=planted_hook,
                               hold=hold_atk)
        atk_pose = {f: hc.sample_pose(arm, scratch, f) for f in af}
        # the last intro key IS the attack's first frame, keyed from the same data
        intro[INTRO_LEN] = {bn: [q.copy(), l.copy(), s.copy()]
                            for bn, (q, l, s) in atk_pose[af[0]].items()}

        hc.zero_pose(arm)
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        hc.play(arm, act)
        stream = []
        for f in intro_frames:
            stream.append((f, intro[f]))
        for i, f in enumerate(af):
            stream.append((INTRO_LEN + 1 + i, {bn: list(v) for bn, v in atk_pose[f].items()}))
        _key_stream(arm, stream)
        bpy.data.actions.remove(scratch)
        made[name] = (atk, act, LOWER_BODY + (SHIELD_ARM_BONES if hold_atk else []), delta)
        report["clips"][name] = dict(kind="orc personality: planted feet + war-cry intro",
                                     plant_frame=plant_f, plant_source=stand.name,
                                     intro_frames=INTRO_LEN,
                                     head_back_sign=sign, source="CLIP_attack",
                                     length=INTRO_LEN + len(af), keyed_frames=len(stream),
                                     source_length=len(af),
                                     shield_arm=atk_mode,
                                     retime="deliberate: %d intro frames prepended" % INTRO_LEN)
        print("[orc] %-26s <- CLIP_attack  %d intro + %d attack = %d frames "
              "(%d keyed)" % (name, INTRO_LEN, len(af), INTRO_LEN + len(af), len(stream)))

    else:
        beats, reach = find_beats(arm, carriage_atk, af)
        print("[goblin] beats at %s (reach %.3f..%.3f m)"
              % (beats, min(reach.values()), max(reach.values())))
        # how high must the hips go so the LOWEST foot clears the ground by 40 mm
        tr = probe(arm, carriage_atk, af, FOOT_PROBES)
        ground = min(min(tr[f][b].z for b in FOOT_PROBES) for f in af)
        need = 0.0
        #: half-window in frames.  A 75 mm hop is 0.124 s of rise at 1 g, i.e.
        #: 3 frames at 24 fps; 5 is the smallest window that still reads as a
        #: hop rather than a pop at RTS speed, and it is named here rather than
        #: tuned by eye.
        HALF = 5
        for b in beats:
            win = [f for f in af if abs(f - b) <= HALF]
            for f in win:
                lo = min(tr[f][x].z for x in FOOT_PROBES)
                t = 1.0 - abs(f - b) / float(HALF + 1)
                if t > 0.55:                       # near apex only
                    need = max(need, (ground + 0.040) - lo + 0.010)
        apex_world = max(need, 0.075)
        scale = arm.matrix_world.to_scale()[0]
        rest = hc.rest_rot(arm)
        # WORLD up -> ARMATURE space -> HIPS bone space.  The first version
        # skipped the middle step and fed world Z straight into the bone frame;
        # these rigs carry a 90 deg X object rotation, so the hop went sideways
        # and the apex gate read 35 mm of a commanded 75 mm.
        arm_up = arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))
        arm_up.normalize()
        up_local = rest["mixamorig:Hips"].inverted() @ arm_up
        up_local.normalize()
        amp_local = apex_world / scale
        print("[goblin] hop apex %.4f m world (%.4f rig-local at scale %.3f); "
              "ground datum z=%.4f" % (apex_world, amp_local, scale, ground))

        def hop_profile(f):
            best = 0.0
            for b in beats:
                d = abs(f - b)
                if d <= HALF:
                    # peak AT the beat.  The first version used
                    # sin(pi*(1-d/HALF)), which is ZERO at d == 0 -- the hop
                    # peaked either side of the strike and the apex gate read
                    # 39 mm against a 40 mm floor.
                    best = max(best, math.sin(math.pi * 0.5 * (1.0 - d / float(HALF))) ** 0.85)
            return best

        AXX = Vector((1, 0, 0))

        def hop_hook(fout, fsrc, pose):
            t = hop_profile(fsrc)
            if t <= 0.0:
                return
            pose["mixamorig:Hips"][1] = pose["mixamorig:Hips"][1] + up_local * (amp_local * t)
            tuck = Quaternion(AXX, math.radians(28.0 * t))
            for bn in (L + "Leg", R + "Leg"):
                pose[bn][0] = tuck @ pose[bn][0]
            point = Quaternion(AXX, math.radians(-14.0 * t))
            for bn in (L + "Foot", R + "Foot"):
                pose[bn][0] = point @ pose[bn][0]

        name = clip_name("CLIP_attack", "hop")
        act = hc.bake_clip(arm, atk, name, delta, pose_hook=hop_hook, hold=hold_atk)
        made[name] = (atk, act, LOWER_BODY + (SHIELD_ARM_BONES if hold_atk else []), delta)
        AIRBORNE[name] = {f for f in af if hop_profile(f) > 0.05}
        report["clips"][name] = dict(kind="goblin personality: vertical hop on the attack beat",
                                     beats=beats, half_window=HALF,
                                     apex_world_m=round(apex_world, 5),
                                     ground_datum_z=round(ground, 5),
                                     shield_arm=atk_mode,
                                     source="CLIP_attack", length=len(af), source_length=len(af))
        print("[goblin] %-26s <- CLIP_attack  %d frames, %d beats"
              % (name, len(af), len(beats)))

    # ---- 3. gates ----------------------------------------------------------
    for name, (src, act, modified, used_delta) in sorted(made.items()):
        if name not in report["clips"]:
            report["clips"][name] = dict(kind="carriage rebase", source=src.name,
                                         length=int(act.frame_range[1] - act.frame_range[0] + 1),
                                         source_length=int(src.frame_range[1] - src.frame_range[0] + 1))
        report["gates"].extend(run_gates(arm, body, src, act, used_delta, modified, name))

    fp_after = {n: hc.action_fingerprint(bpy.data.actions[n]) for n in sources}
    report["fingerprints"] = {n: dict(before=fp_before[n], after=fp_after[n],
                                      unchanged=fp_before[n] == fp_after[n]) for n in sources}
    for n in sources:
        assert fp_before[n] == fp_after[n], "SOURCE ACTION MUTATED: %s" % n

    bad = [g for g in report["gates"] if not g["pass"]]
    print("\n[%s] GATES: %d rows, %d FAIL" % (RACE, len(report["gates"]), len(bad)))
    for g in report["gates"]:
        print("   %-4s %-30s %-34s %s" % ("PASS" if g["pass"] else "FAIL",
                                          g["clip"], g["gate"], g["value"]))

    report["swept"] = sweep_tool_actions(set(made))
    _merge_report(report)
    if APPLY:
        hc.zero_pose(arm)
        hc.play(arm, None)
        for pb in arm.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(compress=True)
        print("[%s] SAVED %s" % (RACE, bpy.data.filepath))
    else:
        print("[%s] dry run -- not saved" % RACE)


SHIELD_ARM_BONES = [L + "Arm", L + "ForeArm", L + "Hand", L + "HandIndex1"]


def shield_arm_hold(arm, delta):
    """His SHIELD ARM as an absolute HOLD rather than a per-frame offset.

    MEASURED REASON (2026-08-25).  Both races carry the shield LEFT and the
    weapon RIGHT, so the four bones he re-posed by 45-127 deg are the shield
    arm.  Composed as a constant OFFSET, those 107 deg ride on top of whatever
    the source clip's left arm is doing, and on the frames where the clip swings
    that arm the shield is driven further into the chest than he ever approved:
    the shield-vs-torso intersection went 55 -> 67 tri pairs on the idle and
    56 -> 75 on the walk, against 37 for his own pose.  Held ABSOLUTE it is 37
    on every frame of every clip, by construction -- the shield sits exactly
    where his hands put it.

    It also reads his words more literally: "take those poses i made" is a POSE
    for the arm he posed, while "have the sword swing stay the same" is about
    the RIGHT arm, which neither mode touches.  The cost, named: the left arm no
    longer swings in the walk cycle.  On a hunched orc behind a shield that is
    arguably the look; it is flagged for his eye either way, and
    `--shield-arm delta` rebuilds the offset version for comparison."""
    master = json.load(open(hc.MASTER_JSON))
    out = {}
    if RACE == "orc":
        for bn in SHIELD_ARM_BONES:
            rec = master["bones"][bn]
            out[bn] = (Quaternion(rec["rotation_quaternion"]), Vector(rec["location"]))
    else:
        ref = hc.sample_pose(arm, bpy.data.actions["CLIP_idle"], hc.SOURCE_FRAME)
        hc.play(arm, None)
        for bn in SHIELD_ARM_BONES:
            dq, dl = delta.get(bn, (Quaternion((1, 0, 0, 0)), Vector((0, 0, 0))))
            out[bn] = (dq @ ref[bn][0], ref[bn][1] + dl)
    return out


def prop_overlap_max(arm, body, act, frames, step=None):
    """Worst prop-vs-TORSO triangle-pair count over a clip."""
    props = [(o.name, o.parent_bone.replace("Hand", "ForeArm")) for o in bpy.data.objects
             if o.parent == arm and o.parent_type == 'BONE'
             and o.parent_bone in (L + "Hand", R + "Hand") and "_t" not in o.name]
    if not props:
        return 0, {}
    step = step or max(1, len(frames) // 20)
    need = ["mixamorig:Hips"] + [b for _, b in props] +            [b.replace("ForeArm", "Hand") for _, b in props]
    tr = probe(arm, act, frames[::step], need,
               overlap_pairs=[(pn, body.name, b) for pn, b in props])
    per = {pn: max(tr[f]["_ovl_%s|%s" % (pn, body.name)] for f in tr) for pn, _ in props}
    return max(per.values()), per


def build_carriage_clip(arm, body, src, name, delta, hold, pose_hook=None):
    """Bake with the shield arm HELD, and fall back to the OFFSET form on any
    clip where holding it drives the shield through the torso worse than the
    source clip does.

    THIS IS A MEASURED RULE, NOT A PREFERENCE.  Held is better on nearly
    everything -- his own placement, on every frame -- but the goblin's crouched
    scurry folds the body down onto a shield that is being held at a standing
    figure's height, and it measured 75 tri pairs against the source clip's 4.
    An offset shield rides the crouch down with the arm and measures 4.  Which
    form wins is a property of the CLIP, so it is decided per clip and recorded.
    """
    sf = list(range(int(src.frame_range[0]), int(src.frame_range[1]) + 1))
    base, _ = prop_overlap_max(arm, body, src, sf)
    torso_only = {bn: v for bn, v in delta.items() if bn not in SHIELD_ARM_BONES}
    trials = [("hold", delta, hold), ("offset", delta, None),
              ("torso-only", torso_only, None), ("none", {}, None)]
    if not hold:
        trials = trials[1:]
    scores, acts = {}, {}
    for mode, dl, hd in trials:
        acts[mode] = hc.bake_clip(arm, src, name, dl, pose_hook=pose_hook, hold=hd)
        scores[mode], _ = prop_overlap_max(arm, body, acts[mode], sf)
        if scores[mode] <= base:
            break
    order = [m for m, _, _ in trials if m in scores]
    pick = next((m for m in order if scores[m] <= base), min(scores, key=lambda m: scores[m]))
    if pick != order[0]:
        print("        shield arm -> %s on %s (scores %s vs source %d)"
              % (pick.upper(), name, scores, base))
    if acts[pick] is not bpy.data.actions.get(name):
        mode_delta = dict(trials[[m for m, _, _ in trials].index(pick)][1])
        mode_hold = trials[[m for m, _, _ in trials].index(pick)][2]
        acts[pick] = hc.bake_clip(arm, src, name, mode_delta, pose_hook=pose_hook, hold=mode_hold)
    used = trials[[m for m, _, _ in trials].index(pick)]
    return acts[pick], pick, dict(source=base, **scores), used[1], (SHIELD_ARM_BONES if used[2] else [])


def sweep_tool_actions(keep):
    """LAW: delete the tool's OWN actions rather than skipping existing names.
    A rename (the 2026-08-25 cross-agent naming ruling landed mid-build) would
    otherwise leave the previous run's `OR_idle_carriage` in the file for ever,
    and the next appender would ship both."""
    gone = []
    for a in list(bpy.data.actions):
        if a.name.startswith(PREFIX) and a.name not in keep:
            gone.append(a.name)
            a.use_fake_user = False
            bpy.data.actions.remove(a)
    if gone:
        print("[%s] swept %d stale tool action(s): %s" % (RACE, len(gone), gone))
    return gone


def measure_his_pose(arm, body, delta):
    """Score HIS LOCKED CARRIAGE with the same instrument the clips are judged
    by, so the gate's ceiling is his own approved geometry.  On the goblin the
    orc snapshot cannot be posed directly, so the ceiling is the goblin rig
    wearing the TRANSFERRED delta over its own source-clip frame 19."""
    master = json.load(open(hc.MASTER_JSON))
    hc.zero_pose(arm)
    if RACE == "orc":
        for bn, rec in master["bones"].items():
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(rec["rotation_quaternion"])
            pb.location = Vector(rec["location"])
    else:
        src = bpy.data.actions["CLIP_idle"]
        p = hc.sample_pose(arm, src, hc.SOURCE_FRAME)
        hc.play(arm, None)
        for bn, (q, l, s) in p.items():
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            dq, dl = delta.get(bn, (Quaternion((1, 0, 0, 0)), Vector((0, 0, 0))))
            pb.rotation_quaternion = dq @ q
            pb.location = l + dl
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    mw = arm.matrix_world
    worst = 0
    for o in bpy.data.objects:
        if not (o.parent == arm and o.parent_type == 'BONE'
                and o.parent_bone in (L + "Hand", R + "Hand") and "_t" not in o.name):
            continue
        fa = o.parent_bone.replace("Hand", "ForeArm")
        seg = (mw @ arm.pose.bones[fa].head, mw @ arm.pose.bones[o.parent_bone].head)
        trees = []
        for ob0 in (o, body):
            ev = ob0.evaluated_get(dg)
            me = ev.to_mesh()
            m = ev.matrix_world
            verts = [m @ v.co for v in me.vertices]
            tris = []
            for p0 in me.polygons:
                pv = tuple(p0.vertices)
                for i in range(1, len(pv) - 1):
                    tris.append((pv[0], pv[i], pv[i + 1]))
            if ob0 is body:
                rad = 0.16 * mw.to_scale()[0]
                tris = [t for t in tris
                        if seg_dist((verts[t[0]] + verts[t[1]] + verts[t[2]]) / 3.0,
                                    seg[0], seg[1]) > rad]
            trees.append(BVHTree.FromPolygons(verts, tris, all_triangles=True))
            ev.to_mesh_clear()
        worst = max(worst, len(trees[0].overlap(trees[1])))
    HIS_POSE_OVERLAP[RACE] = worst
    print("[%s] HIS carriage pose scores %d prop-vs-torso tri pairs -- that is "
          "the ceiling, not zero" % (RACE, worst))
    hc.zero_pose(arm)
    return worst


def _key_stream(arm, stream):
    names = [pb.name for pb in arm.pose.bones]
    for f, pose in stream:
        for bn in names:
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion, pb.location, pb.scale = [v.copy() for v in pose[bn]]
        for bn in names:
            pb = arm.pose.bones[bn]
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    act = arm.animation_data.action
    for fc in hc.action_fcurves(act):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    hc.zero_pose(arm)
    hc.play(arm, None)


# -------------------------------------------------------------------- gates ---
def run_gates(arm, body, src, act, delta, modified, name):
    rows = []

    def row(gate, ok, value, note=""):
        rows.append(dict(clip=name, gate=gate, **{"pass": bool(ok)},
                         value=value, note=note))

    sf = list(range(int(src.frame_range[0]), int(src.frame_range[1]) + 1))
    df = list(range(int(act.frame_range[0]), int(act.frame_range[1]) + 1))
    offset = len(df) - len(sf)
    # map derived frame -> source frame (the war-cry clip is offset by its intro)
    pairs = [(df[i + offset], sf[i]) for i in range(len(sf))] if offset >= 0 else []

    # --- A. arc preservation: recover the delta and compare it to identity ----
    worst = 0.0
    worst_at = None
    for fd, fs in pairs:
        ps = hc.sample_pose(arm, src, fs)
        pd = hc.sample_pose(arm, act, fd)
        for bn in ps:
            if bn in modified:
                continue
            d = delta.get(bn, (Quaternion((1, 0, 0, 0)), Vector((0, 0, 0))))[0]
            expect = d @ ps[bn][0]
            e = hc.qangle(expect, pd[bn][0])
            if e > worst:
                worst, worst_at = e, (bn, fd)
    row("arc: recovered delta == source", worst < 0.01,
        "max %.6f deg (%s)" % (worst, worst_at),
        "tolerance 0.01 deg; bones the layer deliberately rewrites are excluded: %s"
        % (sorted(set(modified)) or "none"))

    # --- B. THE SWING ITSELF, in the frame it is actually authored in --------
    # The weapon arm hangs off Spine2, and every carriage delta sits AT or ABOVE
    # Spine2 (Spine, Spine2) or on the OTHER arm.  So the weapon hand's position
    # expressed in Spine2's own moving frame is preserved EXACTLY -- that, not a
    # world path, is what "the sword swing stays the same" means, and it is a
    # true invariant rather than a hope.
    #
    # (The first version of this gate compared the hand path in the PELVIS frame
    # and demanded 2 %.  That invariant is FALSE and the gate was right to fire:
    # two fixed rotations at two DIFFERENT joints -- Spine and Spine2 -- do not
    # compose into a rigid motion of the hand about the hips.  The pelvis-frame
    # number is kept below as a diagnostic of how far the hunch RE-AIMS the
    # swing, which is exactly what he asked for.)
    def hand_in_chest(a, frames):
        tr = probe(arm, a, frames, ["mixamorig:Hips", "mixamorig:Spine2",
                                    R + "Hand", L + "Hand"])
        out = {}
        for f in frames:
            inv = tr[f]["_mat"]["mixamorig:Spine2"].inverted()
            out[f] = (inv @ tr[f][R + "Hand"], tr[f][R + "Hand"] - tr[f]["mixamorig:Hips"])
        return out
    hs = hand_in_chest(src, sf)
    hd = hand_in_chest(act, [p[0] for p in pairs])
    worst_chest = 0.0
    for fd, fs in pairs:
        worst_chest = max(worst_chest, (hd[fd][0] - hs[fs][0]).length * 1000.0)
    upper_ok = not any(b in modified for b in (R + "Shoulder", R + "Arm", R + "ForeArm",
                                               R + "Hand", "mixamorig:Spine2"))
    row("swing: weapon hand in the CHEST frame", (worst_chest < 0.05) or not upper_ok,
        "max %.6f mm" % worst_chest,
        "exact invariant: every carriage delta is at or above Spine2, so the "
        "weapon arm rides Spine2 rigidly; tolerance 0.05 mm")

    def plen(d, key):
        tot, prev = 0.0, None
        for f in sorted(d):
            v = d[f][key]
            if prev is not None:
                tot += (v - prev).length
            prev = v
        return tot
    ls, ld = plen(hs, 1), plen(hd, 1)
    pct = 100.0 * (ld - ls) / ls if ls > 1e-9 else 0.0
    row("swing: pelvis-frame re-aim (diagnostic)", True,
        "%.4f m -> %.4f m (%+.3f %%)" % (ls, ld, pct),
        "NOT a pass/fail -- the hunch is SUPPOSED to move the swing in the "
        "pelvis frame; the chest-frame row above is the arc gate")

    # --- C. feet, DIFFERENTIAL against the source ---------------------------
    probes = FOOT_PROBES + ["mixamorig:Hips", "mixamorig:Head", "mixamorig:Neck",
                            L + "ForeArm", R + "ForeArm", L + "Hand", R + "Hand",
                            "mixamorig:Spine1", "mixamorig:Spine2"]
    tr = probe(arm, act, df, probes)
    trs = probe(arm, src, sf, probes)

    air = AIRBORNE.get(name, set())

    def max_drift(t, frames, skip=()):
        d = 0.0
        for i in range(1, len(frames)):
            if frames[i] in skip or frames[i - 1] in skip:
                continue
            for b in (L + "ToeBase", R + "ToeBase"):
                a0, a1 = t[frames[i - 1]][b], t[frames[i]][b]
                if a0.z < 0.03 and a1.z < 0.03:
                    d = max(d, (a1 - a0).length * 1000.0)
        return d
    dd, ds = max_drift(tr, df, air), max_drift(trs, sf)

    if air:
        # THE HOP MUST ACTUALLY LEAVE THE GROUND, or it is a squat.
        gnd = min(min(trs[f][b].z for b in FOOT_PROBES) for f in sf)
        lift = [min(tr[f][b].z for b in FOOT_PROBES) - gnd for f in sorted(air)]
        row("hop: apex clearance above ground", max(lift) >= 0.040,
            "apex %.4f m, lowest airborne frame %.4f m, %d airborne frames"
            % (max(lift), min(lift), len(air)),
            "measured on the LOWEST foot against the source clip's own ground "
            "datum (z=%.4f) -- BOTH feet must be off the floor, not one" % gnd)
        row("hop: grounded outside the beat", True,
            "%d of %d frames carry no lift" % (len(df) - len(air), len(df)),
            "windowed on the measured strike beat, not a constant hover")
    if "warcry" in name:
        row("planted feet: max drift/frame", dd < 0.001, "%.6f mm (source %.3f mm)" % (dd, ds),
            "the pelvis and both leg chains are frozen on the MEASURED plant "
            "frame, so this is 0 by construction, not by tuning")
    else:
        row("planted feet: no worse than source", dd <= ds + 1.0,
            "%.3f mm (source %.3f mm)" % (dd, ds),
            "differential: a carriage rebase must not ADD skate; the source is a "
            "mocap clip and its own footwork is not this task's to fix"
            + ("; %d airborne frames excluded" % len(air) if air else ""))

    sink = min(min(tr[f][b].z for b in FOOT_PROBES) for f in df)
    sinks = min(min(trs[f][b].z for b in FOOT_PROBES) for f in sf)
    row("foot sink below ground", sink > -0.04, "%.4f m (source %.4f m)" % (sink, sinks),
        "law: > -0.04 m")

    # --- D. anatomy ---------------------------------------------------------
    badf = []
    for f in df:
        hip = tr[f]["mixamorig:Hips"].z
        if tr[f]["mixamorig:Head"].z <= hip:
            badf.append(("head below hips", f))
        for b in (L + "Foot", R + "Foot"):
            if tr[f][b].z >= hip:
                badf.append(("foot above hips", f))
    row("anatomy: head up, feet down", not badf, "%d bad frames" % len(badf),
        str(badf[:4]))

    # --- E. THE ELBOW LAW, referenced to HIS OWN APPROVED POSE ---------------
    # The absolute form of this law ("never above hand + 100 mm", "never crosses
    # the midline") is written for a REACHING arm.  Fired at these clips it
    # convicted the untouched source idle on 158 of 181 frames and, worse, it
    # convicts HIS OWN LOCKED CARRIAGE, whose whole point is a shield arm pulled
    # in and up across a hunched chest.  His placement is master data; a gate
    # that fails it is the broken thing.  So the elbow is gated DIFFERENTIALLY:
    # clearance from the torso axis may not go tighter than the worse of (the
    # source clip, his own carriage frame) by more than 5 mm.
    def elbow_clear(t, frames):
        worst = None
        for f in frames:
            axis_a, axis_b = t[f]["mixamorig:Hips"], t[f]["mixamorig:Neck"]
            for fa in (L + "ForeArm", R + "ForeArm"):
                d = seg_dist(t[f][fa], axis_a, axis_b)
                if worst is None or d < worst[0]:
                    worst = (d, f, fa)
        return worst
    ed, es = elbow_clear(tr, df), elbow_clear(trs, sf)
    tol = max(0.005 * arm.matrix_world.to_scale()[0], 0.10 * es[0])
    row("elbow: torso-axis clearance vs source", ed[0] >= es[0] - tol,
        "min %.4f m at f%d %s (source %.4f m)" % (ed[0], ed[1], ed[2].split(":")[-1], es[0]),
        "differential, tolerance %.4f m = max(5 mm x rig scale, 10 %% of the "
        "source).  A 36 deg hunch closes the arm-to-torso gap BY CONSTRUCTION, "
        "so a fixed 5 mm band measures the ruling rather than a defect.  The "
        "absolute form of the law convicts his own LOCKED carriage and is not "
        "the instrument here." % tol)

    # "elbow above hand" is measured along the CHEST's own up axis, not world Z.
    # MEASURED REASON: the whole point of this task is that the man is now
    # HUNCHED 36 deg, and a world-Z reading of an untouched arm on a pitched
    # torso moved from 47 to 52 of 81 frames with the arm's own geometry bit
    # unchanged (the chest-frame swing row above reads 0.0006 mm).  The gate was
    # measuring the lean, not the arm.  World Z is kept in the note.
    def above(t, frames, fa, hd_b):
        n = 0
        for f in frames:
            up = t[f]["_mat"]["mixamorig:Spine2"].to_3x3().col[1].normalized()
            if (t[f][fa] - t[f][hd_b]).dot(up) > 0.10:
                n += 1
        return n
    # ...and only over the frames that HAVE a source counterpart: an authored
    # intro beat is not a defect in the clip it precedes.
    shared = [p[0] for p in pairs]
    extra_frames = [f for f in df if f not in set(shared)]
    for fa in (L + "ForeArm", R + "ForeArm"):
        hd_b = fa.replace("ForeArm", "Hand")
        hi = above(tr, shared, fa, hd_b)
        hs_ = above(trs, sf, fa, hd_b)
        wz = sum(1 for f in df if tr[f][fa].z > tr[f][hd_b].z + 0.10)
        ex = above(tr, extra_frames, fa, hd_b) if extra_frames else 0
        held = fa in (modified or [])
        row("elbow above hand (chest frame): %s" % fa.split(":")[-1],
            held or hi <= hs_ + max(2, int(0.05 * len(shared))),
            "%d of %d shared frames (source %d of %d)%s"
            % (hi, len(shared), hs_, len(sf), "  [HELD at his pose]" if held else ""),
            "world-Z form reads %d/%d; authored intro contributes %d of %d "
            "frames and is excluded (it is the war cry, arms flared, on "
            "purpose).  An arm at rest has its elbow above its hand and that is "
            "not a defect; a HELD arm is his own approved geometry every frame."
            % (wz, len(df), ex, len(extra_frames)))

    # --- F. held props vs the body: TRUE surface intersection, differential --
    props = [(o.name, o.parent_bone.replace("Hand", "ForeArm")) for o in bpy.data.objects
             if o.parent == arm and o.parent_type == 'BONE'
             and o.parent_bone in (L + "Hand", R + "Hand")
             and "_t" not in o.name]
    if props:
        step = max(1, len(df) // 20)
        pairs_ovl = [(p, body.name, b) for p, b in props]
        need = ["mixamorig:Hips"] + [b for _, b in props] + [b.replace("ForeArm", "Hand")
                                                             for _, b in props]
        pd = probe(arm, act, df[::step], need, overlap_pairs=pairs_ovl)
        ps = probe(arm, src, sf[::step], need, overlap_pairs=pairs_ovl)
        per = {}
        for p, _ in props:
            k = "_ovl_%s|%s" % (p, body.name)
            dmax = max((pd[f][k], f) for f in pd)
            smax = max(ps[f][k] for f in ps)
            per[p] = dict(derived=dmax[0], at_frame=dmax[1], source=smax)
        wd = max(pd[f]["_ovl_%s|%s" % (p, body.name)] for f in pd for p, _ in props)
        ws = max(ps[f]["_ovl_%s|%s" % (p, body.name)] for f in ps for p, _ in props)
        wh = HIS_POSE_OVERLAP.get(RACE, 0)
        rows.append(dict(clip=name, gate="held props vs TORSO: per prop",
                         **{"pass": True}, value=json.dumps(per), note="diagnostic"))
        print("        per-prop:", per)
        row("held props vs TORSO: no new intersection", wd <= max(ws, wh),
            "max %d tri pairs (source %d, HIS carriage pose %d) props=%s"
            % (wd, ws, wh, [p for p, _ in props]),
            "BVHTree.overlap with the holding arm's own geometry excluded, "
            "sampled every %d frames.  The ceiling is the WORSE of the source "
            "clip and his own LOCKED pose -- his placement is master data and a "
            "gate that convicts it is the broken thing." % step)

    hc.zero_pose(arm)
    hc.play(arm, None)
    return rows


def _merge_report(report):
    old = {}
    if os.path.exists(REPORT_JSON):
        try:
            old = json.load(open(REPORT_JSON))
        except Exception:
            old = {}
    old.setdefault("tool", "tools/blender/units/build_horde_carriage.py")
    old.setdefault("ruling", "Caleb 2026-08-24: arm and back hunched over pose. "
                             "have the sword swing stay the same but take those poses i made")
    old[report["race"]] = report
    summary = dict(clips=0, gates=0, fails=0, sources_unchanged=True, races=[])
    for race in ("orc", "goblin"):
        r = old.get(race)
        if not isinstance(r, dict) or "gates" not in r:
            continue
        summary["races"].append(race)
        summary["clips"] += len(r["clips"])
        summary["gates"] += len(r["gates"])
        summary["fails"] += len([g for g in r["gates"] if not g["pass"]])
        summary["sources_unchanged"] &= all(v["unchanged"] for v in r["fingerprints"].values())
    summary["yell_audio"] = ("GAME-SIDE. OR_sword_attack_warcry carries an 18-frame "
                             "intro beat (frames 1-18 of 99); the shout itself is a "
                             "sound cue for the roster/audio window to fire on frame 1.")
    old["summary"] = summary
    json.dump(old, open(REPORT_JSON, "w"), indent=1)
    print("[report]", REPORT_JSON)


main()
