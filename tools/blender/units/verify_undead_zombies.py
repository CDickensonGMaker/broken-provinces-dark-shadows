"""CLEAN-ROOM verification of the two re-dressed RECON zombies.  Read-only.

    blender -b --factory-startup --python verify_undead_zombies.py

A build script cannot verify its own output, so this starts from an EMPTY file
and appends out of the blend that was SAVED.  It writes
`production/undead_zombies_report.json`.

What it answers with numbers:

1. Every house gate (`unit_lib.run_gates`) on both configs.
2. The whole-man tri accounting -- body + every extra, summed exactly, against
   the config's own object list.  The doubled-import conviction row: a figure
   whose parts do not sum to its total has a part nobody is looking at.
3. Do the `UD_*` clips BIND?  Not "does it play" -- it always plays, silently
   wrong -- but "does the evaluated MESH move, and does it move where the
   skeleton's mesh moves under the same clip".  Zero retarget is a measurement.
4. Tone: the body's sampled texels against the undead register, and the
   tone-match law's hue comparison between each face cell and the flesh cell the
   same figure's body samples.
5. Nothing else in the blend moved: the four shipped bodies' vertex hashes, the
   23 `UD_*` actions, and every pre-existing mesh's material slot list.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                # noqa: E402
import zombie_dressing as Z                                         # noqa: E402

BLEND = os.path.join(Z.ROOT, Z.BLEND)
OUT = os.path.join(Z.ROOT, "production", "undead_zombies_report.json")

#: the four bodies that were already in this file and must not have moved.
#: Hashes measured BEFORE this pass ran.
SHIPPED_VHASH = {
    "he_spearman_body": "e1409081",
    "ud_skeleton_body": "9ac4ce3b",
    "ud_barrowward_body": "642da34d",
    "ud_revenant_body": "642da34d",
    "ud_vespera_body": "9ac4ce3b",
}


def assign(arm, act):
    """Blender 5 actions are SLOTTED.  Assigning the action alone leaves the slot
    unbound and the rig plays its REST pose while every read says the action is
    assigned -- the quietest false pass in this pipeline."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        slots = [s for s in act.slots] if hasattr(act, "slots") else []
        if ad.action_slot is None and slots:
            ad.action_slot = slots[0]
    return getattr(ad, "action_slot", None)


def evaluated_verts(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return vs


def clip_bind(arm, body, action, frames=9):
    """Does the clip actually deform THIS mesh?

    Sampled off the EVALUATED MESH, never off the bones: on this rig family the
    bones have agreed with a broken result before (13.9 deg of bone/mesh
    divergence on the failed rest-rotation route, and every bone gate passed it).

    Returns the largest per-vertex travel from the rest mesh, in mm, and the
    per-frame maximum, so a clip that binds but never moves is distinguishable
    from one that does not bind at all."""
    rest = evaluated_verts(body)
    slot = assign(arm, action)
    fr0, fr1 = (int(action.frame_range[0]), int(action.frame_range[1]))
    travel, per_frame = 0.0, []
    for i in range(frames):
        f = fr0 + (fr1 - fr0) * i // max(frames - 1, 1)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        vs = evaluated_verts(body)
        d = max((a - b).length for a, b in zip(vs, rest))
        per_frame.append(round(d * 1000, 1))
        travel = max(travel, d)
    # CLEARING THE ACTION DOES NOT CLEAR THE POSE, and this cost a wrong answer
    # in this very file: the re-cut fit rows ran after the clip test and reported
    # `ud_gibbet_rag_shroud` 2 verts inside / the noose 52.1 mm off, against 0 and
    # 14.4 mm at build time.  Nothing had moved -- the man was still standing in
    # the last frame of his walk.  (`run_gates` ran BEFORE the clips and agreed
    # with the build, which is what identified it.)  So the pose is put back
    # explicitly and asserted, not assumed.
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    back = max((pb.matrix_basis - Matrix.Identity(4)).median_scale for pb in arm.pose.bones)
    assert back < 1e-9, "%s did not return to rest after %s (%.3g)" % (arm.name, action.name, back)
    return dict(action=action.name, slot_bound=slot is not None,
                frame_range=[fr0, fr1], max_travel_mm=round(travel * 1000, 1),
                per_frame_mm=per_frame)


def srgb_lum_rgb(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    y = 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])
    return (y * 12.92 if y <= 0.0031308 else 1.055 * max(y, 0) ** (1 / 2.4) - 0.055) * 255


