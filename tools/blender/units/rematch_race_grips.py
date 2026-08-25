"""Re-match every race weapon to Caleb's human placement IN THE PALM FRAME.

    "i feel like the weapons arent in the same spots as i had orignally placed
     in the humans hands."   -- Caleb, 2026-08-24

Usage (headless, one blend at a time):

    blender -b human_empire_units.blend --python rematch_race_grips.py -- harvest
    blender -b lizardmen_units.blend    --python rematch_race_grips.py -- derive
    blender -b horde_units.blend        --python rematch_race_grips.py -- check
    blender -b horde_units.blend        --python rematch_race_grips.py -- apply

`harvest` writes production/PALM_GRIPS_MASTER.json from the SIGNED human units.
`derive` adds a race weapon that has been PROVEN to sit on a master, for use as a
donor where the master's own mesh cannot be one.  `check` prints the table and
writes nothing.  `apply` writes the corrected basis, re-measures in the same
session, and saves.

WHY THIS EXISTS -- see palm_frame.py.  The short version: the transfer datum used
to be the hand BONE, and on the orc the bone sits 50.48 mm from the hand-mesh
centroid against the human's 23.93, so his angles landed 6.7 deg out and his
choppa floated 29.4 mm off the visible palm.

WHAT IS DELIBERATELY NOT TOUCHED.  A weapon already within 2 deg / 5 mm of his
palm-frame placement is LEFT ALONE and reported as such.  Re-solving a placement
that already matches is how a signed grip drifts.
"""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palm_frame as PF
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", ".."))
MASTER = os.path.join(ROOT, "production", "PALM_GRIPS_MASTER.json")
PROV = "re-matched to his palm-frame placement, his ruling 8/24"
TOL_DEG, TOL_MM = 2.0, 5.0

SHIELD = ("shield", "pavise")

MASTERS = {
    "M_swordsman_sword": dict(arm="PSXRig_swordsman", body="he_swordsman_body",
                              bone="mixamorig:RightHand", weapon="he_swordsman_sword",
                              unit="human_swordsman", hold="grip"),
    "M_spearman_spear": dict(arm="PSXRig_spearman", body="he_spearman_body",
                             bone="mixamorig:RightHand", weapon="he_spearman_spear",
                             unit="human_spearman", hold="grip_shoulder"),
    "M_town_shieldmen_shield": dict(arm="PSXRig_town_shieldmen", body="he_town_shieldmen_body",
                                    bone="mixamorig:LeftHand", weapon="he_town_shieldmen_shield",
                                    unit="human_town_shieldmen", hold="grip"),
    "M_sword_shield_shield": dict(arm="PSXRig_sword_shield", body="he_sword_shield_body",
                                  bone="mixamorig:LeftHand", weapon="he_sword_shield_shield",
                                  unit="human_sword_shield", hold="grip"),
}

DERIVED = {
    "D_lizard_spear": dict(arm="PSXRig_lizard", body="lz_spearman_body",
                           bone="mixamorig:RightHand", weapon="lz_spearman_spear",
                           unit="lizardman_spearman", hold="grip_shoulder",
                           proven="0.027 deg / 1.08 mm from M_spearman_spear, "
                                  "measured 2026-08-24"),
}

