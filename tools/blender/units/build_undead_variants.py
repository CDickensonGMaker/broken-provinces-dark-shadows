"""Build the UNDEAD REGIMENT VARIANTS -- the rag-tag looks and the arrows.

    blender -b --factory-startup --python build_undead_variants.py -- [--solve] [--apply]

Dry run by default; `--apply` is the only thing that writes the blend.
`--solve` PRINTS the clearance corrections it measures for any NEW piece/body
pairing and does NOT save them -- they are pasted into `undead_ladder.py` by
hand, exactly as `arm_undead_depth.py` established, so a run is deterministic and
a later library rebuild FAILS THE GATE instead of being silently absorbed.

WHAT IT ADDS
------------
Eight variant object sets (`undead_ladder.VARIANTS`) and ONE arrow, built by
duplicate-edit and instanced nine times.  Zero new bodies, zero new rigs, zero
new weapons -- see `undead_ladder`'s docstring for why a variant may not own any
of those, and what that costs (no face-cell rotation).

THE ARROW, AND WHY IT IS NOT A CYLINDER
---------------------------------------
Caleb, 2026-08-04: *"stop making scripts ... just make a copy of one of the core
units and modify it"* -- no procedural geometry.  So the arrow is his own
`he_spearman_spear` duplicated, with faces DELETED and vertices MOVED and nothing
created:

  * the spear's 4-sided BLADE (4 side quads + 4 apex tris + its base quad) is
    kept and becomes the bodkin point and the tapering shaft -- a war arrow's
    point is exactly that, a slender square-section spike;
  * TWO of the shaft's ten side quads are kept -- measured to share no vertex,
    not assumed -- and become the crossed flights;
  * everything else is deleted.  18 tris, 17 verts, no n-gons, one mesh
    datablock shared by all nine instances.

Dimensions are the Mary Rose / Westminster war arrow, scaled to the protruding
stub of one that has been snapped: shaft 9 mm across (Westminster measures 10.7
under the socket, 7.6 at the nock), flights 117 mm long and 36 mm across (Mary
Rose goose fletching runs 185 mm), object length 450 mm of which 90 mm is buried,
so 360 mm stands out -- 8.8 px on a 44 px figure, which is a spike you can see
and not a second silhouette.

THE THREE THINGS THAT MUST NOT MOVE, and how each is watched
------------------------------------------------------------
  1. every BODY in the file -- fingerprint, vhash and uvhash recorded before and
     asserted after.  Dressing a man must not move a vertex.
  2. every hand-placed WEAPON basis.  Variants SHARE those datablocks, so a pass
     that touched one would move it on the signed unit too, silently.
  3. the two REBUILT HELMS (`ud_skel_t2_open_helm`, `ud_barrowward_crest_helm`).
     They are duplicate-and-edited geometry, not library imports, and variant `c`
     of each rung borrows them BY NAME.  Their mesh hash and their basis are
     recorded and asserted, because "borrow" must not become "re-import".
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402
import grip_law as GL                                                # noqa: E402
import undead_ladder as UL                                           # noqa: E402
import tone_armour_materials as TONE                                 # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
CFG_DIR = os.path.join(HERE, "configs")

#: the signed figures this pass is forbidden to move (arm_undead_depth.py's list)
FROZEN_VHASH = {"ud_skeleton_body": "9ac4ce3b", "ud_revenant_body": "642da34d"}

#: the rebuilt helms variants borrow by name.  Not library imports.
REBUILT_HELMS = ("ud_skel_t2_open_helm", "ud_barrowward_crest_helm")

ARROW_DONOR = "he_spearman_spear"
ARROW_MESH = "ud_arrow_mesh"
#: arrow geometry, metres.  Every number sourced in the module docstring.
A_LEN = 0.450
A_BURY = 0.090
A_HEAD_Z, A_HEAD_R = 0.055, 0.0080      # bodkin: widest ring 16 mm across
A_TAIL_R = 0.0045                       # 9 mm shaft
A_FLETCH_Z = (0.320, 0.437)             # 117 mm of flight
A_FLETCH_H = (0.006, 0.018)             # leading 12 mm across, trailing 36 mm

MIN_PROTRUSION_M = 0.30
SKULL_CLEAR_MM = 60.0
SKULL_Z = 1.59          # measured: the 30 skull polys run world z 1.597..1.783

SOLVE_FLOAT_CAP_MM = 55.0
SOLVE_MAX_PUSH_MM = 25.0
SOLVE_MAX_SCALE = 1.30


# ------------------------------------------------------------- materials ----

def ensure_clone(name, donor_name):
    """A new `arm_*` material with the DONOR's hue and nothing else of its own.

    Value is not set here -- `tone_armour_materials` owns every number and is run
    afterwards, so there is exactly one place a luminance can be written."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, False
    donor = bpy.data.materials.get(donor_name)
    assert donor is not None, "no hue donor %r in this blend" % donor_name
    m = donor.copy()
    m.name = name
    return m, True


# ----------------------------------------------------------------- arrow ----