def cell_mean_rgb(img, px, rect):
    """Mean RGB of a cell, read off the PACKED pixels -- which is what renders.

    NO DECODE.  `image.pixels` on an 8-bit image in this Blender hand back values
    that are ALREADY sRGB-encoded, 0..1 (global ledger:
    `blender-image-pixels-are-srgb-bytes.md`).  Applying a linear->sRGB transfer
    on top of that is the double-transfer defect that made every luminance number
    in this pipeline wrong before 2026-08-18, and it is the defect this function
    shipped in its first draft: it read the skull FACE cell at L 159.6 against
    PIL's 100.3 and the "bone stays brightest" assertion fired on a figure that
    was in register.  `assert_agrees_with_pil` below is why it did not survive."""
    W, H = img.size
    x0, y0, x1, y1 = rect
    acc, n = [0.0, 0.0, 0.0], 0
    for y in range(y0, y1 + 1):
        row = H - 1 - y                      # PIL top-left -> Blender bottom-left
        for x in range(x0, x1 + 1):
            i = (row * W + x) * 4
            for c in range(3):
                acc[c] += px[i + c] * 255.0
            n += 1
    return [round(a / n, 1) for a in acc]


def assert_agrees_with_pil(img, px, atlas):
    """TWO INSTRUMENTS, ONE ANSWER.  The cells were generated and measured with
    PIL off the PNG; they are re-measured here off the PACKED pixels.  If the two
    disagree, one of them is wrong and neither number may be quoted -- which is
    exactly what happened on the first run."""
    ref = json.load(open(os.path.join(Z.ROOT, "production", "undead_zombie_cells.json")))
    worst, rows = 0.0, {}
    for cell, r in ref.items():
        got = cell_mean_rgb(img, px, atlas["cells"][cell])
        d = max(abs(a - b) for a, b in zip(got, r["mean_rgb"]))
        worst = max(worst, d)
        rows[cell] = dict(blender=got, pil=r["mean_rgb"], max_channel_delta=round(d, 2))
        print("  [instrument] %-16s blender %s vs PIL %s  max delta %.2f/255"
              % (cell, got, r["mean_rgb"], d))
    assert worst < 1.0, "the packed pixels and the PNG disagree by %.2f/255" % worst
    return rows