# `ref` is the palm-frame donor.  A MASTER unless the master's own mesh cannot be
# one -- his he_spearman_spear is a 29-vert box on local Z while both armory
# shafts are 148 verts on local Y, so the lizard spear (proven 0.027 deg from
# his) is the only legal donor for the goblin.
RACE = {
    "or_bruiser_choppa": dict(
        blend="assets/models/units/horde/horde_units.blend",
        arm="PSXRig_orc", body="or_bruiser_body", bone="mixamorig:RightHand",
        ref="M_swordsman_sword", cfg="4_orc_bruiser.json", key="grip",
        why="choppa and arming sword are the same armory family -- 148 verts, "
            "origin in the grip, pommel at local y -0.190 on BOTH -- so a "
            "palm-frame rotation copy addresses the same point on the haft."),
    "gb_spearman_spear": dict(
        blend="assets/models/units/horde/goblin_units.blend",
        arm="PSXRig_goblin", body="gb_spearman_body", bone="mixamorig:RightHand",
        ref="D_lizard_spear", cfg="34_goblin_spearman.json", key="grip_shoulder",
        why="same armory shaft as the lizard's, which is itself 0.027 deg from "
            "his.  Roll about a square shaft is NOT his data -- his master is a "
            "29-vert box with no head flat to read one from -- so the lizard's "
            "roll is adopted and that choice is recorded here, not hidden."),
    "lz_spearman_spear": dict(
        blend="assets/models/units/lizardmen/lizardmen_units.blend",
        arm="PSXRig_lizard", body="lz_spearman_body", bone="mixamorig:RightHand",
        ref="M_spearman_spear", cfg="5_lizardman_spearman.json", key="grip_shoulder"),
    "lz_spearman_pavise": dict(
        blend="assets/models/units/lizardmen/lizardmen_units.blend",
        arm="PSXRig_lizard", body="lz_spearman_body", bone="mixamorig:LeftHand",
        ref="M_sword_shield_shield", cfg="5_lizardman_spearman.json", key="grip",
        why="the pavise is round_shield re-cut to a tall oval IN ITS OWN LOCAL "
            "SPACE -- plane normal still local Y, outline still local Z, the "
            "same convention as his heater -- so his rotation transfers."),
    "ud_skeleton_sword": dict(
        blend="assets/models/units/undead_army/undead_army_units.blend",
        arm="PSXRig_skeleton", body="ud_skeleton_body", bone="mixamorig:RightHand",
        ref="M_swordsman_sword", cfg="2_undead_skeleton.json", key="grip"),
    "ud_barrowward_sword": dict(
        blend="assets/models/units/undead_army/undead_army_units.blend",
        arm="PSXRig_barrowward", body="ud_barrowward_body", bone="mixamorig:RightHand",
        ref="M_swordsman_sword", cfg="36_undead_barrowward.json", key="grip"),
    # TEGNAR.  Added 2026-08-24 on Caleb's second ruling, verbatim: *"the tegner
    # sword placements need to match the human empire placements too ... all these
    # races have the same animations and weapon placements as the original ...
    # that scales with the units sizes etc."*
    #
    # THIS OVERTURNS A DECREE.  The 8/24 race decree carved out a "Tegnar
    # exception -- oversized weapons cannot inherit unscaled, so Tegnar grips are
    # placed fresh ONCE and become that race's master data", and
    # `tegnar_war_sabre_grip.json` was written LOCKED under it.  His ruling
    # replaces that with a general law: EVERY race shares the human animation
    # library and HIS weapon placements, scale-normalised by that race's size
    # factor.  No race gets a private grip convention.  The old solved values are
    # kept in a `superseded` block of that json rather than deleted, because the
    # thing that made it wrong was a doctrine and not a measurement.
    #
    # `M_swordsman_sword` is the right donor for the same reason the orc's choppa
    # takes it: the sabre is `armory human/greatsword.glb` re-cut, 148 verts with
    # its origin in the grip and its long axis on local Y -- the same armory
    # family, so a palm-frame rotation copy addresses the same point on the haft.
    #
    # AND THEN HIS OWN HAND SUPERSEDED THE MACHINE TRANSFER, 2026-08-24 21:17.
    # `master_json` below points at that placement.  A weapon that carries one is
    # gated against HIS FILE and is never re-solved -- see `locked_master`.
    "tg_umen_rider_sabre": dict(
        blend="assets/models/units/tegnar/tegnar_units.blend",
        arm="PSXRig_tegnar", body="tg_umen_rider_body", bone="mixamorig:RightHand",
        ref="M_swordsman_sword", cfg="34_tegnar_umen_rider.json", key="grip",
        haft_axis=True,
        master_json="production/tegnar_grips/tegnar_war_sabre_grip.json",
        why="his ruling 8/24: all races share the human placements, scale-"
            "normalised.  Same armory family as his arming sword (148 verts, "
            "origin in the grip, long axis local Y), so the palm-frame rotation "
            "copy addresses the same point on the haft."),
    "ud_barrowward_shield": dict(
        blend="assets/models/units/undead_army/undead_army_units.blend",
        arm="PSXRig_barrowward", body="ud_barrowward_body", bone="mixamorig:LeftHand",
        ref="M_town_shieldmen_shield", cfg="36_undead_barrowward.json", key="grip"),
}


