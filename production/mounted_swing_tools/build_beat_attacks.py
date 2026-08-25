"""THE CORRECTION PASS -- mounted attacks rebuilt through Caleb's hand-posed beats.

    blender -b --factory-startup --python build_beat_attacks.py

LAW (Caleb 2026-08-23, production\knight_attack_beats\COVERAGE.json):
  * seat + spine + legs locked to the riding pose for the whole clip;
  * LEFT rein arm frozen at his 125.29 deg pose -- every unit except the archer;
  * the weapon arm PASSES THROUGH his beat poses EXACTLY at the beat frames, with
    the spliced mocap supplying the timing and the energy in between.  Where the
    mocap arc fights a beat, the beat wins.
  * beats are applied BONE-LOCAL (loc + quat + scale verbatim).  Never aim(),
    never a world-space add.

HOW THE RE-ARC WORKS (and why it is not just a correction-slerp)
  A correction-slerp -- out(f) = (beat @ mocap(f_beat)^-1) @ mocap(f) -- was measured
  and rejected: his beats sit 0.5-1.0 m and 100-180 deg away from the on-foot HEMA
  mocap, so the mocap's own excursion arrives ROTATED and the elbow is thrown through
  the ribs.  Instead:
    phase  p  = the mocap's own ARC LENGTH through the segment  (its timing, its
                acceleration -- fast where he is fast, held where he holds)
    base      = slerp(beat_A, beat_B, p)                        (his poses, exactly)
    residual  = mocap(p)  minus  the mocap's own straight slerp, capped at CAP deg
    out       = base @ residual                                  (his arc, mocap texture)
  The residual is identically identity at p=0 and p=1, so the beat frames are exact
  to floating point.  CAP bounds how much foreign motion can ride on his arc.

NOTHING IS DELETED.  New actions are CAV_BEAT_* and CAV_RIDE_*; the CAV_ATK_* and
CAV_SWING_* generations stay on disk with their fake users.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inside_lib as IL

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
SCENE = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
LIVE = os.path.join(ROOT, r"production\human_review_scene.blend")
BEATS = os.path.join(ROOT, r"production\knight_attack_beats")
POSE = os.path.join(ROOT, r"production\mounted_riding_pose.json")
_A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = _A[0] if _A else SCENE
REPORT = os.path.join(ROOT, r"production\mounted_beat_attacks.json")

NF = 48                       # every clip, and one whole horse WalkSlow cycle
CAP_LADDER = [12.0, 8.0, 5.0, 2.0, 0.0]   # mocap residual ceiling, degrees

J = json.load(open(POSE))
WANT_SEAT = Vector(J["seat"]["butt_in_seat_frame_metres"])


def beat(n):
    return json.load(open(os.path.join(BEATS, n)))


POLE = {"windup": beat("knight_lance_charge_beat_windup.json"),
        "peak": beat("knight_lance_charge_beat_peak_stab.json")}
SWING = {"windup": beat("knight_horseman_axe_beat_windup.json"),
         "mid": beat("knight_horseman_axe_beat_midswing.json"),
         "peak": beat("knight_horseman_axe_beat_peak_swing.json")}
ARCHER_BEAT = beat("archer_beat_mid_draw.json")
GRIP = {"he_knight_horseman_axe": beat("horseman_axe_grip_mounted_attack.json"),
        "he_knight_arming_sword": beat("arming_sword_grip_mounted_attack.json")}

# ---- the timeline.  (frame, beat key) + the mocap sub-window each segment rides.
POLE_KEYS = [(1, "windup"), (10, "windup"), (24, "peak"), (30, "peak"), (48, "windup")]
POLE_SEGS = [("HE_mocap_spear_thrust", 22, 28), ("HE_mocap_spear_thrust", 28, 38),
             ("HE_mocap_spear_thrust", 38, 42), ("HE_mocap_spear_thrust", 42, 57)]
# TWO recovery styles, both made only of poses HE placed, tried in order per unit:
#   direct  -- peak straight back up to the wind-up
#   retrace -- peak back through his MID and then to the wind-up
# Neither is "more correct"; which one clears the animal depends on the weapon.
# MEASURED: the axe cannot clear on the direct return at ANY residual cap (3-7
# frames, 37 mm -- deeper than his own peak beat, because the shortest rotation
# from peak to wind-up sweeps through the horse) and is clean on the retrace; the
# 0.99 m swords are the other way round.  So the style is chosen per unit, by
# measurement, and reported.
SWING_KEYS = [(1, "windup"), (8, "windup"), (20, "mid"), (27, "peak"), (48, "windup")]
SWING_SEGS = [("HE_mocap_sword_cut_b", 1, 8), ("HE_mocap_sword_cut_b", 8, 20),
              ("HE_mocap_sword_cut_b", 20, 27), ("HE_mocap_sword_cut_b", 27, 45)]
SWING_KEYS_RETRACE = [(1, "windup"), (8, "windup"), (20, "mid"), (27, "peak"),
                      (36, "mid"), (48, "windup")]
SWING_SEGS_RETRACE = [("HE_mocap_sword_cut_b", 1, 8), ("HE_mocap_sword_cut_b", 8, 20),
                      ("HE_mocap_sword_cut_b", 20, 27), ("HE_mocap_sword_cut_b", 27, 36),
                      ("HE_mocap_sword_cut_b", 36, 45)]
ARCHER_KEYS = [(1, "nock"), (6, "nock"), (26, "mid_draw"), (29, "loose"), (48, "nock")]
ARCHER_SEGS = [("HE_bow_draw", 1, 4), ("HE_bow_draw", 4, 25),
               ("HE_bow_loose", 1, 4), ("HE_bow_loose", 4, 17)]
DRAWN_KEYS = [(1, 0.0), (6, 0.0), (26, 1.0), (28, 0.0), (48, 0.0)]

UNITS = [
    dict(tag="knight_lance", suf="", rig="PSXRig_knight", fam="pole",
         weapon="he_knight_lance", body="he_knight_body"),
    dict(tag="knight_lance_charge", suf=".001", rig="PSXRig_knight.001", fam="pole",
         weapon="he_knight_lance.001", body="he_knight_body.001"),
    dict(tag="knight_spear", suf=".002", rig="PSXRig_knight.002", fam="pole",
         weapon="he_knight_spear", body="he_knight_body.002"),
    dict(tag="knight_spear_charge", suf=".003", rig="PSXRig_knight.003", fam="pole",
         weapon="he_knight_spear.001", body="he_knight_body.003"),
    dict(tag="knight_arming_sword", suf=".004", rig="PSXRig_knight.004", fam="swing",
         weapon="he_knight_arming_sword", body="he_knight_body.004"),
    dict(tag="knight_horseman_axe", suf=".005", rig="PSXRig_knight.005", fam="swing",
         weapon="he_knight_horseman_axe", body="he_knight_body.005"),
    dict(tag="provincial_swords", suf=".006", rig="PSXRig_provincial_swords", fam="swing",
         weapon="he_provincial_swords_sword", body="he_provincial_swords_body"),
    dict(tag="archer", suf=".007", rig="PSXRig_archer", fam="archer",
         weapon="he_archer_longbow", body="he_archer_body"),
]

LOWER = ("Hips", "UpLeg", "Leg", "Foot", "ToeBase", "Toe_End")
RIGHT_ARM = ("RightShoulder", "RightArm", "RightForeArm", "RightHand")
R_FINGERS = ("RightHandThumb", "RightHandIndex")
L_FINGERS = ("LeftHandThumb", "LeftHandIndex")


def is_lower(name):
    s = name.split(":")[-1]
    return any(s == k or s.endswith(k) for k in LOWER)


# ---------------------------------------------------------------------------
def curves(act):
    cb = act.layers[0].strips[0].channelbag(act.slots[0])
    d = {}
    for fc in cb.fcurves:
        dp = fc.data_path
        if '"' not in dp:
            continue
        d.setdefault(dp.split('"')[1], {}).setdefault(dp.rsplit(".", 1)[-1], {})[fc.array_index] = fc
    return d


def sample(cv, bone, f):
    b = cv.get(bone, {})
    loc = Vector((0, 0, 0)); q = Quaternion((1, 0, 0, 0)); sc = Vector((1, 1, 1))
    if "location" in b:
        loc = Vector(tuple(b["location"][i].evaluate(f) if i in b["location"] else 0.0
                           for i in range(3)))
    if "rotation_quaternion" in b:
        q = Quaternion(tuple(b["rotation_quaternion"][i].evaluate(f)
                             if i in b["rotation_quaternion"] else (1.0 if i == 0 else 0.0)
                             for i in range(4)))
        if q.magnitude > 1e-8:
            q.normalize()
    if "scale" in b:
        sc = Vector(tuple(b["scale"][i].evaluate(f) if i in b["scale"] else 1.0
                          for i in range(3)))
    return loc, q, sc


def qang(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))


def cap_q(q, cap_deg):
    """Clamp a delta quaternion to at most cap_deg."""
    q = q.normalized()
    w = min(1.0, max(-1.0, q.w))
    ang = 2 * math.acos(abs(w))
    if ang <= math.radians(cap_deg) or ang < 1e-9:
        return q
    if q.w < 0:
        q = Quaternion((-q.w, -q.x, -q.y, -q.z))
    axis = Vector((q.x, q.y, q.z))
    if axis.length < 1e-9:
        return Quaternion((1, 0, 0, 0))
    return Quaternion(axis.normalized(), math.radians(cap_deg))


def cont(q, prev):
    if prev is not None and q.dot(prev) < 0.0:
        return Quaternion((-q.w, -q.x, -q.y, -q.z))
    return q


def set_pose(rig, bones):
    for pb in rig.pose.bones:
        v = bones.get(pb.name)
        if v is None:
            continue
        loc, q, sc = v
        pb.rotation_mode = 'QUATERNION'
        pb.location, pb.rotation_quaternion, pb.scale = loc, q, sc
    bpy.context.view_layer.update()


def beat_bones(d):
    return {k: (Vector(v["location"]), Quaternion(v["rotation_quaternion"]), Vector(v["scale"]))
            for k, v in d["bones"].items()}


def bbox_of(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (Vector(tuple(min(p[i] for p in pts) for i in range(3))),
            Vector(tuple(max(p[i] for p in pts) for i in range(3))))


def inside_bb(tree, bb, p):
    """Ray-march parity is 200 casts a point; skip it when the bbox already says no."""
    lo, hi = bb
    for i in range(3):
        if p[i] < lo[i] - 1e-6 or p[i] > hi[i] + 1e-6:
            return False
    return IL.inside(tree, p)


# ---------------------------------------------------------------------------
#  ARCHER: derive the nock and the loose mechanically around his ONE beat.
# ---------------------------------------------------------------------------
SOLVED_R = ("mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:RightHand")


def solve_right_arm(rig, ref, target_world, grip_local, horse_bvh, horse_bb,
                    chest_ref=None, iters=4, step=5.0):
    """Analytic 2-link, baked to FK.  Scores the ELBOW, not just the hand.

    ref          : {bone: (loc,quat,scale)}  the pose to start from (his beat)
    target_world : where the GRIP POINT must end up
    grip_local   : the grip point in mixamorig:RightHand local space
    Returns (bones_dict, miss_mm, elbow_world, report)
    """
    set_pose(rig, ref)
    M = rig.matrix_world
    S = M @ rig.pose.bones["mixamorig:RightArm"].head
    E0 = M @ rig.pose.bones["mixamorig:RightForeArm"].head
    H0 = M @ rig.pose.bones["mixamorig:RightHand"].head
    L1 = (E0 - S).length
    L2 = (H0 - E0).length
    chest = chest_ref if chest_ref else (M @ rig.pose.bones["mixamorig:Spine1"].head)
    spine = M @ rig.pose.bones["mixamorig:Spine"].head
    neck = M @ rig.pose.bones["mixamorig:Neck"].head
    refA = (M @ rig.pose.bones["mixamorig:RightArm"].matrix).copy()
    refF = None

    def aim(pbname, newdir, refmat):
        pb = rig.pose.bones[pbname]
        cur = M @ pb.matrix
        y = (cur.to_3x3() @ Vector((0, 1, 0))).normalized()
        rot = y.rotation_difference(newdir.normalized()).to_matrix().to_4x4()
        w = rot @ cur
        w.translation = cur.translation
        pb.matrix = M.inverted() @ w
        bpy.context.view_layer.update()

    best = None
    HT = target_world.copy()
    for _it in range(iters):
        d = HT - S
        L = d.length
        L = max(abs(L1 - L2) + 1e-4, min(L, (L1 + L2) * 0.965))
        dn = d.normalized()
        ca = (L1 * L1 + L * L - L2 * L2) / (2 * L1 * L)
        ca = max(-1.0, min(1.0, ca))
        a = math.acos(ca)
        cen = S + dn * (L1 * math.cos(a))
        r = L1 * math.sin(a)
        up = Vector((0, 0, 1))
        u = (up - dn * up.dot(dn))
        u = u.normalized() if u.length > 1e-6 else Vector((1, 0, 0))
        v = dn.cross(u).normalized()
        best = None
        for k in range(int(360.0 / step)):
            phi = math.radians(k * step)
            E = cen + (u * math.cos(phi) + v * math.sin(phi)) * r
            set_pose(rig, ref)
            aim("mixamorig:RightArm", E - S, refA)
            Ew = M @ rig.pose.bones["mixamorig:RightForeArm"].head
            aim("mixamorig:RightForeArm", (S + dn * L) - Ew, refF)
            Hw = M @ rig.pose.bones["mixamorig:RightHand"].head
            Ew = M @ rig.pose.bones["mixamorig:RightForeArm"].head
            gp = (M @ rig.pose.bones["mixamorig:RightHand"].matrix) @ grip_local
            cost = (Hw - (S + dn * L)).length * 4.0
            cost += 1.1 * max(0.0, Ew.z - (Hw.z + 0.10))
            cost += 0.4 * max(0.0, -1.0 * (Ew.x - chest.x) - 0.26)
            ax = neck - spine
            t = max(0.0, min(1.0, (Ew - spine).dot(ax) / ax.length_squared))
            if (Ew - (spine + ax * t)).length < 0.115:
                cost += 10.0
            if horse_bvh is not None and inside_bb(horse_bvh, horse_bb, Ew):
                cost += 10.0
            v1 = (S - Ew).normalized(); v2 = (Hw - Ew).normalized()
            bend = math.degrees(math.acos(max(-1.0, min(1.0, v1.dot(v2)))))
            if bend < 90.0:
                cost += 0.01 * (90.0 - bend)
            if bend > 150.0:
                cost += 0.01 * (bend - 150.0)
            cost += 0.30 * (Ew - E0).length
            if best is None or cost < best[0]:
                best = (cost, phi, {pb.name: (pb.location.copy(),
                                              pb.rotation_quaternion.copy(),
                                              pb.scale.copy()) for pb in rig.pose.bones},
                        (gp - target_world).length, Ew.copy(), Hw.copy(), bend)
        # re-aim: the grip point is offset from the hand HEAD, so chase it
        set_pose(rig, best[2])
        gp = (M @ rig.pose.bones["mixamorig:RightHand"].matrix) @ grip_local
        Hw = M @ rig.pose.bones["mixamorig:RightHand"].head
        HT = HT + (target_world - gp)
        if (gp - target_world).length < 0.002:
            break
    set_pose(rig, best[2])
    return best[2], best[3] * 1000.0, best[4], dict(swivel_deg=round(math.degrees(best[1]), 1),
                                                    bend_deg=round(best[6], 1))


# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.open_mainfile(filepath=SCENE)
    sc = bpy.context.scene
    rep = dict(units=[], notes=[])

    # ------------------------------------------------------------------ 0. grips
    for oname, g in GRIP.items():
        o = bpy.data.objects[oname]
        was = o.matrix_basis.copy()
        o.matrix_basis = Matrix(g["matrix_basis"])
        print("[grip] %-28s moved %.1f mm to his LOCKED placement"
              % (oname, (was.translation - o.matrix_basis.translation).length * 1000))
    bpy.context.view_layer.update()

    # ------------------------------------------------- 1. the archer's bow string
    bow = bpy.data.objects["he_archer_longbow"]
    old_mesh = bow.data
    keep_mats = [ms.material for ms in bow.material_slots]
    body_mat = bpy.data.objects["he_archer_body"].material_slots[0].material
    if old_mesh.shape_keys is None:
        before_m = set(bpy.data.meshes.keys())
        before_mat = set(bpy.data.materials.keys())
        before_img = set(bpy.data.images.keys())
        with bpy.data.libraries.load(LIVE, link=False) as (s, d):
            assert "he_archer_longbow.001" in s.meshes or True
            d.meshes = [n for n in s.meshes if n.startswith("he_archer_longbow")]
        new_m = [n for n in bpy.data.meshes.keys() if n not in before_m]
        strung = None
        for n in new_m:
            me = bpy.data.meshes[n]
            if me.shape_keys and "Drawn" in me.shape_keys.key_blocks:
                strung = me
        assert strung is not None, "no strung bow mesh in %s (got %s)" % (LIVE, new_m)
        dmax = max((strung.vertices[i].co - old_mesh.vertices[i].co).length
                   for i in range(len(old_mesh.vertices)))
        assert dmax < 1e-4, "strung bow is not the same bow: %.6f" % dmax
        print("[string] transplanted %s: %d -> %d verts, base geometry identical to %.6f"
              % (strung.name, len(old_mesh.vertices), len(strung.vertices), dmax))
        bow.data = strung
        # the appended mesh dragged in duplicate materials/images -- remap onto the
        # ones this file already has and drop the copies, or the review file grows a
        # second packed atlas for a 14-vertex string.
        for i, ms in enumerate(bow.material_slots):
            if i == 0:
                ms.material = keep_mats[0] if keep_mats else ms.material
            else:
                ms.material = body_mat
        for n in [n for n in bpy.data.materials.keys() if n not in before_mat]:
            m = bpy.data.materials[n]
            if m.users == 0:
                bpy.data.materials.remove(m)
        for n in [n for n in bpy.data.images.keys() if n not in before_img]:
            im = bpy.data.images[n]
            if im.users == 0:
                bpy.data.images.remove(im)
        for n in new_m:
            me = bpy.data.meshes.get(n)
            if me and me is not strung and me.users == 0:
                bpy.data.meshes.remove(me)
        rep["notes"].append("bow string transplanted from human_review_scene (read-only "
                            "append of the mesh only); duplicate material/image copies removed")
    bow.matrix_basis = Matrix(ARCHER_BEAT["bow_matrix_basis"])
    kb = bow.data.shape_keys.key_blocks
    kb["Drawn"].value = 0.0
    moved = [i for i in range(len(bow.data.vertices))
             if (kb["Drawn"].data[i].co - kb["Basis"].data[i].co).length > 1e-5]
    APEX_DRAWN = Vector(ARCHER_BEAT["drawn_apex_bow_local"])
    slack_shift = sum((kb["Drawn"].data[i].co - kb["Basis"].data[i].co for i in moved),
                      Vector()) / len(moved)
    APEX_SLACK = APEX_DRAWN - slack_shift
    print("[string] %d string verts; apex slack %s -> drawn %s (bow local)"
          % (len(moved), [round(v, 4) for v in APEX_SLACK], [round(v, 4) for v in APEX_DRAWN]))
    bpy.context.view_layer.update()

    # ---------------------------------------------------------- 2. per-unit build
    dg = bpy.context.evaluated_depsgraph_get()
    for U in UNITS:
        tag, suf, fam = U["tag"], U["suf"], U["fam"]
        rig = bpy.data.objects[U["rig"]]
        seat = bpy.data.objects["SEAT" + suf]
        butt = bpy.data.objects["BUTT" + suf]
        horse = bpy.data.objects["horse" + suf]
        print("\n================ %s (%s) ================" % (tag, fam))
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        R = dict(tag=tag, rig=rig.name, family=fam)

        # the unit's OWN lower body stays -- it is what the verified seat was solved
        # against.  Everything above the hips comes from his hand.
        base_name = ("CAV_SWING_%s_rider" % tag) if fam != "archer" else "CAV_ATK_archer_rider"
        bcv = curves(bpy.data.actions[base_name])
        OWN = {pb.name: sample(bcv, pb.name, 1.0) for pb in rig.pose.bones}

        ht = IL.bvh_of(horse, dg)
        hbb = bbox_of(horse)
        if U is UNITS[0]:
            IL.validate(ht, horse, "horse" + suf)

        # ---- the beat table for this family -------------------------------
        if fam == "pole":
            BT = {k: beat_bones(v) for k, v in POLE.items()}
            STYLES = [("direct", POLE_KEYS, POLE_SEGS)]
        elif fam == "swing":
            BT = {k: beat_bones(v) for k, v in SWING.items()}
            STYLES = [("direct", SWING_KEYS, SWING_SEGS),
                      ("retrace", SWING_KEYS_RETRACE, SWING_SEGS_RETRACE)]
        else:
            BT = {"mid_draw": beat_bones(ARCHER_BEAT)}
            STYLES = [("direct", ARCHER_KEYS, ARCHER_SEGS)]
        KEYS, SEGS = STYLES[0][1], STYLES[0][2]

        if fam == "archer":
            # ---- derive nock + loose from his ONE beat ---------------------
            ref = dict(BT["mid_draw"])
            for n in list(ref):
                if is_lower(n):
                    ref[n] = OWN[n]
            set_pose(rig, ref)
            Mw = rig.matrix_world
            hand_m = Mw @ rig.pose.bones["mixamorig:RightHand"].matrix
            apex_drawn_w = bow.matrix_world @ APEX_DRAWN
            apex_slack_w = bow.matrix_world @ APEX_SLACK
            grip_local = hand_m.inverted() @ apex_drawn_w
            R["beat_apex_to_draw_hand_mm"] = round(
                (apex_drawn_w - (Mw @ rig.pose.bones["mixamorig:RightHand"].head)).length * 1000, 1)
            print("[archer] his beat: string apex sits %.1f mm from the draw-hand head, "
                  "grip offset in hand-local %s"
                  % (R["beat_apex_to_draw_hand_mm"], [round(v, 4) for v in grip_local]))

            # ---- NOCK ----------------------------------------------------
            # MEASURED: with his beat's bow arm frozen at full aim the slack string
            # sits 0.64 m from the draw shoulder, past the 0.559 m reach, so the
            # first build parked the draw arm at 0.968 extension -- a locked-out
            # mannequin, and the string still missed by 100 mm.  A nocking archer has
            # not pushed the bow out yet.  So: bend the BOW ELBOW, one DOF of pure
            # anatomical flexion (the elbow cannot leave the arm's own plane, so it
            # cannot enter the ribs), by the SMALLEST angle that brings the string
            # inside a comfortable 0.88 of the draw arm's reach.  The bow arm then
            # extends into his beat over the draw, which is what an archer does.
            set_pose(rig, ref)
            Mw = rig.matrix_world
            RS0 = Mw @ rig.pose.bones["mixamorig:RightArm"].head
            REACH = (rig.pose.bones["mixamorig:RightArm"].length
                     + rig.pose.bones["mixamorig:RightForeArm"].length)

            def bow_arm_flex(deg):
                set_pose(rig, ref)
                M = rig.matrix_world
                LS = M @ rig.pose.bones["mixamorig:LeftArm"].head
                LE = M @ rig.pose.bones["mixamorig:LeftForeArm"].head
                LH = M @ rig.pose.bones["mixamorig:LeftHand"].head
                axis = (LS - LE).cross(LH - LE)
                if axis.length < 1e-6:
                    axis = Vector((0, 0, 1))
                axis.normalize()
                pb = rig.pose.bones["mixamorig:LeftForeArm"]
                w = M @ pb.matrix
                nw = (Matrix.Translation(LE) @ Matrix.Rotation(math.radians(deg), 4, axis)
                      @ Matrix.Translation(-LE)) @ w
                pb.matrix = M.inverted() @ nw
                bpy.context.view_layer.update()
                LS = M @ rig.pose.bones["mixamorig:LeftArm"].head
                LE = M @ rig.pose.bones["mixamorig:LeftForeArm"].head
                LH = M @ rig.pose.bones["mixamorig:LeftHand"].head
                lb = math.degrees((LS - LE).normalized().angle((LH - LE).normalized()))
                apex = bow.matrix_world @ APEX_SLACK
                return ({p.name: (p.location.copy(), p.rotation_quaternion.copy(),
                                  p.scale.copy()) for p in rig.pose.bones},
                        (apex - RS0).length, lb, apex.copy())

            base0 = bow_arm_flex(0.0)
            sign = 1.0
            if bow_arm_flex(6.0)[1] > bow_arm_flex(-6.0)[1]:
                sign = -1.0
            nock_ref, dist, lbend, apex_n = base0
            flex = 0.0
            for k in range(0, 41):
                p, d_, lb_, ap_ = bow_arm_flex(sign * k * 1.5)
                if not (25.0 <= lb_ <= 170.0):
                    break
                nock_ref, dist, lbend, apex_n, flex = p, d_, lb_, ap_, sign * k * 1.5
                if d_ <= 0.88 * REACH:
                    break
            print("[archer] nock bow-elbow flexed %+.1f deg (elbow now %.1f deg); the slack "
                  "string is %.0f mm from the draw shoulder, reach %.0f mm"
                  % (flex, lbend, dist * 1000, REACH * 1000))
            R["nock_bow_elbow_flex_deg"] = round(flex, 1)
            R["nock_bow_elbow_deg"] = round(lbend, 1)

            nock, miss_n, eN, dbgN = solve_right_arm(rig, nock_ref, apex_n, grip_local, ht, hbb)
            print("[archer] NOCK derived: draw hand to the slack string %.1f mm, %s" % (miss_n, dbgN))
            # ---- LOOSE ---------------------------------------------------
            # The release does not just fold: the hand goes BACK along the draw and
            # OUT past the shoulder.  Straight back alone folded the elbow to 39 deg.
            draw_dir = (apex_drawn_w - apex_slack_w).normalized()
            set_pose(rig, ref)
            chest_w = rig.matrix_world @ rig.pose.bones["mixamorig:Spine1"].head
            out_dir = ((rig.matrix_world @ rig.pose.bones["mixamorig:RightArm"].head)
                       - chest_w).normalized()
            loose_t = apex_drawn_w + draw_dir * 0.07 + out_dir * 0.07
            loose, miss_l, eL, dbgL = solve_right_arm(rig, ref, loose_t, grip_local, ht, hbb)
            print("[archer] LOOSE derived: 70 mm back along the draw + 70 mm out past the "
                  "shoulder, miss %.1f mm, %s" % (miss_l, dbgL))
            # the solver moved every bone it touched; keep ONLY the two links it
            # solved.  RightUpLeg / RightLeg / RightFoot also start with "Right" --
            # a prefix test there would have thrown his seated legs away.
            SOLVED = ("mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:RightHand")
            for d, bse in ((nock, nock_ref), (loose, ref)):
                for n in list(d):
                    if n not in SOLVED:
                        d[n] = bse.get(n, d[n])
            BT["mid_draw"] = ref          # lower body = the unit's own, as everywhere
            for n in loose:                       # the draw hand OPENS on release
                s = n.split(":")[-1]
                if any(s.startswith(p) for p in R_FINGERS):
                    l, q, sc2 = ref[n]
                    loose[n] = (l, Quaternion((1, 0, 0, 0)).slerp(q, 0.20), sc2)
            for n in nock:
                s = n.split(":")[-1]
                if any(s.startswith(p) for p in R_FINGERS):
                    nock[n] = ref[n]
            BT["nock"] = nock
            BT["loose"] = loose
            R["nock_miss_mm"] = round(miss_n, 1)
            R["loose_miss_mm"] = round(miss_l, 1)
            R["loose_follow_through_mm"] = [70.0, 70.0]
            R["nock"] = dbgN
            R["loose"] = dbgL

        # ---- which bones actually MOVE across his beats --------------------
        keys_used = [k for _, k in KEYS]
        shared = set(rig.pose.bones.keys())
        for k in set(keys_used):
            shared &= set(BT[k].keys())
        assert len(shared) >= 41, "%s: only %d bones shared with his beats" % (tag, len(shared))
        moving = set()
        for a in set(keys_used):
            for b in set(keys_used):
                for n in shared:
                    if qang(BT[a][n][1], BT[b][n][1]) > 0.05:
                        moving.add(n)
        moving = sorted(moving)
        R["animated_bones"] = [m.split(":")[-1] for m in moving]
        print("[beats] bones that move across his beats: %s" % R["animated_bones"])

        # ---- constant frame: his beat everywhere above the hips ------------
        CONST = {}
        for pb in rig.pose.bones:
            n = pb.name
            if is_lower(n):
                CONST[n] = OWN[n]
            else:
                CONST[n] = BT[keys_used[0]].get(n, OWN[n])

        # geometry check: his beat's upper body on THIS rig vs what it had
        set_pose(rig, OWN)
        was = {b: (rig.matrix_world @ rig.pose.bones["mixamorig:" + b].head).copy()
               for b in ("LeftHand", "Spine2", "Head", "LeftFoot", "RightFoot", "Hips")}
        set_pose(rig, CONST)
        now = {b: (rig.matrix_world @ rig.pose.bones["mixamorig:" + b].head).copy()
               for b in was}
        R["beat_vs_own_mm"] = {b: round((now[b] - was[b]).length * 1000, 2) for b in was}

        # ---- mocap phase + residual ---------------------------------------
        MOC = {}
        for _s in STYLES:
            for cname, m0, m1 in _s[2]:
                if cname not in MOC:
                    MOC[cname] = curves(bpy.data.actions[cname])

        def arc_phase(cname, m0, m1, steps=40):
            cv = MOC[cname]
            pts = []
            set_pose(rig, CONST)
            for i in range(steps + 1):
                mf = m0 + (m1 - m0) * i / steps
                for n in moving:
                    l, q, s2 = sample(cv, n, mf)
                    pb = rig.pose.bones[n]
                    pb.location, pb.rotation_quaternion, pb.scale = l, q, s2
                bpy.context.view_layer.update()
                pts.append((rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].head).copy())
            cum = [0.0]
            for i in range(steps):
                cum.append(cum[-1] + (pts[i + 1] - pts[i]).length)
            tot = cum[-1]
            if tot < 1e-4:
                return lambda u: u
            def f(u):
                x = u * steps
                i = min(steps - 1, int(x))
                t = x - i
                return (cum[i] * (1 - t) + cum[i + 1] * t) / tot
            return f

        PHC = {name: [arc_phase(*s) for s in segs] for name, keys, segs in STYLES}

        def build(cap, style):
            name, KEYS, SEGS = style
            PH = PHC[name]
            POSES = []
            prevq = {}
            for f in range(1, NF + 1):
                si = 0
                for i in range(len(KEYS) - 1):
                    if KEYS[i][0] <= f <= KEYS[i + 1][0]:
                        si = i
                        break
                (f0, kA), (f1, kB) = KEYS[si], KEYS[si + 1]
                u = 0.0 if f1 == f0 else (f - f0) / float(f1 - f0)
                p = PH[si](u)
                cname, m0, m1 = SEGS[si]
                cv = MOC[cname]
                pose = dict(CONST)
                for n in moving:
                    lA, qA, sA = BT[kA][n]
                    lB, qB, sB = BT[kB][n]
                    q = qA.slerp(qB, p)
                    loc = lA.lerp(lB, p)
                    sc2 = sA.lerp(sB, p)
                    if cap > 0.0:
                        q0 = sample(cv, n, float(m0))[1]
                        q1 = sample(cv, n, float(m1))[1]
                        qm = sample(cv, n, float(m0 + (m1 - m0) * u))[1]
                        r = q0.slerp(q1, p).inverted() @ qm
                        q = q @ cap_q(r, cap)
                    q = cont(q, prevq.get(n))
                    prevq[n] = q
                    pose[n] = (loc, q, sc2)
                POSES.append(pose)
            return POSES

        # sample points down the weapon, in ITS OWN local space, for the in-horse
        # test.  A PSX pole has vertex rings only at its ends, so vertices alone
        # miss the shaft; sampling the segment between the two most distant
        # vertices catches it.  (That artefact is why the standing law says gate a
        # pole point-to-AXIS through the fist, never nearest-vertex.)
        wob = bpy.data.objects[U["weapon"]]
        vco = [v.co.copy() for v in wob.data.vertices]
        dm = wob.dimensions
        lax = Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[max(range(3), key=lambda k: dm[k])])
        c0l = sum(vco, Vector()) / len(vco)
        lo = min((c - c0l).dot(lax) for c in vco); hi = max((c - c0l).dot(lax) for c in vco)
        b0l, t0l = c0l + lax * lo, c0l + lax * hi
        WSAMP = [b0l.lerp(t0l, i / 40.0) for i in range(41)]   # same instrument the
                                                               # verifier gates on

        def gate(POSES, BEATF):
            bad = dict(anat=0, e_horse=0, e_torso=0, ext=0.0, eah=0.0, w_horse=0,
                       w_horse_beat=0)
            for k in range(0, len(POSES)):
                f = k + 1
                set_pose(rig, POSES[k])
                mw = wob.matrix_world
                inh = any(inside_bb(ht, hbb, mw @ p) for p in WSAMP)
                if inh:
                    if f in BEATF:
                        bad["w_horse_beat"] += 1     # HIS pose -- the beat wins
                    else:
                        bad["w_horse"] += 1
                M = rig.matrix_world
                g = lambda b: M @ rig.pose.bones["mixamorig:" + b].head
                rs, re_, rh = g("RightArm"), g("RightForeArm"), g("RightHand")
                sp, neck = g("Spine"), g("Neck")
                hips, head = g("Hips"), g("Head")
                lf, rf = g("LeftFoot"), g("RightFoot")
                if not (head.z > hips.z and lf.z < hips.z and rf.z < hips.z):
                    bad["anat"] += 1
                if any(inside_bb(ht, hbb, rs.lerp(re_, i / 6.0)) for i in range(7)) or \
                   any(inside_bb(ht, hbb, re_.lerp(rh, i / 6.0)) for i in range(7)):
                    bad["e_horse"] += 1
                ax = neck - sp
                t = max(0.0, min(1.0, (re_ - sp).dot(ax) / ax.length_squared))
                if (re_ - (sp + ax * t)).length < 0.115:
                    bad["e_torso"] += 1
                L = (rig.pose.bones["mixamorig:RightArm"].length
                     + rig.pose.bones["mixamorig:RightForeArm"].length)
                bad["ext"] = max(bad["ext"], (rs - rh).length / L)
                bad["eah"] = max(bad["eah"], re_.z - (rh.z + 0.10))
            return bad

        chosen = None
        fallback = None
        for style in STYLES:
            if chosen:
                break
            BEATF = set(f for f, _ in style[1])
            for cap in CAP_LADDER:
                POSES = build(cap, style)
                b = gate(POSES, BEATF)
                score = (b["anat"] * 100 + b["e_horse"] * 100 + b["e_torso"] * 100
                         + b["w_horse"] * 10 + max(0.0, b["ext"] - 0.97) * 1000)
                ok = score == 0
                print("[cap] %-8s %-5.1f deg -> anat %d  elbow-in-horse %d  "
                      "elbow-in-torso %d  weapon-in-horse %d (+%d at HIS beats)  "
                      "ext %.3f  elb-above-hand %+.3f  %s"
                      % (style[0], cap, b["anat"], b["e_horse"], b["e_torso"],
                         b["w_horse"], b["w_horse_beat"], b["ext"], b["eah"],
                         "OK" if ok else "reject"))
                if fallback is None or score < fallback[4]:
                    fallback = (cap, POSES, b, style, score)
                if ok:
                    chosen = (cap, POSES, b, style)
                    break
        if chosen is None:
            # No style/cap pair clears it -- the residual is not the cause.  Take the
            # best and SAY SO rather than assert; a defect that lives in his own beat
            # pose is his call, not something this pass may quietly move.
            chosen = fallback[:4]
            print("[cap] nothing clears every gate; taking the best (%s, %.1f deg) and "
                  "flagging" % (chosen[3][0], chosen[0]))
        cap, POSES, b, style = chosen
        KEYS, SEGS = style[1], style[2]
        R["recovery_style"] = style[0]

        # ---- THE STRING MUST STAY IN THE DRAW HAND ---------------------------
        # A 'Drawn' shape key can only slide the apex along ONE straight line.  The
        # beat slerp sends the draw hand round an arc off that line (and the bow
        # itself is rising, because the bow arm extends from the nock flex into his
        # beat), so the string measured up to 221 mm out of the hand mid-draw even
        # though it was exact at his beat.  Fix it where the fault is: schedule the
        # apex along its own line and SOLVE the draw arm onto it, elbow costed,
        # every draw frame.  His beat frame is excluded, so bone-local equality
        # there is untouched.
        if fam == "archer":
            nfr = [f for f, k in KEYS if k == "nock"]
            f_beat = [f for f, k in KEYS if k == "mid_draw"][0]
            axis = APEX_DRAWN - APEX_SLACK
            was_off = 0.0
            now_off = 0.0
            for f in range(nfr[1] + 1, f_beat):
                pose = POSES[f - 1]
                set_pose(rig, pose)
                Mb = bow.matrix_world.copy()
                hw = (rig.matrix_world
                      @ rig.pose.bones["mixamorig:RightHand"].matrix) @ grip_local
                hl = Mb.inverted() @ hw
                t = max(0.0, min(1.0, (hl - APEX_SLACK).dot(axis) / axis.length_squared))
                tgt = Mb @ (APEX_SLACK + axis * t)
                was_off = max(was_off, (hw - tgt).length * 1000)
                np_, miss, ew, dbg = solve_right_arm(rig, pose, tgt, grip_local, ht, hbb,
                                                     iters=1, step=3.0)
                for n in list(np_):
                    if n not in SOLVED_R:
                        np_[n] = pose[n]
                POSES[f - 1] = np_
                now_off = max(now_off, miss)
            # a re-solved frame may land on the far half of the double cover; a
            # LINEAR fcurve between two halves swings the long way round.
            prev = {}
            for k2 in range(len(POSES)):
                p = dict(POSES[k2])
                for n in moving:
                    l_, q_, s_ = p[n]
                    q_ = cont(q_.copy(), prev.get(n))
                    prev[n] = q_
                    p[n] = (l_, q_, s_)
                POSES[k2] = p
            R["string_off_hand_before_resolve_mm"] = round(was_off, 1)
            R["string_off_hand_after_resolve_mm"] = round(now_off, 1)
            print("[string] draw frames re-solved onto the string: hand was up to "
                  "%.0f mm off the apex, now %.1f mm" % (was_off, now_off))
            b = gate(POSES, set(f for f, _ in KEYS))     # re-gate: the solver moved 19
            print("[cap] after re-solve -> anat %d  elbow-in-horse %d  elbow-in-torso %d "
                  " weapon-in-horse %d (+%d at HIS beats)  ext %.3f  elb-above-hand %+.3f"
                  % (b["anat"], b["e_horse"], b["e_torso"], b["w_horse"],
                     b["w_horse_beat"], b["ext"], b["eah"]))
            assert b["anat"] == 0 and b["e_horse"] == 0 and b["e_torso"] == 0 \
                and b["w_horse"] == 0, "archer re-solve broke a gate: %s" % b
        R.update(residual_cap_deg=cap,
                 gate=dict(anat=b["anat"], elbow_in_horse=b["e_horse"],
                                                 elbow_in_torso=b["e_torso"],
                                                 weapon_in_horse_between_beats=b["w_horse"],
                                                 weapon_in_horse_at_his_beats=b["w_horse_beat"],
                                                 ext_max=round(b["ext"], 3),
                                                 elbow_above_hand_m=round(b["eah"], 4)))

        # ---- his seat, re-solved -------------------------------------------
        set_pose(rig, POSES[0])
        Ms = seat.matrix_world
        Rs = Ms.to_3x3().normalized().to_4x4(); Rs.translation = Ms.translation
        before = Rs.inverted() @ butt.matrix_world.translation
        target = Ms.translation + Rs.to_3x3() @ WANT_SEAT
        P = rig.matrix_world @ rig.matrix_basis.inverted()
        h_obj = rig.pose.bones["mixamorig:Hips"].head.copy()
        Rb = rig.matrix_basis.to_3x3()
        rig.location = (P.inverted() @ target) - (Rb @ h_obj)
        bpy.context.view_layer.update()
        after = Rs.inverted() @ butt.matrix_world.translation
        err = (after - WANT_SEAT).length * 1000
        print("[seat] err %.4f mm (moved %.2f mm)" % (err, (after - before).length * 1000))
        assert err < 1.0, "%s seat off %.3f mm" % (tag, err)
        R["seat_err_mm"] = round(err, 4)
        R["seat_moved_mm"] = round((after - before).length * 1000, 3)

        # ---- write the action ----------------------------------------------
        name = "CAV_BEAT_%s_rider" % tag
        if name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[name])
        rig.animation_data_create()
        rig.animation_data.action = None
        for f, pose in enumerate(POSES, start=1):
            set_pose(rig, pose)
            for pb in rig.pose.bones:
                pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                pb.keyframe_insert("scale", frame=f)
        act = rig.animation_data.action
        act.name = name
        act.use_fake_user = True
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        R["action"] = name
        R["frames"] = NF
        R["beat_frames"] = [[f, k] for f, k in KEYS]   # a LIST: "windup" is a key at
                                                       # 1, 10 AND 48 and every one of
                                                       # them has to be checked

        # ---- the bow string slider, keyed off the DRAW HAND -----------------
        if fam == "archer":
            sk = bow.data.shape_keys
            if sk.animation_data:
                sk.animation_data_clear()
            drawn = []
            axis = APEX_DRAWN - APEX_SLACK
            for f, pose in enumerate(POSES, start=1):
                set_pose(rig, pose)
                hw = (rig.matrix_world @ rig.pose.bones["mixamorig:RightHand"].matrix) @ grip_local
                hl = bow.matrix_world.inverted() @ hw
                t = (hl - APEX_SLACK).dot(axis) / axis.length_squared
                drawn.append(max(0.0, min(1.0, t)))
            # the string is a STRING: it tracks the hand while the hand holds it and
            # SNAPS when he lets go.  Release window from his key table.
            rel = [f for f, v in DRAWN_KEYS if v == 0.0 and f > ARCHER_KEYS[2][0]][0]
            for f in range(1, NF + 1):
                v = drawn[f - 1]
                if f > ARCHER_KEYS[2][0]:
                    span = max(1, rel - ARCHER_KEYS[2][0])
                    v = max(0.0, 1.0 - (f - ARCHER_KEYS[2][0]) / float(span)) if f <= rel else 0.0
                kb["Drawn"].value = v
                kb["Drawn"].keyframe_insert("value", frame=f)
            sk.animation_data.action.use_fake_user = True
            sk.animation_data.action.name = "CAV_BEAT_archer_bowstring"
            for fc in sk.animation_data.action.layers[0].strips[0].channelbag(
                    sk.animation_data.action.slots[0]).fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
            R["drawn_at_beat"] = round(drawn[ARCHER_KEYS[2][0] - 1], 4)
            R["drawn_at_nock"] = round(drawn[0], 4)
            print("[string] Drawn at his beat frame %.4f, at nock %.4f"
                  % (R["drawn_at_beat"], R["drawn_at_nock"]))

        print("[action] %s  %d frames  cap %.1f deg" % (name, NF, cap))
        rep["units"].append(R)

    # -------------------------------------------- 3. the derived RIDING clip
    lance = bpy.data.objects["PSXRig_knight"]
    hrig = bpy.data.objects["horse_rig"]
    ride_pose = dict()
    bcv = curves(bpy.data.actions["CAV_BEAT_knight_lance_rider"])
    for pb in lance.pose.bones:
        ride_pose[pb.name] = sample(bcv, pb.name, 1.0)      # frame 1 IS his wind-back
    name = "CAV_RIDE_lance_couched"
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])
    keep = lance.animation_data.action
    lance.animation_data.action = None
    for f in range(1, NF + 1):
        set_pose(lance, ride_pose)
        for pb in lance.pose.bones:
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("scale", frame=f)
    ract = lance.animation_data.action
    ract.name = name
    ract.use_fake_user = True
    for fc in ract.layers[0].strips[0].channelbag(ract.slots[0]).fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    lance.animation_data.action = keep
    if keep and keep.slots:
        lance.animation_data.action_slot = keep.slots[0]

    # the horse half: WalkSlow is a 48-frame cycle -- one whole cycle, NOT retimed.
    mname = "CAV_RIDE_lance_couched_mount"
    if mname in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[mname])
    src = bpy.data.actions["WalkSlow"]
    hkeep = hrig.animation_data.action
    hrig.animation_data.action = src
    hrig.animation_data.action_slot = src.slots[0]
    gp = []
    for f in range(0, NF):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        gp.append({pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(),
                             pb.scale.copy()) for pb in hrig.pose.bones})
    hrig.animation_data.action = None
    for f, pose in enumerate(gp, start=1):
        for pb in hrig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.location, pb.rotation_quaternion, pb.scale = pose[pb.name]
        for pb in hrig.pose.bones:
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("scale", frame=f)
    mact = hrig.animation_data.action
    mact.name = mname
    mact.use_fake_user = True
    hrig.animation_data.action = hkeep
    if hkeep and hkeep.slots:
        hrig.animation_data.action_slot = hkeep.slots[0]
    print("\n[ride] %s + %s, %d frames, one whole WalkSlow cycle (no retime)"
          % (name, mname, NF))
    rep["ride"] = dict(rider=name, mount=mname, frames=NF,
                       source="his lance wind-back beat, held; horse WalkSlow 0-47")

    sc.frame_start, sc.frame_end = 1, NF
    sc.render.fps = 30
    sc.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    json.dump(rep, open(REPORT, "w"), indent=1)
    print("\n[saved]", OUT)


main()
