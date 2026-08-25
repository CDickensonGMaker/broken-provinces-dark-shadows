"""THE PALM FRAME -- the datum a cross-race weapon grip must be transferred in.

CALEB'S RULING 2026-08-24 (verbatim)
------------------------------------
    "i feel like the weapons arent in the same spots as i had orignally placed
     in the humans hands."

He was right, and the cause is measurable.  Until this module the transfer datum
was the HAND BONE: a signed unit's `matrix_basis` was copied verbatim (rung 1) or
its quaternion copied and only the translation re-solved (rung 2), both of which
are expressed in the bone-parent frame.  That is only valid when the bone sits in
the hand MESH the same way on both figures -- and on the horde bodies it does
not, because the hunch was baked with `armature_apply` and the width treatment
moved hand vertices afterwards:

    figure    bone MIDPOINT -> hand-mesh CENTROID     palm axes vs bone axes
    human            23.93 mm                          (the reference)
    goblin           16.75 mm  = 23.93 x 0.70 EXACT    identical to the human
    lizard           23.93 mm  = identical             identical
    skeleton         23.93 mm  = identical             identical
    tegnar           32.41 mm  = 23.93 x 1.3547 EXACT  identical
    ORC              50.48 mm  <- 2.11x, NOT the scale  12.5 deg on the normal

So the bone frame is a valid datum for four of the five races and INVALID for the
orc, and nothing in the old tooling could tell the difference, because it never
looked at the hand.  His placements were authored against the hand he can SEE.

    origin  = palm centroid   (mean of the verts the hand bone owns, w >= 0.5)
    L       = 1st principal axis  (wrist -> knuckles; the longest extent)
    W       = 2nd principal axis  (across the knuckles)
    N       = 3rd principal axis  (palm normal; the thinnest extent)

Directions come from the mesh alone.  The bone is used for ONE thing -- resolving
the sign of each eigenvector, a +/- choice that a 9-12 deg bone error cannot get
wrong.

THE LAW THIS ESTABLISHES.  A grip transfers in the PALM frame.  The bone frame is
a shortcut that is only legal once `palm_matches_bone()` has PROVED the
bone-to-mesh relationship is the same on both figures; `grip_law.py` rung 1 and
rung 2 both silently assumed it.
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion


# --------------------------------------------------------------- frame ------

def pose_is_identity(arm, tol=1e-6):
    """A grip is a rest-pose datum.  Measuring one on a posed rig reads the pose."""
    bad = []
    for pb in arm.pose.bones:
        d = pb.matrix_basis - Matrix.Identity(4)
        m = max(abs(d[r][c]) for r in range(4) for c in range(4))
        if m > tol:
            bad.append((pb.name, m))
    return (not bad), bad


def bone_verts(body, bone_name, w_min=0.5):
    vg = body.vertex_groups.get(bone_name)
    if vg is None:
        raise RuntimeError("%s has no vertex group %s" % (body.name, bone_name))
    gi = vg.index
    out = []
    for v in body.data.vertices:
        for g in v.groups:
            if g.group == gi and g.weight >= w_min:
                out.append(v.index)
                break
    if len(out) < 4:
        raise RuntimeError("%s: only %d verts on %s -- a frame needs a cloud"
                           % (body.name, len(out), bone_name))
    return out


def _jacobi_eigen(A):
    """Symmetric 3x3 -> [(eigenvalue, eigenvector)] descending.  numpy is not a
    dependency of a Blender-embedded script and mathutils has no eigensolver."""
    V = Matrix.Identity(3)
    A = A.copy()
    for _ in range(64):
        off = sum(A[i][j] ** 2 for i in range(3) for j in range(3) if i != j)
        if off < 1e-24:
            break
        p, q, best = 0, 1, -1.0
        for i in range(3):
            for j in range(i + 1, 3):
                if abs(A[i][j]) > best:
                    best, p, q = abs(A[i][j]), i, j
        th = (math.pi / 4.0 if A[p][p] == A[q][q]
              else 0.5 * math.atan2(2.0 * A[p][q], A[p][p] - A[q][q]))
        c, s = math.cos(th), math.sin(th)
        J = Matrix.Identity(3)
        J[p][p] = c; J[q][q] = c; J[p][q] = -s; J[q][p] = s
        A = J.transposed() @ A @ J
        V = V @ J
    e = [(A[i][i], Vector((V[0][i], V[1][i], V[2][i])).normalized()) for i in range(3)]
    e.sort(key=lambda x: -x[0])
    return e


def palm_frame(body, arm, bone_name, w_min=0.5):
    """(centroid, 3x3 rotation with columns [W, L, N], diagnostics)."""
    idx = bone_verts(body, bone_name, w_min)
    mw = body.matrix_world
    pts = [mw @ body.data.vertices[i].co for i in idx]
    n = len(pts)
    c = Vector((0, 0, 0))
    for p in pts:
        c += p
    c /= n
    M = [[0.0] * 3 for _ in range(3)]
    for p in pts:
        d = p - c
        for i in range(3):
            for j in range(3):
                M[i][j] += d[i] * d[j] / n
    eig = _jacobi_eigen(Matrix(M))
    if eig[1][0] <= 1e-12 or (eig[1][0] - eig[2][0]) < 1e-9 * eig[0][0]:
        raise RuntimeError("%s %s: palm eigenvalues degenerate %s -- the frame "
                           "would spin freely" % (body.name, bone_name,
                                                  [e[0] for e in eig]))
    L, W, N = eig[0][1], eig[1][1], eig[2][1]

    b = arm.data.bones[bone_name]
    am = arm.matrix_world
    head, tail = am @ b.head_local, am @ b.tail_local
    bm = am.to_3x3().normalized() @ b.matrix_local.to_3x3().normalized()
    bY = (tail - head).normalized()
    bX, bZ = bm.col[0].normalized(), bm.col[2].normalized()
    if L.dot(bY) < 0: L = -L
    if W.dot(bX) < 0: W = -W
    if N.dot(bZ) < 0: N = -N
    L = L.normalized()
    N = (N - N.dot(L) * L).normalized()
    W = L.cross(N).normalized()
    if W.dot(bX) < 0:
        W, N = -W, -N
    F = Matrix(((W.x, L.x, N.x), (W.y, L.y, N.y), (W.z, L.z, N.z)))

    mid = (head + tail) * 0.5
    diag = {
        "n_verts": n,
        "centroid": list(c),
        "rms_radius": math.sqrt(sum((p - c).length_squared for p in pts) / n),
        "extent_WLN": [max((p - c).dot(a) for p in pts) - min((p - c).dot(a) for p in pts)
                       for a in (W, L, N)],
        "bone_mid": list(mid),
        "bone_mid_to_centroid_mm": (mid - c).length * 1000.0,
        "frame_vs_bone_deg": [math.degrees(math.acos(max(-1, min(1, a.dot(b_)))))
                              for a, b_ in ((W, bX), (L, bY), (N, bZ))],
    }
    return c, F, diag


def palm_matches_bone(diag_a, diag_b, scale, deg_tol=0.5, mm_tol=1.0):
    """Is the bone frame a LEGAL shortcut between these two figures?

    True only when the bone sits in the hand mesh identically on both, allowing
    for the rig's uniform scale.  When this is True a verbatim `matrix_basis`
    copy is already palm-correct -- which is why the skeleton, the barrow warden
    and the lizard needed no correction and the orc did."""
    dd = max(abs(a - b) for a, b in zip(diag_a["frame_vs_bone_deg"],
                                        diag_b["frame_vs_bone_deg"]))
    dm = abs(diag_a["bone_mid_to_centroid_mm"] * scale - diag_b["bone_mid_to_centroid_mm"])
    return (dd <= deg_tol and dm <= mm_tol), dd, dm


# -------------------------------------------------------------- weapon ------

def long_axis(obj, haft=False, slab=0.18):
    """(axis index, butt_local, tip_local, span).  Butt = the bbox MIN end.

    Butt/tip lie on the bbox CENTRELINE of the other two axes, so the point at a
    fraction f is on the shaft rather than on a corner.

    `haft=True` REPLACES those two lateral coordinates with the VERTEX CENTROID
    of a slab at each end.  It is OPT-IN, and the reason is measured:

      A CURVED BLADE'S BOUNDING BOX CENTRELINE IS NOT ITS HAFT.  The Tegnar war
      sabre spans local x -0.069..+0.299 -- the forward curve sweeps to one side
      while the grip sits at x ~ 0 -- so the bbox centreline runs **115 mm beside
      the grip**, every station on it is in mid-air, and `transfer` solved a
      stand-off of 1.2e-13 mm while the delivered palm-to-surface was 95.7 mm
      against a 12.4 mm target.  The bisection bottomed out because even at zero
      offset it could not get near the target; nothing in the solver could say
      why.

      IT IS OPT-IN BECAUSE MAKING IT THE DEFAULT MOVES SIGNED WORK.  Measured
      across every bone-parented weapon in every race blend: all thirteen of
      Caleb's own straight swords, spears and greatswords shift **0.00 mm** (a
      symmetric weapon's bbox centre IS its vertex centroid), but
      `or_bruiser_choppa` shifts 12.1/13.9 mm and `gb_spearman_spear` 11.2 mm --
      and those two placements are already on his palm-frame match.  A silent
      12 mm move of accepted work is not a bug fix."""
    bb = [Vector(v) for v in obj.bound_box]
    mn = Vector([min(v[i] for v in bb) for i in range(3)])
    mx = Vector([max(v[i] for v in bb) for i in range(3)])
    span = mx - mn
    ax = max(range(3), key=lambda i: span[i])
    ctr = (mn + mx) * 0.5
    butt = ctr.copy(); butt[ax] = mn[ax]
    tip = ctr.copy(); tip[ax] = mx[ax]
    if haft:
        # THE HAFT LINE, NOT THE GRIP-TO-TIP DIAGONAL.  The first version put the
        # butt on the butt-slab centroid and the tip on the TIP-slab centroid,
        # which on a forward-curved sabre is a diagonal running from x ~ 0 at the
        # pommel to x = +0.299 at the point: at his own grip fraction 0.17187 the
        # station then sat 51 mm to the SIDE of the haft and the palm datum came
        # out 24.9 mm against a 12.4 mm target -- worse than the bbox centreline
        # it was meant to fix.  A grip is held on the HAFT, so both ends take the
        # BUTT slab's lateral centroid and the line runs parallel to the object's
        # own long axis through the grip.
        # On a symmetric straight weapon the butt centroid IS the bbox centre, so
        # every one of Caleb's own swords and spears still measures a 0.00 mm
        # shift and nothing signed moves.
        co = [v.co for v in obj.data.vertices]
        w = slab * span[ax]
        sel = [c for c in co if abs(c[ax] - mn[ax]) <= w]
        if len(sel) >= 3:
            for i in range(3):
                if i != ax:
                    m = sum(c[i] for c in sel) / len(sel)
                    butt[i] = m
                    tip[i] = m
    return ax, butt, tip, span[ax]


def station(obj, palm_c, haft=False):
    """(f, residual_world) -- where along the weapon's own long axis the palm
    centroid sits, and the perpendicular offset from that axis to the palm."""
    _, butt, tip, _ = long_axis(obj, haft)
    mw = obj.matrix_world
    wb, wt = mw @ butt, mw @ tip
    d = wt - wb
    f = (palm_c - wb).dot(d) / d.length_squared
    return f, palm_c - (wb + d * f)


def parent_matrix(obj):
    """M with obj.matrix_world == M @ obj.matrix_basis, in the CURRENT pose."""
    return obj.matrix_world @ obj.matrix_basis.inverted()


def surface_mm(obj, pt, signed=False):
    """BVHTree.find_nearest from a world point on the EVALUATED mesh, in mm.

    Never nearest-vertex: on a 148-vertex PSX prop that reads 2.15 mm of pure
    tessellation artefact as though it were a gap.

    `signed=True` returns NEGATIVE inside the mesh.  That matters for solving a
    stand-off: the unsigned distance is V-shaped in the offset -- it falls to
    zero at the haft surface and rises again INSIDE the haft -- so a bisection on
    it can and did converge on the inside branch, burying the goblin's shaft in
    his palm at 3.23 mm where 4.97 mm outside was wanted.  Signed, it is
    monotone and the bracket is unambiguous."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    ob = obj.evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(ob.to_mesh())
    bm.transform(ob.matrix_world)
    t = BVHTree.FromBMesh(bm)
    loc, nor, _, d = t.find_nearest(pt)
    bm.free()
    ob.to_mesh_clear()
    if d is None:
        return None
    if signed and nor is not None and (pt - loc).dot(nor) < 0:
        d = -d
    return d * 1000.0


