"""Bring two RECON zombies into the undead army, re-dressed medieval.

    blender -b --factory-startup --python build_undead_zombies.py -- [--dry]

Re-runnable from the shipped blend: every figure is deleted and rebuilt from the
RECON source, so a second run reproduces the first rather than stacking on it.
RECON is opened READ-ONLY and its sha256 is asserted unchanged at the end.

WHAT ARRIVES, AND WHAT DOES NOT
-------------------------------
Arrives: the eight split body pieces (joined -> one 263/262/958/34 body, which is
the FINGERPRINT LAW's own numbers), the 34-group skinning verbatim, and the head's
face-projection UV island.

Does not: the 8 gore caps (42 tris of red wedge that render at the neck and both
shoulders on an intact man), the 73 hitchhiking US-soldier actions, the six flat
cloth/skin tiles (40 unique colours on a 512x512 -- the flat-fill signature), and
the 34-channel shamble stance (BP wants REST == POSE == T-pose; the shamble is
already in this blend as animation, 23 `UD_*` clips).

THE DEFECT THIS BUILD HAD TO FIX AT SOURCE.  The RECON head island's UV bbox is
82 x 114 px but the painted face inside it is only 72 x 93 -- the rest is the face
atlas's own grid line and bleed from the neighbouring cell.  That is why the sides
and underside of a RECON zombie's skull render black.  `paint_zombie_faces.py`
cuts the gutter out and the island is stretched over painted face only.
"""
import hashlib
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
SHEET = os.path.join(Z.ROOT, Z.SHEET)
ATLAS = os.path.join(Z.ROOT, Z.ATLAS)
DRY = "--dry" in sys.argv


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def link(o):
    """Into the collection the shipped units already live in, and ONLY if the
    object is not already in one.  `wm.append` links to the active collection
    itself, so an unconditional link puts the object in two collections and the
    object count gate reports a number nothing in the file explains."""
    if not o.users_collection:
        coll = bpy.data.collections.get("Collection") or bpy.context.scene.collection
        coll.objects.link(o)
    return o


def purge_object(o):
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if d is not None and d.users == 0:
        if isinstance(d, bpy.types.Mesh):
            bpy.data.meshes.remove(d)
        elif isinstance(d, bpy.types.Armature):
            bpy.data.armatures.remove(d)


# ---------------------------------------------------------------- helpers ----

def fit_uv_island_to_rect(obj, polys, dst_px, image_size):
    """Move a FINISHED island onto a new cell by SCALE + TRANSLATE only.

    UNIT_BUILD_RECIPE trap 3 -- never re-unwrap a face island.  `unit_lib`'s
    `translate_uv_island` is a pure pixel translation and therefore only works
    between cells of equal size; the RECON face cell is 82 x 114 px on a 960 x 896
    atlas and the destination is 40 x 52 on a 256 x 256 sheet, so the island must
    be scaled as well.  The island's OWN measured bbox is the source rect -- not a
    number typed from a manifest, because `make_zombies.py`'s tables have been
    renamed twice and a third scheme is in the file.

    Idempotent by measurement, like `retarget_uv_rect`: an island already inside
    the destination rect is left alone."""
    lay = obj.data.uv_layers[0].data
    W, H = image_size
    uv = [lay[li].uv for pi in polys for li in obj.data.polygons[pi].loop_indices]
    su0, su1 = min(c.x for c in uv), max(c.x for c in uv)
    sv0, sv1 = min(c.y for c in uv), max(c.y for c in uv)
    x0, y0, x1, y1 = dst_px
    du0, du1 = x0 / W, (x1 + 1) / W
    dv0, dv1 = 1 - (y1 + 1) / H, 1 - y0 / H
    if du0 - 1e-6 <= su0 and su1 <= du1 + 1e-6 and dv0 - 1e-6 <= sv0 and sv1 <= dv1 + 1e-6:
        return 0, (su0, sv0, su1, sv1)
    ru = (du1 - du0) / ((su1 - su0) or 1.0)
    rv = (dv1 - dv0) / ((sv1 - sv0) or 1.0)
    for pi in polys:
        for li in obj.data.polygons[pi].loop_indices:
            u, v = lay[li].uv
            lay[li].uv = (du0 + (u - su0) * ru, dv0 + (v - sv0) * rv)
    return len(polys), (su0, sv0, su1, sv1)