def build_arrow_mesh():
    """ONE arrow, by duplicate-edit off his spear.  Returns the mesh datablock."""
    old = bpy.data.meshes.get(ARROW_MESH)
    if old is not None:
        for o in [o for o in bpy.data.objects if o.data is old]:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(old)

    donor = bpy.data.objects[ARROW_DONOR]
    before = (L.vhash(donor), L.fingerprint(donor))
    me = donor.data.copy()
    me.name = ARROW_MESH

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    zmax = max(v.co.z for v in bm.verts)
    # THE HEAD is every face all of whose verts sit above the shaft's top ring.
    # Measured off the donor rather than typed: its shaft ends at z 1.9500 and
    # the blade's own base ring sits at 1.9495, five ten-thousandths BELOW it, so
    # a hand-written threshold between them is exactly the kind of number that
    # silently picks up the wrong faces when the donor is re-exported.
    shaft_top = max(round(v.co.z, 4) for v in bm.verts if round(v.co.z, 4) < 1.96)
    # `len <= 4` is load-bearing: the shaft's TOP CAP is a 10-gon sitting at
    # exactly `shaft_top`, so a z-threshold alone picks it up as a tenth "blade"
    # face and the arrow arrives with an n-gon plate across its middle.
    head = [f for f in bm.faces
            if len(f.verts) <= 4 and min(v.co.z for v in f.verts) >= shaft_top - 0.002]
    assert len(head) == 9, "expected the spear's 9 blade faces, got %d" % len(head)

    # THE FLIGHTS come from two of the shaft's side quads that share NO vertex --
    # measured, because "opposite" on a 10-gon is a guess and two adjacent quads
    # would weld the flights into one bent sheet.
    sides = [f for f in bm.faces
             if len(f.verts) == 4 and f not in head
             and abs(min(v.co.z for v in f.verts)) < 1e-4]
    assert len(sides) >= 2, "no shaft side quads on the donor"
    a = sides[0]
    b = next((f for f in sides[1:] if not (set(f.verts) & set(a.verts))), None)
    assert b is not None, "every shaft quad shares a vertex with the first"
    keep = set(head) | {a, b}

    # CLASSIFY BEFORE DELETING, by exact donor z-level, and prove the two sets
    # are disjoint.  The blade's base ring sits at 1.94950 and the shaft's top
    # ring at 1.95000 -- half a millimetre apart -- so "everything above the
    # shaft" caught four flight vertices as blade vertices and the first run
    # measured 4/8 rings.  Five decimal places separate them; a threshold does
    # not.
    head_z = sorted({round(v.co.z, 5) for f in head for v in f.verts})
    fletch_z = sorted({round(v.co.z, 5) for f in (a, b) for v in f.verts})
    assert len(head_z) == 3, "blade has %d z-levels, expected 3" % len(head_z)
    assert not (set(head_z) & set(fletch_z)), \
        "blade and flight z-levels collide: %s vs %s" % (head_z, fletch_z)

    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES')
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # ---- move the blade into an arrow -------------------------------------
    lvl = {z: [v for v in bm.verts if abs(round(v.co.z, 5) - z) < 1e-6] for z in head_z}
    ring_base, ring_mid, apex_l = lvl[head_z[0]], lvl[head_z[1]], lvl[head_z[2]]
    assert len(ring_mid) == 4 and len(ring_base) == 4 and len(apex_l) == 1, \
        "blade rings measured %d/%d/%d, expected 4/4/1" \
        % (len(ring_base), len(ring_mid), len(apex_l))
    apex = apex_l[0]

    def radial(v, r, z):
        d = Vector((v.co.x, v.co.y)).normalized()
        v.co = Vector((d.x * r, d.y * r, z))

    apex.co = Vector((0.0, 0.0, 0.0))                 # the TIP is the origin
    for v in ring_mid:
        radial(v, A_HEAD_R, A_HEAD_Z)
    for v in ring_base:
        radial(v, A_TAIL_R, A_LEN)

    # ---- and the two shaft quads into crossed flights ----------------------
    z0, z1 = A_FLETCH_Z
    hl, ht = A_FLETCH_H
    flights = [f for f in bm.faces
               if all(round(v.co.z, 5) in set(fletch_z) for v in f.verts)]
    assert len(flights) == 2, "kept %d flight quads, expected 2" % len(flights)
    for f, axis in ((flights[0], 0), (flights[1], 1)):
        corners = [(-hl, z0), (hl, z0), (ht, z1), (-ht, z1)]
        for v, (s, z) in zip(list(f.verts), corners):
            v.co = Vector((s, 0.0, z)) if axis == 0 else Vector((0.0, s, z))

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()

    assert (L.vhash(donor), L.fingerprint(donor)) == before, \
        "the arrow build edited HIS SPEAR -- the donor is read-only"
    ngons = [p.index for p in me.polygons if len(p.vertices) > 4]
    assert not ngons, "arrow has n-gons: %s" % ngons
    loose = [v.index for v in me.vertices
             if not any(v.index in p.vertices for p in me.polygons)]
    assert not loose, "arrow has loose verts: %s" % loose

    me.materials.clear()
    me.materials.append(bpy.data.materials["arm_rust_dark"])
    me.materials.append(bpy.data.materials["arm_fletch"])
    # flights are the only polys reaching the flight half-span; classify by
    # MEASUREMENT, not by remembering an index.
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        flat = (max(abs(v.x) for v in vs) >= ht - 1e-6
                or max(abs(v.y) for v in vs) >= ht - 1e-6)
        p.material_index = 1 if flat else 0
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    nfl = sum(1 for p in me.polygons if p.material_index == 1)
    print("[arrow] %s  %d verts / %d polys / %d tris  (%d flight quads)  "
          "L %.3f m  shaft %.1f mm  flights %.0f x %.0f mm"
          % (ARROW_MESH, len(me.vertices), len(me.polygons), tris, nfl,
             max(d for d in _dims(me)), A_TAIL_R * 2000, (z1 - z0) * 1000, ht * 2000))
    assert tris == 18, "arrow tri count drifted: %d" % tris
    return me