def quat_angle_deg(qa, qb):
    """Chord angle.  q and -q are the same rotation, and asin of the chord stays
    conditioned near identity where 2*acos(dot) reads 0.056 deg of float noise."""
    s = -1.0 if qa.dot(qb) < 0 else 1.0
    return math.degrees(2.0 * math.asin(min(1.0, (qa - qb * s).magnitude * 0.5)))


# ------------------------------------------------------------ transfer ------

def canon_axes(spans):
    """(long axis index, thin axis index, outline_is_circular).

    A round shield is 0.804 x 0.115 x 0.804 -- its longest bbox axis is a
    coin-flip between X and Z, so any "which way does it point" number taken off
    that axis is an artefact of the tie-break.  `circular` says so out loud."""
    lo = max(range(3), key=lambda i: spans[i])
    th = min(range(3), key=lambda i: spans[i])
    rest = sorted(i for i in range(3) if i != th)
    circ = (abs(spans[rest[0]] - spans[rest[1]])
            / max(spans[rest[0]], spans[rest[1]])) < 0.02
    return lo, th, circ


def weapon_axes(obj, palm_c, F, chest=None, haft=False):
    """The weapon's own long axis U and flat/plane-normal N, IN THE PALM FRAME.

    Mesh-convention independent, so a 29-vert box on local Z and a 148-vert
    armory shaft on local Y are directly comparable.

      U  signed AWAY FROM THE HAND -- the direction it points out of his fist.
      N  the thinnest axis.  For a shield it is the plane normal and it is signed
         off the CHEST (the face the enemy sees).  Signing it off the palm
         centroid is DEGENERATE: a shield centred on the forearm has its normal
         nearly perpendicular to (centre - palm), so the test flips on noise --
         it read an exact 180 deg on a shield that measured 0.000 deg once the
         chest was used instead."""
    spans = [max(v[i] for v in obj.bound_box) - min(v[i] for v in obj.bound_box)
             for i in range(3)]
    lo, th, circ = canon_axes(spans)
    # `haft` moves only f and the residual.  U and N come from the object's own
    # LOCAL axes, so the ROTATION his placement delivers is identical either way
    # -- which is why the flag is safe to add to a weapon whose angles are
    # already right and whose station is not.
    f, resid = station(obj, palm_c, haft)
    R = obj.matrix_world.to_3x3().normalized()
    U = Vector((0, 0, 0)); U[lo] = 1.0
    N = Vector((0, 0, 0)); N[th] = 1.0
    Uw, Nw = (R @ U).normalized(), (R @ N).normalized()
    if f > 0.5:
        Uw = -Uw
    if chest is not None:
        ctr = obj.matrix_world @ Vector(
            [0.5 * (max(v[i] for v in obj.bound_box) + min(v[i] for v in obj.bound_box))
             for i in range(3)])
        ref = (ctr - Vector(chest))
        if ref.length < 1e-6 or abs(Nw.dot(ref.normalized())) < 0.2:
            raise RuntimeError("%s: shield normal sign test degenerate (%.3f)"
                               % (obj.name, Nw.dot(ref.normalized())))
        if Nw.dot(ref) < 0:
            Nw = -Nw
    Up = (F.transposed() @ Uw).normalized()
    Np = (F.transposed() @ Nw).normalized()
    Np = (Np - Np.dot(Up) * Up).normalized()
    return dict(U=list(Up), N=list(Np), f=f, resid_palm=list(F.transposed() @ resid),
                resid_mm=resid.length * 1000.0, circular=circ, spans=spans)


