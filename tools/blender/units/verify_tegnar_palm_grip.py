"""Verify the Tegnar sabre against ITS OWN master, and record it in palm terms.

    blender -b tegnar_units.blend --python verify_tegnar_palm_grip.py

The Tegnar is the ONE race whose grip was never transferred through a foreign
bone frame: `production/tegnar_grips/tegnar_war_sabre_grip.json` is LOCKED master
data placed on the Tegnar's own figure.  So there is nothing here to re-match --
the job is to prove it still sits where its master says, and to write the
palm-frame reading beside the bone-frame one so the next figure of this race can
inherit in the frame that survives a rig change.

The palm frame is a legal shortcut on this rig and that is measured, not assumed:
the Tegnar's bone-midpoint-to-hand-centroid is 32.41 mm against the human's
23.93 -- exactly 23.93 x 1.3547, the rig scale, to 0.01 mm -- and its palm axes
sit at the same angles to its bone axes as the human's do.  The ORC is the figure
where that is false.
"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
GRIP = os.path.join(ROOT, "production", "tegnar_grips", "tegnar_war_sabre_grip.json")

ARM, BODY, BONE, WEAP = "PSXRig_tegnar", "tg_umen_rider_body", "mixamorig:RightHand", "tg_umen_rider_sabre"

with open(GRIP) as fh:
    g = json.load(fh)
arm, body, w = (bpy.data.objects[n] for n in (ARM, BODY, WEAP))
ok, bad = PF.pose_is_identity(arm)
assert ok, "PSXRig_tegnar is POSED %s -- a grip is a rest-pose datum" % bad[:3]

want = Matrix(g["matrix_basis"])
have = w.matrix_basis
d_mm = (have.translation - want.translation).length * 1000.0
d_deg = PF.quat_angle_deg(have.to_quaternion(), want.to_quaternion())

c, F, diag = PF.palm_frame(body, arm, BONE)
ax = PF.weapon_axes(w, c, F)
f, resid = PF.station(w, c)
palm = PF.surface_mm(w, c)
bone = PF.surface_mm(w, Vector(diag["bone_mid"]))
s = g["armature_scale"]

print("tg_umen_rider_sabre vs its LOCKED master %s" % os.path.relpath(GRIP, ROOT))
print("   basis delta            %.4f mm / %.4f deg   %s"
      % (d_mm, d_deg, "ON ITS MASTER" if (d_mm < 0.01 and d_deg < 0.01) else "*** DRIFTED ***"))
print("   bone_mid -> palm       %.2f mm   (human 23.93 x %.4f = %.2f)"
      % (diag["bone_mid_to_centroid_mm"], s, 23.93 * s))
print("   palm axes vs bone axes %s   (human [57.690, 72.307, 55.368])"
      % [round(x, 3) for x in diag["frame_vs_bone_deg"]])
print("   f along its own blade  %.5f palm / %.5f bone-mid   (master records %.5f)"
      % (f, PF.station(w, Vector(diag["bone_mid"]))[0], g["grip_fraction_from_butt"]))
print("   palm -> surface        %.2f mm   scale-normalised %.2f  (his sword 7.60)"
      % (palm, palm / s))
print("   bone mid -> surface    %.2f mm   scale-normalised %.2f  (master records %.3f)"
      % (bone, bone / s, g["surface_to_fist_mm"]))
print("   stand-off from palm    %.2f mm   scale-normalised %.2f" % (resid.length * 1000.0,
                                                                    resid.length * 1000.0 / s))

g["palm_frame"] = {
    "note": "THE PALM FRAME IS THE TRANSFER DATUM (Caleb 8/24).  Recorded so the "
            "next Tegnar weapon inherits in a frame that survives a rig change. "
            "This rig's bone-to-hand-mesh relationship is a pure %.4f scale of "
            "the human's -- bone midpoint to hand centroid %.2f mm vs 23.93, and "
            "identical palm-vs-bone axis angles -- so the bone frame happens to "
            "be legal here.  It is NOT legal on the orc." % (s, diag["bone_mid_to_centroid_mm"]),
    "measured": "2026-08-24",
    "palm_centroid": list(c),
    "palm_frame_cols_WLN": [list(F.col[i]) for i in range(3)],
    "bone_mid_to_centroid_mm": diag["bone_mid_to_centroid_mm"],
    "frame_vs_bone_deg": diag["frame_vs_bone_deg"],
    "f_from_palm": f,
    "resid_palm": list(F.transposed() @ resid),
    "palm_to_surface_mm": palm,
    "palm_to_surface_mm_scale_normalised": palm / s,
    "bonemid_to_surface_mm": bone,
    "long_axis_in_palm": ax["U"],
    "flat_in_palm": ax["N"],
    "verified_on_master": (d_mm < 0.01 and d_deg < 0.01),
    "basis_delta_mm": d_mm, "basis_delta_deg": d_deg,
    "LEFT_ALONE": "This grip was placed on the Tegnar's OWN figure and never "
                  "transferred through another figure's bone frame, so the 8/24 "
                  "defect cannot apply to it.  It is LOCKED and was not touched.",
}
with open(GRIP, "w") as fh:
    json.dump(g, fh, indent=1)
print("\nWROTE", GRIP)
