"""RE-MEASURE the stale `palm` blocks in production/race_cavalry_report.json.

    blender -b --factory-startup --python remeasure_cavalry_palms.py -- [race[:variant] ...]

WHY THIS EXISTS.  `build_race_cavalry.palm_at_rest()` measured the palm centroid
through `body.matrix_world` with NO `view_layer.update()` after the append, so a
freshly appended CHILD's matrix was still the parent-relative one: the centroid
came out in ARMATURE-LOCAL space while the bone landmarks came out in world
space.  The tell shipped in the file -- undead, lizard and tegnar were all
published with the IDENTICAL palm centroid [-0.645363, 0.020879, 1.138333] and
the identical 1600.163 mm bone-mid-to-centroid.  Three different figures cannot
agree to six decimals; identical values across regions mean a broken instrument.

The tegnar block was re-measured on 2026-08-25 (blender_notes).  This tool does
the undead and the two lizard drake variants, and it does them under the
REPRODUCE-THE-BROKEN-NUMBER-FIRST discipline:

  1. run the instrument with the update SUPPRESSED and prove it reprints the
     published numbers bit-for-bit -- otherwise the diagnosis is a story;
  2. run the FIXED instrument from disk;
  3. byte-diff the grip's own transform channels against the master of record,
     so a real placement defect can be told apart from an instrument defect.

NOTHING IS SOLVED, MOVED OR SAVED HERE.  Grips are master data.  This file only
measures and writes JSON.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                   # noqa: E402
import cavalry_lib as C                                                # noqa: E402
import palm_frame as PF                                                # noqa: E402
import rematch_race_grips as RM                                        # noqa: E402
import build_race_cavalry as B                                         # noqa: E402

ROOT = C.ROOT
REPORT = os.path.join(ROOT, r"production\race_cavalry_report.json")
OUT = os.path.join(ROOT, r"production\race_cavalry_palm_remeasure.json")

#: where each weapon's placement is RECORDED ON DISK, so the byte diff needs no
#: second Blender session and no trust in the tool being gated.
REMATCH = {
    "ud_skeleton_sword": r"production\palm_rematch_undead_army_units.json",
    "lz_spearman_spear": r"production\palm_rematch_lizardmen_units.json",
    "lz_spearman_pavise": r"production\palm_rematch_lizardmen_units.json",
}

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WANT = ARGS or ["undead", "lizard:pavise_back", "lizard:spear_only"]


def spec_for(key):
    """Exactly the spec `build_race_cavalry.main()` builds, so the measurement is
    of the same figure the report describes."""
    race, _, vname = key.partition(":")
    base = B.RACES[race]
    if not vname:
        return race, None, base
    spec = dict(base)
    spec.pop("variants", None)
    spec.update(base["variants"][vname])
    spec["title"] = "%s [%s]" % (base["title"], vname)
    return race, vname, spec


def measure(src, cfg, spec, update, legacy_bone=False):
    """`palm_at_rest` with its TWO defects as PARAMETERS.

    `update=False, legacy_bone=True` is the instrument exactly as it published
    the report, kept so the numbers can be REPRODUCED rather than merely
    explained; both False is the shipping fix.  The assert that guards the fix
    lives in build_race_cavalry.palm_at_rest and is applied to the fixed pass
    below.

    Defect 2, found here: the old code passed `w.parent_bone` as the palm bone,
    and a forearm-mounted shield's parent bone has no palm on it.  See
    cavalry_lib.palm_bone_for."""
    bpy.ops.wm.read_homefile(use_empty=True)
    names = [cfg["body"], cfg["armature"]] + [w for w in cfg.get("weapons", {})]
    C.append(src, [n for n in names if n])
    if update:
        bpy.context.view_layer.update()
    arm = bpy.data.objects[cfg["armature"]]
    body = bpy.data.objects[cfg["body"]]
    out = {}
    _, _, d = PF.palm_frame(body, arm, "mixamorig:RightHand")
    for wname in cfg.get("weapons", {}):
        w = bpy.data.objects.get(wname)
        if w is None or w.parent_type != 'BONE':
            continue
        haft = spec["weapon_kinds"].get(wname) == "hand" and "sabre" in wname
        pbone = w.parent_bone if legacy_bone else C.palm_bone_for(w)
        r = C.palm_report(body, arm, w, pbone, haft)
        n, deep = PF.body_overlap(w, body)
        r["parent_bone"] = w.parent_bone
        r["palm_bone"] = pbone
        r["verts_in_body"] = n
        r["deepest_in_body_mm"] = round(deep, 2)
        r["haft_axis"] = haft
        if any(s in wname for s in RM.SHIELD):
            # A SHIELD IS NOT GATED ON PALM-TO-SURFACE.  Its landmarks are the
            # hold point in the palm plane and the BACK FACE that rests on the
            # forearm -- `rematch_race_grips.shield_pos_err` explains why a
            # single 3-D origin distance carries 67.8 mm of pure convention.
            c2, F2, _ = PF.palm_frame(body, arm, pbone)
            b1 = arm.data.bones.get("mixamorig:Spine1")
            chest = list(arm.matrix_world @ b1.head_local) if b1 else None
            sd = PF.shield_datum(w, c2, F2, chest)
            man = json.load(open(C.PALM_MASTER))
            ref = man["masters"]["M_sword_shield_shield"]
            inp, bf = RM.shield_pos_err(sd, ref["shield_datum"],
                                        arm.scale[0] / ref["arm_scale"][0])
            r["shield_datum"] = {k: (round(v, 4) if isinstance(v, float) else v)
                                 for k, v in sd.items()}
            r["shield_hold_point_inplane_mm"] = round(inp, 4)
            r["shield_back_face_err_mm"] = round(bf, 4)
            r["shield_ref"] = "M_sword_shield_shield"
        out[wname] = r
    return out, d, arm, body


def channels(w):
    return dict(rotation_mode=w.rotation_mode,
                location=[float(v) for v in w.location],
                rotation_quaternion=[float(v) for v in w.rotation_quaternion],
                scale=[float(v) for v in w.scale],
                matrix_basis=[[float(v) for v in row] for row in w.matrix_basis],
                parent_bone=w.parent_bone,
                parent_inverse_identity=(w.matrix_parent_inverse
                                         == Matrix.Identity(4)))


def max_delta(a, b):
    return max(abs(a[r][c] - b[r][c]) for r in range(4) for c in range(4))


def same(a, b, tol=1e-9):
    """Bit-equal to six published decimals is what a report can be diffed on."""
    return max(abs(x - y) for x, y in zip(a, b)) <= tol


def one(key):
    race, vname, spec = spec_for(key)
    cfg = L.load_config(os.path.join(B.CFG_DIR, spec["cfg"]), ROOT)
    src = (os.path.join(ROOT, cfg["blend"]) if not os.path.isabs(cfg["blend"])
           else cfg["blend"])
    print("=" * 92)
    print("%s   src %s" % (key, src))

    broken, dbroke, _, _ = measure(src, cfg, spec, update=False, legacy_bone=True)
    fixed, dfix, arm, body = measure(src, cfg, spec, update=True)
    ceil_mm = 23.93 * spec["scale"] * 8.0
    assert dfix["bone_mid_to_centroid_mm"] <= ceil_mm, (
        "%s: fixed pass still %.1f mm from the hand bone (ceiling %.1f)"
        % (cfg["body"], dfix["bone_mid_to_centroid_mm"], ceil_mm))
    ch = {n: channels(bpy.data.objects[n]) for n in fixed}

    rec = dict(key=key, race=race, variant=vname, scale=spec["scale"],
               source_blend=src, source_read_only=True,
               palm_broken_reproduction=broken, palm_fixed=fixed,
               bone_mid_to_centroid_mm_broken=round(dbroke["bone_mid_to_centroid_mm"], 3),
               bone_mid_to_centroid_mm_fixed=round(dfix["bone_mid_to_centroid_mm"], 3),
               bone_mid_to_centroid_ceiling_mm=round(ceil_mm, 3),
               source_channels=ch)

    # ---- did the suppressed-update pass reprint what shipped? --------------
    pub = json.load(open(REPORT))
    entry = pub[race][vname] if vname else pub[race]
    was = entry.get("palm", {})
    repro = {}
    for wname, r in broken.items():
        old = was.get(wname)
        if not old:
            repro[wname] = "NOT IN THE PUBLISHED REPORT"
            continue
        keys = ["f", "resid_mm", "palm_to_surface_mm", "bonemid_to_surface_mm",
                "bone_mid_to_centroid_mm"]
        d = {k: (old.get(k), r.get(k)) for k in keys if old.get(k) != r.get(k)}
        cen = same(old["palm_centroid"], r["palm_centroid"], 1e-6)
        repro[wname] = ("BIT-EXACT" if (not d and cen)
                        else {"centroid_matches": cen, "differs": d})
    rec["broken_reproduces_published"] = repro

    # ---- the grip, byte-diffed against the master of record ----------------
    gm = {}
    for wname in fixed:
        p = REMATCH.get(wname)
        if p is None:
            gm[wname] = {"note": "no rematch record on disk"}
            continue
        rows = json.load(open(os.path.join(ROOT, p)))
        row = next((r for r in rows if r["weapon"] == wname), None)
        if row is None:
            gm[wname] = {"note": "not in %s" % p}
            continue
        want = Matrix([[float(v) for v in r] for r in row["basis_after"]])
        have = bpy.data.objects[wname].matrix_basis
        gm[wname] = dict(
            master_record=p, master_verdict=row["verdict"],
            left_alone=row["left_alone"],
            max_abs_delta_vs_master=max_delta(have, want),
            palm_to_surface_recorded_mm=row.get("palm_surf_after"),
            palm_to_surface_target_mm=row.get("palm_surf_target"),
            palm_to_surface_remeasured_mm=fixed[wname]["palm_to_surface_mm"])
        if "shield_hold_point_inplane_mm" in fixed[wname]:
            gm[wname].update(
                hold_point_inplane_recorded_mm=row.get("hold_point_inplane_after_mm"),
                hold_point_inplane_remeasured_mm=fixed[wname]["shield_hold_point_inplane_mm"],
                back_face_err_recorded_mm=row.get("back_face_err_after_mm"),
                back_face_err_remeasured_mm=fixed[wname]["shield_back_face_err_mm"])
    rec["grip_master_check_source"] = gm

    for wname, r in fixed.items():
        b = broken[wname]
        print("  %-20s palm->surf %10.3f -> %8.3f mm   resid %10.3f -> %8.3f mm"
              % (wname, b["palm_to_surface_mm"], r["palm_to_surface_mm"],
                 b["resid_mm"], r["resid_mm"]))
        print("  %-20s bone_mid->centroid %.3f -> %.3f mm   repro %s"
              % ("", b["bone_mid_to_centroid_mm"], r["bone_mid_to_centroid_mm"],
                 repro.get(wname)))
        print("  %-20s grip vs master delta %s"
              % ("", gm.get(wname, {}).get("max_abs_delta_vs_master")))
    return rec


def main():
    out = {}
    if os.path.exists(OUT):
        try:
            out = json.load(open(OUT))
        except Exception:                                              # noqa: BLE001
            out = {}
    for key in WANT:
        out[key] = one(key)
    out["_law"] = ("Nothing here re-solves a grip.  A grip is master data -- "
                   "Caleb's hand, inherited verbatim -- so the only honest test "
                   "is a byte diff against the record on disk.")
    json.dump(out, open(OUT, "w"), indent=1)
    print("\n[written]", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