def axis_delta(a, b):
    """(long-axis angle, roll about it) between two `weapon_axes` dicts, deg.

    Roll is reported mod 180: a flat blade's two faces are the same mesh, and a
    spurious 180 deg flip is not an error his eye would see."""
    Ua, Ub = Vector(a["U"]), Vector(b["U"])
    Na, Nb = Vector(a["N"]), Vector(b["N"])
    dU = math.degrees(math.acos(max(-1.0, min(1.0, Ua.dot(Ub)))))
    q = Ub.rotation_difference(Ua)
    r = math.degrees(math.acos(max(-1.0, min(1.0, Na.dot(q @ Nb)))))
    return dU, min(r, 180.0 - r)


def shield_datum(obj, palm_c, F, chest):
    """A SHIELD's position datum: the hold point, and the back face.

    A shaft is located by a FRACTION of its own length, because two shafts of
    different length share no landmark.  A shield cannot use that rule: a round
    shield is 0.804 x 0.115 x 0.804, so "fraction along the long axis" is a
    fraction along whichever of two equal axes the tie-break happened to pick.
    Two landmarks ARE shared:

      hold point  -- the object ORIGIN, which every shield in this armory puts at
                     the in-plane centre (the boss / where the enarmes are);
      back face   -- the extreme vertex on the chest side of the plane normal,
                     which is the face that rests on the forearm.

    They are separated because the two mesh families do NOT share an origin
    convention ALONG the normal: his heater's origin sits 22.8 mm behind its own
    back face, the round shield's sits inside its thickness.  Aligning origins
    alone would bury one shield 66.6 mm deeper in the arm than the other."""
    ax = weapon_axes(obj, palm_c, F, chest)
    Nw = F @ Vector(ax["N"])
    mw = obj.matrix_world
    d = [(mw @ v.co - palm_c).dot(Nw) for v in obj.data.vertices]
    return {
        "origin_off_palm": list(F.transposed() @ (mw.translation - palm_c)),
        "back_face_mm": min(d) * 1000.0,
        "front_face_mm": max(d) * 1000.0,
        "N_palm": ax["N"],
        "circular": ax["circular"],
    }