def locked_master(spec):
    """His OWN HAND's placement for this weapon, where he has made one.

    THIS OVERRULES THE DERIVED TARGET, AND THE GATE HAD NOT BEEN TOLD (found
    2026-08-25).  `production/palm_gate_tegnar_units.json` (8/24 21:11) recorded
    `stand-off 12.36 mm vs his 12.36 -- PASS` for the MACHINE transfer of his
    human sword (7.604 mm x the 1.6256 race scale).  At 21:17 Caleb re-placed the
    sabre by hand and `propagate_sabre_master.py` wrote it into the blend at
    21:35; his hand delivers **103.906 mm**.  Re-running the gate against the
    derived target would therefore FAIL a grip that is bit-exact on his own
    master -- an instrument failing the very thing it exists to protect.

    So: where a LOCKED hand-placed master exists, THE MASTER IS THE STANDARD.
    The gate's job collapses to a byte diff against his file, and the stand-off
    and angle are REPORTED rather than gated, because he overruled the number
    they would be gated on.

    Read from the file, never frozen into code -- the next time he moves his hand
    the gate re-baselines itself.  And the TRANSFORM is read, not the file's
    `palm_to_surface_mm` scalar: that field still carries the superseded machine
    figure 12.361, which is exactly how a stale target gets believed twice."""
    p = spec.get("master_json")
    if not p:
        return None
    d = json.load(open(os.path.join(ROOT, p)))
    assert d.get("LOCKED"), "%s is not LOCKED -- not a master" % p
    assert d.get("matrix_basis"), "%s carries no matrix_basis" % p
    d["_path"] = p
    return d


def master_delta(obj, master):
    """max |delta| between a weapon's live `matrix_basis` and his master's."""
    m = Matrix([[float(v) for v in row] for row in master["matrix_basis"]])
    b = obj.matrix_basis
    return max(abs(b[r][c] - m[r][c]) for r in range(4) for c in range(4))


def master_standoff_mm(obj, master, palm_c):
    """The stand-off HIS OWN placement delivers, measured by putting his matrix on
    the weapon in-session and reading it back.  Restored afterwards; nothing is
    saved.  This is the re-baselined target -- a measurement of his file, not a
    constant retyped from a report."""
    keep = obj.matrix_basis.copy()
    mode = obj.rotation_mode
    obj.rotation_mode = 'QUATERNION'
    obj.matrix_basis = Matrix([[float(v) for v in row] for row in master["matrix_basis"]])
    bpy.context.view_layer.update()
    v = PF.surface_mm(obj, palm_c)
    obj.matrix_basis = keep
    obj.rotation_mode = mode
    bpy.context.view_layer.update()
    return v


def shield_pos_err(sd, ref_sd, scale):
    """(in-plane hold-point error mm, back-face error mm).

    Split, because the two mesh families do NOT share an origin convention along
    the plane normal -- his heater's origin sits 22.8 mm behind its own back
    face, the round shield's 45.0 mm in front of its.  A single 3-D origin
    distance therefore carries a fixed 67.8 mm of pure convention and would
    report a correctly-seated shield as 67.8 mm wrong.  IN-PLANE is where the
    boss sits on the arm; ALONG THE NORMAL the landmark is the back face, which
    is the surface that rests on the forearm."""
    N = Vector(sd["N_palm"])
    d = Vector(sd["origin_off_palm"]) - Vector(ref_sd["origin_off_palm"]) * scale
    inplane = (d - d.dot(N) * N).length * 1000.0
    return inplane, sd["back_face_mm"] - ref_sd["back_face_mm"] * scale


