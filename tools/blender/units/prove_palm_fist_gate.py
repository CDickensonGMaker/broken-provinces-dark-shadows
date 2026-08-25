"""PROVE THE RE-POINTED FIST GATE, BOTH WAYS.  Read-only; never saves.

    blender -b --factory-startup --python prove_palm_fist_gate.py

A gate that has only ever been run on a correct file is not a gate, it is a
formality.  This runs the OLD instrument and the NEW one side by side over a
swept displacement of each horde weapon and answers the two questions that
matter:

  1. **Does the new gate pass his placements?**  It must read his own scaled
     stand-off on the shipped file, to well inside tolerance.
  2. **Does it fail a genuinely floating weapon?**  The weapon is lifted off the
     hand ALONG THE PALM NORMAL -- the one displacement that is unambiguously a
     float, because it is straight out of the grip and changes nothing else.

And the question that motivated the re-point in the first place:

  3. **Is there a displacement the OLD gate cannot see?**  The old row measured
     `BVHTree.find_nearest` from the hand BONE's midpoint against a fixed 25 mm
     ceiling.  The bone is not in the palm -- 50.48 mm away on the orc, 16.75 on
     the goblin -- so a lift that takes the weapon out of the visible hand can
     take it TOWARDS the bone.  Every millimetre where the bone number stays
     under 25 while the palm number has left his by more than 5 is a floating
     weapon the old gate would have shipped.

THE WEAPON IS RESTORED after every probe and the file is never written.  The
restore is ASSERTED, not assumed: a proof harness that leaves a signed grip
moved would be a worse defect than the one it is proving.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF                                          # noqa: E402
import rematch_race_grips as RM                                  # noqa: E402
import arm_horde as A                                            # noqa: E402
import unit_lib as L                                             # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OLD_TOL_MM = A.FIST_TOL_MM      # 25.0 -- the ceiling the old row used
NEW_TOL_MM = 5.0                # agreement with HIS stand-off
RESID_TOL_DEG = 5.0             # and with WHICH SIDE OF HIS FIST the haft lies on
OUT = os.path.join(ROOT, "production", "palm_fist_gate_proof.json")

CASES = [("or_bruiser_choppa", r"assets\models\units\horde\horde_units.blend"),
         ("gb_spearman_spear", r"assets\models\units\horde\goblin_units.blend")]


def main():
    with open(RM.MASTER) as fh:
        master = json.load(fh)
    report, verdicts = [], []

    for weapon, rel in CASES:
        spec = RM.RACE[weapon]
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, rel))
        arm, body, palm_c, F, diag, chest = RM.figure(spec)
        w = bpy.data.objects[weapon]
        ref = master["masters"].get(spec["ref"]) or master["derived"][spec["ref"]]
        scale = arm.scale[0] / ref["arm_scale"][0]
        want = ref["palm_to_surface_mm"] * scale
        his_resid = Vector(ref["axes_in_palm"]["resid_palm"])
        basis0 = w.matrix_basis.copy()
        vh0 = L.vhash(w)

        # The palm NORMAL in world space: column 2 of the palm frame [W, L, N].
        N = Vector((F[0][2], F[1][2], F[2][2])).normalized()
        # Expressed in the weapon's own PARENT frame so the basis can carry it.
        P = PF.parent_matrix(w)
        n_local = (P.to_3x3().inverted() @ N)

        rows = []
        for mm in range(-30, 31, 2):
            b = basis0.copy()
            b.translation = b.translation + n_local * (mm / 1000.0)
            w.matrix_basis = b
            bpy.context.view_layer.update()
            palm = PF.surface_mm(w, palm_c)
            bone = PF.surface_mm(w, Vector(diag["bone_mid"]))
            f_st, resid_w = PF.station(w, palm_c)
            resid = F.transposed() @ resid_w
            deg = math.degrees(math.acos(max(-1.0, min(1.0,
                resid.normalized().dot(his_resid.normalized())))))
            rows.append(dict(lift_mm=mm, palm_mm=round(palm, 2),
                             bone_mm=round(bone, 2),
                             palm_err=round(abs(palm - want), 2),
                             resid_deg=round(deg, 2),
                             new_gate=(abs(palm - want) <= NEW_TOL_MM
                                       and deg <= RESID_TOL_DEG),
                             old_gate=bone <= OLD_TOL_MM))
        w.matrix_basis = basis0
        bpy.context.view_layer.update()
        # Compare NUMERICALLY, not with `==`.  Assigning `matrix_basis` decomposes
        # into loc/rot/scale and recomposes, so an exact-equality restore check
        # fails on float round-trip even when nothing has moved -- a false alarm
        # is as bad as a missed one.  Tolerance is 1 nanometre.
        back_mm = (w.matrix_basis.translation - basis0.translation).length * 1000.0
        assert back_mm < 1e-6 and L.vhash(w) == vh0, \
            "the proof harness left %s moved by %.9f mm" % (weapon, back_mm)

        shipped = [r for r in rows if r["lift_mm"] == 0][0]
        blind = [r for r in rows if r["old_gate"] and not r["new_gate"]]
        floated = [r for r in rows if abs(r["lift_mm"]) >= 20]

        print("\n" + "=" * 78)
        print("%s   ref %s (%s `%s`), rig scale %.4f, HIS stand-off %.2f mm"
              % (weapon, spec["ref"], ref["master_unit"], ref["hold"], scale, want))
        print("   bone_mid sits %.2f mm from the palm centroid (the human's is "
              "%.2f) -- that gap IS the disagreement"
              % (diag["bone_mid_to_centroid_mm"],
                 master["masters"]["M_swordsman_sword"]["palm"]["bone_mid_to_centroid_mm"]))
        print("=" * 78)
        print("  lift    palm->surf   err vs his   resid deg   NEW gate      "
              "bone->surf   OLD gate")
        for r in rows:
            if r["lift_mm"] % 6 and abs(r["lift_mm"]) > 2:
                continue
            print("  %+4d mm   %7.2f mm   %7.2f mm   %6.2f deg   %-11s  %7.2f mm   %s"
                  % (r["lift_mm"], r["palm_mm"], r["palm_err"], r["resid_deg"],
                     "pass" if r["new_gate"] else "FAIL",
                     r["bone_mm"], "pass" if r["old_gate"] else "FAIL"))

        v = {}
        v["1_new_gate_passes_his_placement"] = shipped["new_gate"]
        v["1_note"] = ("palm %.2f mm vs his %.2f (err %.2f, tol %.0f); residual "
                       "direction %.2f deg off his (tol %.0f)"
                       % (shipped["palm_mm"], want, shipped["palm_err"], NEW_TOL_MM,
                          shipped["resid_deg"], RESID_TOL_DEG))
        v["2_new_gate_fails_a_floated_weapon"] = all(not r["new_gate"] for r in floated)
        v["2_note"] = ("every lift of 20 mm or more off the palm is refused "
                       "(%d probes)" % len(floated))
        v["3_old_gate_passed_his_orc"] = shipped["bone_mm"] <= OLD_TOL_MM
        v["3_note"] = ("bone datum reads %.2f mm against a %.0f mm ceiling -- %s"
                       % (shipped["bone_mm"], OLD_TOL_MM,
                          "PASSES" if shipped["bone_mm"] <= OLD_TOL_MM else
                          "CONVICTS A GRIP CALEB APPROVED"))
        v["4_blind_band_mm"] = [b["lift_mm"] for b in blind]
        v["4_note"] = ("displacements the OLD gate calls fine and the NEW one "
                       "refuses: %s" % ([b["lift_mm"] for b in blind] or "none"))
        print("\n  1. new gate on HIS placement ....... %s   (%s)"
              % ("PASS" if v["1_new_gate_passes_his_placement"] else "FAIL", v["1_note"]))
        print("  2. new gate on a FLOATED weapon .... %s   (%s)"
              % ("refuses" if v["2_new_gate_fails_a_floated_weapon"] else "ACCEPTS", v["2_note"]))
        print("  3. old gate on HIS placement ....... %s" % v["3_note"])
        print("  4. old gate's BLIND BAND ........... %s" % v["4_note"])
        verdicts.append((weapon, v))
        report.append(dict(weapon=weapon, blend=rel, ref=spec["ref"], scale=scale,
                           his_standoff_mm=round(want, 3), rows=rows, verdict=v))

    # ---- the two things this whole exercise had to establish ---------------
    ok = True
    print("\n" + "=" * 78)
    for weapon, v in verdicts:
        ok &= v["1_new_gate_passes_his_placement"] and v["2_new_gate_fails_a_floated_weapon"]
    any_blind = any(v["4_blind_band_mm"] for _w, v in verdicts)
    any_convicted = any(not v["3_old_gate_passed_his_orc"] for _w, v in verdicts)
    print("RE-POINTED FIST GATE: %s" % ("PROVEN BOTH WAYS" if ok else "NOT PROVEN"))
    print("  the OLD bone-datum gate convicted an APPROVED grip: %s" % any_convicted)
    print("  the OLD bone-datum gate had a blind band that shipped floats: %s" % any_blind)
    with open(OUT, "w") as fh:
        json.dump(report, fh, indent=1)
    print("wrote", OUT)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