def _frame(U, N):
    """Orthonormal right-handed 3x3 from a long axis and a flat, U authoritative."""
    U = Vector(U).normalized()
    N = Vector(N)
    N = (N - N.dot(U) * U).normalized()
    M = N.cross(U)
    return Matrix(((U.x, M.x, N.x), (U.y, M.y, N.y), (U.z, M.z, N.z)))


def align_rotation(cur_axes, want_axes, F, keep_roll=False):
    """The proper WORLD rotation carrying the weapon's current axes onto his.

    Composed onto the existing matrix rather than replacing it, because
    `matrix_world.to_3x3().normalized()` throws away everything that is not a
    rotation.  The lizard's pavise carries a basis scale of (-1, -1, -1) -- a
    point inversion, determinant -1 -- and rebuilding its matrix from a proper
    rotation and three positive column lengths silently UN-MIRRORED it, which
    inverts its face winding and turns the shield inside out.  A composed
    rotation preserves determinant, scale and shear exactly.

    BOTH axis sets are PALM-frame -- that is what `weapon_axes` returns.  Feeding
    one in palm coordinates and the other in world coordinates builds a rotation
    between two different frames, which is not a small error: it read 22.2 deg on
    a choppa that the frame-consistent form places at 0.000."""
    A = _frame(cur_axes["U"], cur_axes["N"])
    if keep_roll:
        # The long axis is his; the roll about it is NOT.  His he_spearman_spear
        # is a perfectly square 34.6 x 34.6 mm box, so its "thinnest axis" is a
        # tie-break, not a measurement -- imposing it would spin the armory
        # shaft's spearhead to an angle he never chose.  Carry the roll the
        # weapon already has across by the MINIMAL rotation onto his axis.
        Ua, Ub = Vector(cur_axes["U"]), Vector(want_axes["U"])
        N = Ua.rotation_difference(Ub) @ Vector(cur_axes["N"])
        B = _frame(want_axes["U"], N)
    else:
        B = _frame(want_axes["U"], want_axes["N"])
    return F @ (B @ A.transposed()) @ F.transposed()