def conform_op(o, body, offset_mm):
    """Push the vertices that are INSIDE the body out to surface + offset.

    Lifted verbatim from `build_lizard_ladder.conform_op` (which cannot be
    imported: that module calls `main()` at module scope).  Needed here for the
    same reason it was needed there and then some -- the undead library's pieces
    were conformed to the SKELETON body, and this zombie body is the UNSHRUNKEN
    one: `ud_skeleton_body` sits up to 95.3 mm inside it (182 of 263 verts moved),
    so a grave-wrap that fits the skeleton is buried in this man's hip.

    Only the offending vertices move, so the piece's outer silhouette survives,
    and no op changes topology -- the library tri count still convicts drift.
    Signed by the BODY's own surface normal in world space, which is the same
    instrument `unit_lib.armour_fit` convicts with."""
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BW = bev.matrix_world
    BWI = BW.inverted()
    NM = BW.to_3x3().inverted().transposed()
    OWI = o.matrix_world.inverted()
    off = offset_mm / 1000.0
    moved, worst = 0, 0.0
    for v in o.data.vertices:
        wp = o.matrix_world @ v.co
        ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not ok:
            continue
        surf = BW @ loc
        d = wp - surf
        if d.length > L.ARMOUR_PROXIMITY_M:
            continue
        n = (NM @ nrm).normalized()
        s = d.dot(n)
        if s < off:
            worst = min(worst, s)
            v.co = OWI @ (surf + n * off)
            moved += 1
    o.data.update()
    bpy.context.view_layer.update()
    return moved, worst * 1000.0


def escape_inside(o, body, off_mm, tries=14, growth=1.4):
    """Free the vertices a single conform pass CANNOT free, and only those.

    MEASURED FAILURE, and the reason this exists.  `ud_gibbet_noose` came out of
    `conform_op` with one vertex still inside, and re-running the whole pass six
    times did not fix it -- it moved 155 vertices and the count stayed at 1.  That
    is an OSCILLATION, not a slow convergence: the vertex sits in the jaw/neck
    CONCAVITY, where pushing it to the nearest surface plus 8 mm along that
    polygon's normal puts it inside a different polygon whose nearest point is the
    one it just came from.  Re-running a converging-looking loop and watching the
    number not move is the tell.

    So: grow the offset for the STUBBORN vertices only, until they clear.  Growing
    it in `conform_op` instead would re-move every vertex already sitting at
    exactly `off` and inflate the whole piece by 40 % of the standoff per pass --
    which is how a fit gate gets satisfied by making the armour bigger.

    Returns (how many vertices had to escape, the offset in mm they needed)."""
    off = off_mm / 1000.0
    for k in range(tries):
        f = L.armour_fit(o, body)
        if f["inside"] == 0:
            return (0, 0.0) if k == 0 else (esc, off * 1000.0)
        off *= growth
        dg = bpy.context.evaluated_depsgraph_get()
        bev = body.evaluated_get(dg)
        BW = bev.matrix_world
        BWI = BW.inverted()
        NM = BW.to_3x3().inverted().transposed()
        OWI = o.matrix_world.inverted()
        esc = 0
        for v in o.data.vertices:
            wp = o.matrix_world @ v.co
            ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
            if not ok:
                continue
            surf = BW @ loc
            d = wp - surf
            if d.length > L.ARMOUR_PROXIMITY_M:
                continue
            n = (NM @ nrm).normalized()
            if d.dot(n) < 0.0:
                v.co = OWI @ (surf + n * off)
                esc += 1
        o.data.update()
        bpy.context.view_layer.update()
    raise AssertionError("%s: %d verts will not clear the body after %d escapes"
                         % (o.name, L.armour_fit(o, body)["inside"], tries))