def ang_normal(ref, axes):
    """Plane-normal angle -- the only meaningful angle on a circular shield."""
    a, b = Vector(ref["axes_in_palm"]["N"]), Vector(axes["N"])
    return math.degrees(math.acos(max(-1.0, min(1.0, a.dot(b)))))


def figure(spec):
    arm = bpy.data.objects[spec["arm"]]
    body = bpy.data.objects[spec["body"]]
    ok, bad = PF.pose_is_identity(arm)
    if not ok:
        raise RuntimeError("%s is POSED (%s) -- a grip is a rest-pose datum"
                           % (arm.name, bad[:3]))
    c, F, diag = PF.palm_frame(body, arm, spec["bone"])
    b = arm.data.bones.get("mixamorig:Spine1")
    chest = list(arm.matrix_world @ b.head_local) if b else None
    return arm, body, c, F, diag, chest


def _read(table, key, spec, out_key):
    arm, body, c, F, diag, chest = figure(spec)
    w = bpy.data.objects[spec["weapon"]]
    is_shield = any(s in spec["weapon"] for s in SHIELD)
    r = PF.read_reference(body, arm, spec["bone"], w, chest if is_shield else None)
    r["master_unit"] = spec["unit"]
    r["hold"] = spec["hold"]
    r["arm_scale"] = list(arm.scale)
    if spec.get("proven"):
        r["proven"] = spec["proven"]
    table[out_key][key] = r
    print("  %-24s palm %d verts  bone_mid->centroid %7.2f mm  f %.5f  "
          "resid %6.2f mm  palm->surf %6.2f mm  bone->surf %6.2f mm"
          % (key, diag["n_verts"], diag["bone_mid_to_centroid_mm"], r["f_palm"],
             r["resid_palm_mm"], r["palm_to_surface_mm"], r["bonemid_to_surface_mm"]))


def harvest():
    out = {"ruling": '"i feel like the weapons arent in the same spots as i had '
                     'orignally placed in the humans hands."  -- Caleb 2026-08-24',
           "law": "THE PALM FRAME IS THE TRANSFER DATUM for a cross-race grip. "
                  "The hand-BONE frame is only a valid datum when the "
                  "bone-to-hand-MESH relationship is identical on both figures; "
                  "prove it with palm_frame.palm_matches_bone() before taking "
                  "that shortcut.  grip_law.py rungs 1 and 2 both assumed it "
                  "silently, and on the orc it is false by 26.55 mm.",
           "instrument": "palm centroid = mean of the verts the hand bone owns at "
                         "weight >= 0.5; axes = PCA of that cloud, signs from the "
                         "bone.  Distance by BVHTree.find_nearest from the PALM "
                         "CENTROID, with the bone-midpoint number kept beside it.",
           "generated_by": "tools/blender/units/rematch_race_grips.py -- harvest",
           "blend": bpy.data.filepath, "masters": {}, "derived": {}}
    for k, s in MASTERS.items():
        _read(out, k, s, "masters")
    with open(MASTER, "w") as fh:
        json.dump(out, fh, indent=1)
    print("WROTE", MASTER)


def derive():
    with open(MASTER) as fh:
        out = json.load(fh)
    out.setdefault("derived", {})
    for k, s in DERIVED.items():
        if bpy.data.objects.get(s["arm"]) is None:
            continue
        _read(out, k, s, "derived")
    with open(MASTER, "w") as fh:
        json.dump(out, fh, indent=1)
    print("WROTE", MASTER)


def report_path():
    return os.path.join(ROOT, "production", "palm_rematch_%s.json"
                        % os.path.splitext(os.path.basename(bpy.data.filepath))[0])