def transfer_shield(ref, dst_obj, dst_palm_c, dst_F, chest, rig_scale,
                    rotate=True):
    """His shield placement, re-expressed against the destination's hand.

    `rotate=False` keeps the current rotation untouched and corrects position
    only.  That is the right call for a CIRCULAR outline: its in-plane angle is
    not a measurement, so imposing his would spin the texture on a shipped asset
    to no visible benefit."""
    Mw = dst_obj.matrix_world
    cur = weapon_axes(dst_obj, dst_palm_c, dst_F, chest)
    dR = (align_rotation(cur, ref["axes_in_palm"], dst_F) if rotate
          else Matrix.Identity(3))
    core = (dR @ Mw.to_3x3()).to_4x4()

    rd = ref["shield_datum"]
    want_origin = dst_palm_c + dst_F @ (Vector(rd["origin_off_palm"]) * rig_scale)
    Mtry = Matrix.Translation(want_origin) @ core

    # The outward normal AFTER the rotation is known -- it is his, by
    # construction.  Re-deriving its sign from the chest at the trial pose is a
    # trap: the test is (centre - chest) . N, and at an intermediate pose that
    # dot product ran to -0.029 and threw.  Use the known direction.
    Nw = (dst_F @ Vector(ref["axes_in_palm"]["N"]) if rotate
          else dst_F @ Vector(cur["N"]))

    old = dst_obj.matrix_basis.copy()
    par = parent_matrix(dst_obj)
    dst_obj.rotation_mode = 'QUATERNION'
    dst_obj.matrix_basis = par.inverted() @ Mtry
    bpy.context.view_layer.update()
    mw = dst_obj.matrix_world
    back = min((mw @ v.co - dst_palm_c).dot(Nw) for v in dst_obj.data.vertices) * 1000.0
    dst_obj.matrix_basis = old
    bpy.context.view_layer.update()

    slide = (rd["back_face_mm"] * rig_scale - back) / 1000.0
    Mnew = Matrix.Translation(want_origin + Nw * slide) @ core
    return par.inverted() @ Mnew, slide * 1000.0