def clear_pose(arm):
    """Put the rig at REST == POSE == T-pose, and make it STAY there.

    THE 34-CHANNEL RECON STANCE IS NOT AN UNKEYED POSE.  The 8/18 survey read
    `animation_data.action` as None, concluded the hunched shamble was raw
    unkeyed pose-channel values, and warned it would be lost if anything
    re-evaluated the rig.  Measured here, that is wrong in both directions: the
    rig carries an **NLA track `rifle_reel` with 73 strips and `use_nla = True`**,
    which is where the stance comes from -- so it is perfectly reproducible, AND
    it cannot be cleared the obvious way.

        arm.animation_data.action = None    -> no effect (the pose is NLA output)
        pb.matrix_basis = Identity          -> reads 0.000 immediately...
        bpy.context.view_layer.update()     -> ...and 1.532 again straight after

    The whole stance came back on the next depsgraph evaluation, and the first
    build asserted its way out of a file that looked cleared when it was measured.
    `animation_data_clear()` removes the reel; only then does clearing the
    channels stick.  Verified after an explicit `view_layer.update()`, because a
    value that has not survived one is not a value.

    Side benefit: it is also what makes the 73 hitchhiking actions zero-user, so
    the sweep can actually remove them."""
    n = sum(1 for pb in arm.pose.bones
            if (pb.matrix_basis - Matrix.Identity(4)).median_scale > 1e-9)
    nla = len(arm.animation_data.nla_tracks) if arm.animation_data else 0
    strips = sum(len(t.strips) for t in arm.animation_data.nla_tracks) if nla else 0
    arm.animation_data_clear()
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    arm.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    worst = max((pb.matrix_basis - Matrix.Identity(4)).median_scale
                for pb in arm.pose.bones)
    assert worst < 1e-9, "%s is still posed (%.4g) AFTER a depsgraph update" % (arm.name, worst)
    print("  [pose] cleared %d posed channels + %d NLA track(s) / %d strips -> "
          "max deviation %.1e after update" % (n, nla, strips, worst))
    return dict(channels=n, nla_tracks=nla, nla_strips=strips)


# ------------------------------------------------------------------ build ----

