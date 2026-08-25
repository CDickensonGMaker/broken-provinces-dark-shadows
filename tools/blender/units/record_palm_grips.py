"""Write the re-matched grips back as RACE MASTER DATA.  Plain CPython.

    python tools/blender/units/record_palm_grips.py --apply

Reads the measured reports `production/palm_rematch_*.json` -- which the apply
pass wrote from the blends themselves -- and stamps each race config's grip block
with the corrected transform, its provenance and the numbers that justify it.

TWO THINGS THIS RECORDS THAT THE OLD FORMAT COULD NOT
-----------------------------------------------------
1.  THE FULL 4x4.  A grip block stored `loc` + `quat` only.  Three of these
    weapons carry a non-identity basis SCALE (goblin spear 1.22024, tegnar sabre
    0.73817) and one carries a NEGATIVE one (lizard pavise -1, -1, -1 -- a point
    inversion).  Recomposing from loc+quat drops 0.37 m of goblin spear and turns
    the pavise inside out.  `basis` is now the truth and loc/quat are kept only
    so existing readers do not break.

2.  THE DATUM.  Every entry says which frame its angles are expressed in.  The
    defect Caleb caught was invisible precisely because nothing recorded that.
"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
CFG = os.path.join(ROOT, "tools", "blender", "units", "configs")
PROD = os.path.join(ROOT, "production")
MANIFEST = os.path.join(PROD, "WEAPON_GRIPS_MANIFEST.json")
PROV = "re-matched to his palm-frame placement, his ruling 8/24"

# weapon -> (config file, which hold block the SHIPPED state lives in)
WHERE = {
    "or_bruiser_choppa": ("4_orc_bruiser.json", "grip"),
    "gb_spearman_spear": ("34_goblin_spearman.json", "grip_shoulder"),
    "lz_spearman_spear": ("5_lizardman_spearman.json", "grip_shoulder"),
    "lz_spearman_pavise": ("5_lizardman_spearman.json", "grip"),
    "ud_skeleton_sword": ("2_undead_skeleton.json", "grip"),
    "ud_barrowward_sword": ("36_undead_barrowward.json", "grip"),
    "ud_barrowward_shield": ("36_undead_barrowward.json", "grip"),
}

DATUM = ("PALM FRAME -- palm centroid + PCA of the hand verts, "
         "tools/blender/units/palm_frame.py.  The hand-BONE frame is NOT the "
         "datum and is only a legal shortcut where palm_matches_bone() proves "
         "the bone-to-hand-mesh relationship identical on both figures.")


def rows():
    out = []
    for f in sorted(os.listdir(PROD)):
        if f.startswith("palm_rematch_") and f.endswith(".json"):
            with open(os.path.join(PROD, f)) as fh:
                out += json.load(fh)
    return out


def main(write):
    touched = {}
    for r in rows():
        w = r["weapon"]
        if w not in WHERE:
            print("  ?? %s has no config mapping" % w)
            continue
        cf, key = WHERE[w]
        cfg = touched.get(cf)
        if cfg is None:
            with open(os.path.join(CFG, cf)) as fh:
                cfg = touched[cf] = json.load(fh)
        blk = cfg.setdefault(key, {}).get(w)
        if blk is None:
            print("  ?? %s not in %s[%s]" % (w, cf, key))
            continue
        b = r["basis_after"]
        m = dict(datum=DATUM,
                 source="%s (%s, his hand, `%s`)" % (r["ref"], r["ref_unit"], r["hold"]),
                 angle_deg_vs_his=r.get("dPrimary_after", r["dPrimary_before"]),
                 bone_mid_to_palm_centroid_mm=r["bone_mid_to_centroid_mm"],
                 his_bone_mid_to_palm_centroid_mm=r["ref_bone_mid_to_centroid_mm"])
        if r["is_shield"]:
            m.update(hold_point_inplane_mm=r.get("hold_point_inplane_after_mm",
                                                 r["hold_point_inplane_before_mm"]),
                     back_face_err_vs_his_mm=r.get("back_face_err_after_mm",
                                                   r["back_face_err_before_mm"]))
        else:
            m.update(palm_to_surface_mm=r.get("palm_surf_after", r["palm_surf_before"]),
                     his_palm_to_surface_mm_scaled=r["palm_surf_target"],
                     bonemid_to_surface_mm=r.get("bone_surf_after", r["bone_surf_before"]),
                     f_along_shaft=r.get("f_after", r["f_before"]), his_f=r["f_ref"])

        if r["left_alone"]:
            blk["palm_frame_verified"] = (
                "2026-08-24: MEASURED AGAINST HIS HAND IN THE PALM FRAME AND LEFT "
                "ALONE -- %.3f deg, inside the 2 deg / 5 mm band.  This rig's "
                "bone-to-hand-mesh relationship is identical to the human's "
                "(bone midpoint to hand centroid %.2f mm vs his %.2f), so the "
                "verbatim basis it already carried was ALREADY palm-correct. "
                "Not re-solved: churning a placement that matches is how a "
                "signed grip drifts."
                % (r["dPrimary_before"], r["bone_mid_to_centroid_mm"],
                   r["ref_bone_mid_to_centroid_mm"]))
            blk["palm_frame_measured"] = m
        else:
            blk["loc"] = r["loc_after"]
            blk["quat"] = r["quat_after"]
            blk["scale"] = r["scale_after"]
            blk["basis"] = [[round(v, 9) for v in row] for row in b]
            s = r["scale_after"]
            if min(s) < 0:
                why = ("this weapon's basis scale is NEGATIVE %s -- a point "
                       "inversion, determinant %+.3f.  Rebuilding it from loc+quat "
                       "un-mirrors the mesh and turns the shield inside out."
                       % (s, r["det_after"]))
            elif max(abs(v - 1.0) for v in s) > 1e-3:
                why = ("this weapon's basis carries a %.5f SCALE.  Rebuilding it "
                       "from loc+quat drops it, which is %.2f m of this weapon."
                       % (s[1], abs(s[1] - 1.0) * max(r["spans"]) if r.get("spans")
                          else abs(s[1] - 1.0)))
            else:
                why = ("this weapon's basis scale is unity, so loc+quat happen to "
                       "be sufficient TODAY.  Read `basis` anyway -- three of its "
                       "siblings' are not.")
            blk["basis_note"] = ("THE FULL 4x4 IS THE TRUTH: " + why)
            blk["provenance"] = PROV
            blk["was"] = dict(
                angle_deg_vs_his=r["dPrimary_before"],
                note="the placement his eye rejected on 2026-08-24; its angles "
                     "were transferred in the hand-BONE frame")
            blk["palm_frame_measured"] = m
        print("  %-22s %-28s %s  %.3f deg" %
              (w, "%s[%s]" % (cf, key), "LEFT ALONE" if r["left_alone"] else "RE-MATCHED",
               m["angle_deg_vs_his"]))

    # The existing `grip_note` on each config argues for the transfer that was
    # just superseded, and parts of it are measurably false ("keeps the
    # hand-relative ANGLES" -- the goblin's shaft was 90 deg out).  It is NOT
    # rewritten: the reasoning is the record of how the defect got in.  The
    # correction sits beside it where anyone reading one reads the other.
    CORRECTION = (
        "SUPERSEDED IN PART, 2026-08-24, by Caleb's ruling: \"i feel like the "
        "weapons arent in the same spots as i had orignally placed in the humans "
        "hands.\"  He was right and the note above is where it went wrong.  It "
        "claims the transfer 'keeps the hand-relative ANGLES' -- but those angles "
        "were kept in the hand-BONE frame, and (a) on the ORC the bone sits "
        "50.48 mm from the hand-mesh centroid against the human's 23.93 with the "
        "palm normal 12.5 deg off, so the angles landed 6.671 deg out and the "
        "choppa floated 29.44 mm from the visible palm; (b) on the GOBLIN the "
        "bone frame was fine, but his he_spearman_spear is a 29-vert box on local "
        "Z while the armory shaft is 148 verts on local Y, so a verbatim "
        "quaternion carried a 90 deg axis change straight through and pointed the "
        "spear at the ground.  Both passed every gate the note quotes, because "
        "the instrument was a surface distance from the BONE MIDPOINT and a "
        "surface distance cannot see an angle.  The grips are now re-matched in "
        "the PALM FRAME (tools/blender/units/palm_frame.py) and the per-hold "
        "blocks below carry the measurements.  What SURVIVES from the note above: "
        "the fraction-of-length station rule, which was right and is still used.")
    for cf, cfg in touched.items():
        if "grip_note" in cfg:
            cfg["grip_note_2026_08_24_correction"] = CORRECTION

    # the lizard's `grip` for the SPEAR is a duplicate of its carry, not an
    # attack hold -- say so where a reader will trip over it
    lz = touched.get("5_lizardman_spearman.json")
    if lz and lz.get("grip", {}).get("lz_spearman_spear"):
        lz["grip"]["lz_spearman_spear"]["NOT_AN_ATTACK_HOLD"] = (
            "2026-08-24: this block is a DUPLICATE of `grip_shoulder`, not a "
            "distinct attack hold -- measured 99.6 deg from his own attack hold "
            "of he_spearman_spear, which is what a copy of the carry reads as. "
            "The goblin's attack hold WAS re-matched (see 34_goblin_spearman); "
            "this one is left for Caleb, because authoring a hold the lizard "
            "never had is placing a weapon, not re-matching one.")

    if write:
        for cf, cfg in touched.items():
            with open(os.path.join(CFG, cf), "w") as fh:
                json.dump(cfg, fh, indent=2)
            print("WROTE", os.path.join(CFG, cf))
        with open(MANIFEST) as fh:
            man = json.load(fh)
        man["palm_frame_law"] = {
            "ruling": '"i feel like the weapons arent in the same spots as i had '
                      'orignally placed in the humans hands."  -- Caleb 2026-08-24',
            "law": "FOR A CROSS-RACE TRANSFER THE DATUM IS THE PALM FRAME, not the "
                   "hand bone.  A signed matrix_basis is expressed in the "
                   "bone-parent frame, so copying it verbatim (rung 1) or copying "
                   "its quaternion (rung 2) only reproduces his placement when the "
                   "bone sits in the hand MESH the same way on both figures.  On "
                   "the orc it does not: bone midpoint to hand-mesh centroid is "
                   "50.48 mm against the human's 23.93, and the palm normal is "
                   "12.5 deg off, so his angles landed 6.7 deg out and his choppa "
                   "floated 29.4 mm from the visible palm.",
            "before_you_take_the_bone-frame_shortcut": "prove it with "
                   "palm_frame.palm_matches_bone().  It held for the goblin, the "
                   "lizard, the skeleton, the barrow warden and the tegnar -- "
                   "whose bone-to-mesh distances are EXACTLY the human's 23.93 mm "
                   "times the rig scale -- and failed only for the orc.",
            "second_failure_mode": "an axis-convention change.  His "
                   "he_spearman_spear is a 29-vert box on local Z; both armory "
                   "shafts are 148 verts on local Y.  A verbatim quaternion "
                   "carried that 90 deg straight through and pointed the goblin's "
                   "spear at the ground, on a rig whose bone frame was perfectly "
                   "legal.  Compare LONG AXIS and FLAT, never raw local axes.",
            "instrument": "distance from the PALM CENTROID by "
                   "BVHTree.find_nearest.  The bone-midpoint number is kept beside "
                   "it and the two disagree by 35 mm on the orc; the goblin's "
                   "attack hold passed the bone-midpoint check at 24.57 mm while "
                   "its shaft was 90 deg wrong.",
            "masters": "production/PALM_GRIPS_MASTER.json (carry) and "
                       "PALM_GRIPS_ATTACK_MASTER.json (his attack hold)",
            "tools": ["tools/blender/units/palm_frame.py",
                      "tools/blender/units/rematch_race_grips.py",
                      "tools/blender/units/rematch_attack_hold.py",
                      "tools/blender/units/gate_palm_grips.py"],
            "recorded": "2026-08-24",
        }
        with open(MANIFEST, "w") as fh:
            json.dump(man, fh, indent=1)
        print("WROTE", MANIFEST)
    else:
        print("(check mode -- nothing written)")


if __name__ == "__main__":
    main("--apply" in sys.argv)