def body_overlap(weapon, body):
    """(weapon verts inside `body`, deepest penetration mm).

    Recorded for the MASTER too, because the absolute number is meaningless on
    its own: in the REST pose the arms are out to the side, so his own signed
    heater has 14 verts and 244.2 mm inside his own torso.  A shield gate that
    demands zero fails his placement.  The comparison is always against his."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    ob = body.evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(ob.to_mesh())
    bm.transform(ob.matrix_world)
    t = BVHTree.FromBMesh(bm)
    n, deep = 0, 0.0
    mw = weapon.matrix_world
    for v in weapon.data.vertices:
        p = mw @ v.co
        loc, nor, _, d = t.find_nearest(p)
        if loc is not None and (p - loc).dot(nor) < 0:
            n += 1
            deep = max(deep, d * 1000.0)
    bm.free()
    ob.to_mesh_clear()
    return n, deep


def limb_gap_mm(weapon, arm, bone_name):
    """Nearest distance from a bone's MIDPOINT to the weapon surface."""
    b = arm.data.bones[bone_name]
    return surface_mm(weapon, arm.matrix_world @ ((b.head_local + b.tail_local) * 0.5))


def max_half_extent_mm(weapon):
    """Half the weapon's largest WORLD span -- how far it reaches from its own
    centre.  A 1.05 m pavise necessarily sweeps deeper through a torso than a
    0.693 m heater on the identical angle, and that difference is geometry, not
    a placement error."""
    return max(weapon.dimensions) * 500.0


