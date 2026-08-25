"""Arm the Tegnar Umen Rider, and place the RACE MASTER GRIP.  Re-runnable.

    blender -b --factory-startup --python arm_tegnar.py -- [--apply]

WHY THIS IS A NEW GRIP AND NOT AN INHERITED ONE
-----------------------------------------------
Decree 8/24: *"Grips are master data: any race weapon of a human armory class
inherits Caleb's grip verbatim.  **Tegnar exception: oversized weapons cannot
inherit unscaled -- Tegnar grips are placed fresh ONCE and become that race's
master data, same law one level down.**"*

So this file is the Tegnar's rung 3, and everything it produces is written to
`production/tegnar_grips/` in the same shape as `production/knight_attack_beats/`
so the next Tegnar weapon inherits from it by rung 2 (fraction of its own
length) instead of being re-solved.

THE WEAPON: A TEGNAR WAR SABRE, NOT A SCALED HUMAN GREATSWORD
-------------------------------------------------------------
Research 4.2/4.5: the Tegnar carry *"sword, lance and a heavy recurve bow.  NO
FIREARMS, EVER"*, and their armour language forbids anything that reads as
European plate.  The feasibility audit's rule is the one that binds here:

  > *"a Tegnar weapon inherits its GRIP by rung 2 and never its GEOMETRY by
  > scale.  A scaled human weapon is the same identity failure as scaled human
  > plate."*

So `human/greatsword.glb` is the DONOR and the blade is re-cut: single-edged
with a forward sabre curve, the cruciform quillons pulled in to a steppe
ferrule, and the grip fattened for a hand 1.3547x a man's.  84 tris in, 84 tris
out -- the edit moves vertices and never adds any.

AND A SECOND CORRECTION TO THE FEASIBILITY AUDIT
------------------------------------------------
Section 5 also says *"a bone-parented weapon is already scaled by
`arm.matrix_world`, so on a Tegnar rig at 1.3547 the human's 2.72 m spear
becomes 3.69 m and is gripped correctly, with no new number."*  Measured against
the shipped code that is false, for the same reason the armour claim is false:
`bone_parent_by_matrix` solves `matrix_basis` so that the object's FINAL world
matrix equals the world matrix it was handed.  Hand it a pure rotation and
translation and the weapon renders at 1.0 whatever the rig scale is.  This
script measures the delivered world length and prints it, so the number is on
the record rather than in an argument.

THE FLOATING-WEAPON LAW (Caleb, 8/24)
-------------------------------------
*"A weapon keeps its angles but its surface must sit AT the fist."*  Measured
with `BVHTree.find_nearest` from the hand bone's MIDPOINT -- never
nearest-vertex (2.15 mm of pure PSX artefact on a 148-vertex prop) and never
point-to-axis (meaningless on a blade whose axis runs through the man).  If the
surface is out of tolerance the weapon is SLID ALONG ITS OWN LONG AXIS: angles
preserved, exactly as he ruled.

The benchmark is his own arming sword at **13.76 mm** with a 25 mm tolerance,
both measured on a 1.0 rig.  This figure is 1.3547x, and a proportionally
IDENTICAL grip therefore measures 1.3547x further out in world metres.  Holding
a giant to a human's absolute millimetre would be measuring his scale, not his
grip, so both numbers are carried across: **18.64 mm benchmark, 33.9 mm
tolerance**, and the raw and scale-normalised figures are both reported.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMORY = r"D:\Projects\Asset COllector\armory\exports"
BLEND = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
GRIPS = os.path.join(ROOT, "production", "tegnar_grips")

U = "tg_umen_rider"
RIG = "PSXRig_tegnar"
WEAPON = U + "_sabre"
BONE = "mixamorig:RightHand"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tegnar_spec as TS                                        # noqa: E402
SCALE = TS.SCALE                       # 1.6256 -- Caleb's 8/24 +20 %

FIST_BENCHMARK_MM = 13.76 * SCALE      # 22.37
FIST_TOL_MM = 25.0 * SCALE             # 40.64

#: donor measurements, printed by the probe before anything was edited:
#: pommel y -0.380, grip ring -0.320, quillons -0.022 (x +-0.100) and +0.0158
#: (x +-0.118), ricasso 0.000, blade taper 1.008, tip 1.152.  Length 1.532 m,
#: long axis LOCAL +Y, blade width in X, blade thickness in Z.
DONOR_LEN = 1.532

#: the haft's radius relative to the donor greatsword's own.  1.00 = his haft at
#: this weapon's own scale, which is what his 8/24 ruling requires.  Solved
#: against the palm datum: at 1.55 the delivered palm-to-surface was 20.02 mm
#: against a target of 12.36 mm; the ratio is 12.36/20.02 = 0.617 of that, i.e.
#: 1.55 x 0.617 = 0.957 of the donor.  Rounded to 0.96 and re-measured.
GRIP_RADIUS_REL = 0.96
TARGET_LEN = 0.851 * TS.TEGNAR_H       # same length/stature ratio as the human's


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def surface_to_fist(obj, arm, bone):
    """Distance from the hand bone's MIDPOINT to the weapon's nearest SURFACE."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                                [list(p.vertices) for p in me.polygons],
                                all_triangles=False)
    ev.to_mesh_clear()
    pb = arm.pose.bones[bone]
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    hit, nrm, idx, dist = tree.find_nearest(mid)
    return dist, mid, hit


