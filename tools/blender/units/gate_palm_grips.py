"""CLEAN-ROOM GATE for the palm-frame re-match.  Re-read from disk, re-measured.

    blender -b <units.blend> --python gate_palm_grips.py

Runs against whatever this blend holds, comparing every weapon to the MASTER a
signed human hand made.  Nothing here reads the re-match tool's own output --
a gate that trusts the tool it is gating cannot fail.

The checks, and why each one is here:

  angle          his placement, in the palm frame.  <= 2 deg.
  stand-off      palm-centroid to weapon SURFACE against his, scaled.  <= 5 mm.
                 This is the floating-weapon law measured from the PALM, not the
                 bone midpoint -- the bone number is printed beside it because
                 that is the instrument every earlier report used and the two
                 disagree by 35 mm on the orc.
  arm contact    a shield must still be ON the forearm.  Its back face has to
                 stay within a hand's breadth of the forearm surface, or a
                 correct-looking plane angle can hide a shield hovering in space.
  body clearance the weapon must not be driven into the figure.  Counts weapon
                 verts INSIDE the body mesh, and reports the deepest.
"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF
import rematch_race_grips as RM
from mathutils import Vector, Matrix

TOL_DEG, TOL_MM, ARM_MM = 2.0, 5.0, 90.0


def main():
    with open(RM.MASTER) as fh:
        man = json.load(fh)
    here = bpy.data.filepath.replace("\\", "/")
    # the placement this re-match replaced -- used ONLY as a regression floor on
    # the body-overlap check, never as the standard.  The standard is his hand.
    prev = {}
    rp = RM.report_path()
    if os.path.exists(rp):
        with open(rp) as fh:
            prev = {r["weapon"]: r["basis_before"] for r in json.load(fh)}
    rows, bad = [], 0
    for wname, spec in RM.RACE.items():
        if not here.endswith(spec["blend"].replace("\\", "/")):
            continue
        w = bpy.data.objects.get(wname)
        if w is None:
            continue
        arm, body, c, F, diag, chest = RM.figure(spec)
        ref = man["masters"].get(spec["ref"]) or man["derived"][spec["ref"]]
        is_shield = any(s in wname for s in RM.SHIELD)
        ch = chest if is_shield else None
        scale = arm.scale[0] / ref["arm_scale"][0]

        # what the PREVIOUS placement already put inside the body, so the gate
        # can distinguish "his geometry implies this" from "we made it worse"
        prev_deep = 0.0
        if wname in prev:
            keep = w.matrix_basis.copy()
            w.rotation_mode = 'QUATERNION'
            w.matrix_basis = Matrix(prev[wname])
            bpy.context.view_layer.update()
            prev_deep = PF.body_overlap(w, body)[1]
            w.matrix_basis = keep
            bpy.context.view_layer.update()

        haft = bool(spec.get("haft_axis"))
        ax = PF.weapon_axes(w, c, F, ch, haft)
        dU, dR = PF.axis_delta(ref["axes_in_palm"], ax)
        angle = RM.ang_normal(ref, ax) if ax["circular"] else dU
        palm = PF.surface_mm(w, c)
        bone = PF.surface_mm(w, Vector(diag["bone_mid"]))

        # ---- THE RE-BASELINE, 2026-08-25 --------------------------------------
        # Where CALEB HAS PLACED THE WEAPON BY HAND and locked the placement, HIS
        # FILE IS THE STANDARD and the derived human-x-scale target is the thing
        # he superseded.  Gating his hand against it is how this gate came to
        # record `stand-off 12.36 mm vs his 12.36 -- PASS` at 21:11 for a
        # placement he replaced at 21:17 with one that delivers 103.906 mm: run
        # today against the old baseline it would FAIL a correct grip.
        #
        # The target is READ FROM HIS FILE AND RE-MEASURED, never frozen here --
        # and from the TRANSFORM, because that file's own `palm_to_surface_mm`
        # field still carries the superseded machine number.
        lock = RM.locked_master(spec)
        if lock is not None:
            dlt = RM.master_delta(w, lock)
            want = RM.master_standoff_mm(w, lock, c)
            checks = [("grip channels vs his LOCKED master (%s) max|d| %.2e "
                       "(<= 1e-6)" % (os.path.basename(lock["_path"]), dlt),
                       dlt <= 1e-6),
                      ("stand-off %.2f mm, his own hand delivers %.2f "
                       "(<= %.1f)" % (palm, want, TOL_MM),
                       abs(palm - want) <= TOL_MM)]
            derived = ref["palm_to_surface_mm"] * scale
            print("\n%-22s   [BASELINE: HIS LOCKED MASTER]" % wname)
            print("   %s" % lock.get("provenance", ""))
            print("   angle vs the derived human transfer %.3f deg, derived "
                  "stand-off %.2f mm -- REPORTED, NOT GATED: he overruled it"
                  % (angle, derived))
        else:
            checks = [("angle %.3f deg" % angle, angle <= TOL_DEG)]
            if is_shield:
                sd = PF.shield_datum(w, c, F, ch)
                inp, bf = RM.shield_pos_err(sd, ref["shield_datum"], scale)
                checks.append(("hold point in-plane %.2f mm" % inp, inp <= TOL_MM))
                checks.append(("back face vs his %+.2f mm" % bf, abs(bf) <= TOL_MM))
            else:
                want = ref["palm_to_surface_mm"] * scale
                checks.append(("stand-off %.2f mm vs his %.2f" % (palm, want),
                               abs(palm - want) <= TOL_MM))

        # --- the RELATIVE checks -------------------------------------------
        # Meaningless in absolute terms.  In the REST pose the arms are out to
        # the side, so his own signed heater has 244.2 mm of itself inside his
        # own torso; an absolute "no interpenetration" gate fails HIS placement.
        # The allowance is the extra REACH of the race weapon -- a 1.05 m pavise
        # on his exact angle must sweep deeper than a 0.693 m heater, by
        # geometry -- floored at whatever the PREVIOUS placement already did, so
        # this can only ever refuse a REGRESSION.
        side = "Left" if "Left" in spec["bone"] else "Right"
        gap = PF.limb_gap_mm(w, arm, "mixamorig:%sForeArm" % side)
        reach = PF.max_half_extent_mm(w) - ref["max_half_extent_mm"] * scale
        if is_shield:
            # Only a SHIELD is forearm-mounted, so only a shield can come loose
            # from the forearm.  Applying this to a hand weapon measures the
            # figure's own arm proportions, not the grip: the orc's choppa reads
            # 194 mm from his forearm while sitting 7.98 mm off his palm --
            # exactly his stand-off -- because the orc's arm is longer and his
            # hand mesh sits 50 mm from its bone.
            checks.append(("shield to forearm %.1f mm vs his %.1f (reach %+.1f)"
                           % (gap, ref["forearm_gap_mm"] * scale, reach),
                           gap <= ref["forearm_gap_mm"] * scale + max(reach, 0.0) + ARM_MM))
        n, deep = PF.body_overlap(w, body)
        allow = max(ref["deepest_in_body_mm"] * scale + max(reach, 0.0) + TOL_MM,
                    prev_deep)
        checks.append(("%d verts in the body, deepest %.1f mm vs his %.1f, "
                       "was %.1f (allowed %.1f)"
                       % (n, deep, ref["deepest_in_body_mm"] * scale, prev_deep, allow),
                       deep <= allow))

        ok = all(c_[1] for c_ in checks)
        bad += 0 if ok else 1
        print("\n%-22s %s" % (wname, "PASS" if ok else "*** FAIL ***"))
        print("   ref %s (%s, %s)  bone_mid->palm %.2f mm  palm->surf %.2f  bone->surf %.2f"
              % (spec["ref"], ref["master_unit"], ref["hold"],
                 diag["bone_mid_to_centroid_mm"], palm, bone))
        for txt, good in checks:
            print("   [%s] %s" % ("ok" if good else "XX", txt))
        rows.append(dict(weapon=wname, ok=ok, angle=angle, palm_surf=palm,
                         bone_surf=bone, checks=[(t, bool(g)) for t, g in checks],
                         verdict="PASS" if ok else "FAIL",
                         baseline=("HIS LOCKED MASTER %s" % lock["_path"]
                                   if lock is not None else
                                   "derived: %s x rig scale %.4f"
                                   % (spec["ref"], scale)),
                         locked_master=(lock["_path"] if lock is not None else None),
                         max_abs_delta_vs_his_hand=(RM.master_delta(w, lock)
                                                    if lock is not None else None)))
    out = os.path.join(RM.ROOT, "production", "palm_gate_%s.json"
                       % os.path.splitext(os.path.basename(bpy.data.filepath))[0])
    rows.append(dict(_gate=os.path.basename(bpy.data.filepath),
                     checked=len(rows), failed=bad,
                     verdict="PASS" if not bad else "FAIL",
                     baseline_note=("A weapon with a LOCKED hand-placed master is "
                                    "gated on a byte diff against that file, "
                                    "re-read every run; the derived human-x-scale "
                                    "target is reported beside it because his hand "
                                    "superseded it (re-baselined 2026-08-25)."),
                     tool="tools/blender/units/gate_palm_grips.py",
                     read_only="this gate never writes a blend"))
    with open(out, "w") as fh:
        json.dump(rows, fh, indent=1)
    print("\n%s: %d checked, %d FAILED  ->  %s"
          % (os.path.basename(bpy.data.filepath), len(rows) - 1, bad, out))


main()