def _dims(me):
    out = []
    for ax in range(3):
        vals = [v.co[ax] for v in me.vertices]
        out.append(max(vals) - min(vals))
    return out


def nearest_bone(arm, p_world):
    """Bone whose head-tail SEGMENT is nearest a world point.  Reported for every
    arrow; it is the parenting rule for an arrow in the BODY."""
    best, bd = None, 1e9
    for b in arm.data.bones:
        h = arm.matrix_world @ b.head_local
        t = arm.matrix_world @ b.tail_local
        d = t - h
        if d.length < 1e-9:
            q = h
        else:
            u = max(0.0, min(1.0, (p_world - h).dot(d) / d.length_squared))
            q = h + d * u
        dist = (p_world - q).length
        if dist < bd:
            best, bd = b.name, dist
    return best, bd * 1000.0


def dominant_bone(body, arm, p_world):
    """The bone the SKIN at this point actually follows -- argmax vertex weight.

    THE NEAREST BONE IS THE WRONG LAW ON A DEFORMING SURFACE and the clip
    verifier proved it.  `ud_skel_t2c_arrow_1` entered the right shoulder 79.3 mm
    deep; the nearest bone to that point is `RightShoulder`, so it was parented
    there, and at the top of `HE_sword_attack` -- where the ARM swings and the
    clavicle barely moves -- it stood 4.1 mm out of a man it was 79 mm inside at
    rest.  Nearest is a GEOMETRIC fact about the rest pose; dominant weight is a
    KINEMATIC fact about what the skin does, and a decoration stuck in skin must
    follow the skin.  Measured off the closest face's own loop weights.

    AND IT IS A FIELD, NOT A POINT.  Parenting to the ENTRY's dominant bone and
    then burying the tip 90 mm made it worse, not better (4.1 mm out became
    44.4 mm out): 90 mm in from an outer shoulder is halfway across a chest, and
    the surface nearest the TIP is governed by `Spine2`, which does not move with
    the arm.  So `measured_bury` walks inward and STOPS where this function's
    answer changes -- the buried length is kept inside one bone's region, and
    then a rigid parent is exactly right for the whole of it.
    """
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    TW = ev.matrix_world
    ok, loc, _nrm, idx = ev.closest_point_on_mesh(TW.inverted() @ p_world)
    assert ok, "closest_point_on_mesh failed on %s" % body.name
    me = body.data
    vids = list(me.polygons[idx].vertices)
    acc = {}
    for vi in vids:
        for g in me.vertices[vi].groups:
            nm = body.vertex_groups[g.group].name
            if nm in arm.data.bones:
                acc[nm] = acc.get(nm, 0.0) + g.weight
    assert acc, "no bone weights on the face nearest %s" % list(p_world)
    top = max(acc.items(), key=lambda kv: kv[1])
    return top[0], top[1] / sum(acc.values())


def surface_hit(target, seed_world):
    """Entry point and outward normal, READ off the target's evaluated surface."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    TW = ev.matrix_world
    NM = TW.to_3x3().inverted().transposed()
    ok, loc, nrm, _ = ev.closest_point_on_mesh(TW.inverted() @ seed_world)
    assert ok, "closest_point_on_mesh failed on %s" % target.name
    return TW @ loc, (NM @ nrm).normalized()


def signed_clearance_mm(target, p_world):
    """+ outside, - inside, by the TARGET's own surface normal."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    TW = ev.matrix_world
    NM = TW.to_3x3().inverted().transposed()
    ok, loc, nrm, _ = ev.closest_point_on_mesh(TW.inverted() @ p_world)
    if not ok:
        return None
    d = p_world - (TW @ loc)
    return d.dot((NM @ nrm).normalized()) * 1000.0