def build_figure(fig, cfg, report):
    print("\n=== %s  (RECON donor: %s)" % (fig["name"], fig["donor"]))
    rec = report.setdefault(fig["name"], {})

    # ---- 0. remove any previous run's objects (re-runnable) -----------------
    old = [o for o in bpy.data.objects
           if o.name == fig["armature"] or o.name.startswith(fig["prefix"] + "_")]
    # `ud_gibbet_` is a prefix of `ud_gibbet_b_`; do not eat the sibling
    if fig["prefix"] == "ud_gibbet":
        old = [o for o in old if not o.name.startswith("ud_gibbet_b_")]
    for o in old:
        purge_object(o)
    if old:
        print("  [rebuild] removed %d objects from a previous run" % len(old))

    # ---- 1. append the eight split pieces + the rig, READ-ONLY -------------
    names = ["zed_%s_body_%s" % (fig["donor"], p) for p in Z.PIECES] + \
            ["ZedRig_%s" % fig["donor"]]
    bpy.ops.wm.append(directory=Z.RECON_BLEND + os.sep + "Object" + os.sep,
                      files=[{"name": n} for n in names], link=False)
    got = [bpy.data.objects.get(n) for n in names]
    assert all(got), "append failed: %s" % [n for n, o in zip(names, got) if not o]
    arm = got[-1]
    pieces = got[:-1]
    arm.hide_viewport = False

    # ---- 2. join the eight shells into one body ----------------------------
    # The pieces are DISJOINT SHELLS sharing no vertices (33+67+13+17+27+26+44+36
    # = 263 exactly), which is why a join lands on the fingerprint instead of
    # somewhere above it.  Torso is the join target: it is the only piece carrying
    # the (1, 1.13, 1) object scale every BP body has, and a join adopts the ACTIVE
    # object's matrix.
    for o in bpy.data.objects:
        o.select_set(False)
    for o in pieces:
        link(o)
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    assert tuple(round(c, 4) for c in pieces[0].scale) == (1.0, 1.13, 1.0), \
        "torso lost its 1.13 Y scale: %s" % (tuple(pieces[0].scale),)
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = fig["body"]
    body.data.name = fig["body"]

    fp = L.fingerprint(body)
    assert fp == L.FINGERPRINT, "joined body is %s, want %s" % (fp, L.FINGERPRINT)
    assert abs(L.raw_xspan(body) - L.XSPAN) < L.XSPAN_TOL, L.raw_xspan(body)
    rec["fingerprint"] = list(fp)
    rec["vhash"] = L.vhash(body)
    rec["raw_xspan"] = round(L.raw_xspan(body), 4)

    # ---- 3. rig: name, place, and clear the shamble stance -----------------
    arm.name = fig["armature"]
    arm.data.name = fig["armature"]
    arm.location = (fig["x_offset"], 0.0, 0.0)
    rec["pose_channels_cleared"] = clear_pose(arm)
    bpy.context.view_layer.update()

    # one armature modifier, pointing at THIS rig
    for m in list(body.modifiers):
        if m.type == 'ARMATURE':
            body.modifiers.remove(m)
    body.modifiers.new("Armature", 'ARMATURE').object = arm
    body.parent = arm

    # geometry gate on the placement: a wrong parent inverse puts the man on his
    # face and no count gate would say so.
    wz = [(body.matrix_world @ v.co).z for v in body.data.vertices]
    wx = [(body.matrix_world @ v.co).x for v in body.data.vertices]
    assert -0.01 < min(wz) and 1.79 < max(wz) < 1.82, "world Z %.4f..%.4f" % (min(wz), max(wz))
    assert abs((min(wx) + max(wx)) / 2 - fig["x_offset"]) < 0.02, \
        "body is not centred on its rig: %.4f" % ((min(wx) + max(wx)) / 2)
    rec["world_z"] = [round(min(wz), 4), round(max(wz), 4)]

    # ---- 4. one material, the undead sheet ---------------------------------
    body.data.materials.clear()
    body.data.materials.append(bpy.data.materials["ud_bone_mat"])

    # ---- 5. UVs: body by facing classification, head by scale+translate ----
    atlas = json.load(open(ATLAS))
    size = tuple(atlas["size"])
    print("  [uv] body islands ->", fig["flesh_cell"])
    n = L.retexture(body, atlas, cfg["retexture"]["islands"], size, verbose=False)
    # THE FACE GOES ON THE FACE PLANE, AND ONLY ON IT.  Registering the whole
    # head island to the cell is what the first build did, and it put the painted
    # face across one cheek and the atlas's dark background across the other --
    # the RECON projection is misregistered against its own art.  So the FRONT
    # polys alone are fitted to the cell (a scale+translate of a finished island,
    # never a re-unwrap) and everything else on the skull becomes rot flesh.
    head_all = L.select_polys(body, groups=["Head"])
    face = L.select_polys(body, groups=["Head"], facing=cfg["retexture"]["head"]["facing"])
    rest = [p for p in head_all if p not in set(face)]
    moved, src = fit_uv_island_to_rect(body, face, atlas["cells"][fig["face_cell"]], size)
    print("  [uv] face plane %d polys -> %s  (src bbox uv %.4f,%.4f..%.4f,%.4f)"
          % (moved, fig["face_cell"], *src))
    assert moved == len(face), "face island did not move (%d of %d)" % (moved, len(face))
    L.uv_project_by_facing(body, rest, atlas["cells"][fig["flesh_cell"]], size)
    print("  [uv] skull sides/back/top %d polys -> %s" % (len(rest), fig["flesh_cell"]))
    rec["uv"] = dict(body_polys=n, head_polys=len(head_all), face_polys=len(face),
                     skull_polys=len(rest), uvhash=L.uvhash(body))
    head = head_all
    assert L.degenerate_uv_polys(body) == 0, L.degenerate_uv_polys(body)
    assert n + len(head) == 262, "islands do not partition the body: %d + %d" % (n, len(head))

    # ---- 6. the clothes: donor pieces, re-conformed to THIS body -----------
    rec["pieces"] = {}
    wants = [(name, r["bone"], r["tris"], r.get("offset_mm", 8.0), r.get("oversized", False),
              cfg["armour"]["materials"][r["piece"]],
              "library %s via %s" % (r["object"], Z.IN_BLEND_DONOR[r["object"]]),
              Z.IN_BLEND_DONOR[r["object"]])
             for name, r in L.armour_pieces(cfg)]
    for r in cfg.get("recut", []):
        man = L.armour_manifest()[r["library"]]
        wants.append(("%s_%s" % (fig["prefix"], r["piece"]), r["bone"], r["tris"],
                      man.get("offset_mm", 8.0), r["oversized"], r["material"],
                      "recut of %s (%s)" % (r["donor"], r["library"]), r["donor"]))

    for name, bone, tris, off, oversized, mat, prov, donor_name in wants:
        donor = bpy.data.objects.get(donor_name)
        assert donor is not None, "no donor %r in this blend" % donor_name
        assert donor.parent_bone == bone, \
            "%s: donor %s sits on %s, the library says %s" % (name, donor_name,
                                                              donor.parent_bone, bone)
        o = donor.copy()
        o.data = donor.data.copy()
        o.name = name
        o.data.name = name
        link(o)
        # THE PLACEMENT IS INHERITED VERBATIM.  The donor is a shipped, gated
        # placement on a rig whose 41 rest bones are bit-identical to this one's,
        # and `matrix_basis` on a BONE parent is bone-relative -- so copying it is
        # exact, and re-solving it is how a signed placement drifts.
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = bone
        o.matrix_basis = donor.matrix_basis.copy()
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials[mat])
        bpy.context.view_layer.update()
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        assert t == tris, "%s is %d tris, library says %d" % (name, t, tris)
        moved, worst = conform_op(o, body, off)
        escapes, esc_mm = escape_inside(o, body, off)
        f = L.armour_fit(o, body)
        print("  [piece] %-26s %-10s %3d tris  conformed %2d verts (worst in %6.1f mm)"
              "%s  -> inside %d/%d, out %.1f mm"
              % (name, bone.split(":")[-1], t, moved, worst,
                 "  +%d escaped to %.1f mm" % (escapes, esc_mm) if escapes else "",
                 f["inside"], f["near"], f["worst_out_mm"]))
        assert f["inside"] == 0, "%s has %d verts inside the body" % (name, f["inside"])
        rec["pieces"][name] = dict(bone=bone, tris=t, material=mat, provenance=prov,
                                   conformed=moved, worst_in_before_mm=round(worst, 2),
                                   inside=f["inside"], near=f["near"], verts=f["verts"],
                                   worst_out_mm=round(f["worst_out_mm"], 2),
                                   escaped=escapes, escaped_to_mm=round(esc_mm, 2),
                                   oversized=oversized)

    # ---- 7. the weapon, inherited verbatim ---------------------------------
    if fig["weapon"]:
        w = fig["weapon"]
        donor = bpy.data.objects[w["donor"]]
        o = donor.copy()                    # mesh datablock SHARED on purpose
        o.name = w["name"]
        link(o)
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = w["bone"]
        o.matrix_basis = donor.matrix_basis.copy()
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        d = max(abs(o.matrix_basis[r][c] - donor.matrix_basis[r][c])
                for r in range(4) for c in range(4))
        assert d == 0.0, "grip basis drifted by %g" % d
        print("  [weapon] %s inherits %s -- basis delta %.1g, %d tris"
              % (w["name"], w["donor"], d,
                 sum(len(p.vertices) - 2 for p in o.data.polygons)))
        rec["weapon"] = dict(name=w["name"], donor=w["donor"], basis_delta=d,
                             tris=sum(len(p.vertices) - 2 for p in o.data.polygons),
                             shares_mesh=o.data is donor.data)

    tot = sum(len(p.vertices) - 2 for p in body.data.polygons)
    tot += sum(v["tris"] for v in rec["pieces"].values())
    tot += rec.get("weapon", {}).get("tris", 0)
    rec["whole_man_tris"] = tot
    rec["body_tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print("  [tris] whole man %d = body %d + pieces %s%s"
          % (tot, rec["body_tris"], sum(v["tris"] for v in rec["pieces"].values()),
             " + weapon %d" % rec["weapon"]["tris"] if rec.get("weapon") else ""))
    assert tot <= 1000, "whole man %d tris, undead ceiling is 1000" % tot
    return body, arm