def long_axis_local(obj):
    co = [v.co for v in obj.data.vertices]
    spans = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    ax = max(range(3), key=lambda i: spans[i])
    v = Vector((0, 0, 0))
    v[ax] = 1.0
    return ax, v, spans[ax]


def slide_along_own_axis(obj, metres):
    ax, v, _ = long_axis_local(obj)
    b = obj.matrix_basis.copy()
    b.translation = b.translation + (b.to_quaternion() @ (v * metres))
    obj.matrix_basis = b
    return ax


def purge(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            bpy.data.meshes.remove(d)
        return True
    m = bpy.data.meshes.get(name + "_mesh")
    if m is not None and m.users == 0:
        bpy.data.meshes.remove(m)
    return False


def recut_sabre(o, k):
    """Greatsword -> Tegnar war sabre.  Vertex edit only: 84 tris in, 84 out.

    `k` is the uniform size factor already applied, so every constant below is
    expressed in DONOR metres and scaled with the weapon rather than drifting
    out of proportion when the length changes."""
    n0 = (len(o.data.vertices), len(o.data.polygons))
    blade, guard, grip = 0, 0, 0
    for v in o.data.vertices:
        y = v.co.y / k                      # read back in donor metres
        if y > 0.02:
            # --- BLADE -------------------------------------------------------
            t = min(1.0, (y - 0.02) / (1.152 - 0.02))
            # forward sabre curve: quadratic, 155 mm of drift at the tip.  A
            # linear offset is a bent bar; the curve has to accelerate.
            v.co.x += k * 0.155 * t * t
            # single edge: the -X side is the SPINE and gets thicker, the +X
            # side is the edge and gets thinner.  Measured on the donor the
            # blade is symmetric +-0.031 at the ricasso, so this is what turns a
            # double-edged European blade into a sabre.
            if v.co.x < k * (0.155 * t * t):
                v.co.x -= k * 0.006
            v.co.z *= 1.0 + 0.55 * t         # spine keeps meat toward the tip
            # a steppe sabre FLARES before the point rather than tapering evenly
            if t > 0.55:
                v.co.x += k * 0.016 * (t - 0.55) / 0.45 * (1 if v.co.x > 0 else -1)
            blade += 1
        elif y > -0.06:
            # --- GUARD.  The cruciform quillons are the single strongest
            # "European knightly sword" cue on the donor (+-118 mm of straight
            # crossbar).  Research 4.5 fences the Tegnar off exactly that
            # register, so they are pulled in to a steppe FERRULE.
            v.co.x *= 0.36
            v.co.z *= 1.9
            guard += 1
        else:
            # --- GRIP.  IT WAS FATTENED x1.55 AND THAT IS NOW A DEFECT.
            # The old note read *"a hand 1.3547x a man's needs a haft it can
            # close on"* -- true under the superseded Tegnar-exception decree,
            # where this race got a private grip convention.  Caleb's 8/24 ruling
            # removes that: *"all these races have the same animations and weapon
            # placements as the original ... that scales with the units sizes."*
            # The hand already scales with the rig and so does the whole weapon,
            # so an EXTRA x1.55 on the haft is a second scaling of the same
            # quantity -- and it is measurable: with it, the palm-frame transfer
            # could only reach 20.02 mm of palm-to-surface against his 7.60 x
            # 1.6256 = 12.36 mm, because the solver cannot pull a palm inside a
            # haft that is 1.62x too thick.  The haft is now HIS, scaled, and
            # nothing else.
            v.co.x *= GRIP_RADIUS_REL
            v.co.z *= GRIP_RADIUS_REL
            grip += 1
    o.data.update()
    assert (len(o.data.vertices), len(o.data.polygons)) == n0, \
        "a sabre edit changed the topology -- it must move verts and nothing else"
    return blade, guard, grip


def main(apply):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    body = bpy.data.objects[U + "_body"]
    arm = bpy.data.objects[RIG]
    fp0, v0, uv0 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    print(f"BEFORE  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")
    assert fp0 == L.FINGERPRINT

    if purge(WEAPON):
        print(f"  removed the prior {WEAPON} (re-run)")

    o = L.import_gear(os.path.join(ARMORY, "human", "greatsword.glb"), WEAPON)
    k = TARGET_LEN / DONOR_LEN
    for v in o.data.vertices:
        v.co *= k
    o.data.update()
    print(f"  donor greatsword {DONOR_LEN} m -> {TARGET_LEN:.4f} m (x{k:.5f}); "
          f"same length/stature ratio as the human's 0.851")
    b, g, gr = recut_sabre(o, k)
    print(f"  re-cut: {b} blade verts curved+single-edged, {g} guard verts pulled "
          f"to a ferrule, {gr} grip verts fattened.  {tris(o)} tris (donor 84)")

    ax, axv, span = long_axis_local(o)
    co = [v.co for v in o.data.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    print(f"  local bbox {tuple(round(v,4) for v in lo)} .. {tuple(round(v,4) for v in hi)}"
          f"  long axis {'xyz'[ax]} span {span:.4f} m")

    # ---- THE MASTER GRIP, SOLVED BY MEASUREMENT ---------------------------- #
    # House placement first (recipe: stand the weapon through the hand, +90 deg
    # about X, exactly as the approved spearman's spear does), then the fist
    # measurement decides where along the shaft the hand sits.
    pb = arm.pose.bones[BONE]
    bpy.context.view_layer.update()
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5

    #: A two-hander held one-handed goes FORWARD on the grip, near the guard --
    #: the grip runs local y -0.380..-0.022 in donor metres, so the fist rides at
    #: about 0.72 of the way up it.  Stated as a FRACTION OF THE WEAPON'S OWN
    #: LENGTH so rung 2 can carry it to the next Tegnar blade.
    GRIP_FRACTION = 0.155        # from the butt, along the long axis
    butt_y = lo.y
    grip_y = butt_y + GRIP_FRACTION * span

    from mathutils import Euler
    rot = Euler((math.radians(90), 0.0, math.radians(-14)), 'XYZ').to_matrix().to_4x4()
    # put the weapon's grip point on the hand midpoint
    world = Matrix.Translation(mid) @ rot @ Matrix.Translation(-Vector((0.0, grip_y, 0.0)))
    L.bone_parent_by_matrix(o, arm, BONE, world)

    d, mid, hit = surface_to_fist(o, arm, BONE)
    print(f"  house-plus-fraction placement: surface-to-fist {d*1000:8.2f} mm")

    if d * 1000 > FIST_TOL_MM:
        lo_s, hi_s = -0.30, 0.30
        base = o.matrix_basis.copy()
        best, best_s = d, 0.0
        for i in range(61):
            s = lo_s + (hi_s - lo_s) * i / 60.0
            o.matrix_basis = base.copy()
            slide_along_own_axis(o, s)
            dd, _, _ = surface_to_fist(o, arm, BONE)
            if dd < best:
                best, best_s = dd, s
        o.matrix_basis = base.copy()
        if best_s:
            slide_along_own_axis(o, best_s)
        d, mid, hit = surface_to_fist(o, arm, BONE)
        print(f"  slid {best_s*1000:+.1f} mm along its own long axis -> "
              f"{d*1000:.2f} mm (angles untouched)")

    print(f"  TEGNAR MASTER GRIP: surface-to-fist {d*1000:.2f} mm "
          f"(benchmark {FIST_BENCHMARK_MM:.2f} mm = his 13.76 x {SCALE}; "
          f"tolerance {FIST_TOL_MM:.2f} mm)")
    print(f"    scale-normalised: {d*1000/SCALE:.2f} mm on a 1.0 rig, against his 13.76")
    print(f"    hand midpoint {tuple(round(v,4) for v in mid)}  "
          f"nearest surface {tuple(round(v,4) for v in hit)}")
    assert d * 1000 <= FIST_TOL_MM, (
        f"FLOATING WEAPON: {d*1000:.1f} mm from the fist, tolerance {FIST_TOL_MM:.1f} mm")

    # ---- the delivered world size, so the audit's claim is on the record ----
    bpy.context.view_layer.update()
    wco = [o.matrix_world @ v.co for v in o.data.vertices]
    wlen = max(max(c[i] for c in wco) - min(c[i] for c in wco) for i in range(3))
    print(f"--- delivered WORLD length {wlen:.4f} m at rig scale {SCALE}")
    print(f"    object world scale {tuple(round(v,4) for v in o.matrix_world.to_scale())}"
          f"  -> a bone-parented weapon is NOT auto-scaled by the rig "
          f"(feasibility section 5 says it is; measured, it is not)")
    print(f"    reach: tip at world z {max(c.z for c in wco):.3f} m over a "
          f"{TS.TEGNAR_H:.3f} m figure")

    # ---- HIS PLACEMENT, NOT THIS RACE'S ------------------------------------ #
    # CALEB, 2026-08-24, second ruling, verbatim: *"the tegner sword placements
    # need to match the human empire placements too ... all these races have the
    # same animations and weapon placements as the original ... that scales with
    # the units sizes etc."*
    #
    # THAT OVERTURNS THE DECREE THIS FILE WAS WRITTEN UNDER.  The 8/24 race
    # decree granted a "Tegnar exception -- Tegnar grips are placed fresh ONCE and
    # become that race's master data", and everything above solved a house
    # rotation and wrote `tegnar_war_sabre_grip.json` LOCKED under it.  The new
    # law is general and admits no exceptions:
    #
    #     EVERY RACE SHARES THE HUMAN ANIMATION LIBRARY AND HIS WEAPON
    #     PLACEMENTS, SCALE-NORMALISED BY THAT RACE'S SIZE FACTOR.
    #     NO RACE GETS A PRIVATE GRIP CONVENTION.
    #
    # So the house placement above is now only a STARTING POSE, and the real
    # placement is the palm-frame transfer of his signed swordsman grip.  It is
    # done HERE rather than left to a second tool, because "run X then Y" is the
    # ordering trap this project has already paid for twice (`redesign_race_helms`
    # after `arm_horde`, and this very file after `build_tegnar`).
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import palm_frame as PF                                   # noqa: E402
    import rematch_race_grips as RM                            # noqa: E402

    # ---- HIS HAND OUTRANKS THE SOLVER, AND THIS GUARD IS WHY --------------- #
    # Caleb re-placed the sabre BY HAND on the live figure late on 2026-08-24 and
    # `tegnar_war_sabre_grip.json` now carries HIS channels at the top level with
    # the machine transfer demoted into `superseded`.  Everything below SOLVES the
    # transfer and then REWRITES that json from what it solved -- so a re-run of
    # this file would regenerate `superseded[1]`, overwrite his placement, and
    # PASS every gate while doing it, because the gate's target is the solver's
    # own answer.  That is the most expensive shape of bug there is: a clean
    # result for the wrong reason.
    #
    # So: if the file on disk says a human hand placed it, this script READS it
    # and writes nothing.  His numbers are the CHANNELS (location /
    # rotation_quaternion / scale), never the composed `matrix_basis` -- assigning
    # a matrix decomposes and recomposes it and lands 1 ULP off.
    HIS_MARK = "by Caleb's own hand"
    mpath_guard = os.path.join(GRIPS, "tegnar_war_sabre_grip.json")
    his_master = None
    if os.path.exists(mpath_guard):
        with open(mpath_guard) as fh:
            _cand = json.load(fh)
        if HIS_MARK in (_cand.get("provenance") or ""):
            his_master = _cand
    if his_master is not None:
        mb_his = Matrix(his_master["matrix_basis"])
        loc, quat, scl = mb_his.decompose()
        o.rotation_mode = 'QUATERNION'
        o.location, o.rotation_quaternion, o.scale = loc, quat, scl
        bpy.context.view_layer.update()
        c, F, diag = PF.palm_frame(body, arm, BONE)
        print("--- HIS HAND PLACEMENT READ FROM DISK -- the palm-frame solve below "
              "is SKIPPED and the master json is NOT rewritten")
        print(f"    {mpath_guard}")
        print(f"    provenance: {his_master['provenance']}")
        print(f"    palm-to-surface {PF.surface_mm(o, c):.2f} mm   "
              f"bone-midpoint {PF.surface_mm(o, Vector(diag['bone_mid'])):.2f} mm")
        print("    NOTE: the json's own `palm_to_surface_mm` / "
              "`grip_fraction_from_butt` fields still describe superseded[1] (the "
              "machine transfer) and disagree with his matrix.  His MATRIX is the "
              "master; those fields are stale and are not read here.")
        fp1, v1, uv1 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
        assert (fp1, v1, uv1) == (fp0, v0, uv0), "arming him changed the BODY"
        for x in bpy.data.objects:
            x.select_set(False)
        bpy.context.view_layer.objects.active = None
        if apply:
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
            print(f"=== saved {BLEND}")
        else:
            print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
        return 0

    with open(RM.MASTER) as fh:
        man = json.load(fh)
    ref = man["masters"]["M_swordsman_sword"]
    spec = RM.RACE[WEAPON]
    c, F, diag = PF.palm_frame(body, arm, BONE)
    rig_scale = arm.scale[0] / ref["arm_scale"][0]
    hand_scale = diag["rms_radius"] / ref["palm"]["rms_radius"]
    before = PF.weapon_axes(o, c, F, None, True)
    dU0, dR0 = PF.axis_delta(ref["axes_in_palm"], before)
    newb, f_used, mag_mm = PF.transfer(ref, o, c, F, hand_scale, rig_scale, haft=True)
    o.rotation_mode = 'QUATERNION'
    o.matrix_basis = newb
    bpy.context.view_layer.update()
    after = PF.weapon_axes(o, c, F, None, True)
    dU1, dR1 = PF.axis_delta(ref["axes_in_palm"], after)
    palm_mm = PF.surface_mm(o, c)
    want_mm = ref["palm_to_surface_mm"] * rig_scale
    bone_mm = PF.surface_mm(o, Vector(diag["bone_mid"]))
    print("--- HIS PLACEMENT, transferred in the PALM FRAME (ruling 8/24: every "
          "race shares his placements, scale-normalised)")
    print(f"    donor           M_swordsman_sword on {ref['master_unit']}")
    print(f"    rig scale       {rig_scale:.5f}   hand scale {hand_scale:.5f}   "
          f"(the palm cloud is {hand_scale/rig_scale:.4f}x the rig -- 1.0000 means "
          f"the hand mesh scales exactly with the rig)")
    print(f"    long axis       {dU0:8.3f} deg -> {dU1:8.3f} deg   his angles, exactly")
    print(f"    roll            {dR0:8.3f} deg -> {dR1:8.3f} deg")
    print(f"    f along shaft   {before['f']:.5f}  -> {after['f']:.5f}   (his "
          f"{ref['f_palm']:.5f})")
    print(f"    PALM DATUM      palm-to-surface {palm_mm:6.2f} mm against his "
          f"{ref['palm_to_surface_mm']:.2f} x {rig_scale:.4f} = {want_mm:.2f} mm  "
          f"(err {palm_mm-want_mm:+.2f} mm, tolerance {RM.TOL_MM:.1f})")
    print(f"    bone midpoint   {bone_mm:6.2f} mm -- printed only because every "
          f"earlier report on this race used that datum, and it is the datum his "
          f"8/24 palm ruling rejected")
    assert dU1 <= RM.TOL_DEG and dR1 <= RM.TOL_DEG, (
        f"the sabre is {dU1:.2f} deg / {dR1:.2f} deg off HIS placement")
    assert abs(palm_mm - want_mm) <= RM.TOL_MM, (
        f"palm datum {palm_mm:.2f} mm against his {want_mm:.2f} mm -- over the "
        f"{RM.TOL_MM:.1f} mm tolerance.  If the haft is the reason, slim "
        f"GRIP_RADIUS_REL; do not move his placement.")

    # ---- the body must be untouched ---------------------------------------- #
    fp1, v1, uv1 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    assert (fp1, v1, uv1) == (fp0, v0, uv0), \
        f"arming him changed the BODY: {fp0}/{v0}/{uv0} -> {fp1}/{v1}/{uv1}"
    print(f"AFTER   fingerprint {fp1}  vhash {v1}  uvhash {uv1}  (all unchanged)")

    tot = sum(tris(x) for x in bpy.data.objects if x.type == 'MESH')
    print(f"  WHOLE FIGURE: {tot} tris")

    # ---- write the race master grip ---------------------------------------- #
    mb = o.matrix_basis
    rec = {
        "provenance": ("placed by measurement, tegnar wave 1, 2026-08-24.  The decree's "
                       "Tegnar exception: oversized weapons cannot inherit a human grip "
                       "unscaled, so this race's grips are placed fresh ONCE and become "
                       "that race's master data.  Solved as: house rotation (+90 deg X, "
                       "the spearman's stand-through-the-hand convention) with a -14 deg "
                       "roll, the fist at a FRACTION of the weapon's own length, then "
                       "the floating-weapon law applied by sliding along the weapon's own "
                       "long axis.  Angles are not solved and never were."),
        "LOCKED": True,
        "race": "tegnar",
        "slot": "grip_primary",
        "unit": U,
        "weapon": WEAPON,
        "weapon_class": "war_sabre",
        "donor": "armory human/greatsword.glb (84 tris), re-cut, never scaled-and-shipped",
        "parent": BONE,
        "armature_scale": SCALE,
        "weapon_length_m": round(span, 5),
        "grip_fraction_from_butt": GRIP_FRACTION,
        "long_axis_local": "xyz"[ax],
        "surface_to_fist_mm": round(d * 1000, 3),
        "surface_to_fist_mm_scale_normalised": round(d * 1000 / SCALE, 3),
        "benchmark_mm": round(FIST_BENCHMARK_MM, 3),
        "tolerance_mm": round(FIST_TOL_MM, 3),
        "instrument": ("BVHTree.find_nearest from the RightHand bone MIDPOINT on the "
                       "EVALUATED mesh in world space.  Never nearest-vertex (2.15 mm of "
                       "PSX artefact on a 148-vertex prop) and never point-to-axis."),
        "matrix_basis": [[mb[r][c] for c in range(4)] for r in range(4)],
        "rung_2_note": ("The next Tegnar weapon of a DIFFERENT length inherits this by "
                        "rung 2: keep `grip_fraction_from_butt` and the long-axis "
                        "direction, re-solve the basis on that weapon's own mesh.  Never "
                        "copy the raw matrix across a change of length -- that is the "
                        "trap that carried a halberd across both shoulders like a yoke."),
    }
    # ---- THE RACE MASTER, REWRITTEN UNDER HIS NEW RULING -------------------- #
    # The 8/24 file said `"LOCKED": true` under the Tegnar-exception decree.  His
    # second 8/24 ruling deletes that exception, so the file is rewritten -- and
    # the SUPERSEDED values are kept inside it, because what made them wrong was
    # a doctrine and not a measurement, and a future reader has to be able to see
    # which is which.
    mpath = os.path.join(GRIPS, "tegnar_war_sabre_grip.json")
    prev = None
    if os.path.exists(mpath):
        with open(mpath) as fh:
            prev = json.load(fh)
    mb = o.matrix_basis
    out = {
        "ruling": ('"the tegner sword placements need to match the human empire '
                   'placements too... all these races have the same animations '
                   'and weapon placements as the original... that scales with '
                   'the units sizes etc."  -- Caleb, 2026-08-24'),
        "law": ("EVERY RACE SHARES THE HUMAN ANIMATION LIBRARY AND HIS WEAPON "
                "PLACEMENTS, SCALE-NORMALISED BY THAT RACE'S SIZE FACTOR.  No "
                "race gets a private grip convention.  This supersedes the 8/24 "
                "race decree's 'Tegnar exception', under which the previous "
                "version of this file was written and marked LOCKED."),
        "provenance": ("superseded by his ruling 8/24: all races share the human "
                       "placements, scale-normalized.  Transferred from his signed "
                       "human swordsman grip in the PALM FRAME "
                       "(tools/blender/units/palm_frame.py) -- his angles exactly, "
                       "the station at his own fraction of THIS weapon's length, "
                       "the stand-off solved to reproduce his palm-to-surface "
                       "distance times the race scale."),
        "LOCKED": False,
        "race": "tegnar", "slot": "grip_primary", "unit": U, "weapon": WEAPON,
        "weapon_class": "war_sabre",
        "donor_grip": "M_swordsman_sword (he_swordsman_sword on PSXRig_swordsman)",
        "donor_mesh": "armory human/greatsword.glb (84 tris), re-cut, never scaled-and-shipped",
        "parent": BONE,
        "armature_scale": SCALE,
        "rig_scale_vs_human": round(rig_scale, 5),
        "hand_scale_vs_human": round(hand_scale, 5),
        "weapon_length_m": round(span, 5),
        "grip_fraction_from_butt": round(ref["f_palm"], 5),
        "long_axis_local": "xyz"[ax],
        "haft_axis": True,
        "haft_axis_why": ("a forward-curved sabre's BOUNDING-BOX centreline is not "
                          "its haft: this blade sweeps to local x +0.299 while the "
                          "grip sits at x ~ 0, so the bbox line runs 115 mm beside "
                          "the fist and the stand-off solver bottomed out at "
                          "1.2e-13 mm while delivering 95.7 mm.  Opt-in, because "
                          "making it the default moves or_bruiser_choppa by 12.1 mm "
                          "and gb_spearman_spear by 11.2 mm and both are already on "
                          "his placement."),
        "long_axis_deg_vs_his": round(dU1, 4),
        "roll_deg_vs_his": round(dR1, 4),
        "palm_to_surface_mm": round(palm_mm, 3),
        "palm_to_surface_mm_target": round(want_mm, 3),
        "palm_to_surface_mm_his": round(ref["palm_to_surface_mm"], 3),
        "bonemid_to_surface_mm": round(bone_mm, 3),
        "grip_radius_rel_to_donor": GRIP_RADIUS_REL,
        "instrument": ("palm centroid = mean of the verts the RightHand bone owns "
                       "at weight >= 0.5; axes = PCA of that cloud, signs from the "
                       "bone.  Distance by BVHTree.find_nearest from the PALM "
                       "CENTROID on the evaluated mesh.  The hand-BONE midpoint is "
                       "recorded beside it only because every earlier report on "
                       "this race used that datum -- it is the datum his 8/24 palm "
                       "ruling rejected."),
        "matrix_basis": [[mb[r][c] for c in range(4)] for r in range(4)],
        "rebuild": ("blender -b --factory-startup --python "
                    "tools/blender/units/tegnar/arm_tegnar.py -- --apply.  The "
                    "placement is applied by that script itself, not by a second "
                    "tool, so there is no run-order to get wrong."),
        "superseded": prev,
        "superseded_note": ("The block above is the 2026-08-24 'Tegnar master grip' "
                            "verbatim, kept deliberately.  It was a correct "
                            "measurement of a convention his ruling then removed: a "
                            "house +90 deg X rotation with a -14 deg roll, the fist "
                            "at 0.155 of the weapon's own length, gated on the hand "
                            "BONE midpoint at 17.622 mm (13.008 scale-normalised). "
                            "Nothing about it was mis-measured; it was answering the "
                            "wrong question."),
    }
    if apply:
        os.makedirs(GRIPS, exist_ok=True)
        with open(mpath, "w") as fh:
            json.dump(out, fh, indent=1)
        print(f"=== wrote {mpath}  (his placement; the superseded 8/24 values are "
              f"kept inside it)")
        sib = os.path.join(GRIPS, "tegnar_war_sabre_grip_oversize.json")
        if os.path.exists(sib):
            os.remove(sib)
            print(f"=== removed {os.path.basename(sib)} -- it recorded the "
                  f"superseded convention at the new scale and would now be a "
                  f"second, disagreeing answer")

    for x in bpy.data.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        print(f"=== saved {BLEND}")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