def read_reference(body, arm, bone, weapon, chest=None):
    """Everything the transfer needs from a signed figure, as plain JSON.

    Serialised rather than passed as objects because the reference lives in a
    DIFFERENT blend -- appending his swordsman into a race file to read one
    matrix would leave datablocks behind in a shared file."""
    c, F, diag = palm_frame(body, arm, bone)
    f, resid = station(weapon, c)
    side = "Left" if bone.startswith("mixamorig:Left") else "Right"
    n_in, deep = body_overlap(weapon, body)
    return {
        "axes_in_palm": weapon_axes(weapon, c, F, chest),
        "shield_datum": (shield_datum(weapon, c, F, chest)
                         if chest is not None else None),
        "verts_inside_body": n_in,
        "deepest_in_body_mm": deep,
        "forearm_gap_mm": limb_gap_mm(weapon, arm, "mixamorig:%sForeArm" % side),
        "max_half_extent_mm": max_half_extent_mm(weapon),
        "chest": list(chest) if chest is not None else None,
        "body": body.name, "armature": arm.name, "bone": bone,
        "weapon": weapon.name,
        "palm_centroid": list(c),
        "palm_frame_cols_WLN": [list(F.col[i]) for i in range(3)],
        "palm_R_in_frame": [list((F.transposed() @ weapon.matrix_world.to_3x3()
                                  .normalized()).col[i]) for i in range(3)],
        "f_palm": f,
        "resid_palm": list(F.transposed() @ resid),
        "resid_palm_mm": resid.length * 1000.0,
        "palm_to_surface_mm": surface_mm(weapon, c),
        "bonemid_to_surface_mm": surface_mm(weapon, Vector(diag["bone_mid"])),
        "weapon_local_spans": [max(v[i] for v in weapon.bound_box)
                               - min(v[i] for v in weapon.bound_box) for i in range(3)],
        "weapon_local_min": [min(v[i] for v in weapon.bound_box) for i in range(3)],
        "palm": diag,
    }


def _cols(l):
    return Matrix(((l[0][0], l[1][0], l[2][0]),
                   (l[0][1], l[1][1], l[2][1]),
                   (l[0][2], l[1][2], l[2][2])))