def tilt_direction(n, yaw_deg, pitch_deg):
    """The measured normal, yawed about world UP then pitched TOWARD it.

    +pitch raises the TAIL, i.e. the shaft came down from above.  That is what
    plunging fire does and it is why arrows stand out of a shield face at an
    angle rather than square to it."""
    up = Vector((0, 0, 1))
    d = (Matrix.Rotation(math.radians(yaw_deg), 3, 'Z') @ n).normalized()
    ax = d.cross(up)
    if ax.length > 1e-6:
        d = (Matrix.Rotation(math.radians(pitch_deg), 3, ax.normalized()) @ d).normalized()
    return d


def measured_bury(target, P, D, same_region=None):
    """How deep the tip may go and still be INSIDE, measured on this geometry.

    NOT a design number -- a fit.  The default 90 mm is right for a torso and
    wrong for a 12 mm shield board, and a shell whose far side is hollow would put
    the "buried" tip in fresh air with the signed test reporting it OUTSIDE.

    Walk inward in 2 mm steps and take THE DEEPEST POINT, not a fraction of the
    run.  The first version took 60 % of the run and the clip verifier convicted
    it: `ud_bward_c_arrow_3` sat 6.3 mm inside a thigh at rest and stood 18.5 mm
    OUT of it by mid-stride, because a rigidly bone-parented decoration does not
    deform with the limb it is stuck in and 6 mm of margin is less than a walk
    cycle moves the surface.  Deepest-point maximises that margin, which is the
    only quantity that matters here."""
    run, best_t, best_c = 0.0, 0.0, 0.0
    for i in range(1, 61):                       # up to 120 mm
        t = i * 0.002
        p = P - D * t
        c = signed_clearance_mm(target, p)
        if c is None or c >= 0.0:
            break
        if same_region is not None and not same_region(p):
            break                                # left the parent bone's region
        run = t
        if c < best_c:
            best_c, best_t = c, t
    return max(0.008, min(A_BURY, best_t)), run


