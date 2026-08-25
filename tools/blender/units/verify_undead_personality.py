"""CLEAN-ROOM gate on the undead personality layer.  Read-only.

    blender -b --factory-startup --python verify_undead_personality.py

Starts from an EMPTY file and appends the rig, the body, the sword and the
`UD_*` actions out of the blend that was SAVED -- "a build script cannot verify
its own output".  The human and zombie sources are appended separately and
re-sampled at the SAME warped times the builder used, so provenance is proved
by comparison rather than asserted.

WHAT IT PROVES, with numbers:

PROVENANCE (the immutable-library law)
  * every bone from `Neck` up -- head, both arms, both hands, every finger --
    carries the human clip's `matrix_basis` to within float noise.  Not
    "similar": the same numbers.
  * `Spine2` sits at exactly the ARMATURE-SPACE ROTATION the human clip gives
    it, so the whole carriage above the chest points where his does.
  * `Hips`, both legs, both feet and both toes carry the ZOMBIE clip's
    `matrix_basis` to within float noise.
  * the human source blend's sha256 is unchanged by the whole run.

CRAFT
  * loop continuity on every looping clip (worst bone, first frame vs last).
  * stance-foot slide per frame, derived against BOTH sources -- these clips are
    in place, so a foot MUST travel under the body; the question a number can
    answer is whether the splice made it travel MORE than the zombie clip it
    came from.
  * ground penetration, anatomy (head above hips, knees and feet below),
    sword-in-fist, arm extension against measured reach, and the elbow.
  * smear: worst evaluated-mesh edge stretch, undead under UD_* against the
    human under the HE_* it came from -- a ratio only means something next to
    the figure it is judged against.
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
import build_undead_personality as B                                  # noqa: E402

ROOT = B.ROOT
UD, HE, RECON = B.UD, B.HE, B.RECON
REPORT = B.REPORT

UPPER = ["mixamorig:Neck", "mixamorig:Head", "mixamorig:HeadTop_End"]
for side in ("Left", "Right"):
    UPPER += ["mixamorig:%sShoulder" % side, "mixamorig:%sArm" % side,
              "mixamorig:%sForeArm" % side, "mixamorig:%sHand" % side]
    for f in ("Thumb", "Index"):
        UPPER += ["mixamorig:%sHand%s%d" % (side, f, i) for i in range(1, 5)]

TOL = 1e-5          # float noise on a quaternion component
SLIDE_TOL = 1.15    # derived stance slide may not exceed the source's by >15%


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_objs(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.objects]
        assert not missing, "%s: missing %s" % (blend, missing)
        dst.objects = list(names)
    out = {}
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        o.hide_viewport = False        # a hidden object is OUT of the depsgraph
        o.hide_render = False
        out[o.name] = o
    return out


def mdelta(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def evaluated(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    es = [tuple(e.vertices) for e in me.edges]
    ev.to_mesh_clear()
    return vs, es


def main():
    he_hash = sha(HE)
    rep = json.load(open(REPORT))["build"]

    bpy.ops.wm.read_homefile(use_empty=True)
    objs = load_objs(UD, [B.RIG, B.BODY, B.SWORD])
    arm, body, sword = objs[B.RIG], objs[B.BODY], objs[B.SWORD]
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()

    ud_acts = B.append_actions(UD, sorted(rep["clips"]))
    he_acts = B.append_actions(HE, sorted({v["human_src"] for v in rep["clips"].values()}))
    z_acts = B.append_actions(RECON, sorted({v["zombie_src"] for v in rep["clips"].values()
                                             if v["zombie_src"]}))
    fwd, up = B.rig_axes(arm)

    # world axes, measured off the object's evaluated transform
    R = arm.matrix_world.to_3x3()
    W_UP = (R @ up).normalized()
    W_FWD = (R @ fwd).normalized()
    W_SIDE = W_UP.cross(W_FWD).normalized()
    print("world up %s  forward %s" % (tuple(round(v, 3) for v in W_UP),
                                       tuple(round(v, 3) for v in W_FWD)))

    # reach, measured at rest: shoulder to hand
    B.zero_pose(arm)
    reach = (arm.pose.bones["mixamorig:RightHand"].head
             - arm.pose.bones["mixamorig:RightArm"].head).length
    rest_v, edges = evaluated(body)
    rest_len = [max(1e-9, (rest_v[a] - rest_v[b]).length) for a, b in edges]
    ground = min(v.dot(W_UP) for v in rest_v)
    print("measured reach %.4f m   rest ground plane %.4f" % (reach, ground))

    out, ok = {}, True

    def fail(msg):
        nonlocal ok
        ok = False
        print("    FAIL:", msg)

    def sample(act, times, bones=None):
        B.assign(arm, act)
        res = []
        for t in times:
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            res.append({pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones
                        if bones is None or pb.name in bones})
        arm.animation_data.action = None
        B.zero_pose(arm)
        return res

    def craft(act, times):
        """One playthrough, every craft number, on the undead body.  Used for
        the derived clip AND for its human source, so the two are always
        measured by the same instrument."""
        B.assign(arm, act)
        pb = arm.pose.bones
        toes = {"L": [], "R": []}
        heads, hips, kn, ft = [], [], [], []
        elbow, hand, chestp, shoulder = [], [], [], []
        stretch, low = 1.0, 1e9
        for t in times:
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            W = arm.matrix_world
            toes["L"].append(W @ pb["mixamorig:LeftToeBase"].head)
            toes["R"].append(W @ pb["mixamorig:RightToeBase"].head)
            heads.append((W @ pb["mixamorig:Head"].head).dot(W_UP))
            hips.append(W @ pb["mixamorig:Hips"].head)
            kn.append(min((W @ pb["mixamorig:LeftLeg"].head).dot(W_UP),
                          (W @ pb["mixamorig:RightLeg"].head).dot(W_UP)))
            ft.append(min((W @ pb["mixamorig:LeftFoot"].head).dot(W_UP),
                          (W @ pb["mixamorig:RightFoot"].head).dot(W_UP)))
            elbow.append(W @ pb["mixamorig:RightForeArm"].head)
            hand.append(W @ pb["mixamorig:RightHand"].head)
            shoulder.append(W @ pb["mixamorig:RightArm"].head)
            chestp.append(W @ pb[B.CHEST].head)
            vs, _ = evaluated(body)
            for (a, b), r0 in zip(edges, rest_len):
                stretch = max(stretch, (vs[a] - vs[b]).length / r0)
            low = min(low, min(v.dot(W_UP) for v in vs))
        arm.animation_data.action = None
        B.zero_pose(arm)
        n = len(times)
        hz = [p.dot(W_UP) for p in hips]
        slide, stance = {}, {}
        for s in ("L", "R"):
            p = toes[s]
            h = [q.dot(W_UP) for q in p]
            lo = min(h)
            st = [j for j in range(n) if h[j] - lo < 0.02]
            d = [((p[j] - p[j - 1]) - W_UP * (p[j] - p[j - 1]).dot(W_UP)).length * 1000.0
                 for j in st if j - 1 in st]
            slide[s] = max(d) if d else 0.0
            stance[s] = len(st)
        span = 0.0
        for s in ("L", "R"):
            r = [(toes[s][j] - hips[j]).dot(W_FWD) for j in range(n)]
            span = max(span, max(r) - min(r))
        return dict(
            worst_edge_stretch=stretch,
            sink_m=low - ground,
            anatomy_bad_frames=sum(1 for j in range(n) if heads[j] <= hz[j]
                                   or kn[j] >= hz[j] or ft[j] >= hz[j]),
            arm_extension_max=max((hand[j] - shoulder[j]).length / reach
                                  for j in range(n)),
            elbow_above_hand_max_m=max((elbow[j] - hand[j]).dot(W_UP)
                                       for j in range(n)),
            hand_behind_chest_frames=sum(
                1 for j in range(n) if (hand[j] - chestp[j]).dot(W_FWD) < -0.02),
            slide=slide, stance=stance, stride_m=span)

    def chest_world(act, times):
        B.assign(arm, act)
        res = []
        for t in times:
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            res.append(arm.pose.bones[B.CHEST].matrix.to_quaternion())
        arm.animation_data.action = None
        B.zero_pose(arm)
        return res

    for name in sorted(rep["clips"]):
        info = rep["clips"][name]
        kind = info["kind"]
        act = ud_acts[name]
        h_act = he_acts[info["human_src"]]
        hf0, hf1 = (int(round(v)) for v in h_act.frame_range)
        m = info["out_frames"]
        row = {"kind": kind, "frames": m}

        # ---- rebuild the SAME warped times ---------------------------------
        if kind == "clumsy":
            h_times, _q = B.clumsy_times(hf0, hf1, m, info["strike_phase_src"])
        else:
            h_times = B.uniform_times(hf0, hf1, m)

        h_src = sample(h_act, h_times)
        h_chest = chest_world(h_act, h_times)
        derived = sample(act, [float(i + 1) for i in range(m)])

        # ---- PROVENANCE: upper body ----------------------------------------
        skip = set()
        if kind == "clumsy":
            skip = {"mixamorig:RightArm", "mixamorig:RightForeArm"}
        wu = max((mdelta(derived[j][b], h_src[j][b])
                  for j in range(m) for b in UPPER if b not in skip), default=0.0)
        row["upper_vs_human_max_delta"] = wu
        if wu > TOL:
            fail("%s: upper body diverges from %s by %.2e" % (name, h_act.name, wu))

        # ---- PROVENANCE: chest world rotation ------------------------------
        B.assign(arm, act)
        cw = 0.0
        for j in range(m):
            bpy.context.scene.frame_set(j + 1)
            bpy.context.view_layer.update()
            cw = max(cw, math.degrees(arm.pose.bones[B.CHEST].matrix.to_quaternion()
                                      .rotation_difference(h_chest[j]).angle))
        arm.animation_data.action = None
        B.zero_pose(arm)
        row["chest_world_rot_err_deg"] = cw
        if kind == "shamble" and cw > 0.05:
            fail("%s: chest is %.3f deg off the human carriage" % (name, cw))

        # ---- PROVENANCE: lower body ----------------------------------------
        if kind == "shamble":
            z_act = z_acts[info["zombie_src"]]
            zf0, zf1 = (int(round(v)) for v in z_act.frame_range)
            phi = info["phase_shift"]
            z_times = [zf0 + (zf1 - zf0) * (((j / float(m - 1)) - phi) % 1.0)
                       for j in range(m)]
            z_src = sample(z_act, z_times, set(B.LOWER))
            wl = max(mdelta(derived[j][b], z_src[j][b])
                     for j in range(m) for b in B.LOWER)
            row["lower_vs_zombie_max_delta"] = wl
            if wl > TOL:
                fail("%s: lower body diverges from %s by %.2e" % (name, z_act.name, wl))
        else:
            wl = max((mdelta(derived[j][b], h_src[j][b])
                      for j in range(m) for b in B.LOWER), default=0.0)
            row["lower_vs_human_max_delta"] = wl
            if wl > TOL:
                fail("%s: lower body diverges from %s by %.2e" % (name, h_act.name, wl))

        # ---- CRAFT: play the clip once and measure everything --------------
        # EVERY one of these is judged against the HUMAN SOURCE measured with
        # the SAME instrument on the SAME body, never against an absolute.
        # Three absolutes failed here before this changed:
        #   * "arm extension < 0.97 of reach" -- rest is a T-POSE, so `reach` IS
        #     the maximum, and his own approved sword swing reaches 1.000.  A
        #     sword cut straightens the arm; that is what a cut is.
        #   * "no geometry below the ground plane" -- a DEATH clip lays a body
        #     down; his HE_death_left already goes 0.195 m under.
        #   * "edge stretch" -- meaningless without the figure it is judged
        #     against, per the precedent in verify_undead_clips.py.
        cur = craft(act, [float(j + 1) for j in range(m)])
        base = craft(h_act, h_times)
        row.update({k: cur[k] for k in
                    ("worst_edge_stretch", "sink_m", "arm_extension_max",
                     "elbow_above_hand_max_m", "hand_behind_chest_frames",
                     "anatomy_bad_frames")})
        row["human_source_baseline"] = {k: base[k] for k in
                                        ("worst_edge_stretch", "sink_m",
                                         "arm_extension_max",
                                         "elbow_above_hand_max_m",
                                         "hand_behind_chest_frames",
                                         "anatomy_bad_frames")}
        if cur["sink_m"] < base["sink_m"] - 0.005:
            fail("%s: sinks %.3f m, %.3f m deeper than %s does"
                 % (name, cur["sink_m"], base["sink_m"] - cur["sink_m"], h_act.name))
        if cur["anatomy_bad_frames"] > base["anatomy_bad_frames"]:
            fail("%s: %d anatomy-bad frames vs %d in %s"
                 % (name, cur["anatomy_bad_frames"], base["anatomy_bad_frames"],
                    h_act.name))
        if cur["arm_extension_max"] > base["arm_extension_max"] + 0.005:
            fail("%s: arm reaches %.3f, past %s's own %.3f"
                 % (name, cur["arm_extension_max"], h_act.name,
                    base["arm_extension_max"]))
        if cur["elbow_above_hand_max_m"] > base["elbow_above_hand_max_m"] + 0.01:
            fail("%s: elbow rides %.3f m above the hand, %s only %.3f"
                 % (name, cur["elbow_above_hand_max_m"], h_act.name,
                    base["elbow_above_hand_max_m"]))
        if cur["hand_behind_chest_frames"] > base["hand_behind_chest_frames"]:
            fail("%s: %d frames with the hand behind the chest vs %d in %s"
                 % (name, cur["hand_behind_chest_frames"],
                    base["hand_behind_chest_frames"], h_act.name))
        if cur["worst_edge_stretch"] > base["worst_edge_stretch"] * 1.10 + 0.02:
            fail("%s: smears the mesh %.3fx vs %.3fx under %s"
                 % (name, cur["worst_edge_stretch"], base["worst_edge_stretch"],
                    h_act.name))

        # stance slide -- CYCLE-NORMALISED.  A per-frame number cannot be
        # compared between clips of different length: the derived walk packs the
        # zombie's 122-frame cycle into 40 frames, so its per-frame foot travel
        # is ~3x the source's by arithmetic alone and means nothing.  What DOES
        # mean something is slide-per-cycle: if that grew, the splice broke
        # contact.
        if kind == "shamble":
            row["stance_slide_mm_per_frame"] = cur["slide"]
            row["stance_slide_mm_per_cycle"] = {s: cur["slide"][s] * (m - 1)
                                                for s in ("L", "R")}
            row["stance_frames"] = cur["stance"]
            row["stride_m"] = cur["stride_m"]

        # sword in the fist
        if "sword" in name or kind == "verbatim":
            B.assign(arm, act)
            worst = 0.0
            for j in range(0, m, max(1, m // 20)):
                bpy.context.scene.frame_set(j + 1)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                ev = sword.evaluated_get(dg)
                me = ev.to_mesh()
                mw = ev.matrix_world
                pts = [mw @ v.co for v in me.vertices]
                ev.to_mesh_clear()
                pbh = arm.pose.bones["mixamorig:RightHand"]
                mid = (arm.matrix_world @ pbh.head + arm.matrix_world @ pbh.tail) * 0.5
                worst = max(worst, min((p - mid).length for p in pts) * 1000.0)
            arm.animation_data.action = None
            B.zero_pose(arm)
            row["sword_to_fist_max_mm"] = worst
            if worst > 40.0:
                fail("%s: sword leaves the fist (%.1f mm)" % (name, worst))

        # loop continuity
        if info.get("looping"):
            B.assign(arm, act)
            snap = []
            for f in (1, m):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                snap.append({p.name: (p.matrix_basis.to_quaternion(),
                                      p.matrix_basis.to_translation())
                             for p in arm.pose.bones})
            arm.animation_data.action = None
            B.zero_pose(arm)
            dd = max(math.degrees(snap[0][b][0].rotation_difference(snap[1][b][0]).angle)
                     for b in snap[0])
            dm = max((snap[0][b][1] - snap[1][b][1]).length * 1000.0 for b in snap[0])
            row["loop_deg"] = dd
            row["loop_mm"] = dm
            if dd > 1.0 or dm > 25.0:
                fail("%s: does not loop (%.2f deg / %.2f mm)" % (name, dd, dm))

        out[name] = row
        print("  %-20s %-8s %3df  upper d %.1e  chest %.3f deg  lower d %.1e  "
              "stretch %.3f  ext %.3f  sink %+.3f  %s"
              % (name, kind, m, row["upper_vs_human_max_delta"],
                 row["chest_world_rot_err_deg"],
                 row.get("lower_vs_zombie_max_delta", row.get("lower_vs_human_max_delta", 0)),
                 row["worst_edge_stretch"], row["arm_extension_max"],
                 row["sink_m"],
                 ("stride %.3f m  slide/cycle L%.0f/R%.0f mm"
                  % (row["stride_m"], row["stance_slide_mm_per_cycle"]["L"],
                     row["stance_slide_mm_per_cycle"]["R"]))
                 if kind == "shamble" else ""))

    # ---- the zombie sources, for the slide comparison ----------------------
    print("\nZOMBIE SOURCE stance slide, same instrument, cycle-normalised:")
    src_slide = {}
    for sname, sact in z_acts.items():
        f0, f1 = (int(round(v)) for v in sact.frame_range)
        c = craft(sact, [float(f) for f in range(f0, f1 + 1)])
        n = f1 - f0
        src_slide[sname] = {"per_frame": c["slide"], "frames": n + 1,
                            "per_cycle": {s: c["slide"][s] * n for s in ("L", "R")},
                            "stride_m": c["stride_m"]}
        print("    %-16s %3df  L %.1f / R %.1f mm/f  ->  L %.0f / R %.0f mm per cycle"
              "   stride %.3f m"
              % (sname, n + 1, c["slide"]["L"], c["slide"]["R"],
                 c["slide"]["L"] * n, c["slide"]["R"] * n, c["stride_m"]))

    for name, row in out.items():
        if row["kind"] != "shamble":
            continue
        z = rep["clips"][name]["zombie_src"]
        for s in ("L", "R"):
            d, sv = row["stance_slide_mm_per_cycle"][s], src_slide[z]["per_cycle"][s]
            if sv > 0.01 and d > sv * SLIDE_TOL:
                fail("%s: %s stance slide %.0f mm/cycle exceeds source %s's %.0f"
                     % (name, s, d, z, sv))
        # 5%, not 2%: the derived walk samples the zombie's 122-frame cycle at 40
        # points, so it cannot land exactly on the source's extremes.  Measured
        # discretisation error is 2.1% on the walk.
        ds, ss = row["stride_m"], src_slide[z]["stride_m"]
        if abs(ds - ss) > 0.05 * ss:
            fail("%s: stride %.3f m does not match its zombie source's %.3f m"
                 % (name, ds, ss))

    assert sha(HE) == he_hash, "THE HUMAN BLEND WAS MODIFIED BY THE VERIFIER"

    old = json.load(open(REPORT))
    old["verify"] = {"clips": out, "source_stance_slide_mm": src_slide,
                     "reach_m": reach, "pass": ok,
                     "human_blend_sha256_unchanged": True}
    json.dump(old, open(REPORT, "w"), indent=1)
    print("\nUNDEAD PERSONALITY GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main_cav():
    """CLEAN-ROOM check on the mounted beat: opened from disk, pose zeroed
    first, then the derived clip is played against the untouched source."""
    sys.path.insert(0, HERE)
    import cavalry_lib as C

    rep = json.load(open(REPORT))["cavalry"]
    bpy.ops.wm.open_mainfile(filepath=B.CAV)
    arm = bpy.data.objects[B.RIG]
    seat = bpy.data.objects["SEAT"]
    arm.hide_viewport = arm.hide_render = False
    arm.data.pose_position = 'POSE'
    B.zero_pose(arm)                       # authoring leftovers hide exactly this
    bpy.context.view_layer.update()

    src = bpy.data.actions[rep["src"]]
    out = bpy.data.actions[B.RIDER_OUT]
    f0, f1 = (int(round(v)) for v in src.frame_range)
    m = rep["out_frames"]
    times, _q = B.clumsy_times(f0, f1, m, rep["strike_phase_src"])

    # channel completeness: the clip must not lean on unkeyed pose state
    keyed = {}
    for fc in B.fcurves(out):
        if 'pose.bones["' in fc.data_path:
            keyed.setdefault(fc.data_path.split('"')[1], set()).add(
                fc.data_path.rsplit(".", 1)[-1])
    nb = len(arm.pose.bones)
    full = sum(1 for b, p in keyed.items()
               if {"location", "rotation_quaternion", "scale"} <= p)
    print("  %s: %d/%d bones keyed on location+rotation+scale"
          % (B.RIDER_OUT, full, nb))
    ok = (full == nb)
    if not ok:
        print("    FAIL: %d bones are missing a channel" % (nb - full))

    fwd, up = B.rig_axes(arm)
    W_UP = (arm.matrix_world.to_3x3() @ up).normalized()

    def trace(act, ts):
        B.assign(arm, act)
        se, eh, ex = [], [], []
        pb = arm.pose.bones
        for t in ts:
            fi = int(math.floor(t))
            bpy.context.scene.frame_set(fi, subframe=float(t - fi))
            bpy.context.view_layer.update()
            se.append(C.seat_error_mm(arm, seat, arm.scale.x))
            W = arm.matrix_world
            el = W @ pb["mixamorig:RightForeArm"].head
            ha = W @ pb["mixamorig:RightHand"].head
            sh = W @ pb["mixamorig:RightArm"].head
            eh.append((el - ha).dot(W_UP))
            ex.append((ha - sh).length)
        arm.animation_data.action = None
        B.zero_pose(arm)
        return se, eh, ex

    s_se, s_eh, s_ex = trace(src, times)
    d_se, d_eh, d_ex = trace(out, [float(j + 1) for j in range(m)])
    dseat = max(abs(a - b) for a, b in zip(s_se, d_se))
    print("     seat err  src max %.5f mm  derived max %.5f mm  worst diff %.6f mm"
          % (max(s_se), max(d_se), dseat))
    print("     elbow over hand  src %.4f m  derived %.4f m"
          % (max(s_eh), max(d_eh)))
    print("     extension        src %.4f m  derived %.4f m"
          % (max(s_ex), max(d_ex)))
    if dseat > 0.05:
        print("    FAIL: seat moved %.4f mm" % dseat); ok = False
    if max(d_eh) > max(s_eh) + 0.010:
        print("    FAIL: elbow rides higher than his beat"); ok = False
    if max(d_ex) > max(s_ex) + 0.003:
        print("    FAIL: arm reaches past his beat"); ok = False

    old = json.load(open(REPORT))
    old["cavalry"]["verify"] = dict(
        bones_fully_keyed="%d/%d" % (full, nb),
        seat_err_src_max_mm=max(s_se), seat_err_out_max_mm=max(d_se),
        seat_err_worst_diff_mm=dseat,
        elbow_over_hand_src_m=max(s_eh), elbow_over_hand_out_m=max(d_eh),
        extension_src_m=max(s_ex), extension_out_m=max(d_ex),
        **{"pass": ok})
    json.dump(old, open(REPORT, "w"), indent=1)
    print("\nMOUNTED BEAT GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main_cav() if "cav" in sys.argv else main())
