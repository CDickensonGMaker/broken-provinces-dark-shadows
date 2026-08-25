"""Clean-room verify: EMPTY file, append the saved review the way a consumer would,
reset every pose bone to identity first, then evaluate and gate on numbers.

The inside-mesh test is inside_lib's ray-march parity, and it VALIDATES itself on a
known-inside and a known-outside point for every mesh before it is trusted -- the
first pass used find_nearest + normal side at a 0.6 m capture radius and reported
0.597 m of "penetration" for an elbow plainly clear of the animal.
"""
import json, math, os, sys
import bpy
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inside_lib as IL

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
_A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = _A[0] if _A else os.path.join(ROOT, r"production\cavalry_attack_review.blend")
J = json.load(open(os.path.join(ROOT, r"production\mounted_riding_pose.json")))
REIN = json.load(open(os.path.join(ROOT, r"production\rein_grip_point.json")))
SPEC = json.load(open(os.path.join(ROOT, r"production\mounted_attack_swings.json")))
WANT = Vector(J["seat"]["butt_in_seat_frame_metres"])
HIS_ELBOW = J["left_arm_signature"]["elbow_angle_deg"]

SUF = {"knight_lance": "", "knight_lance_charge": ".001", "knight_spear": ".002",
       "knight_spear_charge": ".003", "knight_arming_sword": ".004",
       "knight_horseman_axe": ".005", "provincial_swords": ".006", "archer": ".007"}
WEAPON = {"knight_lance": "he_knight_lance", "knight_lance_charge": "he_knight_lance.001",
          "knight_spear": "he_knight_spear", "knight_spear_charge": "he_knight_spear.001",
          "knight_arming_sword": "he_knight_arming_sword",
          "knight_horseman_axe": "he_knight_horseman_axe",
          "provincial_swords": "he_provincial_swords_sword"}
BODY = {"knight_lance": "he_knight_body", "knight_lance_charge": "he_knight_body.001",
        "knight_spear": "he_knight_body.002", "knight_spear_charge": "he_knight_body.003",
        "knight_arming_sword": "he_knight_body.004",
        "knight_horseman_axe": "he_knight_body.005",
        "provincial_swords": "he_provincial_swords_body"}

bpy.ops.wm.read_homefile(use_empty=True)
ONDISK = []
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    ONDISK = list(src.actions)
    dst.collections = list(src.collections)
# NOTHING MAY HAVE BEEN STOMPED.  A pass that "appends" is only honest if every
# datablock that was there before is still on disk afterwards.  (Fake-user state is
# NOT preserved through libraries.load, so it is checked by open_preserved.py, which
# opens the file rather than appending from it.)
KEEP = ["CAV_ATK_%s_%s" % (t, k) for t in
        ("knight_lance", "knight_lance_charge", "knight_spear", "knight_spear_charge",
         "knight_arming_sword", "knight_horseman_axe", "provincial_swords", "archer")
        for k in ("rider", "mount")]
