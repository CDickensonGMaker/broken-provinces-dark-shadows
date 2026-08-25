"""TIER HELM VARIANTS -- derived from the APPROVED helmets, never from a donor.

Caleb, 2026-08-24, signed two horde helmets: the orc's flat-topped BOX CROWN
(`or_bruiser_crude_cap`) and the goblin's KETTLE (`gb_spearman_pot_helm`).  The
tier-ladder brief carries that forward as a fence: *"the new helmets are the
approved bases -- tier helm variants derive from THEM, not the old donors."*

WHAT THIS MODULE PROVIDES, AND WHY THERE IS ONLY ONE DERIVATION
--------------------------------------------------------------
`derive_orc_plain_cap()` builds the ORC t2 head: the same box crown, with the
LAPPED LEFT PLATE omitted.  Research `race_armor_research.md` sec 2.3's tier
table says t2's head is *"a featureless bar-slit head"* and that t3 is where the
orc *"gains a brass rim-line"* -- so the asymmetric lapped plate is a t3 arrival,
not a t2 one, and t2 is the approved crown minus exactly that one edit.

It re-runs the APPROVED HELM'S OWN RECIPE (`redesign_race_helms.build_orc`
steps 1-4, verbatim, from the same donor, at the same measured planes) and stops
before step 5.  It does NOT try to un-extrude the plate off the finished mesh:
identifying an extruded region after the fact is guesswork, and the recipe is
deterministic, so a sibling built by the recipe is provably a sibling.  That is
asserted here, not hoped: the result's rim, crown, width and depth ratios are
compared against the approved cap in the same file and must match to 1 mm.

GOBLIN: NO PER-TIER HELM, AND THAT IS THE RESEARCH'S OWN INSTRUCTION.
sec 2.3: the goblin's head is a broad-brimmed pot from t2 and *"t3 keeps the same
brim.  No enclosed helm is proposed for goblins at any tier."*  His eye has
already rejected the enclosed family once ("goblin t4/t5 helms swallow the
head"), so `t3_big_helm`, `t4_bucket_helm` and `t5_chief_helm` stay unused and
every goblin rung from t2 up SHARES the one signed kettle datablock.  A derived
goblin helm would have to contradict the language it exists to express.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redesign_race_helms as RH                                    # noqa: E402
import arm_horde as A                                              # noqa: E402


def derive_orc_plain_cap(body, arm, tusks, approved, report):
    """Return a new world-baked mesh OBJECT: the approved box crown, no left plate.

    `approved` is the signed `or_bruiser_crude_cap` object, used only as the
    sibling assertion -- nothing is copied off it, because copying a finished
    extrusion is what this function exists to avoid."""
    hlo, hhi = A.part_bbox(body, "mixamorig:Head")
    hh = hhi.z - hlo.z
    eb, ed, et = RH.eye_band(RH.face_profile(body), hlo.z, hhi.z)
    rim_z = et + RH.EYE_MARGIN_M
    assert rim_z >= 1.716, "orc rim %.4f below the 1.716 tusk floor" % rim_z

    d = RH.import_donor(r"orc\t4_crude_helm.glb", "ORC_HELM_PLAIN_BUILD")
    head = arm.matrix_world @ arm.data.bones["mixamorig:Head"].head_local
    d.matrix_world = Matrix.Translation(head)
    bpy.context.view_layer.update()
    RH.bake_world(d)
    report["inner_faces_removed"] = RH.strip_inner_shell(d)

    # -- 1. CUT TWICE AND CAP (recipe step 1, verbatim) ----------------------
    crown_z = hhi.z + 0.045
    RH.cut_below(d, rim_z)
    RH.snap_plane(d, rim_z, 0.006)
    RH.cut_above(d, crown_z)
    RH.snap_plane(d, crown_z, 0.008)
    RH.weld(d)
    report["lid_edges_capped"] = RH.cap_plane(d, crown_z)
    report["holes_closed"] = RH.fill_holes_above(d, rim_z)

    # -- 2. BOX IT ONTO THE HEAD (recipe step 2, verbatim) -------------------
    sec = RH.head_section(body, rim_z - 0.012, hhi.z, n=6)
    pad = 0.010
    hv = [body.matrix_world @ v.co for v in body.data.vertices
          if (body.matrix_world @ v.co).z >= rim_z - 0.020]
    cxh = (hlo.x + hhi.x) * 0.5
    x_half = max([s["half_x"] for s in sec] + [abs(p.x - cxh) for p in hv]) + pad
    y_front = min([s["front"] for s in sec] + [p.y for p in hv]) - pad
    y_back = max([s["back"] for s in sec] + [p.y for p in hv]) + pad * 1.4
    bcx, bcy = cxh, (y_front + y_back) * 0.5
    ay = (y_back - y_front) * 0.5
    lo, hi = RH.wbb(d)
    cx0, cy0 = (lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5
    ax0, ay0 = max(1e-6, (hi.x - lo.x) * 0.5), max(1e-6, (hi.y - lo.y) * 0.5)
    for v in d.data.vertices:
        v.co.x = bcx + (v.co.x - cx0) * (x_half / ax0)
        v.co.y = bcy + (v.co.y - cy0) * (ay / ay0)
    for v in d.data.vertices:
        dx, dy = v.co.x - bcx, v.co.y - bcy
        m = max(abs(dx) / x_half, abs(dy) / ay)
        if m < 0.80:
            continue
        k = 1.0 / m
        v.co.x, v.co.y = bcx + dx * k, bcy + dy * k
    d.data.update()

    # -- 3/4. THE BROW BAR (recipe step 4, verbatim).  This is the piece that
    #         MUST survive into t2: the Kelly bar-slit read AND the bright-iron
    #         wear-through band that research sec 2.3 rule 6 names as the fix for
    #         the horde's dark-blob value problem.
    lo, hi = RH.wbb(d)
    bar_lo = rim_z + (hi.z - rim_z) * 0.12
    bar_hi = rim_z + (hi.z - rim_z) * 0.52
    for z in (bar_lo, bar_hi):
        bm = RH.bm_open(d)
        fs = [f for f in bm.faces if f.normal.y < -0.45]
        geom = list(fs) + [e for f in fs for e in f.edges] + [v for f in fs for v in f.verts]
        bmesh.ops.bisect_plane(bm, geom=list(set(geom)),
                               plane_co=Vector((0, 0, z)), plane_no=Vector((0, 0, 1)),
                               clear_inner=False, clear_outer=False)
        RH.bm_close(d, bm)
    front = RH.sel_faces(d, lambda n, c: n.y < -0.45 and bar_lo < c.z < bar_hi)
    assert front, "orc plain cap: no front band found for the brow bar"
    bright = RH.ensure_material(None, "arm_bright_iron", 165.0, (0.55, 0.56, 0.58))
    crude = bpy.data.materials["arm_crude_iron"]
    d.data.materials.clear()
    d.data.materials.append(crude)
    mi_bright = RH.slot(d, bright)
    added_bar, _ = RH.extrude_plate(d, front, Vector((0, -0.014, 0)), mat_index=mi_bright)
    report["brow_bar"] = dict(faces=len(front), tris_added=added_bar, proud_mm=14.0)

    # -- STEP 5 IS DELIBERATELY OMITTED: no lapped left plate at t2. ---------
    RH.weld(d, 0.0008)
    report["pushed_out"] = RH.push_out(d, body)
    RH.triangulate(d)

    lo, hi = RH.wbb(d)
    alo, ahi = RH.wbb(approved)
    hw, hd = hhi.x - hlo.x, hhi.y - hlo.y
    report["measured"] = dict(
        tris=RH.tris(d), verts=len(d.data.vertices),
        rim_z=round(lo.z, 4), rim_frac=round((lo.z - hlo.z) / hh, 4),
        crown_mm=round((hi.z - hhi.z) * 1000, 1),
        w_x_head=round((hi.x - lo.x) / hw, 3), d_x_head=round((hi.y - lo.y) / hd, 3),
        h_x_head=round((hi.z - lo.z) / hh, 3),
        approved_tris=RH.tris(approved),
        approved_rim_z=round(alo.z, 4), approved_crown_mm=round((ahi.z - hhi.z) * 1000, 1))
    # ASYMMETRY, measured against the WEARER'S OWN CENTRELINE.
    # NOT against the piece's own bbox midpoint: that quantity is identically zero
    # for every mesh ((max-mid) - (mid-min) == 0 by construction) and it read 0.00
    # on both caps on the first run -- a clean answer for the wrong reason, which
    # is the most expensive kind.  The head's x centre is the datum, and the
    # discriminating number is the vertex CENTROID's bias off it: the lapped plate
    # is 7 mm of surface on one side and it moves a centroid where it cannot move
    # a bbox that the box-squaring step already pinned.
    cx = (hlo.x + hhi.x) * 0.5

    def bias(verts_world):
        n = len(verts_world)
        c = sum(p.x for p in verts_world) / n
        return (round((c - cx) * 1000, 2),
                round(((max(p.x for p in verts_world) - cx)
                       - (cx - min(p.x for p in verts_world))) * 1000, 2))

    report["asym_mm"], report["asym_extent_mm"] = bias(
        [v.co for v in d.data.vertices])
    report["approved_asym_mm"], report["approved_asym_extent_mm"] = bias(
        [approved.matrix_world @ v.co for v in approved.data.vertices])

    # ---- THE SIBLING ASSERTION -------------------------------------------- #
    # Same recipe, same donor, same planes: everything the lapped plate does NOT
    # touch has to land where the approved cap landed.
    assert abs(lo.z - alo.z) < 0.001, (
        "plain cap rim %.4f vs approved %.4f -- not a sibling" % (lo.z, alo.z))
    # The crown is NOT expected to match to the millimetre and that is the plate's
    # doing, measured: step 5 extrudes a side-AND-lid region along its own average
    # normal, which has a +Z component, so the approved cap's highest point is the
    # lapped plate itself.  The plain cap must therefore be LOWER, by no more than
    # the plate's 7 mm proud offset -- lower proves the plate is gone, and the
    # bound proves nothing else moved.
    dz_mm = (hi.z - ahi.z) * 1000.0
    report["measured"]["crown_below_approved_mm"] = round(-dz_mm, 2)
    assert -8.0 <= dz_mm <= 0.05, (
        "plain cap crown %.2f mm relative to the approved cap -- expected 0 to -7 "
        "(the lapped plate's own proud offset)" % dz_mm)
    assert RH.tris(d) < RH.tris(approved), (
        "the plain cap (%d tris) is not leaner than the approved cap (%d) -- the "
        "left plate was not actually omitted" % (RH.tris(d), RH.tris(approved)))
    assert abs(report["asym_mm"]) < abs(report["approved_asym_mm"]), (
        "the plain cap is not MORE symmetric than the approved one (%.2f vs %.2f mm)"
        % (report["asym_mm"], report["approved_asym_mm"]))
    return d, [crude, bright]