# ------------------------------------------------------------------- sweep ---

def sweep(baseline):
    """An append drags armatures, actions, materials and images.  Sweep, then
    prove the file contains only what it should."""
    killed = {"actions": 0, "materials": 0, "images": 0, "objects": 0}
    for a in list(bpy.data.actions):
        if not a.name.startswith("UD_"):
            bpy.data.actions.remove(a)
            killed["actions"] += 1
    for m in list(bpy.data.materials):
        if m.name.startswith("zed_") or (m.users == 0 and m.name not in baseline["materials"]):
            bpy.data.materials.remove(m)
            killed["materials"] += 1
    for i in list(bpy.data.images):
        if i.name not in baseline["images"] and i.name != "Render Result":
            bpy.data.images.remove(i)
            killed["images"] += 1
    for o in list(bpy.data.objects):
        if o.name.startswith("zed_") or o.name.startswith("ZedRig_"):
            purge_object(o)
            killed["objects"] += 1
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for ar in list(bpy.data.armatures):
        if ar.users == 0:
            bpy.data.armatures.remove(ar)
    print("[sweep]", killed)
    assert all(a.name.startswith("UD_") for a in bpy.data.actions), \
        [a.name for a in bpy.data.actions if not a.name.startswith("UD_")]
    return killed


def main():
    recon_before = sha(Z.RECON_BLEND)
    human = os.path.join(Z.ROOT, "assets/models/units/human_empire/human_empire_units.blend")
    human_before = sha(human) if os.path.exists(human) else None

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    baseline = dict(
        objects=sorted(o.name for o in bpy.data.objects),
        materials=sorted(m.name for m in bpy.data.materials),
        images=sorted(i.name for i in bpy.data.images),
        actions=sorted(a.name for a in bpy.data.actions),
        # material slot lists of every PRE-EXISTING mesh -- slots live on the MESH,
        # and a stray `materials.append` on a shared datablock retextures a
        # neighbour's unit silently
        slots={o.name: [m.name if m else None for m in o.data.materials]
               for o in bpy.data.objects if o.type == 'MESH'},
        meshhash={o.name: L.vhash(o) for o in bpy.data.objects if o.type == 'MESH'},
    )
    print("[open] %s  %d objects, %d actions"
          % (Z.BLEND, len(baseline["objects"]), len(baseline["actions"])))

    # THE PACKED COPY IS WHAT RENDERS.  `paint_zombie_faces.py` has just rewritten
    # the sheet on disk; the datablock in here still holds the pre-run pixels.
    img = bpy.data.images["ud_units_sheet"]
    img.filepath = SHEET
    img.source = 'FILE'
    img.reload()
    img.pack()
    print("[sheet] reloaded + repacked %s (%d bytes on disk)"
          % (SHEET, os.path.getsize(SHEET)))

    report = {"blend": Z.BLEND, "sheet_bytes": os.path.getsize(SHEET),
              "recon_source": Z.RECON_BLEND, "figures": {}}
    for fig in Z.FIGURES:
        cfg = L.load_config(os.path.join(Z.CONFIG_DIR,
                                         "%d_%s.json" % (fig["num"], fig["name"])))
        build_figure(fig, cfg, report["figures"])

    report["swept"] = sweep(baseline)

    # ---- the house assertions ---------------------------------------------
    for name, slots in baseline["slots"].items():
        o = bpy.data.objects.get(name)
        assert o is not None, "pre-existing mesh %s vanished" % name
        now = [m.name if m else None for m in o.data.materials]
        assert now == slots, "%s material slots changed: %s -> %s" % (name, slots, now)
        assert L.vhash(o) == baseline["meshhash"][name], "%s geometry changed" % name
    assert sorted(a.name for a in bpy.data.actions) == baseline["actions"], \
        "the UD_* clip set changed"
    coll = [o.name for o in bpy.data.objects
            if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not coll, "name collisions: %s" % coll
    added = sorted(set(o.name for o in bpy.data.objects) - set(baseline["objects"]))
    print("[added] %d objects: %s" % (len(added), added))
    report["objects_before"] = len(baseline["objects"])
    report["objects_after"] = len(bpy.data.objects)
    report["objects_added"] = added

    # AN UNKEYED POSE IS VOLATILE -- zero every rig before the file is written.
    for a in bpy.data.objects:
        if a.type == 'ARMATURE':
            worst = max((pb.matrix_basis - Matrix.Identity(4)).median_scale
                        for pb in a.pose.bones)
            assert worst < 1e-9, "%s is posed (%.3g) at save time" % (a.name, worst)
            a.hide_viewport = True
    report["recon_sha_unchanged"] = sha(Z.RECON_BLEND) == recon_before
    assert report["recon_sha_unchanged"], "RECON SOURCE WAS MODIFIED"
    if human_before:
        assert sha(human) == human_before, "human blend was modified"

    if DRY:
        print("[dry] nothing saved")
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    report["blend_bytes"] = os.path.getsize(BLEND)
    print("[saved] %s  %.2f MB" % (BLEND, report["blend_bytes"] / 1e6))
    with open(os.path.join(Z.ROOT, "production", "undead_zombies_build.json"), "w") as f:
        json.dump(report, f, indent=1)


main()
