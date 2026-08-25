"""CLEAN-ROOM verify of the beat correction pass.

Empty file -> append the SAVED review the way a consumer loads it -> reset every
pose bone to identity so an authoring leftover cannot stand in for a keyed value ->
evaluate -> gate on numbers.

The headline gate is new: at each of HIS beat frames the weapon-arm bone-local
loc/quat/scale must equal his json to 1e-4.  Everything else (seat, rein elbow,
anatomy, elbow-in-geometry, prop-to-hand) is the standing mounted gate set.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inside_lib as IL

# Grips whose matrix_basis is HIS LOCKED value.  A gap there is a fact about his
# placement, not a defect this pass may move -- it is reported, never "fixed".
HIS_LOCKED_GRIP = {"he_knight_horseman_axe", "he_knight_arming_sword",
                   "he_archer_longbow"}

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
_A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = _A[0] if _A else os.path.join(ROOT, r"production\cavalry_attack_review.blend")
BEATS = os.path.join(ROOT, r"production\knight_attack_beats")
J = json.load(open(os.path.join(ROOT, r"production\mounted_riding_pose.json")))
BUILD = json.load(open(os.path.join(ROOT, r"production\mounted_beat_attacks.json")))
WANT = Vector(J["seat"]["butt_in_seat_frame_metres"])
HIS_ELBOW = J["left_arm_signature"]["elbow_angle_deg"]
NF = 48


def beat(n):
    return json.load(open(os.path.join(BEATS, n)))


POLE = {"windup": beat("knight_lance_charge_beat_windup.json"),
        "peak": beat("knight_lance_charge_beat_peak_stab.json")}
SWING = {"windup": beat("knight_horseman_axe_beat_windup.json"),
         "mid": beat("knight_horseman_axe_beat_midswing.json"),
         "peak": beat("knight_horseman_axe_beat_peak_swing.json")}
ARCHER_BEAT = beat("archer_beat_mid_draw.json")
GRIPJ = {"he_knight_horseman_axe": beat("horseman_axe_grip_mounted_attack.json"),
         "he_knight_arming_sword": beat("arming_sword_grip_mounted_attack.json")}

SUF = {"knight_lance": "", "knight_lance_charge": ".001", "knight_spear": ".002",
       "knight_spear_charge": ".003", "knight_arming_sword": ".004",
       "knight_horseman_axe": ".005", "provincial_swords": ".006", "archer": ".007"}
WEAPON = {"knight_lance": "he_knight_lance", "knight_lance_charge": "he_knight_lance.001",
          "knight_spear": "he_knight_spear", "knight_spear_charge": "he_knight_spear.001",
          "knight_arming_sword": "he_knight_arming_sword",
          "knight_horseman_axe": "he_knight_horseman_axe",
          "provincial_swords": "he_provincial_swords_sword",
          "archer": "he_archer_longbow"}
ARM = ["mixamorig:RightShoulder", "mixamorig:RightArm",
       "mixamorig:RightForeArm", "mixamorig:RightHand"]

# ---------------------------------------------------------------- load & preserve
bpy.ops.wm.read_homefile(use_empty=True)
RIDE_NAMES = ["CAV_RIDE_lance_couched", "CAV_RIDE_lance_couched_mount"]
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    ONDISK = list(src.actions)
    dst.collections = list(src.collections)
    # the ride clip is not the ACTIVE action on anything, so appending collections
    # alone would not bring it -- and "not found" would look like "not written".
    dst.actions = [n for n in src.actions if n in RIDE_NAMES]
KEEP = ["CAV_ATK_%s_%s" % (t, k) for t in SUF for k in ("rider", "mount")]
KEEP += ["CAV_SWING_%s_rider" % t for t in SUF if t != "archer"]
KEEP += ["HE_mocap_spear_thrust", "HE_mocap_sword_cut_a", "HE_mocap_sword_cut_b",
         "HE_bow_draw", "HE_bow_aim", "HE_bow_loose", "HE_idle", "HE_walk",
         "Idle", "Walk", "WalkSlow"]
missing = [n for n in KEEP if n not in ONDISK]
print("preserved on disk: %d/%d prior actions" % (len(KEEP) - len(missing), len(KEEP)))
NEW = ["CAV_BEAT_%s_rider" % t for t in SUF] + \
      ["CAV_BEAT_archer_bowstring", "CAV_RIDE_lance_couched", "CAV_RIDE_lance_couched_mount"]
absent = [n for n in NEW if n not in ONDISK]
print("new on disk:      %d/%d" % (len(NEW) - len(absent), len(NEW)))
assert not missing, "STOMPED: %s" % missing
assert not absent, "NOT WRITTEN: %s" % absent

for c in bpy.data.collections:
    if c.name not in [x.name for x in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(c)
sc = bpy.context.scene

# CLEAN ROOM
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        for pb in o.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.scale = (1, 1, 1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

FAIL, WARN, rows = [], [], []


def qdiff(a, b):
    a = a.normalized(); b = b.normalized()
    if a.dot(b) < 0:
        b = Quaternion((-b.w, -b.x, -b.y, -b.z))
    return max(abs(a[i] - b[i]) for i in range(4))


def seg_dist(a, b, c, d):
    return min((a.lerp(b, i / 12.0) - c.lerp(d, j / 12.0)).length
               for i in range(13) for j in range(13))


def long_axis_local(o):
    dm = o.dimensions
    i = max(range(3), key=lambda k: dm[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), dm[i]


# ------------------------------------------------------------------ the grip lock
print("\n=== his LOCKED grips ===")
for oname, g in GRIPJ.items():
    o = bpy.data.objects[oname]
    d = max(abs(o.matrix_basis[r][c] - g["matrix_basis"][r][c])
            for r in range(4) for c in range(4))
    print("  %-28s max |matrix_basis - his| = %.2e" % (oname, d))
    if d > 1e-6:
        FAIL.append("%s grip is not his locked matrix_basis (%.2e)" % (oname, d))
bow = bpy.data.objects["he_archer_longbow"]
d = max(abs(bow.matrix_basis[r][c] - ARCHER_BEAT["bow_matrix_basis"][r][c])
        for r in range(4) for c in range(4))
print("  %-28s max |matrix_basis - his| = %.2e  (parent %s / %s)"
      % ("he_archer_longbow", d, bow.parent.name if bow.parent else None, bow.parent_bone))
if d > 1e-6:
    FAIL.append("bow is not on his placement (%.2e)" % d)
if bow.parent_bone != "mixamorig:LeftHand":
    FAIL.append("bow is not bone-parented to mixamorig:LeftHand")
assert bow.data.shape_keys and "Drawn" in bow.data.shape_keys.key_blocks, "bow has no string"

# ------------------------------------------------------------------- per unit
for B in BUILD["units"]:
    tag = B["tag"]; suf = SUF[tag]; fam = B["family"]
    rig = bpy.data.objects[B["rig"]]
    seat = bpy.data.objects["SEAT" + suf]; butt = bpy.data.objects["BUTT" + suf]
    horse = bpy.data.objects["horse" + suf]; w = bpy.data.objects[WEAPON[tag]]
    assert rig.animation_data.action.name == B["action"], "%s plays %s" % (
        tag, rig.animation_data.action.name)
    print("\n== %s  (%s)" % (tag, B["action"]))
    ht = IL.bvh_of(horse, dg)
    if tag == "knight_lance":
        IL.validate(ht, horse, "horse" + suf)
    m = dict(tag=tag, action=B["action"], family=fam, frames=NF,
             residual_cap_deg=B["residual_cap_deg"])

    # ---- HIS BEATS, bone-local, at the beat frames -----------------------
    if fam == "pole":
        BSET = {"windup": POLE["windup"], "peak": POLE["peak"]}
        which = ["mixamorig:RightArm", "mixamorig:RightForeArm",
                 "mixamorig:RightShoulder", "mixamorig:RightHand"]
    elif fam == "swing":
        BSET = {"windup": SWING["windup"], "mid": SWING["mid"], "peak": SWING["peak"]}
        which = ARM
    else:
        BSET = {"mid_draw": ARCHER_BEAT}
        which = ARM + ["mixamorig:LeftShoulder", "mixamorig:LeftArm",
                       "mixamorig:LeftForeArm", "mixamorig:LeftHand"]
    worst = 0.0; worst_at = ""
    for f, key in B["beat_frames"]:
        if key not in BSET:
            continue
        sc.frame_set(f); bpy.context.view_layer.update()
        for bn in which:
            pb = rig.pose.bones[bn]
            e = BSET[key]["bones"][bn]
            dq = qdiff(pb.rotation_quaternion, Quaternion(e["rotation_quaternion"]))
            dl = max(abs(pb.location[i] - e["location"][i]) for i in range(3))
            ds = max(abs(pb.scale[i] - e["scale"][i]) for i in range(3))
            v = max(dq, dl, ds)
            if v > worst:
                worst, worst_at = v, "%s f%d %s" % (key, f, bn.split(":")[-1])
        print("   beat %-9s f%-3d  max |bone-local - his| over %d bones = %.2e"
              % (key, f, len(which), worst))
    m["beat_max_err"] = worst
    m["beat_worst_at"] = worst_at
    if worst > 1e-4:
        FAIL.append("%s beat mismatch %.2e at %s" % (tag, worst, worst_at))

    # ---- the whole clip ---------------------------------------------------
    seat_err = []; lelb = []; relb = []; ext = []; lext = []; eah = []; eout = []
    anat = 0; behind = 0; e_horse = 0; e_torso = 0; w_horse = 0; w_deep = 0.0
    w_horse_beat = 0; w_beat_deep = 0.0; w_horse_frames = []
    slide = 0.0; hgap = 9.0; w_larm = 9.0; prev_toes = None
    lax, WLEN = long_axis_local(w)
    BEATF = set(f for f, _ in B["beat_frames"])
    for f in range(1, NF + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        M = rig.matrix_world
        g = lambda b: M @ rig.pose.bones["mixamorig:" + b].head
        Ms = seat.matrix_world
        Rs = Ms.to_3x3().normalized().to_4x4(); Rs.translation = Ms.translation
        seat_err.append((Rs.inverted() @ butt.matrix_world.translation - WANT).length * 1000)
        LS, LE, LH = g("LeftArm"), g("LeftForeArm"), g("LeftHand")
        lelb.append(math.degrees((LS - LE).normalized().angle((LH - LE).normalized())))
        lext.append((LS - LH).length / (rig.pose.bones["mixamorig:LeftArm"].length
                                        + rig.pose.bones["mixamorig:LeftForeArm"].length))
        rs, re_, rh = g("RightArm"), g("RightForeArm"), g("RightHand")
        relb.append(math.degrees((rs - re_).normalized().angle((rh - re_).normalized())))
        ext.append((rs - rh).length / (rig.pose.bones["mixamorig:RightArm"].length
                                       + rig.pose.bones["mixamorig:RightForeArm"].length))
        chest, hips, head = g("Spine1"), g("Hips"), g("Head")
        sp, neck = g("Spine"), g("Neck")
        eah.append(max(0.0, re_.z - (rh.z + 0.10)))
        eout.append(max(0.0, -1.0 * (re_.x - chest.x) - 0.26))
        lf, rf, lk, rk = g("LeftFoot"), g("RightFoot"), g("LeftLeg"), g("RightLeg")
        if not (head.z > hips.z and lf.z < hips.z and rf.z < hips.z
                and lk.z < hips.z and rk.z < hips.z):
            anat += 1
        if (rh - chest).dot(Vector((0, -1, 0))) < -0.05:
            behind += 1
        hgap = min(hgap, (rh - LH).length)
        if any(IL.inside(ht, rs.lerp(re_, k / 8.0)) for k in range(9)) or \
           any(IL.inside(ht, re_.lerp(rh, k / 8.0)) for k in range(9)):
            e_horse += 1
        ax = neck - sp
        u = max(0.0, min(1.0, (re_ - sp).dot(ax) / ax.length_squared))
        if (re_ - (sp + ax * u)).length < 0.115:
            e_torso += 1
        co = [w.matrix_world @ v.co for v in w.data.vertices]
        c0 = sum(co, Vector()) / len(co)
        dd = (w.matrix_world.to_3x3() @ lax).normalized()
        lo = min((c - c0).dot(dd) for c in co); hi = max((c - c0).dot(dd) for c in co)
        b0, t0 = c0 + dd * lo, c0 + dd * hi
        hit = 0.0
        for i in range(41):
            dpt = IL.depth(ht, b0.lerp(t0, i / 40.0))
            hit = max(hit, dpt)
        if hit > 0:
            if f in BEATF:
                w_horse_beat += 1; w_beat_deep = max(w_beat_deep, hit)
            else:
                w_horse += 1; w_deep = max(w_deep, hit)
            w_horse_frames.append(f)
        if fam != "archer":
            w_larm = min(w_larm, seg_dist(b0, t0, LS, LE), seg_dist(b0, t0, LE, LH))
        toes = (g("LeftToeBase"), g("RightToeBase"))
        if prev_toes:
            slide = max(slide, max((toes[i] - prev_toes[i]).length * 1000 for i in (0, 1)))
        prev_toes = toes

    # ---- is the prop IN THE FIST? ----------------------------------------
    # Three instruments were compared and two of them lie:
    #   nearest-VERTEX  -- a PSX pole has rings only at its ends, so it reads a
    #                      metre for a shaft running straight through the fist;
    #   point-to-AXIS   -- the "axis" is the line through the VERTEX CENTROID, and
    #                      on an axe (head off to one side) or a curved bow stave
    #                      that line is not the haft at all: it read 171 mm for an
    #                      axe the render shows crossing the fingers.
    # The honest one is the distance to the prop's SURFACE (BVH find_nearest) from
    # the KNUCKLE (bone tail) -- the bone head is the wrist, ~40 mm behind the palm.
    sc.frame_set(1); bpy.context.view_layer.update()
    pbh = rig.pose.bones[w.parent_bone]
    Mr = rig.matrix_world
    ev = w.evaluated_get(dg); me_ = ev.to_mesh()
    wt = BVHTree.FromPolygons([w.matrix_world @ v.co for v in me_.vertices],
                              [list(p.vertices) for p in me_.polygons],
                              all_triangles=False, epsilon=0.0)
    ev.to_mesh_clear()
    def surf(p):
        h = wt.find_nearest(p, 2.0)
        return round(h[3] * 1000, 1) if h[0] is not None else 9999.0
    m["prop_surface_from_wrist_mm"] = surf(Mr @ pbh.head)
    m["prop_surface_from_fist_mm"] = surf(Mr @ ((pbh.head + pbh.tail) / 2))
    m["prop_surface_from_knuckle_mm"] = surf(Mr @ pbh.tail)
    hand = Mr @ pbh.head
    co = [w.matrix_world @ v.co for v in w.data.vertices]
    adir = (w.matrix_world.to_3x3() @ lax).normalized()
    c0 = sum(co, Vector()) / len(co); dv = hand - c0
    m["weapon_len_m"] = round(WLEN, 3)
    m["shaft_miss_mm"] = round((dv - adir * dv.dot(adir)).length * 1000, 1)
    m["nearest_vertex_mm"] = round(min((hand - c).length for c in co) * 1000, 1)
    m["grip_is_his_locked"] = w.name in HIS_LOCKED_GRIP
    m["weapon_gate_mm"] = m["prop_surface_from_knuckle_mm"]

    m.update(seat_err_max_mm=round(max(seat_err), 4),
             rein_elbow_min=round(min(lelb), 3), rein_elbow_max=round(max(lelb), 3),
             bow_arm_ext_max=round(max(lext), 3),
             right_elbow_min=round(min(relb), 1), right_elbow_max=round(max(relb), 1),
             ext_max=round(max(ext), 3), elbow_above_hand_max_m=round(max(eah), 4),
             elbow_out_max_m=round(max(eout), 4), anat_bad=anat,
             hand_behind_chest=behind, hand_to_hand_min_m=round(hgap, 3),
             shaft_to_rein_arm_min_m=round(w_larm, 3) if fam != "archer" else None,
             elbow_in_horse=e_horse, elbow_in_torso=e_torso,
             weapon_in_horse_frames=w_horse, weapon_in_horse_deep_m=round(w_deep, 4),
             weapon_in_horse_at_his_beats=w_horse_beat,
             weapon_in_horse_at_his_beats_deep_m=round(w_beat_deep, 4),
             weapon_in_horse_frame_list=w_horse_frames,
             foot_slide_max_mm=round(slide, 4))

    # ---- the archer's string ---------------------------------------------
    if fam == "archer":
        kb = bow.data.shape_keys.key_blocks
        APEX_D = Vector(ARCHER_BEAT["drawn_apex_bow_local"])
        moved = [i for i in range(len(bow.data.vertices))
                 if (kb["Drawn"].data[i].co - kb["Basis"].data[i].co).length > 1e-5]
        shift = sum((kb["Drawn"].data[i].co - kb["Basis"].data[i].co for i in moved),
                    Vector()) / len(moved)
        APEX_S = APEX_D - shift
        bf = [f for f, k in B["beat_frames"] if k == "mid_draw"][0]
        lf_ = [f for f, k in B["beat_frames"] if k == "loose"][0]
        gaps = []
        vals = []
        for f in range(1, NF + 1):
            sc.frame_set(f); bpy.context.view_layer.update()
            v = kb["Drawn"].value
            vals.append(v)
            apex = bow.matrix_world @ (APEX_S + (APEX_D - APEX_S) * v)
            gaps.append((apex - (rig.matrix_world
                                 @ rig.pose.bones["mixamorig:RightHand"].head)).length * 1000)
        m["string_apex_to_draw_hand_at_beat_mm"] = round(gaps[bf - 1], 2)
        m["string_apex_to_draw_hand_max_while_held_mm"] = round(
            max(gaps[:bf]), 2)
        m["drawn_at_nock"] = round(vals[0], 5)
        m["drawn_at_beat"] = round(vals[bf - 1], 5)
        m["drawn_after_loose_max"] = round(max(vals[lf_ - 1:]), 5)
        m["drawn_release_frames"] = sum(1 for i in range(bf, NF) if vals[i] > 0.001)
        if m["string_apex_to_draw_hand_at_beat_mm"] > 5.0:
            FAIL.append("archer string apex %.1f mm from the draw hand at his beat"
                        % m["string_apex_to_draw_hand_at_beat_mm"])
        if m["drawn_at_nock"] > 0.001:
            FAIL.append("archer string not slack at nock (%.4f)" % m["drawn_at_nock"])
        if m["drawn_after_loose_max"] > 0.001:
            FAIL.append("archer string not slack after loose (%.4f)" % m["drawn_after_loose_max"])
        if m["string_apex_to_draw_hand_max_while_held_mm"] > 20.0:
            FAIL.append("archer string leaves the draw hand by %.0f mm mid-draw"
                        % m["string_apex_to_draw_hand_max_while_held_mm"])

    # ---- gates ------------------------------------------------------------
    T = tag
    if m["seat_err_max_mm"] > 1.0:
        FAIL.append("%s seat %.3f mm" % (T, m["seat_err_max_mm"]))
    if fam != "archer" and max(abs(m["rein_elbow_max"] - HIS_ELBOW),
                               abs(m["rein_elbow_min"] - HIS_ELBOW)) > 0.05:
        FAIL.append("%s rein elbow %.2f-%.2f vs his %.2f"
                    % (T, m["rein_elbow_min"], m["rein_elbow_max"], HIS_ELBOW))
    if m["anat_bad"]:
        FAIL.append("%s anatomy bad on %d frames" % (T, m["anat_bad"]))
    if m["elbow_in_horse"]:
        FAIL.append("%s ELBOW IN THE HORSE %d frames" % (T, m["elbow_in_horse"]))
    if m["elbow_in_torso"]:
        FAIL.append("%s ELBOW IN THE TORSO %d frames" % (T, m["elbow_in_torso"]))
    if m["weapon_in_horse_frames"]:
        FAIL.append("%s WEAPON IN THE HORSE %d frames between beats (%.0f mm, frames %s)"
                    % (T, m["weapon_in_horse_frames"], m["weapon_in_horse_deep_m"] * 1000,
                       m["weapon_in_horse_frame_list"]))
    if m["weapon_in_horse_at_his_beats"]:
        WARN.append("%s weapon enters the horse %.0f mm AT HIS OWN BEAT frame(s) %s -- "
                    "his pose, the beat wins; needs his eye"
                    % (T, m["weapon_in_horse_at_his_beats_deep_m"] * 1000,
                       [f for f in m["weapon_in_horse_frame_list"] if f in BEATF]))
    if m["foot_slide_max_mm"] > 0.5:
        FAIL.append("%s foot slid %.2f mm/frame" % (T, m["foot_slide_max_mm"]))
    if fam != "archer" and m["shaft_to_rein_arm_min_m"] < 0.05:
        FAIL.append("%s blade %.0f mm from the rein arm" % (T, m["shaft_to_rein_arm_min_m"] * 1000))
    if fam != "archer" and m["hand_to_hand_min_m"] < 0.12:
        FAIL.append("%s hands %.0f mm apart" % (T, m["hand_to_hand_min_m"] * 1000))
    if m["weapon_gate_mm"] > 70.0:
        (WARN if m["grip_is_his_locked"] else FAIL).append(
            "%s prop sits %.0f mm off the knuckle (%.0f mm off the fist centre)%s"
            % (T, m["prop_surface_from_knuckle_mm"], m["prop_surface_from_fist_mm"],
               " -- HIS LOCKED grip, reproduced exactly from his own scene; needs his eye"
               if m["grip_is_his_locked"] else ""))
    if m["ext_max"] > 0.97:
        WARN.append("%s weapon-arm extension peaks %.3f" % (T, m["ext_max"]))
    if fam == "archer" and m["bow_arm_ext_max"] > 0.97:
        WARN.append("archer BOW arm extension peaks %.3f -- HIS beat is a locked-out "
                    "bow arm (0.993); the beat wins" % m["bow_arm_ext_max"])
    if m["elbow_above_hand_max_m"] > 0.0:
        WARN.append("%s elbow rides %.0f mm above hand+100 (his beat)"
                    % (T, m["elbow_above_hand_max_m"] * 1000))
    if m["elbow_out_max_m"] > 0.0:
        WARN.append("%s elbow flares %.0f mm past the rib limit" % (T, m["elbow_out_max_m"] * 1000))
    rows.append(m)

# ------------------------------------------------------- the derived riding clip
print("\n=== derived riding clip ===")
lance = bpy.data.objects["PSXRig_knight"]
hrig = bpy.data.objects["horse_rig"]
seat = bpy.data.objects["SEAT"]; butt = bpy.data.objects["BUTT"]
keepA, keepH = lance.animation_data.action, hrig.animation_data.action
ra = bpy.data.actions[BUILD["ride"]["rider"]]
ma = bpy.data.actions[BUILD["ride"]["mount"]]
lance.animation_data.action = ra; lance.animation_data.action_slot = ra.slots[0]
hrig.animation_data.action = ma; hrig.animation_data.action_slot = ma.slots[0]
wq = 0.0; se = []; le = []; bz = []
for f in range(1, NF + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    Ms = seat.matrix_world
    Rs = Ms.to_3x3().normalized().to_4x4(); Rs.translation = Ms.translation
    se.append((Rs.inverted() @ butt.matrix_world.translation - WANT).length * 1000)
    M = lance.matrix_world
    g = lambda b: M @ lance.pose.bones["mixamorig:" + b].head
    LS, LE, LH = g("LeftArm"), g("LeftForeArm"), g("LeftHand")
    le.append(math.degrees((LS - LE).normalized().angle((LH - LE).normalized())))
    bz.append((hrig.matrix_world @ hrig.pose.bones["Back"].head).z)
    for bn in ("mixamorig:RightArm", "mixamorig:RightForeArm"):
        pb = lance.pose.bones[bn]
        wq = max(wq, qdiff(pb.rotation_quaternion,
                           Quaternion(POLE["windup"]["bones"][bn]["rotation_quaternion"])))
RIDE = dict(rider=ra.name, mount=ma.name, frames=NF,
            weapon_arm_vs_his_windback_max=wq,
            seat_err_max_mm=round(max(se), 4),
            rein_elbow_min=round(min(le), 3), rein_elbow_max=round(max(le), 3),
            horse_back_travel_mm=round((max(bz) - min(bz)) * 1000, 1),
            loop_gap_mm=None)
sc.frame_set(1); bpy.context.view_layer.update()
p1 = [(hrig.matrix_world @ pb.head).copy() for pb in hrig.pose.bones]
sc.frame_set(NF); bpy.context.view_layer.update()
pN = [(hrig.matrix_world @ pb.head).copy() for pb in hrig.pose.bones]
RIDE["loop_gap_mm"] = round(max((p1[i] - pN[i]).length for i in range(len(p1))) * 1000, 2)
print("  %s + %s: weapon arm vs his wind-back %.2e, seat %.4f mm, rein elbow %.2f-%.2f, "
      "horse back rides %.1f mm, loop gap %.2f mm"
      % (RIDE["rider"], RIDE["mount"], RIDE["weapon_arm_vs_his_windback_max"],
         RIDE["seat_err_max_mm"], RIDE["rein_elbow_min"], RIDE["rein_elbow_max"],
         RIDE["horse_back_travel_mm"], RIDE["loop_gap_mm"]))
if RIDE["weapon_arm_vs_his_windback_max"] > 1e-4:
    FAIL.append("ride clip weapon arm is not his wind-back (%.2e)"
                % RIDE["weapon_arm_vs_his_windback_max"])
if RIDE["seat_err_max_mm"] > 1.0:
    FAIL.append("ride clip seat %.3f mm" % RIDE["seat_err_max_mm"])
if abs(RIDE["rein_elbow_max"] - HIS_ELBOW) > 0.05:
    FAIL.append("ride clip rein elbow %.2f" % RIDE["rein_elbow_max"])
lance.animation_data.action = keepA
if keepA and keepA.slots: lance.animation_data.action_slot = keepA.slots[0]
hrig.animation_data.action = keepH
if keepH and keepH.slots: hrig.animation_data.action_slot = keepH.slots[0]

# ------------------------------------------------------------------- the tables
print("\n%-22s %9s %8s %15s %9s %6s %5s %6s %6s %6s %8s" % (
    "unit", "beat_err", "seat_mm", "rein elbow", "R elbow", "ext", "anat", "elb>H",
    "elb>T", "wpn>H", "slide_mm"))
for m in rows:
    print("%-22s %9.2e %8.4f %6.2f-%-7.2f %4.0f-%-4.0f %6.3f %5d %6d %6d %6d %8.3f" % (
        m["tag"], m["beat_max_err"], m["seat_err_max_mm"], m["rein_elbow_min"],
        m["rein_elbow_max"], m["right_elbow_min"], m["right_elbow_max"], m["ext_max"],
        m["anat_bad"], m["elbow_in_horse"], m["elbow_in_torso"],
        m["weapon_in_horse_frames"], m["foot_slide_max_mm"]))
print("\n%-22s %7s %7s %7s %7s %6s %8s %10s %9s %5s" % (
    "unit", "wpn_m", "knuckl", "fist", "wrist", "HIS?", "handgap", "shaft-Larm",
    "behindcht", "cap"))
for m in rows:
    print("%-22s %7.2f %7.0f %7.0f %7.0f %6s %8.3f %10s %9d %5.1f" % (
        m["tag"], m["weapon_len_m"], m["prop_surface_from_knuckle_mm"],
        m["prop_surface_from_fist_mm"], m["prop_surface_from_wrist_mm"],
        "yes" if m["grip_is_his_locked"] else "-", m["hand_to_hand_min_m"],
        ("%.3f" % m["shaft_to_rein_arm_min_m"]) if m["shaft_to_rein_arm_min_m"] is not None else "-",
        m["hand_behind_chest"], m["residual_cap_deg"]))

print("\nFAILS: %d" % len(FAIL))
for f in FAIL:
    print("  FAIL", f)
print("WARNINGS: %d" % len(WARN))
for f in WARN:
    print("  warn", f)
json.dump(dict(rows=rows, ride=RIDE, fails=FAIL, warnings=WARN),
          open(os.path.join(ROOT, r"production\mounted_beat_verify.json"), "w"), indent=1)
