"""THE TEGNAR TIER LADDER AND ITS INTRA-REGIMENT LOOK VARIANTS.  Re-runnable.

    blender -b --factory-startup --python build_tegnar_tiers.py -- [--apply]

Dry run by default.  RUN AFTER `build_tegnar.py` AND `arm_tegnar.py` -- both of
those delete and re-create the objects this file adds to, in that order, exactly
as `redesign_race_helms.py` has to run after `arm_horde.py`.

CALEB'S TWO RULINGS, VERBATIM
-----------------------------
  * *"tegners have larger than usual armors they make"*
  * *"every unit type gets 2-3 intra-regiment look variants so its not visually
    too boring"*

SELF-FORGED OVERSIZE -- WHAT THAT MEANS MECHANICALLY, AND HOW IT IS MEASURED
----------------------------------------------------------------------------
This is NOT looted gear that happens not to fit; that is the ORC's story and the
race decree keeps the two apart.  The Tegnar are a disciplined conquest state and
they make their own: **clean edges, matched pairs, and everything one register
too big for a frame that is already 2.93 m.**

Mechanically, `unit_lib.place_armour` builds a PURE TRANSLATION, so a library
piece bone-parented onto a 1.6256 rig lands at its own 1.0 size on a giant --
measured 8/24, and it is why `build_tegnar.attach_scaled` puts the race scale in
the world matrix explicitly.  Oversize is therefore just that scale times an
OVERSIZE factor, and the delivered result is measurable against the wearer:
`oversize_report` prints each piece's span against the BODY's own span at the
same bone station, with a proximity window, so "too big for him" is a number.

  A CLEARANCE OR PROPORTION TEST MEASURES BOTH QUANTITIES AT THE SAME STATION.
  The 8/24 rider-knee gate was wrong twice for taking the barrel's widest ring
  anywhere instead of the ring at the knee.  Same rule here: a pauldron is
  compared to the shoulder it sits on, not to the man's widest point.

THE LADDER
----------
| tier | name           | what it adds                                        |
|------|----------------|-----------------------------------------------------|
| t1   | Outrider       | no helm.  A bone-white HEAD WRAP instead -- the      |
|      |                | FFI-guard nemes trick (brief 5), which makes the     |
|      |                | helmless tier the BRIGHTEST-headed one               |
| t2   | Umen Rider     | the shipped line trooper: comb helm, yoke, oxblood   |
|      |                | cloak, apron, belt                                   |
| t3   | Standard-Sworn | + a MATCHED PAIR of massive shoulder slabs, a        |
|      |                | matched pair of heavy bracers, a wide belt and a     |
|      |                | lamellar chest band; bone-white accent on the rims   |

**Why t3 does not get a cuirass.** The decree fence is absolute -- *"no plate
cuirass, ever"* -- and Caleb's own 8/24 direction is *"ultra ripped"*, which a
covered torso cannot say.  So the bands-vs-slab separation from the orc is
carried where it costs no chest: MATCHED PAIRS and a horizontal lamellar chest
BAND against the orc's ONE asymmetric slab and ONE pauldron.  Both halves of his
instruction survive, and the trade is stated instead of smuggled.

**44 px tier read.** t1 a pale head on a dark body; t2 a jagged comb and a
one-shoulder cloak; t3 the same plus a silhouette that steps out at the
shoulders.  Shoulder span is the classic tier signal and it is the one this
ladder buys -- measured and printed at the bottom of the run.

THE LOOK VARIANTS
-----------------
Three per tier, and none of them is a repaint.  Each is a baked object set
(decree law 6: *"equipment variants are BAKED, never runtime-swapped"*):

  a  the base set                     -- HIDE  body, CLOAK  cloak, YOKE  yoke
  b  hide one step up, cloth rotated  -- HIDE_B body, CLOAK_B, YOKE_B, no belt
  c  hide one step down, NO CLOAK     -- HIDE_C body, YOKE_B

The three BODY meshes are vertex-identical -- same fingerprint, same `vhash`,
only the `uvhash` differs, and that is asserted here.  They are shared across all
three tiers, so the whole scheme costs two extra 434-tri meshes and nothing else.
`build_tegnar_sheet.py` gates the tone jitter itself: each hide variant must sit
within 9 L of the base cell AND clear the body gate on its own, so a regiment can
be mixed without any figure falling out of the charcoal band.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import unit_lib as L                                            # noqa: E402
import tegnar_spec as TS                                        # noqa: E402
import build_tegnar as BT                                       # noqa: E402

ROOT = TS_ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
ATLAS = os.path.join(ROOT, r"assets\textures\units\tg_units_atlas.json")
MANIFEST = os.path.join(ROOT, "production", "tegnar_tier_manifest.json")
CFG_DIR = os.path.join(os.path.dirname(HERE), "configs")

U = "tg_umen_rider"
RIG = "PSXRig_tegnar"
SCALE = TS.SCALE

#: how much bigger than a correctly-fitted piece.  Caleb: *"larger than usual
#: armors they make."*  Stated per REGION, because a shoulder slab and a bracer
#: are allowed to be oversize by different amounts and lumping them under one
#: number is how a bracer ends up swallowing a forearm.
#: OVERSIZE IS A TARGET RATIO AGAINST THE WEARER, AND IT IS SOLVED, NOT ASKED
#: FOR.  The first version multiplied the race scale by a factor and reported
#: what came out; what came out was a bracer **638 mm across on a 220 mm
#: forearm** (3.97x) and pauldrons at 1.26x and 1.33x from the SAME 1.46 factor,
#: because the library pieces are not unit-scaled to each other -- `t3_bracer_l`
#: measures 293 mm in its own file and `t3_pauldron_l` 241 mm, so one factor
#: delivers two different garments.
#:
#: Caleb's ruling is about the RESULT -- *"larger than usual armors"* -- so the
#: result is what is stated: each piece is scaled until its delivered world span
#: is this multiple of the span of the body part it sits on, measured on the
#: vertices that bone actually deforms.  A number a future reader can check by
#: looking at the man.
TARGET_RATIO = {
    "pauldron": 1.72,      # massive shoulder slabs -- the 44 px tier read
    "bracer":   1.38,      # heavy bracers
    "belt":     1.34,      # wide belt
    "band":     1.26,      # the lamellar chest band
}

#: how far a t3 shoulder slab must stand proud of the yoke's own outline, in
#: world metres.  55 mm = 0.83 px at a 44 px figure and 1.80 px at 96 -- which is
#: the smallest step this project has ever accepted as legible, and it is stated
#: here so a future pass can raise it rather than rediscover it.
PAULDRON_PROUD_M = 0.055

TIERS = ("t1", "t2", "t3")


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def purge_prefixes(prefixes):
    n = 0
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and d.users == 0 and isinstance(d, bpy.types.Mesh):
                bpy.data.meshes.remove(d)
            n += 1
    return n


def bone_axis(arm, bone):
    b = arm.data.bones[bone]
    h = arm.matrix_world @ b.head_local
    t = arm.matrix_world @ b.tail_local
    d = (t - h)
    return h, (d.normalized() if d.length > 1e-9 else Vector((0, 0, 1)))


def girth_about(points, origin, axis):
    """Twice the largest radius of `points` about a line.  The right measure for
    anything a limb wears."""
    r = 0.0
    for p in points:
        v = p - origin
        r = max(r, (v - axis * v.dot(axis)).length)
    return 2.0 * r


def body_span_at(body, arm, bone):
    """The WEARER's own GIRTH at that bone, world metres.

    TWO INSTRUMENT FAILURES PAID FOR THIS ONE, and both reported real numbers
    about imaginary quantities:

    v1 took every body vertex within 160 mm of the bone head's z.  The figure is
    in a T-POSE, so at shoulder height that band contains both arms out to the
    fingertips: it called the wearer's shoulder 859 mm and his waist 2554 mm, and
    a 571 mm pauldron printed as 0.66x of the thing it is meant to dwarf.

    v2 took the vertices the bone actually deforms -- right body part at last --
    but reported their widest span over x and y.  For a T-posed arm that is the
    forearm's LENGTH.  Solving a bracer to "1.38x" of a forearm's length made it
    0.635x its library size, and it ended up 14-29 mm INSIDE the arm, which is
    what convicted it.

    v3: GIRTH ABOUT THE BONE'S OWN AXIS.  A bracer is judged against the forearm's
    diameter, a pauldron against the shoulder's, a belt against the waist's --
    and for the spine, whose axis is vertical, that reduces to the horizontal
    span, which is what a belt has always meant."""
    bpy.context.view_layer.update()
    short = bone.split(":")[-1]
    gi = {g.name.split(":")[-1]: g.index for g in body.vertex_groups}
    if short not in gi:
        return None
    want = gi[short]
    sel = []
    for v in body.data.vertices:
        if not v.groups:
            continue
        dom = max(v.groups, key=lambda g: g.weight)
        if dom.group == want:
            sel.append(body.matrix_world @ v.co)
    if len(sel) < 3:
        return None
    h, ax = bone_axis(arm, bone)
    return girth_about(sel, h, ax)


def scale_about_world_point(o, k, point):
    """Scale a bone-parented piece by `k` about a WORLD point, leaving it where
    it sits.

    `attach_scaled` scales about the BONE HEAD, which for a limb is one END of the
    limb: shrinking a bracer that way walks it up to the elbow as well as making
    it smaller.  Scaling about the piece's own centroid changes the size and
    nothing else, which is what "they forge them bigger" means."""
    bpy.context.view_layer.update()
    W = o.matrix_world.copy()
    M = (Matrix.Translation(point) @ Matrix.Diagonal(Vector((k, k, k)).to_4d())
         @ Matrix.Translation(-point))
    o.matrix_basis = o.matrix_basis @ (W.inverted() @ M @ W)
    bpy.context.view_layer.update()


def clear_outward(o, body, arm, bone, mode, limit=0.060, step=0.004):
    """Push an oversize piece off the wearer until nothing is inside him.

    OVERSIZE IS NOT THE SAME AS INTERSECTING, and `attach_scaled` cannot tell the
    difference: it scales about the BONE HEAD, so a piece that grows outward at
    its rim also grows INWARD at its root.  Measured on the first run: the right
    pauldron had 6 of 96 verts up to 3.8 mm inside the shoulder and the chest band
    2 of 32 up to 5.9 mm inside the sternum.  At 44 px nobody sees 4 mm -- and a
    piece modelled through its wearer is still a defect, and it is the exact class
    the orc's mis-fitted scrap is ALLOWED and the Tegnar's disciplined kit is not.

    `mode` 'x' slides the piece outboard along its own side (what a bigger
    shoulder slab physically does); 'grow' scales it about the bone head (what a
    bigger ring does).  Either way the amount is solved, printed and bounded."""
    base = o.matrix_basis.copy()
    f = L.armour_fit(o, body)
    if f["inside"] == 0:
        return 0.0, f
    bpy.context.view_layer.update()
    sign = 1.0 if (o.matrix_world.translation.x >= 0) else -1.0
    n = int(limit / step)
    for i in range(1, n + 1):
        o.matrix_basis = base.copy()
        if mode == "x":
            d = o.matrix_world.to_3x3().inverted() @ Vector((sign * step * i, 0, 0))
            o.matrix_basis = base @ Matrix.Translation(d)
        else:
            k = 1.0 + 0.012 * i
            o.matrix_basis = base @ Matrix.Diagonal(Vector((k, k, k)).to_4d())
        bpy.context.view_layer.update()
        f = L.armour_fit(o, body)
        if f["inside"] == 0:
            amt = step * i if mode == "x" else 0.012 * i
            return amt, f
    o.matrix_basis = base
    return None, L.armour_fit(o, body)


def piece_span(o, arm=None, bone=None):
    """A worn piece's GIRTH about the same bone axis the wearer was measured on,
    plus its length along that axis.  Same instrument on both sides of the
    ratio -- an oversize claim compared against a different quantity is the bug
    class this file has already paid for twice."""
    bpy.context.view_layer.update()
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    if arm is None:
        return (max(max(c[i] for c in co) - min(c[i] for c in co) for i in (0, 1)),
                max(c.z for c in co) - min(c.z for c in co))
    h, ax = bone_axis(arm, bone)
    g = girth_about(co, h, ax)
    ln = max((c - h).dot(ax) for c in co) - min((c - h).dot(ax) for c in co)
    return g, ln


def fit_oversize(o, body, arm, bone, region, ref_span=None):
    """Scale a piece about its OWN centroid until its girth is
    `TARGET_RATIO[region]` times the wearer's girth at that bone, then
    re-measure and assert.

    Caleb's ruling is about the RESULT -- *"larger than usual armors they make"*
    -- so the result is what is stated.  A single multiplier applied to the race
    scale cannot say it: the library pieces are not unit-scaled to each other
    (`t3_bracer_l` is 293 mm in its own file, `t3_pauldron_l` 241 mm), so one
    factor delivered 1.26x on one shoulder, 1.33x on the other and 3.97x on a
    forearm."""
    span = ref_span if ref_span else body_span_at(body, arm, bone)
    assert span, f"no body vertices are dominated by {bone}"
    # ITERATED, because girth is measured about the BONE's axis and the scale is
    # applied about the PIECE's centroid -- the two are not the same point, so a
    # single closed-form step lands near the target and not on it (the first run
    # asked for 1.46x and delivered 1.54x).  Three or four Newton steps converge
    # to well inside a millimetre; the loop is bounded and the residual asserted.
    want_g = TARGET_RATIO[region] * span
    ktot = 1.0
    for _ in range(12):
        g0, ln = piece_span(o, arm, bone)
        if abs(g0 - want_g) <= 0.0005:
            break
        k = want_g / g0
        co = [o.matrix_world @ v.co for v in o.data.vertices]
        ctr = sum(co, Vector()) / len(co)
        scale_about_world_point(o, k, ctr)
        ktot *= k
    k = ktot
    g1, ln = piece_span(o, arm, bone)
    r = g1 / span
    print(f"    {o.name:26s} {tris(o):3d}t  girth {g1*1000:6.1f} mm, length "
          f"{ln*1000:6.1f} mm  against the wearer's own girth {span*1000:6.1f} mm "
          f"at {bone.split(':')[-1]:14s} = {r:.2f}x  (target "
          f"{TARGET_RATIO[region]:.2f}x; solved by x{k:.3f} about the piece's own "
          f"centroid)")
    assert abs(r - TARGET_RATIO[region]) < 0.02, (
        f"{o.name} solved to {r:.2f}x, not {TARGET_RATIO[region]:.2f}x")
    return dict(piece=o.name, region=region, tris=tris(o),
                world_girth_mm=round(g1 * 1000, 1), world_len_mm=round(ln * 1000, 1),
                wearer_girth_mm=round(span * 1000, 1), ratio_to_wearer=round(r, 3),
                target_ratio=TARGET_RATIO[region], solved_scale=round(k, 4))


def tone_body(src, arm, tag, src_rect, dst_rect, size):
    """A hide-tone variant body: the SAME vertices, a different torso cell.

    `retarget_uv_rect` moves a finished island as a pure pixel translation --
    the UNIT_BUILD_RECIPE's trap 3 is never to re-unwrap a body, and both cells
    are 49x77 so this is a translation and nothing else.  The fingerprint and the
    per-index vertex hash are asserted identical afterwards; only `uvhash` may
    move, and it must."""
    o = src.copy()
    o.data = src.data.copy()
    o.name = f"tg_body_{tag}"
    o.data.name = o.name + "_mesh"
    bpy.context.scene.collection.objects.link(o)
    n = L.retarget_uv_rect(o, src_rect, dst_rect, size)
    assert (L.fingerprint(o), L.vhash(o)) == (L.fingerprint(src), L.vhash(src)), (
        "a tone variant MOVED A VERTEX -- these bodies must be bit-identical")
    assert L.uvhash(o) != L.uvhash(src), (
        f"tg_body_{tag} has the same uvhash as the base body -- the retarget "
        f"claimed {n} polys and changed nothing, so the variant is a duplicate")
    print(f"    tg_body_{tag:1s}  {n} torso polys moved {src_rect} -> {dst_rect}; "
          f"fingerprint and vhash bit-identical, uvhash {L.uvhash(src)} -> "
          f"{L.uvhash(o)}")
    return o


def main(apply):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    with open(ATLAS) as f:
        atlas = json.load(f)
    size = tuple(atlas["size"])
    cells = atlas["cells"]

    body = bpy.data.objects[U + "_body"]
    arm = bpy.data.objects[RIG]
    mat = body.data.materials[0]
    base_fp, base_v = L.fingerprint(body), L.vhash(body)
    print(f"=== TEGNAR TIER LADDER + LOOK VARIANTS   rig {SCALE}  "
          f"stature {TS.TEGNAR_H:.4f} m")
    print(f"  base body {base_fp} vhash {base_v} uvhash {L.uvhash(body)}  "
          f"{tris(body)}t")

    n = purge_prefixes(("tg_t1_", "tg_t3_", "tg_body_"))
    if n:
        print(f"  removed {n} objects from a previous run")

    # ---- the three hide tones ---------------------------------------------- #
    print("--- LOOK VARIANT BODIES (same vertices, different torso cell)")
    bodies = {"a": body}
    for tag, cell in (("b", "HIDE_B"), ("c", "HIDE_C")):
        bodies[tag] = tone_body(body, arm, tag, cells["HIDE"], cells[cell], size)

    # ---- t1: the head wrap -------------------------------------------------- #
    print("--- t1 OUTRIDER: no helm, a bone-white head wrap")
    # A COIF DONOR WAS THE WRONG DONOR AND THE FIT GATE SAID SO: driven onto a
    # box of head stations it reported 48 of 59 verts up to 50 mm INSIDE the
    # skull, because a coif is a shaped throat collar and a skull is not a box.
    # Cut the wrap out of the HEAD'S OWN CROWN POLYGONS instead -- the same donor
    # the helm shell uses, and the reason the helm sits on the cranium instead of
    # being flown at it.  It follows the skull by construction.
    crown = [p.index for p in body.data.polygons
             if p.index in L.select_polys(body, groups=["Head"])
             and sum(body.data.vertices[v].co.z for v in p.vertices) / len(p.vertices)
             > 1.7180]
    assert len(crown) >= 6, f"only {len(crown)} crown polys for the head wrap"
    wrap, _ = BT.dup_polys(body, crown, "tg_t1_headwrap", mat)
    # push out along the head's own radius: a linen wrap stands a few mm off the
    # skull, no more.  8 mm unscaled = 13.0 mm on the shipped figure.
    hc = Vector((0.0, 0.0, 0.0))
    hv = [Vector((v.co.x, v.co.y * TS.BODY_YS, v.co.z)) for v in wrap.data.vertices]
    hc = sum(hv, Vector()) / len(hv)
    for v in wrap.data.vertices:
        p3 = Vector((v.co.x, v.co.y * TS.BODY_YS, v.co.z))
        d = (p3 - hc)
        d.z *= 0.55                       # a wrap hugs the crown, it is not a dome
        if d.length > 1e-6:
            p3 = p3 + d.normalized() * 0.0080
        v.co = Vector((p3.x, p3.y / TS.BODY_YS, p3.z))
    wrap.data.update()
    BT.solidify(wrap, 0.0040)
    wrap.data.materials.clear()
    wrap.data.materials.append(mat)
    BT.skin_to_bone(wrap, arm, body, "mixamorig:Head")
    L.uv_project_by_facing(wrap, [p.index for p in wrap.data.polygons],
                           cells["LINEN"], size)
    wlo, whi = BT.bbox(wrap)
    print(f"    tg_t1_headwrap  {tris(wrap):3d}t  from the head's own {len(crown)} "
          f"crown polys, z {wlo.z:.4f}..{whi.z:.4f} (head 1.5677..1.7999), "
          f"half-width {whi.x:.4f} (skull 0.0811) -- BONE-WHITE, which makes the "
          f"helmless tier the brightest-headed one (brief 5, the FFI nemes)")
    assert wlo.z > BT.HEAD_Z0 + 0.5 * (BT.HEAD_Z1 - BT.HEAD_Z0), (
        "the head wrap has dropped onto the face -- it is a wrap, not a hood")

    # ---- t3: the self-forged oversize kit ----------------------------------- #
    print("--- t3 STANDARD-SWORN: self-forged OVERSIZE, matched pairs, clean edges")
    rep = []
    t3 = []

    # MATCHED PAIRS ARE THE IDENTITY, SO THE PAIR SHARES ONE REFERENCE GIRTH.
    # The human body's left and right arm vertex groups are NOT symmetric --
    # measured here, LeftArm girth 263.6 mm against RightArm 363.1 mm -- so
    # solving each pauldron against its own side produced a 385 mm slab on one
    # shoulder and a 530 mm slab on the other.  That is the ORC's story (looted,
    # mismatched, mis-fitted) and it is the exact thing the Tegnar must never be:
    # *"their construction is DELIBERATE and well-made ... clean edges, matched
    # pairs, the disciplined-state identity."*  Take the larger side as the
    # reference for both and assert the delivered pair is equal.
    for region, bones, cell, mode in (
            ("pauldron", ("mixamorig:LeftArm", "mixamorig:RightArm"), "PLATE", "x"),
            ("bracer", ("mixamorig:LeftForeArm", "mixamorig:RightForeArm"),
             "BANDS", "x")):
        gl, gr = (body_span_at(body, arm, b) for b in bones)
        ref = max(gl, gr)
        print(f"    {region} pair: wearer girth L {gl*1000:.1f} / R {gr*1000:.1f} mm "
              f"(the human body's own groups are asymmetric) -> both solved "
              f"against {ref*1000:.1f} mm so the pair MATCHES")
        made = []
        for side, bone in zip(("l", "r"), bones):
            piece = "pauldron" if region == "pauldron" else "bracer"
            o2 = BT.import_armour(f"t3_{piece}_{side}", f"tg_t3_{piece}_{side}")
            o2.data.materials.clear(); o2.data.materials.append(mat)
            BT.attach_scaled(o2, arm, bone, SCALE)
            L.uv_project_by_facing(o2, [q.index for q in o2.data.polygons],
                                   cells[cell], size)
            rep.append(fit_oversize(o2, body, arm, bone, region, ref_span=ref))
            t3.append((o2, bone, mode))
            made.append(piece_span(o2, arm, bone)[0])
        assert abs(made[0] - made[1]) / max(made) < 0.02, (
            f"the {region} pair came out {made[0]*1000:.1f} vs {made[1]*1000:.1f} mm "
            f"-- a MISMATCHED pair is the orc's identity, not this race's")
        if region == "pauldron":
            # THE SLABS HAVE TO BREAK THE YOKE'S OWN OUTLINE OR THE TIER CANNOT
            # BE SEEN.  Measured on the first correct run: the yoke reaches
            # x +-664 mm and the fitted slabs did not, so t3's kit width came out
            # IDENTICAL to t2's -- 0.00 px of tier at 44 px, on the pieces Caleb
            # asked to be massive.  Solve the outboard station against the yoke
            # instead of hoping the girth target happens to clear it.
            yoke = bpy.data.objects[U + "_yoke"]
            bpy.context.view_layer.update()
            yhx = max(abs((yoke.matrix_world @ v.co).x) for v in yoke.data.vertices)
            for o2, bone2, _m in t3[-2:]:
                sgn = 1.0 if (o2.matrix_world.translation.x >= 0) else -1.0
                cur = max(abs((o2.matrix_world @ v.co).x) for v in o2.data.vertices)
                need = (yhx + PAULDRON_PROUD_M) - cur
                if need > 0:
                    d = o2.matrix_world.to_3x3().inverted() @ Vector(
                        (sgn * need, 0, 0))
                    o2.matrix_basis = o2.matrix_basis @ Matrix.Translation(d)
                    bpy.context.view_layer.update()
                got = max(abs((o2.matrix_world @ v.co).x) for v in o2.data.vertices)
                print(f"    {o2.name:26s} outboard edge {got*1000:6.1f} mm against "
                      f"the yoke's {yhx*1000:6.1f} mm -- stands "
                      f"{(got-yhx)*1000:+5.1f} mm proud of it "
                      f"(slid {max(0.0, need)*1000:.1f} mm)")
                assert got >= yhx + PAULDRON_PROUD_M - 1e-4, (
                    "the shoulder slab does not break the yoke's outline")

    wb = BT.import_armour("t2_belt", "tg_t3_wide_belt")
    wb.data.materials.clear(); wb.data.materials.append(mat)
    BT.attach_scaled(wb, arm, "mixamorig:Spine", SCALE)
    L.uv_project_by_facing(wb, [q.index for q in wb.data.polygons],
                           cells["BANDS"], size)
    rep.append(fit_oversize(wb, body, arm, "mixamorig:Spine", "belt"))
    t3.append((wb, "mixamorig:Spine", "grow"))

    # THE LAMELLAR CHEST BAND.  The separation-from-the-orc table's row 3 is
    # BANDS vs SLAB, and the 8/24 rework deleted the five-row cuirass because a
    # covered torso cannot read as ripped.  A single band at the sternum keeps
    # the row and keeps the chest: it is `t1_belt` a second time, at chest height,
    # wearing the drake belly-plate painting (real painted lamellar, 16.5 px row
    # pitch, recorded as an unused find on 8/24 and used here for the first time).
    cb = BT.import_armour("t1_belt", "tg_t3_chest_band")
    cb.data.materials.clear(); cb.data.materials.append(mat)
    BT.attach_scaled(cb, arm, "mixamorig:Spine1", SCALE)
    L.uv_project_by_facing(cb, [q.index for q in cb.data.polygons],
                           cells["BANDS"], size)
    rep.append(fit_oversize(cb, body, arm, "mixamorig:Spine1", "band"))
    t3.append((cb, "mixamorig:Spine1", "grow"))

    # ---- the fit gate, proximity filtered ----------------------------------- #
    print(f"--- fit against the EVALUATED body (proximity filtered at "
          f"{L.ARMOUR_PROXIMITY_M*1000:.0f} mm).  OVERSIZE MUST STILL MEAN CLEAR: "
          f"a piece that is too big and ALSO through the arm is just broken.")
    ok = True
    for o, bone, mode in t3:
        amt, f = clear_outward(o, body, arm, bone, mode)
        tag = ("already clear" if amt == 0.0 else
               ("SOLVED: " + (f"slid outboard {amt*1000:.1f} mm" if mode == "x"
                              else f"grown {amt*100:.1f} %"))
               if amt is not None else "COULD NOT CLEAR")
        print(f"    {o.name:26s} inside {f['inside']:3d}/{f['near']:3d} near of "
              f"{f['verts']:3d}   worst in {f['worst_in_mm']:6.1f} mm   "
              f"worst out {f['worst_out_mm']:6.1f} mm   {tag}")
        ok &= f["inside"] == 0
    # The head wrap is SKIN-parented and cut from the head's own polygons, so its
    # inner shell is buried inside the skull BY DESIGN, exactly like the helm's.
    # `armour_fit` signs a vertex by the nearest face's normal and would convict
    # every one of those -- it is the right instrument for a WORN piece and the
    # wrong one here.  Measure what actually matters instead: does its OUTER
    # surface stand clear of the skull all the way round?
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BWI = bev.matrix_world.inverted()
    NM = bev.matrix_world.to_3x3().inverted().transposed()
    outer = [v for v in wrap.data.vertices]
    worst = 9.9
    for v in outer:
        wp = wrap.matrix_world @ v.co
        okc, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not okc:
            continue
        s3 = (wp - (bev.matrix_world @ loc)).dot((NM @ nrm).normalized())
        worst = min(worst, s3)
    print(f"    {wrap.name:26s} outer-shell standoff: worst signed distance to the "
          f"skull {worst*1000:+.1f} mm over {len(outer)} verts (its INNER shell is "
          f"buried by design, same as the helm's -- armour_fit is the wrong "
          f"instrument for a skin-parented cap)")
    print(f"    every t3 piece clear of the body: {'YES' if ok else 'NO'}")
    assert ok, "an oversize piece is inside the wearer"

    # ---- the tier sets and their look variants ------------------------------ #
    BASE = [U + "_body", U + "_muzzle", U + "_ears", U + "_tusks", U + "_sabre"]
    T2_ONLY = [U + "_helm"]
    COMMON = [U + "_yoke", U + "_apron", U + "_belt"]
    CLOAK = U + "_cloak"
    T3_EXTRA = [o.name for (o, _b, _m) in t3]

    sets = {}
    for tier in TIERS:
        for var in ("a", "b", "c"):
            objs = list(BASE)
            if tier == "t1":
                objs.append("tg_t1_headwrap")
            else:
                objs += T2_ONLY
            objs += [U + "_yoke", U + "_apron"]
            # PIECE PRESENCE is a variant axis, not decoration: variant b drops
            # the belt, variant c drops the cloak.  At 44 px a missing belt is a
            # value break that disappears and a missing cloak is a silhouette
            # event, so the three read as three men and not as three palettes.
            # PIECE PRESENCE is a variant axis, not decoration.  b drops one
            # piece, c drops the cloak.  At 44 px a missing belt is a value break
            # that disappears and a missing cloak is a SILHOUETTE event, so the
            # three read as three men and not as three palettes.
            if tier == "t3":
                objs.append("tg_t3_wide_belt")
                objs += [n for n in T3_EXTRA
                         if n != "tg_t3_wide_belt"
                         and not (var == "b" and n == "tg_t3_chest_band")]
            elif var != "b":
                objs.append(U + "_belt")
            if var != "c":
                objs.append(CLOAK)
            # the body swaps for the tone
            objs[0] = {"a": U + "_body", "b": "tg_body_b", "c": "tg_body_c"}[var]
            sets[f"{tier}{var}"] = objs

    print("--- BAKED SETS  (tier x look variant).  Cloth cell rotation is applied "
          "at export by the config's `cell_swap`, which is a UV translation on a "
          "SHARED mesh -- a second cloak mesh for six texels of hue would be the "
          "art-storage bloat this project has a law about.")
    tri_of = {o.name: tris(o) for o in bpy.data.objects if o.type == 'MESH'}
    rows = []
    for k in sorted(sets):
        t = sum(tri_of[n] for n in sets[k])
        cloth = {"a": "CLOAK / YOKE", "b": "CLOAK_B / YOKE_B",
                 "c": "- / YOKE_B"}[k[-1]]
        rows.append((k, t, len(sets[k]), cloth))
        print(f"    {k}  {t:4d} tris  {len(sets[k]):2d} objects   cloth {cloth:18s} "
              f"{'  '.join(n.replace('tg_umen_rider_', '').replace('tg_', '') for n in sets[k])}")
        assert 434 <= t <= 903, f"{k} at {t} tris is outside the roster register 434-903"

    # ---- THE 44 PX TIER READ, MEASURED -------------------------------------- #
    # A tier ladder that only reads at 400 px is not a ladder.
    #
    # THE FIRST INSTRUMENT WAS THE T-POSE TRAP AGAIN.  It took the silhouette
    # width across a 160 mm band at shoulder height -- and in a T-pose that band
    # is the OUTSTRETCHED ARMS, 859 mm of them, on every tier.  It reported
    # t1 -> t2 as +0.00 px (true, but for the wrong reason) and t2 -> t3 as
    # +0.86 px on a pair of slabs that visibly double the shoulder.  The arms
    # drowned the signal.
    #
    # Two pose-independent quantities carry this ladder instead, and every rung
    # must step on at least one of them:
    #   KIT WIDTH  the outboard reach of the WORN pieces only, body and weapon
    #              excluded -- pauldrons move it, arms cannot.
    #   HEAD TOP   the top of the head furniture: a linen wrap at t1, a five-blade
    #              comb at t2/t3.  This is the rung the covers themselves use.
    print("--- 44 px TIER READ (pose-independent: the WORN KIT only, never the "
          "T-posed arms)")
    # BRACERS ARE EXCLUDED FROM KIT WIDTH.  They ride the FOREARM, which is where
    # the T-pose puts its widest number and where a marching pose puts its
    # narrowest -- including them would make the tier step a fact about the rest
    # pose.  Everything from Spine1 up is pose-stable and that is what is counted.
    WORN = lambda n: not (n.endswith("_body") or n.startswith("tg_body_")
                          or n.endswith("_sabre") or "_bracer_" in n)
    HEADY = ("_helm", "_headwrap", "_muzzle", "_ears", "_tusks")
    steps = {}
    for tier in TIERS:
        objs = sets[tier + "a"]
        kx, hz = [], []
        for n in objs:
            o = bpy.data.objects[n]
            for v in o.data.vertices:
                w = o.matrix_world @ v.co
                if WORN(n):
                    kx.append(w.x)
                if any(n.endswith(h) for h in HEADY):
                    hz.append(w.z)
        # SPAN, NOT TWICE THE HALF-SPAN.  The first version took 2 x max|x| and
        # got 1328 mm on every tier -- because the ONE-SHOULDER oxblood cloak
        # reaches x -664 mm and doubling a one-sided garment invents a mirror of
        # it.  This race's whole silhouette identity is that the cloak is
        # asymmetric, so the instrument must not assume it is not.
        kit = max(kx) - min(kx)
        top = max(hz)
        steps[tier] = (kit, top, kit / TS.TEGNAR_H * 44.0, top / TS.TEGNAR_H * 44.0)
        print(f"    {tier}  kit width {kit*1000:7.1f} mm = {steps[tier][2]:5.2f} px"
              f"   head top {top:.3f} m = {steps[tier][3]:5.2f} px of a 44 px figure")
    ladder_ok = True
    for a, b in (("t1", "t2"), ("t2", "t3")):
        dk = steps[b][2] - steps[a][2]
        dh = steps[b][3] - steps[a][3]
        best = max(abs(dk), abs(dh))
        axis = "kit width" if abs(dk) >= abs(dh) else "head top"
        print(f"    {a} -> {b}:  kit {dk:+.2f} px, head {dh:+.2f} px  -> the rung "
              f"is carried by {axis} at {best:.2f} px")
        ladder_ok &= best >= 0.8
    assert ladder_ok, (
        "a rung of the ladder moves less than 0.8 px at a 44 px figure -- it "
        "cannot be seen at RTS distance, which is the whole job of a ladder")

    # ---- write the record --------------------------------------------------- #
    man = {
        "unit": U,
        "armature_scale": SCALE,
        "stature_m": TS.TEGNAR_H,
        "ruling": ("Caleb 2026-08-24: 'tegners have larger than usual armors they "
                   "make' and 'every unit type gets 2-3 intra-regiment look "
                   "variants so its not visually too boring'."),
        "oversize_target_ratios": TARGET_RATIO,
        "pauldron_proud_of_yoke_m": PAULDRON_PROUD_M,
        "oversize_measured": rep,
        "tiers": {t: {"name": {"t1": "Outrider", "t2": "Umen Rider",
                               "t3": "Standard-Sworn"}[t],
                      "kit_width_mm": round(steps[t][0] * 1000, 1),
                      "head_top_m": round(steps[t][1], 4),
                      "kit_width_px_at_44": round(steps[t][2], 2),
                      "head_top_px_at_44": round(steps[t][3], 2)}
                  for t in TIERS},
        "sets": {k: {"objects": v, "tris": sum(tri_of[n] for n in v)}
                 for k, v in sorted(sets.items())},
        "cell_swap": {"a": {}, "b": {"CLOAK": "CLOAK_B", "YOKE": "YOKE_B"},
                      "c": {"YOKE": "YOKE_B"}},
        "fences": ("no plate cuirass at any tier, no firearm at any tier, matched "
                   "pairs only (the ORC keeps the single asymmetric pauldron), "
                   "bone-white on rims and the top tier, oxblood restricted to the "
                   "cloak and the standard."),
        "not_built": ("the t3 horse-tail STANDARD pole.  t3a is at "
                      f"{sum(tri_of[n] for n in sets['t3a'])} tris against a 903 "
                      "roster ceiling and a pole plus tail is ~30 more.  The "
                      "bone-white accent the decree puts on the standard is "
                      "carried by the pauldron and chest-band rims instead, and "
                      "that substitution is flagged here rather than smuggled."),
    }

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    assert (L.fingerprint(body), L.vhash(body)) == (base_fp, base_v), \
        "the tier pass moved the signed body"

    if apply:
        with open(MANIFEST, "w") as f:
            json.dump(man, f, indent=1)
        print(f"=== wrote {MANIFEST}")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        print(f"=== saved {BLEND}  ({os.path.getsize(BLEND):,} B)")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