def restore():
    """Put every weapon back on the basis this tool recorded as `basis_before`.

    Exists so a re-run's BEFORE column is the state Caleb objected to, not the
    state a previous run of this tool left.  A tool that reports its own output
    as the baseline can only ever report success."""
    with open(report_path()) as fh:
        rows = json.load(fh)
    n = 0
    for r in rows:
        w = bpy.data.objects.get(r["weapon"])
        if w is None:
            continue
        w.rotation_mode = 'QUATERNION'
        w.matrix_basis = Matrix(r["basis_before"])
        n += 1
        print("  restored %s" % r["weapon"])
    bpy.context.view_layer.update()
    if n:
        bpy.ops.wm.save_mainfile(compress=True)
        print("SAVED", bpy.data.filepath)


def run(apply_it):
    with open(MASTER) as fh:
        man = json.load(fh)
    here = bpy.data.filepath.replace("\\", "/")
    rows = []
    for wname, spec in RACE.items():
        if not here.endswith(spec["blend"].replace("\\", "/")):
            continue
        w = bpy.data.objects.get(wname)
        if w is None:
            print("  SKIP %s -- not in this blend" % wname)
            continue
        arm, body, c, F, diag, chest = figure(spec)
        ref = man["masters"].get(spec["ref"]) or man["derived"][spec["ref"]]
        is_shield = any(s in wname for s in SHIELD)
        ch = chest if is_shield else None

        # HIS HAND OUTRANKS THIS TOOL.  Without this guard a re-run of `apply`
        # would measure the tegnar sabre 91.5 mm off the DERIVED target
        # (103.906 delivered vs 12.362 derived), decide that was a defect, and
        # solve his own 8/24 placement away.  The derived target is what his
        # hand superseded; it is not a standard his hand can fail.
        lock = locked_master(spec)
        if lock is not None:
            dlt = master_delta(w, lock)
            rows.append(dict(
                weapon=wname, ref=spec["ref"], ref_unit=ref["master_unit"],
                left_alone=True, is_shield=is_shield, circular=False,
                locked_master=lock["_path"],
                locked_master_provenance=lock.get("provenance"),
                max_abs_delta_vs_his_hand=dlt,
                palm_surf_delivered_mm=PF.surface_mm(w, c),
                palm_surf_derived_target_mm=ref["palm_to_surface_mm"]
                * (arm.scale[0] / ref["arm_scale"][0]),
                basis_before=[list(r) for r in w.matrix_basis],
                basis_after=[list(r) for r in w.matrix_basis],
                moved_mm=0.0, moved_deg=0.0,
                verdict=("LEFT ALONE -- a LOCKED hand-placed master exists; the "
                         "grip is master data and is never re-solved"
                         if dlt <= 1e-6 else
                         "*** DRIFTED OFF HIS LOCKED MASTER -- max|d| %.3e.  NOT "
                         "re-solved: the repair is to write HIS matrix back, not "
                         "to solve a new one ***" % dlt)))
            print("\n%-22s %s" % (wname, rows[-1]["verdict"]))
            continue

        haft = bool(spec.get("haft_axis"))
        before = PF.weapon_axes(w, c, F, ch, haft)
        dU0, dR0 = PF.axis_delta(ref["axes_in_palm"], before)
        # a round outline has no long axis -- the plane normal IS the angle
        prim0 = ang_normal(ref, before) if before["circular"] else dU0
        palm0 = PF.surface_mm(w, c)
        bone0 = PF.surface_mm(w, Vector(diag["bone_mid"]))
        scale = arm.scale[0] / ref["arm_scale"][0]
        hand_scale = diag["rms_radius"] / ref["palm"]["rms_radius"]

        # THE POSITION GATE.  A shaft is gated on its stand-off from the palm; a
        # shield on its HOLD POINT, because "palm to nearest surface" compares a
        # 0.5418 m heater's rim with a 0.804 m disc's rim and is not the same
        # measurement twice.
        if is_shield:
            sd0 = PF.shield_datum(w, c, F, ch)
            inp0, bf0 = shield_pos_err(sd0, ref["shield_datum"], scale)
            # BOTH landmarks gate.  Gating on the in-plane number alone passed a
            # barrow warden whose back face sat 32.8 mm deeper into the arm than
            # his -- the shield was in the right place on the plane and the wrong
            # place through it.
            pos0 = max(inp0, abs(bf0))
            want = 0.0
        else:
            want = ref["palm_to_surface_mm"] * scale
            pos0 = abs(palm0 - want)

        row = dict(weapon=wname, ref=spec["ref"], ref_unit=ref["master_unit"],
                   haft_axis=haft,
                   hold=ref["hold"], hand_scale=hand_scale, rig_scale=scale,
                   circular=before["circular"], is_shield=is_shield,
                   bone_mid_to_centroid_mm=diag["bone_mid_to_centroid_mm"],
                   ref_bone_mid_to_centroid_mm=ref["palm"]["bone_mid_to_centroid_mm"],
                   dPrimary_before=prim0, dLongAxis_before=dU0, dRoll_before=dR0,
                   f_before=before["f"], f_ref=ref["f_palm"],
                   resid_before_mm=before["resid_mm"], resid_ref_mm=ref["resid_palm_mm"],
                   palm_surf_before=palm0, bone_surf_before=bone0,
                   pos_err_before_mm=pos0,
                   palm_surf_target=want, ref_palm_surf=ref["palm_to_surface_mm"],
                   basis_before=[list(r) for r in w.matrix_basis],
                   why=spec.get("why", ""))
        if is_shield:
            row["hold_point_inplane_before_mm"] = inp0
            row["back_face_err_before_mm"] = bf0
            row["back_face_before_mm"] = sd0["back_face_mm"]
            row["back_face_ref_mm"] = ref["shield_datum"]["back_face_mm"] * scale

        if prim0 <= TOL_DEG and pos0 <= TOL_MM:
            row.update(dPrimary_after=prim0, dLongAxis_after=dU0, dRoll_after=dR0,
                       palm_surf_after=palm0, bone_surf_after=bone0,
                       f_after=before["f"], resid_after_mm=before["resid_mm"],
                       pos_err_after_mm=pos0,
                       basis_after=row["basis_before"], moved_mm=0.0, moved_deg=0.0,
                       left_alone=True,
                       verdict="LEFT ALONE -- already on his palm-frame placement")
            rows.append(row)
            continue

        if is_shield:
            # A CIRCULAR outline's in-plane angle is not a measurement.  If its
            # plane normal already matches his, rotating it would only spin the
            # texture on a shipped asset, so the correction is translation-only.
            rotate = not (before["circular"] and prim0 <= TOL_DEG)
            newb, slide = PF.transfer_shield(ref, w, c, F, ch, scale, rotate)
            row["rotation_touched"] = rotate
            row["back_face_slide_mm"] = slide
        else:
            newb, f_used, mag_mm = PF.transfer(ref, w, c, F, hand_scale, scale,
                                               haft=haft)
            row["rotation_touched"] = True
            row["standoff_solved_mm"] = mag_mm
            row["standoff_if_hand_scaled_mm"] = ref["resid_palm_mm"] * hand_scale
        row["left_alone"] = False
        if apply_it:
            old = w.matrix_world.copy()
            w.rotation_mode = 'QUATERNION'
            w.matrix_basis = newb
            bpy.context.view_layer.update()
            after = PF.weapon_axes(w, c, F, ch, haft)
            dU1, dR1 = PF.axis_delta(ref["axes_in_palm"], after)
            if is_shield:
                sd1 = PF.shield_datum(w, c, F, ch)
                inp1, bf1 = shield_pos_err(sd1, ref["shield_datum"], scale)
                pos1 = max(inp1, abs(bf1))
                row["back_face_after_mm"] = sd1["back_face_mm"]
                row["back_face_err_after_mm"] = bf1
                row["hold_point_inplane_after_mm"] = inp1
                prim1 = ang_normal(ref, after) if after["circular"] else dU1
            else:
                pos1 = abs(PF.surface_mm(w, c) - want)
                prim1 = dU1
            row.update(dPrimary_after=prim1, dLongAxis_after=dU1, dRoll_after=dR1,
                       f_after=after["f"], resid_after_mm=after["resid_mm"],
                       pos_err_after_mm=pos1,
                       palm_surf_after=PF.surface_mm(w, c),
                       bone_surf_after=PF.surface_mm(w, Vector(diag["bone_mid"])),
                       basis_after=[list(r) for r in w.matrix_basis],
                       moved_mm=(w.matrix_world.translation - old.translation).length * 1000.0,
                       moved_deg=PF.quat_angle_deg(w.matrix_world.to_quaternion(),
                                                   old.to_quaternion()),
                       verdict="RE-MATCHED (" + PROV + ")")
        else:
            row.update(basis_after=[list(r) for r in newb],
                       verdict="WOULD RE-MATCH -- check mode, nothing written")
        rows.append(row)

    for r in rows:
        if r.get("locked_master"):
            print("\n%-22s LOCKED MASTER %s" % (r["weapon"], r["locked_master"]))
            print("   channels vs his hand   max|d| %.3e" % r["max_abs_delta_vs_his_hand"])
            print("   palm->surface          %8.2f mm delivered by HIS hand "
                  "(the derived target he superseded was %.2f mm)"
                  % (r["palm_surf_delivered_mm"], r["palm_surf_derived_target_mm"]))
            continue
        print("\n%-22s ref %-20s %s" % (r["weapon"], r["ref"], r["verdict"]))
        print("   %-14s %8.3f deg -> %8.3f deg" % (
            "PLANE NORMAL" if r["circular"] else "long axis",
            r["dPrimary_before"], r.get("dPrimary_after", float("nan"))))
        print("   roll           %8.3f deg -> %8.3f deg%s" % (
            r["dRoll_before"], r.get("dRoll_after", float("nan")),
            "   (square shaft / round outline -- not his data)" if r["circular"] else ""))
        if r["is_shield"]:
            print("   hold pt in-pl  %8.2f mm  -> %8.2f mm   (vs his, palm frame)"
                  % (r["hold_point_inplane_before_mm"],
                     r.get("hold_point_inplane_after_mm", float("nan"))))
            print("   back face      %8.2f mm  -> %8.2f mm   his %.2f"
                  % (r["back_face_before_mm"], r.get("back_face_after_mm", float("nan")),
                     r["back_face_ref_mm"]))
        else:
            print("   palm->surface  %8.2f mm  -> %8.2f mm   his %.2f x rig %.3f = %.2f"
                  % (r["palm_surf_before"], r.get("palm_surf_after", float("nan")),
                     r["ref_palm_surf"], r["rig_scale"], r["palm_surf_target"]))
            print("   f along shaft  %8.5f     -> %8.5f      (his %.5f)"
                  % (r["f_before"], r.get("f_after", float("nan")), r["f_ref"]))
        print("   bonemid->surf  %8.2f mm  -> %8.2f mm"
              % (r["bone_surf_before"], r.get("bone_surf_after", float("nan"))))
    out = report_path()
    with open(out, "w") as fh:
        json.dump(rows, fh, indent=1)
    print("\nWROTE", out)
    if apply_it and any(not r["left_alone"] for r in rows):
        bpy.ops.wm.save_mainfile(compress=True)
        print("SAVED", bpy.data.filepath)
    elif apply_it:
        print("nothing to write -- every weapon in this blend was already on his placement")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    mode = argv[0] if argv else "check"
    {"harvest": harvest, "derive": derive,
     "restore": restore}.get(mode, lambda: run(mode == "apply"))()