def transfer(ref, dst_obj, dst_palm_c, dst_F, hand_scale, rig_scale,
             keep_roll=False, haft=False):
    """His placement, re-expressed against the destination figure's VISIBLE HAND.

    `ref` is a `read_reference()` dict.  Returns the new `matrix_basis`.  Two
    halves, deliberately different in kind:

      ANGLES are HIS, exactly -- the reference rotation read in the reference
      palm frame is written back in the destination palm frame.  Valid only when
      the two meshes share a local-axis convention (same armory family), which
      the caller must establish; a raw copy across an axis change is the trap
      that laid a halberd across both shoulders.

      POSITION is re-solved, because the destination weapon is a different
      length: the hand goes to the SAME FRACTION of this weapon's own long axis,
      and his residual hand-to-shaft offset is carried in the palm frame scaled
      by the hand.

    Object SCALE is preserved bit-for-bit; several of these weapons carry a
    non-identity basis scale and recomposing from T@R would silently drop it."""
    f_ref = ref["f_palm"]
    resid_palm = Vector(ref["resid_palm"])

    ax, butt, tip, _ = long_axis(dst_obj, haft)
    Mw = dst_obj.matrix_world
    cur = weapon_axes(dst_obj, dst_palm_c, dst_F, None, haft)
    dR = align_rotation(cur, ref["axes_in_palm"], dst_F, keep_roll)
    core = (dR @ Mw.to_3x3()).to_4x4()
    p_local = butt + (tip - butt) * f_ref
    par = parent_matrix(dst_obj)

    # THE STAND-OFF.  His residual is the vector from the shaft axis to his palm
    # centroid: its DIRECTION is his (which side of the fist the haft sits on)
    # but its LENGTH must not simply be scaled by the hand, because a haft's own
    # thickness does not scale with a hand.  Scaling it put the orc's choppa
    # 18.07 mm off his palm against his own 7.98 mm -- a visible float.  So the
    # direction is his and the magnitude is SOLVED to reproduce his
    # palm-to-SURFACE distance, which is what the floating-weapon law gates on.
    d = resid_palm.normalized() if resid_palm.length > 1e-9 else Vector((0, 0, 1))
    dw = dst_F @ d
    if haft:
        # AND IT MUST BE PERPENDICULAR TO **THIS** SHAFT.
        # The bisection below is documented as valid because "signed distance is
        # monotone in mag" -- true only while the slide direction crosses the
        # shaft.  His residual is perpendicular to HIS shaft, but re-expressed in
        # a different figure's palm frame it can land nearly ALONG the
        # destination's, and then sliding keeps the palm inside the haft for the
        # whole length of the weapon: measured on the Tegnar sabre the solver
        # bracketed past the pommel and returned a 1.8 m offset with a palm datum
        # of 1846 mm, and every number in the solve was internally consistent.
        # Project the along-shaft component out.  What his placement encodes is
        # WHICH SIDE OF THE FIST the haft sits on, and that is a perpendicular
        # quantity; the along-shaft station is already carried by `f`.
        Uw = (Mw.to_3x3().normalized() @ (tip - butt)).normalized()
        dw = (dw - dw.dot(Uw) * Uw)
        if dw.length < 1e-6:
            raise RuntimeError("%s: his stand-off direction is parallel to this "
                               "shaft -- there is no perpendicular to carry"
                               % dst_obj.name)
        dw.normalize()

    def place(mag):
        t = (dst_palm_c - dw * mag) - (core @ p_local)
        return Matrix.Translation(t) @ core

    def surf(mag):
        old = dst_obj.matrix_basis.copy()
        dst_obj.rotation_mode = 'QUATERNION'
        dst_obj.matrix_basis = par.inverted() @ place(mag)
        bpy.context.view_layer.update()
        v = surface_mm(dst_obj, dst_palm_c, signed=True)
        dst_obj.matrix_basis = old
        bpy.context.view_layer.update()
        return v

    # A surface solve assumes the palm sits BESIDE a shaft.  His attack hold puts
    # the butt cap IN the palm -- f = -0.01998, i.e. the station is past the end
    # of the weapon -- and there the nearest surface is the butt cap, so the
    # distance is dominated by the along-axis term and sliding sideways cannot
    # reach his number.  For an off-the-shaft station, carry his residual scaled
    # by the hand and say so.
    if not (0.02 <= f_ref <= 0.98):
        mag = resid_palm.length * hand_scale
        return par.inverted() @ place(mag), f_ref, mag * 1000.0

    target = ref["palm_to_surface_mm"] * rig_scale
    lo, hi = 0.0, max(resid_palm.length * hand_scale, target / 1000.0) * 2.0
    for _ in range(24):                      # widen until the target is bracketed
        if surf(hi) >= target:
            break
        hi *= 1.5
    else:
        raise RuntimeError("%s: cannot reach a %.2f mm stand-off on this haft"
                           % (dst_obj.name, target))
    for _ in range(48):                      # signed distance is monotone in mag
        mid = 0.5 * (lo + hi)
        if surf(mid) < target:
            lo = mid
        else:
            hi = mid
    mag = 0.5 * (lo + hi)
    return par.inverted() @ place(mag), f_ref, mag * 1000.0