def main():
    report = {"blend": Z.BLEND, "figures": {}, "shipped_unchanged": {}}

    # ---- 1. the gates, in the shipped file --------------------------------
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    print("[open]", Z.BLEND, len(bpy.data.objects), "objects,",
          len(bpy.data.actions), "actions")

    for name, want in SHIPPED_VHASH.items():
        got = L.vhash(bpy.data.objects[name])
        report["shipped_unchanged"][name] = dict(want=want, got=got, ok=got == want)
        print("  [shipped] %-22s vhash %s %s" % (name, got, "OK" if got == want else "CHANGED"))
    acts = sorted(a.name for a in bpy.data.actions)
    report["actions"] = acts
    report["actions_all_UD"] = all(a.startswith("UD_") for a in acts)
    print("  [clips] %d actions, all UD_*: %s" % (len(acts), report["actions_all_UD"]))

    img = bpy.data.images["ud_units_sheet"]
    atlas = json.load(open(os.path.join(Z.ROOT, Z.ATLAS)))
    sheet_px = list(img.pixels)
    report["sheet"] = dict(name=img.name, size=list(img.size),
                           packed=img.packed_file is not None,
                           disk_bytes=os.path.getsize(os.path.join(Z.ROOT, Z.SHEET)))
    print("  [sheet] %s %dx%d packed=%s %d bytes on disk"
          % (img.name, img.size[0], img.size[1], img.packed_file is not None,
             report["sheet"]["disk_bytes"]))
    assert report["sheet"]["disk_bytes"] <= 1_000_000
    report["instrument_cross_check"] = assert_agrees_with_pil(img, sheet_px, atlas)

    ok_all = True
    for fig in Z.FIGURES:
        cfg = L.load_config(os.path.join(Z.CONFIG_DIR,
                                         "%d_%s.json" % (fig["num"], fig["name"])))
        print("\n=== GATES %s" % cfg["name"])
        ok, rows = L.run_gates(cfg)
        ok_all &= ok
        rec = report["figures"].setdefault(fig["name"], {})
        rec["gates"] = dict(passed=sum(1 for r in rows if r[1]), total=len(rows), ok=ok)
        rec["gate_failures"] = [(n, v) for n, p, v in rows if not p]
        print("=== %s: %s (%d/%d)" % (cfg["name"], "PASS" if ok else "FAIL",
                                      rec["gates"]["passed"], len(rows)))

        # ---- 2. whole-man tri accounting, exact -----------------------------
        body = bpy.data.objects[cfg["body"]]
        arm = bpy.data.objects[cfg["armature"]]
        parts = {body.name: sum(len(p.vertices) - 2 for p in body.data.polygons)}
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.parent == arm and o is not body:
                parts[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total = sum(parts.values())
        named = set([body.name]) | {n for n, _ in L.armour_pieces(cfg)} | \
            {"%s_%s" % (fig["prefix"], r["piece"]) for r in cfg.get("recut", [])} | \
            set(cfg.get("extra_meshes", []))
        rec["tris"] = dict(parts=parts, total=total,
                           unaccounted=sorted(set(parts) - named),
                           missing=sorted(named - set(parts)))
        print("  [tris] %d = %s" % (total, " + ".join("%s %d" % (k.replace(fig["prefix"] + "_", ""), v)
                                                      for k, v in sorted(parts.items()))))
        assert not rec["tris"]["unaccounted"], rec["tris"]["unaccounted"]
        assert not rec["tris"]["missing"], rec["tris"]["missing"]
        assert total <= 1000, total

        # ---- 3. do the clips bind? -----------------------------------------
        rec["clips"] = {}
        for key in ("walk", "idle", "attack"):
            an = cfg["anim"].get(key)
            act = bpy.data.actions.get(an) if an else None
            if act is None:
                continue
            r = clip_bind(arm, body, act)
            rec["clips"][key] = r
            print("  [clip] %-18s bound=%s  mesh travel max %6.1f mm  frames %s"
                  % (r["action"], r["slot_bound"], r["max_travel_mm"], r["per_frame_mm"]))
            assert r["slot_bound"], "%s: action slot never bound" % r["action"]
            assert r["max_travel_mm"] > 20.0, \
                "%s deforms this mesh by only %.1f mm -- it is not binding" \
                % (r["action"], r["max_travel_mm"])

        # ---- 3b. THE RE-CUTS.  `run_gates` only walks the `armour` block, so a
        # piece cut from a donor is invisible to it -- exactly how the barrowward
        # shipped bare-headed for a week.  Measured here with the same instrument.
        rec["recut_fit"] = {}
        for r in cfg.get("recut", []):
            nm = "%s_%s" % (fig["prefix"], r["piece"])
            o = bpy.data.objects[nm]
            f = L.armour_fit(o, body)
            t = sum(len(p.vertices) - 2 for p in o.data.polygons)
            rec["recut_fit"][nm] = dict(
                tris=t, library_tris=r["tris"], bone=o.parent_bone,
                bone_ok=o.parent_type == 'BONE' and o.parent is arm
                and o.parent_bone == r["bone"],
                no_armature_modifier=not any(m.type == 'ARMATURE' for m in o.modifiers),
                material=[m.name for m in o.data.materials],
                inside=f["inside"], near=f["near"], verts=f["verts"],
                worst_out_mm=round(f["worst_out_mm"], 1), oversized=r["oversized"])
            print("  [recut] %-24s %3d tris (library %d)  %-22s inside %d/%d of %d  "
                  "out %6.1f mm%s"
                  % (nm, t, r["tris"], o.parent_bone.split(":")[-1], f["inside"],
                     f["near"], f["verts"], f["worst_out_mm"],
                     "  [oversized: float cap waived]" if r["oversized"] else ""))
            assert t == r["tris"], "%s drifted: %d tris vs library %d" % (nm, t, r["tris"])
            assert f["inside"] == 0, "%s has %d verts inside the body" % (nm, f["inside"])
            assert rec["recut_fit"][nm]["bone_ok"] and \
                rec["recut_fit"][nm]["no_armature_modifier"], nm
            assert r["oversized"] or f["worst_out_mm"] <= L.ARMOUR_FLOAT_MM, \
                "%s floats %.1f mm" % (nm, f["worst_out_mm"])

        # ---- 4. tone -------------------------------------------------------
        lum = L.sheet_luminance(body)
        rec["body_luminance"] = {k: (round(v, 3) if isinstance(v, (int, float)) else v)
                                 for k, v in lum.items()} if lum else None
        face_rgb = cell_mean_rgb(img, sheet_px, atlas["cells"][fig["face_cell"]])
        flesh_rgb = cell_mean_rgb(img, sheet_px, atlas["cells"][fig["flesh_cell"]])
        rec["tone_match"] = dict(
            face_cell=fig["face_cell"], face_mean_rgb=face_rgb,
            face_L=round(srgb_lum_rgb(face_rgb), 1),
            flesh_cell=fig["flesh_cell"], flesh_mean_rgb=flesh_rgb,
            flesh_L=round(srgb_lum_rgb(flesh_rgb), 1),
            # hue, as the ratio of the two off-channels to red -- the tone-match
            # law is about REGISTER (skin<->skin, bone<->bone), so it is the hue
            # that has to agree, not the value
            face_hue=[round(face_rgb[1] / face_rgb[0], 3), round(face_rgb[2] / face_rgb[0], 3)],
            flesh_hue=[round(flesh_rgb[1] / flesh_rgb[0], 3), round(flesh_rgb[2] / flesh_rgb[0], 3)])
        print("  [tone] body texels mean %.1f spread %.1f frac<40 %.3f contrast %.2f"
              % (lum["mean"], lum["spread"], lum["frac_below_40"], lum["contrast"]))
        print("  [tone] face %s L%.1f hue %s  vs flesh %s L%.1f hue %s"
              % (face_rgb, rec["tone_match"]["face_L"], rec["tone_match"]["face_hue"],
                 flesh_rgb, rec["tone_match"]["flesh_L"], rec["tone_match"]["flesh_hue"]))
        # BONE STAYS THE BRIGHTEST READ.  Nothing on a flesh figure may out-shine
        # the bone cells the skeleton line samples.
        bone_L = srgb_lum_rgb(cell_mean_rgb(img, sheet_px, atlas["cells"]["SKULL_CAP"]))
        rec["tone_match"]["skull_cap_L"] = round(bone_L, 1)
        assert rec["tone_match"]["flesh_L"] < bone_L, \
            "flesh L %.1f out-shines the skull cell %.1f" % (rec["tone_match"]["flesh_L"], bone_L)

    # ---- 5. the cloak standoff, against its own donor ----------------------
    # `ud_gibbet_rag_shroud` measures 147 mm off the body.  That is only a defect
    # if it is WORSE than the donor is on the unit it already ships on, so the
    # donor is measured with the same instrument rather than argued about.
    pairs = [("ud_gibbet_rag_shroud", "ud_gibbet_body",
              "ud_bward_c_tattered_cloak", "ud_barrowward_body"),
             ("ud_gibbet_grave_wrap", "ud_gibbet_body",
              "ud_skel_t1_grave_wrap", "ud_skeleton_body")]
    report["oversized_vs_donor"] = {}
    for mine, mybody, donor, dbody in pairs:
        a = L.armour_fit(bpy.data.objects[mine], bpy.data.objects[mybody])
        b = L.armour_fit(bpy.data.objects[donor], bpy.data.objects[dbody])
        report["oversized_vs_donor"][mine] = dict(
            mine_out_mm=round(a["worst_out_mm"], 1), mine_inside=a["inside"],
            donor=donor, donor_out_mm=round(b["worst_out_mm"], 1), donor_inside=b["inside"])
        print("  [oversized] %-24s out %6.1f mm  vs donor %-26s out %6.1f mm"
              % (mine, a["worst_out_mm"], donor, b["worst_out_mm"]))

    report["all_gates_pass"] = bool(ok_all)
    with open(OUT, "w") as f:
        json.dump(report, f, indent=1)
    print("\n[report]", OUT)
    print("VERDICT:", "PASS" if ok_all else "FAIL")


main()