def plant_arrow(name, mesh, arm, target, body, spec, skull_pts, solve=False):
    seed = (arm.matrix_world @ arm.data.bones[spec["anchor"][0]].head_local
            + Vector(spec["anchor"][1]))
    P, N = surface_hit(target, seed)
    D = tilt_direction(N, spec["tilt"][0], spec["tilt"][1])
    nb, nbd = nearest_bone(arm, P)
    db, dbw = dominant_bone(body, arm, P)
    # a plate is rigid and has no weight field; a BODY does, and the buried run
    # must stay inside the entry bone's region -- see `dominant_bone`.
    region = None if (target.parent_type == 'BONE' and target.parent_bone)         else (lambda p: dominant_bone(body, arm, p)[0] == db)
    bury, run = measured_bury(target, P, D, region)

    # WHICH BONE, decided by what the arrow is stuck IN.  Under `--solve` the
    # measured answer is USED and printed for pasting; otherwise the table's
    # answer is used and asserted equal to the measurement, so a shipped build is
    # deterministic and a change in the body or the library FAILS rather than
    # being quietly absorbed.
    want = (target.parent_bone if (target.parent_type == 'BONE' and target.parent_bone)
            else db)
    bone = want if solve else spec["bone"]

    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    W = (Matrix.Translation(P - D * bury)
         @ D.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    L.bone_parent_by_matrix(o, arm, bone, W)
    o.select_set(False)
    bpy.context.view_layer.update()

    tip = o.matrix_world @ Vector((0, 0, 0))
    tail = o.matrix_world @ Vector((0, 0, A_LEN))
    tip_mm = signed_clearance_mm(target, tip)
    prot = (tail - P).length

    # NEVER THROUGH THE FACE CELLS.  Both the vertices AND 21 samples down the
    # shaft, because a 17-vertex stick can straddle a skull with every vertex
    # clear of it.
    pts = [o.matrix_world @ v.co for v in mesh.vertices]
    pts += [tip + (tail - tip) * (i / 20.0) for i in range(21)]
    skull_mm = min(min((p - s).length for s in skull_pts) for p in pts) * 1000.0

    row = dict(name=name, bone=bone, target=target.name,
               entry=[round(c, 4) for c in P], dir=[round(c, 3) for c in D],
               tip_mm=tip_mm, protrusion_m=prot, skull_mm=skull_mm,
               bury_mm=bury * 1000.0, run_mm=run * 1000.0,
               nearest_bone=nb, nearest_mm=nbd, weight_bone=db, weight_frac=dbw)
    # A DEFORMING target needs MARGIN, a rigid one does not.  An arrow parented to
    # a bone is rigid; a body is not, and `verify_undead_variants.py` proved 6.3 mm
    # of rest margin becomes 18.5 mm OUTSIDE by mid-stride.  A plate on the same
    # bone as its arrow cannot move relative to it at all, so 4 mm there is exact.
    deforms = any(m.type == 'ARMATURE' for m in target.modifiers)
    floor = -12.0 if deforms else -0.5
    assert tip_mm is not None and tip_mm <= floor, (
        "%s: tip sits %.1f mm from the %s surface, needs %.1f mm INSIDE (%s target)"
        % (name, tip_mm or 0.0, target.name, -floor,
           "deforming" if deforms else "rigid"))
    assert prot >= MIN_PROTRUSION_M, (
        "%s protrudes only %.0f mm, floor %.0f" % (name, prot * 1e3, MIN_PROTRUSION_M * 1e3))
    assert skull_mm >= SKULL_CLEAR_MM, (
        "%s passes %.1f mm from the skull -- 'never through the face cells', floor %.0f mm"
        % (name, skull_mm, SKULL_CLEAR_MM))

    # THE PARENTING RULE, ASSERTED.  Two cases, and the difference matters:
    #   * an arrow standing in a PLATE takes THAT PLATE's bone, so the two are
    #     rigid to each other and the arrow cannot shear out of the shield it is
    #     stuck in halfway through a swing.  `ud_bward_c_arrow_1` proves this is
    #     not decoration: its NEAREST bone is LeftArm, its shield hangs off
    #     LeftForeArm, and following "nearest" would have shorn it;
    #   * an arrow in the BODY takes the bone THE SKIN THERE FOLLOWS -- see
    #     `dominant_bone`, and the shoulder arrow that popped 4.1 mm out at the
    #     top of a swing because it was parented to the nearest bone instead.
    if not solve:
        assert spec["bone"] == want, (
            "%s: the table says %s, the measurement says %s.  %s  The measurement "
            "wins -- change the table."
            % (name, spec["bone"], want,
               ("It stands in %s, which hangs off %s." % (target.name, want))
               if (target.parent_type == 'BONE' and target.parent_bone) else
               ("It is in the BODY; skin there follows %s with %.0f%% of the face's "
                "weight, while the nearest bone is %s at %.0f mm."
                % (db, dbw * 100, nb, nbd))))
    return o, row


# ----------------------------------------------------------------- solve ----

def place_piece(o, arm, bone, oversize=1.0, push=None, drop_mm=0.0):
    """`arm_undead_depth.place_armour_piece`, unchanged in behaviour and quoted
    here rather than imported because that module runs a build at import time."""
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.data.bones[bone].head_local
    s = Vector((oversize,) * 3) if isinstance(oversize, (int, float)) else Vector(oversize)
    world = Matrix.Translation(head)
    if tuple(s) != (1.0, 1.0, 1.0):
        world = world @ Matrix.Diagonal(s.to_4d())
    L.bone_parent_by_matrix(o, arm, bone, world)
    if drop_mm:
        bpy.context.view_layer.update()
        L.bone_parent_by_matrix(o, arm, bone,
                                Matrix.Translation(Vector((0, 0, -drop_mm / 1000.0)))
                                @ o.matrix_world)
    if push:
        bpy.context.view_layer.update()
        nrm = _body_outward_normal(o, push["body"])
        if nrm.length > 1e-9:
            L.bone_parent_by_matrix(o, arm, bone,
                                    Matrix.Translation(nrm * (push["mm"] / 1000.0))
                                    @ o.matrix_world)


def _body_outward_normal(obj, body):
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BW, BWI = bev.matrix_world, bev.matrix_world.inverted()
    NM = BW.to_3x3().inverted().transposed()
    acc, n = Vector((0, 0, 0)), 0
    for v in obj.data.vertices:
        wp = obj.matrix_world @ v.co
        ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not ok or (wp - (BW @ loc)).length > L.ARMOUR_PROXIMITY_M:
            continue
        acc += (NM @ nrm).normalized()
        n += 1
    return (acc / n).normalized() if n and acc.length > 1e-9 else Vector((0, 0, 0))


def solve_fit(o, arm, body, rec, oversize, push):
    """Smallest push, then smallest XY scale, that clears the body.  MEASURED."""
    cap = 1e9 if rec.get("oversized") else SOLVE_FLOAT_CAP_MM
    p = push
    while p <= SOLVE_MAX_PUSH_MM + 1e-9:
        place_piece(o, arm, rec["bone"], oversize,
                    push={"body": body, "mm": p} if p else None)
        f = L.armour_fit(o, body)
        if f["inside"] == 0 and f["worst_out_mm"] <= cap and f["near"] == f["verts"]:
            return ("push_mm", p), f
        p = round(p + 0.5, 2)
    sx = oversize if isinstance(oversize, (int, float)) else oversize[0]
    sz = 1.0 if isinstance(oversize, (int, float)) else oversize[2]
    while sx <= SOLVE_MAX_SCALE + 1e-9:
        s = [round(sx, 3), round(sx, 3), sz]
        place_piece(o, arm, rec["bone"], s)
        f = L.armour_fit(o, body)
        if f["inside"] == 0 and f["worst_out_mm"] <= cap and f["near"] == f["verts"]:
            return ("oversize", s), f
        sx = round(sx + 0.005, 3)
    place_piece(o, arm, rec["bone"], oversize,
                push={"body": body, "mm": push} if push else None)
    return (None, None), L.armour_fit(o, body)


# ------------------------------------------------------------------ main ----

def main(apply, solve):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0

    cfg_files = {}
    n = UL.FIRST_CFG_NO
    for v in UL.VARIANTS:
        cfg_files[v["name"]] = "%d_%s.json" % (n, v["name"])
        n += 1
    cfgs = []
    for v in UL.VARIANTS:
        p = os.path.join(CFG_DIR, cfg_files[v["name"]])
        assert os.path.exists(p), ("%s missing -- run `python undead_ladder.py --write`"
                                   % p)
        cfgs.append(L.load_config(p, ROOT))

    # ---- 0. preconditions ---------------------------------------------------
    posed = []
    for o in bpy.data.objects:
        if o.type != 'ARMATURE':
            continue
        if o.animation_data and o.animation_data.action:
            posed.append((o.name, "action " + o.animation_data.action.name))
            continue
        for pb in o.pose.bones:
            if (pb.matrix_basis - Matrix.Identity(4)).median_scale > 1e-6:
                posed.append((o.name, "pose bone " + pb.name))
                break
    assert not posed, ("rigs are not at rest -- every standoff and every arrow entry "
                       "below would be measured against a man mid-stride: %s" % posed)
    print("[rest] all %d rigs at rest"
          % sum(1 for o in bpy.data.objects if o.type == 'ARMATURE'))

    for k, donor in UL.CLONE_OF.items():
        assert k in TONE.TARGET_L, (
            "%s has no value in tone_armour_materials.TARGET_L -- that module is the "
            "canonical home for these numbers and a material without one would keep "
            "whatever its hue donor happened to be at" % k)

    bodies = [o.name for o in bpy.data.objects
              if o.type == 'MESH' and o.name.endswith("_body")]
    before = {b: (L.fingerprint(bpy.data.objects[b]), L.vhash(bpy.data.objects[b]),
                  L.uvhash(bpy.data.objects[b])) for b in bodies}
    for k, v in FROZEN_VHASH.items():
        assert before[k][1] == v, ("%s arrived at vhash %s, expected the signed %s -- "
                                   "the file changed underneath this script"
                                   % (k, before[k][1], v))
    print("[baseline] %d bodies fingerprinted; signed hashes confirmed %s"
          % (len(before), {k: before[k][1] for k in FROZEN_VHASH}))

    weapons_before = {}
    for c in cfgs:
        for g in list(c.get("gear_import", [])) + list(c.get("gear", [])):
            o = bpy.data.objects.get(g["name"])
            if o is not None:
                weapons_before[g["name"]] = (o.matrix_basis.copy(), o.parent_bone)
    print("[baseline] %d shared weapon grips recorded" % len(weapons_before))

    helms_before = {}
    for h in REBUILT_HELMS:
        o = bpy.data.objects.get(h)
        assert o is not None, ("%s is missing -- variant c borrows it by name.  Run "
                               "redesign_race_helms.py first." % h)
        helms_before[h] = (L.vhash(o), L.fingerprint(o), o.matrix_basis.copy(),
                           o.parent_bone)
    print("[baseline] %d rebuilt helms recorded (borrowed, never re-imported)"
          % len(helms_before))

    GL.require_variant_inheritance(cfgs)
    print("[grip law] %d variant configs pass require_variant_inheritance "
          "(no variant owns a weapon object or a grip block)" % len(cfgs))

    # ---- 1. the palette -----------------------------------------------------
    made = []
    for name, donor in UL.CLONE_OF.items():
        m, isnew = ensure_clone(name, donor)
        if name == "arm_fletch":
            # DOUBLE-SIDED, and only this one.  Two crossed single-sided quads
            # lose BOTH flights over a quarter of the eight sprite facings --
            # that is a backface-cull fact, not an opinion -- and making
            # `arm_rag` double-sided to fix it would make every grave-cloth
            # piece on the race double-sided too.
            m.use_backface_culling = False
        made.append((name, donor, isnew))
    for name, donor, isnew in made:
        print("[palette] %-15s %-8s hue <- %-16s target L %.1f"
              % (name, "created" if isnew else "reused", donor, TONE.TARGET_L[name]))

    # ---- 2. re-runnability --------------------------------------------------
    gone = []
    for v, c in zip(UL.VARIANTS, cfgs):
        names = [nm for nm, _ in L.armour_pieces(c)]
        names += ["%s_%s" % (v["prefix"], a["suffix"]) for a in v.get("arrows", [])]
        for nm in names:
            o = bpy.data.objects.get(nm)
            if o is None:
                continue
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and d.users == 0 and d.name != ARROW_MESH:
                bpy.data.meshes.remove(d)
            gone.append(nm)
    if gone:
        print("[rerun] removed %d objects from a prior run" % len(gone))

    # ---- 3. the arrow -------------------------------------------------------
    arrow_mesh = build_arrow_mesh()

    # skull points, taken ONCE at rest, for the face-clearance assertion
    skulls = {}
    for c in cfgs:
        b = bpy.data.objects[c["body"]]
        if b.name in skulls:
            continue
        skulls[b.name] = [b.matrix_world @ v.co for v in b.data.vertices
                          if (b.matrix_world @ v.co).z >= SKULL_Z]
    print("[skull] face-clearance datum: %s"
          % {k: len(v) for k, v in skulls.items()})

    # ---- 4. the variants ----------------------------------------------------
    fits, arrow_rows, solved, totals = [], [], {}, {}
    for v, c in zip(UL.VARIANTS, cfgs):
        arm = bpy.data.objects[c["armature"]]
        body = bpy.data.objects[c["body"]]
        blk = c["armour"]
        over, pushes = blk.get("oversize", {}), blk.get("push_mm", {})
        drops = blk.get("drop_mm", {})
        print("[variant] %-26s %-3s t%d  %d pieces on %s"
              % (c["name"], v["rung"] + v["letter"], blk["tier"],
                 len(L.armour_pieces(c)), c["armature"]))
        for name, rec in L.armour_pieces(c):
            o = L.import_gear(os.path.join(L.ARMOUR_ROOT,
                                           rec["glb"].replace("/", os.sep)),
                              name, verbose=False)
            s = over.get(rec["piece"], 1.0)
            p = pushes.get(rec["piece"], 0.0)
            dz = drops.get(rec["piece"], 0.0)
            place_piece(o, arm, rec["bone"], s,
                        push={"body": body, "mm": p} if p else None, drop_mm=dz)
            fit = L.armour_fit(o, body)
            if solve and (fit["inside"] or fit["worst_out_mm"] > SOLVE_FLOAT_CAP_MM
                          and not rec.get("oversized")):
                (lever, val), fit2 = solve_fit(o, arm, body, rec, s, p)
                if lever:
                    solved.setdefault(c["name"], {}).setdefault(lever, {})[rec["piece"]] = val
                    print("   [solve] %-28s %s -> %s   inside %d -> %d  standoff "
                          "%.1f -> %.1f mm" % (name, lever, val, fit["inside"],
                                               fit2["inside"], fit["worst_out_mm"],
                                               fit2["worst_out_mm"]))
                    fit = fit2
                else:
                    print("   [solve] %-28s NO LEVER REACHES IT  inside %d  standoff "
                          "%.1f mm" % (name, fit["inside"], fit["worst_out_mm"]))
            want = blk.get("materials", {}).get(rec["piece"])
            if want:
                m = bpy.data.materials.get(want)
                assert m is not None, "%s: no material %r in this blend" % (name, want)
                o.data.materials.clear()
                o.data.materials.append(m)
            fits.append((c["name"], name, rec, fit))
            print("   %-30s %3d tris %-13s %-24s inside %d/%d  standoff %6.1f mm  %s"
                  % (name, rec["tris"], rec["bone"].split(":")[-1],
                     ("x%s" % (round(s, 3) if isinstance(s, float) else s))
                     + ("" if not p else " push %.1f" % p)
                     + ("" if not dz else " drop %.1f" % dz),
                     fit["inside"], fit["near"], fit["worst_out_mm"], want or "-"))
        for a in c.get("arrows", []):
            tgt = body if a["target"] == "BODY" else bpy.data.objects[a["target"]]
            o, row = plant_arrow(a["name"], arrow_mesh, arm, tgt, body, a,
                                 skulls[body.name], solve=solve)
            arrow_rows.append((c["name"], row))
            print("   %-30s ARROW on %-13s in %-26s bury %4.1f/%4.1f mm  tip %5.1f mm "
                  "IN, %.0f mm proud, skull %5.1f mm  (skin follows %s %.0f%%; "
                  "nearest bone %s @ %.0f mm)"
                  % (a["name"], row["bone"].split(":")[-1], row["target"],
                     row["bury_mm"], row["run_mm"], -row["tip_mm"],
                     row["protrusion_m"] * 1000, row["skull_mm"],
                     row["weight_bone"].split(":")[-1], row["weight_frac"] * 100,
                     row["nearest_bone"].split(":")[-1], row["nearest_mm"]))

    if solve and solved:
        print("[solve] paste these into undead_ladder.VARIANTS:")
        print(json.dumps(solved, indent=1))

    # ---- 5. the value pass, absolute and therefore idempotent ---------------
    rows = []
    for name in sorted(set(UL.CLONE_OF) | {"arm_rust_shell", "arm_bone",
                                           "arm_bone_grey", "arm_rag",
                                           "arm_linen_pale", "arm_verdigris"}):
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        bsdf = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        inp = bsdf.inputs["Base Color"]
        assert not inp.is_linked, "%s: Base Color is LINKED, default_value is inert" % name
        rgb = list(inp.default_value[:3])
        b = TONE.srgb_lum(rgb)
        k = TONE.solve_scale(rgb, TONE.TARGET_L[name])
        new = [min(1.0, ch * k) for ch in rgb]
        inp.default_value = (*new, 1.0)
        m.diffuse_color = (*new, 1.0)
        rows.append((name, m.users, b, TONE.srgb_lum(new), TONE.TARGET_L[name]))
    print("[tone] %-16s %3s %9s %8s %8s" % ("material", "use", "L before", "L after", "target"))
    for nm, u, b, aft, t in rows:
        print("       %-16s %3d %9.1f %8.1f %8.1f" % (nm, u, b, aft, t))
        assert abs(aft - t) < 0.6, "%s landed at %.1f, wanted %.1f" % (nm, aft, t)

    for m in list(bpy.data.materials):
        if m.name.startswith("arm_") and m.users == 0:
            print("[tone] purged unused %s" % m.name)
            bpy.data.materials.remove(m)

    # ---- 6. NOTHING SIGNED MOVED -------------------------------------------
    moved = []
    for nm, (fp, vh, uh) in before.items():
        o = bpy.data.objects[nm]
        if (L.fingerprint(o), L.vhash(o), L.uvhash(o)) != (fp, vh, uh):
            moved.append(nm)
    assert not moved, "this pass changed an existing BODY: %s" % moved
    print("[assert] all %d pre-existing bodies bit-identical" % len(before))

    gm = []
    for nm, (mb, pb) in weapons_before.items():
        o = bpy.data.objects.get(nm)
        if o is None:
            gm.append((nm, "DELETED"))
            continue
        d = (o.matrix_basis.translation - mb.translation).length * 1000.0
        if d > 1e-9 or o.parent_bone != pb:
            gm.append((nm, "moved %.9f mm, bone %s -> %s" % (d, pb, o.parent_bone)))
    assert not gm, ("this pass MOVED a hand-placed weapon, and variants SHARE those "
                    "datablocks, so it moved on the signed unit too: %s" % gm)
    print("[assert] all %d shared weapon grips bit-identical (his hand)"
          % len(weapons_before))
    gok, grows = GL.verify_objects(set(weapons_before))
    for label, good, note in grows:
        print("   [%s] %-34s %s" % ("ok " if good else "FAIL", label, note))
    assert gok, "weapon grips drifted from WEAPON_GRIPS_MANIFEST.json"

    hm = []
    for nm, (vh, fp, mb, pb) in helms_before.items():
        o = bpy.data.objects.get(nm)
        if o is None:
            hm.append((nm, "DELETED"))
            continue
        if (L.vhash(o), L.fingerprint(o)) != (vh, fp):
            hm.append((nm, "GEOMETRY changed -- a borrow became a re-import"))
        elif (o.matrix_basis.translation - mb.translation).length > 1e-9 \
                or o.parent_bone != pb:
            hm.append((nm, "moved"))
    assert not hm, "a rebuilt helm was disturbed: %s" % hm
    print("[assert] both rebuilt helms bit-identical (borrowed by name, not rebuilt)")

    stray = [o.name for o in bpy.data.objects
             if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not stray, "name collisions created: %s" % stray

    # ---- 7. gates -----------------------------------------------------------
    allok = True
    for c in cfgs:
        print("--- gates: %s" % c["name"])
        ok, grows = L.run_gates(c)
        allok &= ok
        keep = ({c["body"]} | {g["name"] for g in c.get("gear_import", [])}
                | {nm for nm, _ in L.armour_pieces(c)} | set(c.get("extra_meshes", [])))
        t = sum(sum(len(p.vertices) - 2 for p in bpy.data.objects[nm].data.polygons)
                for nm in keep if nm in bpy.data.objects)
        totals[c["name"]] = (t, len(keep), sum(1 for r in grows if r[1]), len(grows))
        print("    %s: %s (%d/%d checks)  WHOLE FIGURE %d tris across %d meshes"
              % (c["name"], "PASS" if ok else "FAIL",
                 sum(1 for r in grows if r[1]), len(grows), t, len(keep)))
    assert allok, "gates FAILED -- refusing to save"

    dropped = []
    for img in list(bpy.data.images):
        base = img.name.rsplit(".", 1)[0]
        if (img.name[-4:-3] == "." and img.name[-3:].isdigit()
                and img.users == 0 and base in bpy.data.images):
            dropped.append(img.name)
            bpy.data.images.remove(img)
    if dropped:
        print("[purge] orphaned duplicate image datablocks removed: %s" % dropped)

    print("--- embedded images (texture budget law)")
    for i in sorted(bpy.data.images, key=lambda x: x.name):
        if i.packed_file is None:
            continue
        mb = i.packed_file.size / 1024 / 1024
        print("  %s  %-26s %-12s %9d B  %.3f MB%s"
              % ("OVER" if mb > 1.0 else "    ", i.name, str(tuple(i.size)),
                 i.packed_file.size, mb,
                 "   <- pre-existing legacy sheet, KEPT (fossil law)"
                 if "legacy" in i.name else ""))

    print("=== TRI REGISTER")
    for nm, (t, k, p, q) in totals.items():
        print("    %-28s %4d tris  %d meshes  %d/%d gates" % (nm, t, k, p, q))

    print("=== ARROWS  %d planted" % len(arrow_rows))
    for cname, r in arrow_rows:
        print("    %-28s %-26s on %-14s tip %6.1f mm in, %3.0f mm proud, "
              "skull %5.1f mm" % (cname, r["name"], r["bone"].split(":")[-1],
                                  -r["tip_mm"], r["protrusion_m"] * 1000, r["skull_mm"]))

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        b1 = BLEND + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print("=== saved", BLEND)
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv, "--solve" in argv))