missing = [n for n in KEEP if n not in ONDISK]
print("preserved on disk: %d/%d of the original CAV_ATK_* actions" % (len(KEEP) - len(missing), len(KEEP)))
assert not missing, "STOMPED: %s" % missing
for c in bpy.data.collections:
    if c.name not in [x.name for x in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(c)
sc = bpy.context.scene

# CLEAN ROOM: identity every pose bone before the action is evaluated, so an
# authoring leftover cannot stand in for a keyed value.
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        for pb in o.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.scale = (1, 1, 1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def seg_dist(a, b, c, d):
    return min((a.lerp(b, i / 12.0) - c.lerp(d, j / 12.0)).length
               for i in range(13) for j in range(13))


def long_axis_local(o):
    dm = o.dimensions
    i = max(range(3), key=lambda k: dm[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), dm[i]


rows, FAIL, WARN = [], [], []
for S in SPEC:
    tag = S["tag"]; suf = SUF[tag]
    rig = bpy.data.objects[S["rig"]]
    hrig = bpy.data.objects["horse_rig" + suf]
    seat = bpy.data.objects["SEAT" + suf]; butt = bpy.data.objects["BUTT" + suf]
    horse = bpy.data.objects["horse" + suf]; w = bpy.data.objects[WEAPON[tag]]
    assert rig.animation_data.action.name == S["action"], "%s plays %s" % (
        tag, rig.animation_data.action.name)
    print("== %s" % tag)
    ht = IL.bvh_of(horse, dg); IL.validate(ht, horse, "horse" + suf)

    nf = max(1, S["frames"])
    m = dict(tag=tag, action=S["action"], src=S["source"], win=S["window"], frames=nf,
             licence=[S.get("licence_elev_deg"), S.get("licence_yaw_deg")]
             if S.get("licence_yaw_deg") is not None else None)
    seat_err = []; lelb = []; relb = []; ext = []; eah = []; eout = []; lean = []
    anat = 0; behind = 0; e_horse = 0; e_torso = 0; w_horse = 0; w_deep = 0.0
    slide = 0.0; cross = -9.0; w_larm = 9.0; hgap = 9.0; hspd = []
    prev_toes = None; prev_rh = None; rein_miss = []
    lax, WLEN = long_axis_local(w)
    for f in range(1, nf + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        M = rig.matrix_world
        g = lambda b: M @ rig.pose.bones["mixamorig:" + b].head
        Ms = seat.matrix_world
        Rs = Ms.to_3x3().normalized().to_4x4(); Rs.translation = Ms.translation
        seat_err.append((Rs.inverted() @ butt.matrix_world.translation - WANT).length * 1000)
        LS, LE, LH = g("LeftArm"), g("LeftForeArm"), g("LeftHand")
        lelb.append(math.degrees((LS - LE).normalized().angle((LH - LE).normalized())))
        rs, re_, rh = g("RightArm"), g("RightForeArm"), g("RightHand")
        relb.append(math.degrees((rs - re_).normalized().angle((rh - re_).normalized())))
        ext.append((rs - rh).length / (rig.pose.bones["mixamorig:RightArm"].length
                                       + rig.pose.bones["mixamorig:RightForeArm"].length))
        chest, hips, head = g("Spine1"), g("Hips"), g("Head")
        sp, sp2, neck = g("Spine"), g("Spine2"), g("Neck")
        eah.append(max(0.0, re_.z - (rh.z + 0.10)))
        eout.append(max(0.0, -1.0 * (re_.x - chest.x) - 0.26))
        lean.append(math.degrees((sp2 - sp).angle(Vector((0, 0, 1)))))
        lf, rf, lk, rk = g("LeftFoot"), g("RightFoot"), g("LeftLeg"), g("RightLeg")
        if not (head.z > hips.z and lf.z < hips.z and rf.z < hips.z
                and lk.z < hips.z and rk.z < hips.z):
            anat += 1
        if (rh - chest).dot(Vector((0, -1, 0))) < -0.05:
            behind += 1
        cross = max(cross, rh.x - chest.x)          # rider faces -Y, his right is -x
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
        hit = False
        for i in range(41):
            dpt = IL.depth(ht, b0.lerp(t0, i / 40.0))
            if dpt > 0:
                hit = True; w_deep = max(w_deep, dpt)
        w_horse += hit
        w_larm = min(w_larm, seg_dist(b0, t0, LS, LE), seg_dist(b0, t0, LE, LH))
        toes = (g("LeftToeBase"), g("RightToeBase"))
        if prev_toes:
            slide = max(slide, max((toes[i] - prev_toes[i]).length * 1000 for i in (0, 1)))
        prev_toes = toes
        if prev_rh:
            hspd.append((rh - prev_rh).length * 1000)
        prev_rh = rh.copy()
        st = REIN["units"].get(tag)
        if st:
            rein_miss.append((LH - (Vector(st["mount_local"])
                                    + Vector((hrig.location.x, 0, 0)))).length * 1000)
        if f == 1:
            m["rein_hand_mount_local"] = [round(v, 5) for v in
                                          (LH - Vector((hrig.location.x, 0, 0)))]

    sc.frame_set(1); bpy.context.view_layer.update()
    hand = rig.matrix_world @ rig.pose.bones[w.parent_bone].head
    co = [w.matrix_world @ v.co for v in w.data.vertices]
    adir = (w.matrix_world.to_3x3() @ lax).normalized()
    c0 = sum(co, Vector()) / len(co); dv = hand - c0
    m["weapon_len_m"] = round(WLEN, 3)
    m["shaft_miss_mm"] = round((dv - adir * dv.dot(adir)).length * 1000, 1)
    m["nearest_vertex_mm"] = round(min((hand - c).length for c in co) * 1000, 1)
    m["weapon_gate"] = "shaft" if WLEN >= 1.20 else "nearest"
    m["weapon_gate_mm"] = m["shaft_miss_mm"] if WLEN >= 1.20 else m["nearest_vertex_mm"]

    m.update(seat_err_max_mm=round(max(seat_err), 4),
             rein_elbow_min=round(min(lelb), 3), rein_elbow_max=round(max(lelb), 3),
             rein_elbow_target=HIS_ELBOW,
             right_elbow_min=round(min(relb), 1), right_elbow_max=round(max(relb), 1),
             ext_max=round(max(ext), 3), elbow_above_hand_max_m=round(max(eah), 4),
             elbow_out_max_m=round(max(eout), 4),
             lean_min=round(min(lean), 1), lean_max=round(max(lean), 1),
             anat_bad=anat, hand_behind_chest=behind,
             cross_past_centreline_m=round(cross, 3),
             hand_to_hand_min_m=round(hgap, 3),
             shaft_to_rein_arm_min_m=round(w_larm, 3),
             elbow_in_horse=e_horse, elbow_in_torso=e_torso,
             weapon_in_horse_frames=w_horse, weapon_in_horse_deep_m=round(w_deep, 4),
             foot_slide_max_mm=round(slide, 4),
             hand_travel_max_mm=round(max(hspd) if hspd else 0.0, 1),
             rein_hand_to_station_mm=round(min(rein_miss), 1) if rein_miss else None)

    T = m["tag"]
    if m["seat_err_max_mm"] > 1.0: FAIL.append("%s seat %.3f mm" % (T, m["seat_err_max_mm"]))
    if max(abs(m["rein_elbow_max"] - HIS_ELBOW), abs(m["rein_elbow_min"] - HIS_ELBOW)) > 0.05:
        FAIL.append("%s rein elbow %.2f-%.2f vs his %.2f" % (T, m["rein_elbow_min"], m["rein_elbow_max"], HIS_ELBOW))
    if m["anat_bad"]: FAIL.append("%s anatomy bad on %d frames" % (T, m["anat_bad"]))
    if m["elbow_in_horse"]: FAIL.append("%s ELBOW IN THE HORSE %d frames" % (T, m["elbow_in_horse"]))
    if m["elbow_in_torso"]: FAIL.append("%s ELBOW IN THE TORSO %d frames" % (T, m["elbow_in_torso"]))
    if m["weapon_in_horse_frames"]: FAIL.append("%s WEAPON IN THE HORSE %d frames (%.3f m)" % (
        T, m["weapon_in_horse_frames"], m["weapon_in_horse_deep_m"]))
    if m["foot_slide_max_mm"] > 0.5: FAIL.append("%s foot slid %.2f mm/frame" % (T, m["foot_slide_max_mm"]))
    if m["shaft_to_rein_arm_min_m"] < 0.05: FAIL.append("%s blade %.0f mm from the rein arm" % (
        T, m["shaft_to_rein_arm_min_m"] * 1000))
    if m["hand_to_hand_min_m"] < 0.12: FAIL.append("%s hands %.0f mm apart" % (T, m["hand_to_hand_min_m"] * 1000))
    if m["weapon_gate_mm"] > (140 if m["weapon_gate"] == "shaft" else 120):
        FAIL.append("%s weapon %s %.0f mm over tolerance" % (T, m["weapon_gate"], m["weapon_gate_mm"]))
    if m["ext_max"] > 0.97: WARN.append("%s weapon-arm extension peaks %.3f (source clip's own overhead guard)" % (T, m["ext_max"]))
    if m["elbow_above_hand_max_m"] > 0.0: WARN.append("%s elbow rides %.0f mm above the hand+100" % (T, m["elbow_above_hand_max_m"] * 1000))
    if m["elbow_out_max_m"] > 0.0: WARN.append("%s elbow flares %.0f mm past the rib limit" % (T, m["elbow_out_max_m"] * 1000))
    rows.append(m)

print("\n=== seat lock with the mount swept through its own gait ===")
for S in SPEC:
    tag = S["tag"]; suf = SUF[tag]
    rig = bpy.data.objects[S["rig"]]; hrig = bpy.data.objects["horse_rig" + suf]
    seat = bpy.data.objects["SEAT" + suf]; butt = bpy.data.objects["BUTT" + suf]
    keep = hrig.animation_data.action
    for gname in ("Idle", "Walk", "WalkSlow", "Charge", "Run"):
        cand = [a for a in bpy.data.actions if a.name.split(".")[0] == gname]
        if not cand:
            continue
        a = cand[0]
        hrig.animation_data.action = a
        if a.slots: hrig.animation_data.action_slot = a.slots[0]
        worst = 0.0
        for f in range(0, int(a.frame_range[1]) + 1, 3):
            sc.frame_set(f); bpy.context.view_layer.update()
            Ms = seat.matrix_world
            Rs = Ms.to_3x3().normalized().to_4x4(); Rs.translation = Ms.translation
            worst = max(worst, (Rs.inverted() @ butt.matrix_world.translation - WANT).length * 1000)
        print("  %-22s %-10s f0-%-4d seat error max %.4f mm" % (tag, a.name, a.frame_range[1], worst))
        if worst > 1.0: FAIL.append("%s seat drifts %.3f mm over %s" % (tag, worst, a.name))
    hrig.animation_data.action = keep
    if keep and keep.slots: hrig.animation_data.action_slot = keep.slots[0]

print("\n%-22s %3s %8s %15s %9s %6s %5s %6s %6s %6s %8s" % (
    "unit", "f", "seat_mm", "rein elbow", "R elbow", "ext", "anat", "elb>H", "elb>T",
    "wpn>H", "slide_mm"))
for m in rows:
    print("%-22s %3d %8.4f %6.2f-%-7.2f %4.0f-%-4.0f %6.3f %5d %6d %6d %6d %8.3f" % (
        m["tag"], m["frames"], m["seat_err_max_mm"], m["rein_elbow_min"], m["rein_elbow_max"],
        m["right_elbow_min"], m["right_elbow_max"], m["ext_max"], m["anat_bad"],
        m["elbow_in_horse"], m["elbow_in_torso"], m["weapon_in_horse_frames"],
        m["foot_slide_max_mm"]))
print("\n%-22s %8s %8s %8s %10s %9s %9s %9s %8s" % (
    "unit", "wpn_m", "gate", "gate_mm", "lean", "cross_m", "handgap", "shaft-Larm", "rein-stn"))
for m in rows:
    print("%-22s %8.2f %8s %8.1f %4.0f-%-4.0f %9.3f %9.3f %9.3f %8s" % (
        m["tag"], m["weapon_len_m"], m["weapon_gate"], m["weapon_gate_mm"],
        m["lean_min"], m["lean_max"], m["cross_past_centreline_m"],
        m["hand_to_hand_min_m"], m["shaft_to_rein_arm_min_m"], m["rein_hand_to_station_mm"]))
print("\nFAILS: %d" % len(FAIL))
for f in FAIL: print("  FAIL", f)
print("WARNINGS: %d" % len(WARN))
for f in WARN: print("  warn", f)
json.dump(dict(rows=rows, fails=FAIL, warnings=WARN),
          open(os.path.join(ROOT, r"production\mounted_attack_verify.json"), "w"), indent=1)
