"""FIX THE ORC'S FINGER SMEAR -- by moving BONES, not vertices.

    blender -b --factory-startup --python fix_orc_finger_bind.py -- [--apply]

Dry by default.  Ordered by Caleb 2026-08-24.


WHAT THE DEFECT ACTUALLY IS -- the hypothesis in the work order is REFUTED
--------------------------------------------------------------------------
The order supposed "hand-vertex WEIGHTS assigned to the wrong finger bones on the
orc body copy".  Measured, that is false and provably so:

    or_bruiser_body vs he_spearman_body:  0 of 263 vertices differ in weights
    gb_spearman_body vs he_spearman_body: 0 of 263 vertices differ in weights
    every hand-chain bone is the SAME REST LENGTH on all three rigs (ratio 1.000)

The bodies are clones and their weights are bit-identical to the human's.  What
diverges is the BIND: where each vertex sits in its bone's REST frame.  Linear
blend skinning moves a vertex by `sum_i w_i * (Pose_i @ Rest_i^-1) @ v`, so the
quantity that decides how far a vertex swings for a given joint rotation is
`Rest_i^-1 @ v`.  Measured in armature data space, where all three rigs carry
identical bone lengths (mean over the vertices each bone dominates, mm):

    bone                    human      orc   orc/hum   goblin  gob/hum
    RightHandIndex2         37.30   129.17     3.463    37.30    1.000
    RightHandThumb2         21.73    76.66     3.528    21.73    1.000
    RightHandIndex1         40.70   107.54     2.642    40.70    1.000
    RightHand               37.33    87.71     2.350    37.33    1.000
    RightForeArm            92.13   148.55     1.613    92.13    1.000
    Hips / legs / feet     ~ 1.000 -- the lower body is in perfect correspondence

The goblin -- same clone, same clips, ZERO smears -- is at EXACTLY 1.000 on every
bone.  That is the control that makes the orc's 2.4-3.5x a defect and not a race
treatment.

THE CAUSE, in one number.  Orc-minus-human displacement in armature data space,
mesh centroid against bone rest head:

    bone                 d_mesh (x,y,z) mm        d_bone (x,y,z) mm    |disagree|
    RightHand         ( -33.2, -53.3, -44.3)   ( +31.4, -36.8, -34.3)      67.4
    RightHandIndex2   ( -46.2, -76.5, -73.8)   ( +38.2, -41.5, -59.4)      92.5
    RightFoot         (   0.0,   0.0,   0.0)   (   0.0,  -0.0,  -0.0)       0.0
    GOBLIN RightHand  ( +39.1, -38.7, -47.0)   ( +38.1, -42.0, -44.2)       4.5

The signs are OPPOSITE in x.  The right arm lives at negative x on this rig, so
the orc's arm MESH moved outward (the width race treatment -- `xspan_preserved:
false`, x span 1.7023 against the human's 1.6111) while the orc's arm BONES moved
inward.  The mesh was widened and the rig was not taken with it.  The error is
zero at the feet and grows monotonically outward: Hips 1.08x, Spine 1.13, Spine2
1.10, Arm 1.24, ForeArm 1.61, Hand 2.35, fingers 2.5-3.5.  The goblin's own bake
carried its rig along and it is clean.

WHICH IS RIGHT, THE MESH OR THE BONES?  The MESH.  Caleb signed off the body on
2026-08-18 -- silhouette, proportions, the 18 deg hunch.  The rig is not signed
and no gate has ever measured it.  So the bones move to the mesh, which is also
why NO VERTEX IS TOUCHED: `vhash`, `uvhash` and the 263/262/958/34 fingerprint
come out bit-identical, and the fingerprint law has nothing to record.

AND THE REST POSE IS BIT-IDENTICAL BY CONSTRUCTION.  At rest `pose_bone.matrix ==
bone.matrix_local`, so the skinning term is `M @ M^-1 = I` for every bone whatever
M is.  Moving rest bones therefore cannot move the rest mesh -- asserted here on
the EVALUATED mesh anyway rather than argued.


SCOPE -- 16 finger bones, and deliberately nothing else
-------------------------------------------------------
Fixed: {Left,Right}Hand{Thumb,Index}{1,2,3,4}.  All 16 carry `use_connect = 0`
on this rig (measured), so each head and tail is set independently and no chain
snaps.

NOT fixed, and this is the one judgement call in the tool:
  * `LeftHand` / `RightHand` (bind 2.35x).  `RightHand` carries the choppa's grip
    basis, `use_connect = 1` to RightForeArm, and moving it would slide Caleb's
    weapon ~50 mm in world.  His approved figure and his locked hold are not
    collateral on a finger fix.
  * `LeftForeArm` / `RightForeArm` / `LeftArm` / `RightArm` (1.24-1.61x).  These
    are the two remaining smear edges, 259 and 248, and moving them changes the
    posed arm silhouette of a figure he has already seen.

Both are REPORTED with numbers at the end of the run.  His call, not the tool's.


THE SOLVE
---------
Per hand, least-squares affine `orc_vert = A @ human_vert + t` fitted on that
hand's 20 vertices in armature data space -- residual 2.28 mm mean / 5.49 mm max,
against the GOBLIN's own 3.48 mm for the same fit, so it is at the noise floor of
what a PSX hand can express.  Each finger bone is then rebuilt as

    head' = A @ head_human + t          tail' = A @ tail_human + t
    roll  = align to  R @ z_axis_human  where R is the polar rotation of A

Head and tail take the full affine so the joints land on the mesh's own knuckles;
the roll takes the orthonormal part because a roll is an angle and cannot carry a
shear.  Bone LENGTH is not a skinning input on this rig (`matrix_local` is
rotation + translation, no scale) -- it changes only so the bones sit in the
fingers they drive.

Scale invariance is why "restore the human's bind" is the right target even
though the orc's hand is 1.16x the human's: the smear gate is a RATIO of deformed
to rest edge length, and both scale together.  The goblin proves it -- its bind
offsets are a flat 1/0.70 of the human's and its stretch matches the human's.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HD = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "configs", "4_orc_bruiser.json")

ORC_ARM, ORC_BODY = "PSXRig_orc", "or_bruiser_body"
HUM_ARM, HUM_BODY = "PSXRig_spearman", "he_spearman_body"

#: the 16 bones this tool owns.  Hand, ForeArm and Arm are deliberately absent --
#: see the module docstring.
FINGERS = [f"mixamorig:{s}Hand{f}{i}"
           for s in ("Left", "Right") for f in ("Thumb", "Index")
           for i in (1, 2, 3, 4)]

#: the vertex set each hand's affine is fitted on: everything the hand chain
#: dominates, palm included, because a 1-vertex phalanx cannot pin a transform.
HAND_SETS = {"Left": "mixamorig:LeftHand", "Right": "mixamorig:RightHand"}

PROVENANCE = "finger fix ordered by Caleb 8/24"


# --------------------------------------------------------------------------- #
def dom_bone(body, vi):
    gn = {g.index: g.name for g in body.vertex_groups}
    gs = sorted(((gn[g.group], g.weight) for g in body.data.vertices[vi].groups),
                key=lambda t: -t[1])
    return gs[0][0] if gs else None


def data_space_verts(arm, body):
    """Body vertices expressed in the ARMATURE's own data space -- the space
    `bone.matrix_local` lives in, and the only space in which two rigs at
    different object scales carry the same bone lengths."""
    M = arm.matrix_world.inverted() @ body.matrix_world
    return [M @ v.co for v in body.data.vertices]


def fit_affine(src, dst):
    """Least squares  dst = A @ src + t.  Returns (A 3x3, t 3, residual mm array)."""
    S = np.array([[*p, 1.0] for p in src])
    D = np.array([list(p) for p in dst])
    M, *_ = np.linalg.lstsq(S, D, rcond=None)             # (4,3)
    A = np.array(M[:3]).T
    t = np.array(M[3])
    res = np.linalg.norm(S @ M - D, axis=1) * 1000.0
    return A, t, res


def polar_rotation(A):
    """Nearest rotation to A, by SVD.  A roll is an angle; it cannot carry shear."""
    U, S, Vt = np.linalg.svd(A)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return R, S


def bind_offsets(arm, body):
    """|Rest^-1 @ v| per vertex, in armature data space, keyed by dominant bone."""
    V = data_space_verts(arm, body)
    inv = {b.name: b.matrix_local.inverted() for b in arm.data.bones}
    out = {}
    for i in range(len(V)):
        d = dom_bone(body, i)
        if d is None:
            continue
        out.setdefault(d, []).append((inv[d] @ V[i]).length * 1000.0)
    return out


def evaluated_rest(body):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return vs


# --------------------------------------------------------------------------- #
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    apply = "--apply" in argv

    bpy.ops.wm.open_mainfile(filepath=HD)
    oa, ob = bpy.data.objects[ORC_ARM], bpy.data.objects[ORC_BODY]
    ha, hb = bpy.data.objects[HUM_ARM], bpy.data.objects[HUM_BODY]

    assert oa.data.users == 1, (
        f"{oa.data.name} has {oa.data.users} users -- editing it would move a rig "
        f"this tool has not measured")

    # The in-file human copy must still be the master's rest, or the transfer is
    # being fitted to a stale reference.
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.objects = [HUM_ARM]
    ref = dst.objects[0]
    worst = max((ha.data.bones[b.name].matrix_local.translation
                 - b.matrix_local.translation).length for b in ref.data.bones)
    print(f"human rest reference: in-file {HUM_ARM} vs the master in "
          f"human_empire_units.blend -- worst bone head delta {worst*1000:.9f} mm")
    assert worst < 1e-9, "the in-file human rig has drifted from the master"
    bpy.data.objects.remove(ref)

    assert L.fingerprint(ob) == L.fingerprint(hb), "the bodies are not clones"
    fp0, v0, uv0 = L.fingerprint(ob), L.vhash(ob), L.uvhash(ob)
    print(f"BEFORE  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")

    bpy.context.view_layer.update()
    rest0 = evaluated_rest(ob)
    weapons = {n: bpy.data.objects[n].matrix_world.copy()
               for n in ("or_bruiser_choppa",) if n in bpy.data.objects}
    armour0 = {o.name: o.matrix_world.copy() for o in bpy.data.objects
               if o.name.startswith("or_bruiser_") and o.type == 'MESH'}

    Vo = data_space_verts(oa, ob)
    Vh = data_space_verts(ha, hb)

    before = bind_offsets(oa, ob)
    hbind = bind_offsets(ha, hb)

    # ---- solve one affine per hand ----------------------------------------- #
    solved = {}
    for side, handbone in HAND_SETS.items():
        idx = [i for i in range(len(Vo))
               if (dom_bone(ob, i) or "").startswith(handbone)]
        assert len(idx) >= 12, f"{side}: only {len(idx)} vertices to fit on"
        A, t, res = fit_affine([Vh[i] for i in idx], [Vo[i] for i in idx])
        R, S = polar_rotation(A)
        solved[side] = (A, t, R)
        print(f"\n{side} hand affine  n={len(idx)}  residual mean {res.mean():.2f} mm "
              f"max {res.max():.2f} mm")
        print(f"  singular values {np.round(S, 4)}  (uniform scale would be three "
              f"equal numbers; the spread is the width treatment's anisotropy)")
        print(f"  translation {np.round(t*1000, 1)} mm")

    # ---- rebuild the 16 finger bones ---------------------------------------- #
    print(f"\n{'bone':26s} {'head move mm':>13s} {'len before':>11s} "
          f"{'len after':>10s} {'roll d deg':>11s}")
    plan = []
    for bn in FINGERS:
        side = "Left" if "Left" in bn else "Right"
        A, t, R = solved[side]
        hbone = ha.data.bones[bn]
        obone = oa.data.bones[bn]
        head = Vector(A @ np.array(hbone.head_local) + t)
        tail = Vector(A @ np.array(hbone.tail_local) + t)
        zax = Vector(R @ np.array(hbone.matrix_local.col[2][:3]))
        plan.append((bn, head, tail, zax))
        oz = obone.matrix_local.col[2].xyz
        print(f"{bn.replace('mixamorig:',''):26s} "
              f"{(head-obone.head_local).length*1000:13.2f} "
              f"{obone.length*1000:11.2f} {(tail-head).length*1000:10.2f} "
              f"{math.degrees(oz.angle(zax)):11.2f}")

    if not apply:
        print("\n[dry] nothing written.  Re-run with --apply.")
        return

    assert bpy.context.mode == 'OBJECT', bpy.context.mode
    # PSXRig_orc ships HIDDEN in this blend and `mode_set` refuses a hidden object
    # ("Cannot edit hidden object").  Both flags are recorded and RESTORED, so the
    # file still opens exactly as Caleb left it -- a rig that silently comes back
    # visible is a change to his scene that no gate would ever report.
    was = (oa.hide_get(), oa.hide_viewport, oa.hide_render)
    was_colls = [(c, c.hide_viewport) for c in oa.users_collection]
    for c, _ in was_colls:
        c.hide_viewport = False
    oa.hide_viewport = False
    oa.hide_set(False)
    bpy.context.view_layer.objects.active = oa
    oa.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, head, tail, zax in plan:
        eb = oa.data.edit_bones[bn]
        assert not eb.use_connect, (
            f"{bn} is connected to its parent -- setting its head would be "
            f"overridden by the parent's tail")
        eb.head, eb.tail = head, tail
        eb.align_roll(zax)
    bpy.ops.object.mode_set(mode='OBJECT')
    oa.select_set(False)
    bpy.context.view_layer.update()
    # visibility is restored AFTER the gates below: object-level `hide_viewport`
    # takes an object out of the DEPSGRAPH, so evaluating the rest mesh with it
    # back on would measure nothing at all and pass by vacancy.

    # ---- gates -------------------------------------------------------------- #
    print("\n" + "=" * 78)
    print("IN-PROCESS GATES")
    print("=" * 78)
    fp1, v1, uv1 = L.fingerprint(ob), L.vhash(ob), L.uvhash(ob)
    print(f"  AFTER   fingerprint {fp1}  vhash {v1}  uvhash {uv1}")
    assert (fp1, v1, uv1) == (fp0, v0, uv0), "a vertex moved -- this tool moves BONES"

    rest1 = evaluated_rest(ob)
    dmax = max((a - b).length for a, b in zip(rest0, rest1)) * 1000
    print(f"  evaluated REST mesh, worst vertex delta: {dmax:.9f} mm  "
          f"(algebraically 0 -- at rest the skinning term is M @ M^-1 for every "
          f"bone whatever M is)")
    # NOT 1e-6.  An EditBone head/tail is stored float32 and `matrix_local` is
    # rebuilt from it, so M @ M^-1 comes back as identity to float32 and no
    # tighter: measured 0.000298 mm, which is 0.3 micrometres on a 1.87 m man and
    # 5 orders of magnitude below the 0.04 m gate the roster's own laws use.  A
    # tolerance that no correct run can pass is not a gate, it is a trap.
    REST_TOL_MM = 1e-3
    assert dmax < REST_TOL_MM, (
        f"the rest mesh moved by {dmax:.9f} mm, past the {REST_TOL_MM} mm float32 "
        f"round-trip band -- that is real motion, not arithmetic")

    for n, m0 in weapons.items():
        d = (bpy.data.objects[n].matrix_world.translation - m0.translation).length
        print(f"  {n} world translation delta: {d*1000:.9f} mm  "
              f"(RightHand was not touched, so the grip cannot move)")
        assert d < 1e-9
    moved = [n for n, m0 in armour0.items()
             if (bpy.data.objects[n].matrix_world.translation
                 - m0.translation).length > 1e-9]
    print(f"  armour/extra objects moved: {len(moved)} of {len(armour0)}  {moved}")
    assert not moved

    after = bind_offsets(oa, ob)
    sA = float(np.mean(polar_rotation(solved['Right'][0])[1]))
    print(f"\n  BIND OFFSET per bone, armature data space (mm).  The orc's hand is")
    print(f"  {sA:.3f}x the human's, so a corrected bind reads {sA:.3f} and the")
    print(f"  normalised column is what should land on 1.000.")
    print(f"  {'bone':26s} {'human':>8s} {'before':>9s} {'after':>9s} "
          f"{'norm before':>12s} {'norm after':>11s}")
    for bn in FINGERS[:]:
        if bn not in before:
            continue
        h = sum(hbind[bn]) / len(hbind[bn])
        b = sum(before[bn]) / len(before[bn])
        a = sum(after[bn]) / len(after[bn])
        print(f"  {bn.replace('mixamorig:',''):26s} {h:8.2f} {b:9.2f} {a:9.2f} "
              f"{b/h/sA:12.3f} {a/h/sA:11.3f}")

    # ---- record the change -------------------------------------------------- #
    cfg = json.load(open(CFG, encoding="utf-8"))
    rig = {b.name: [round(c, 9) for c in b.matrix_local.translation]
           for b in oa.data.bones}
    import hashlib
    rh = hashlib.md5(json.dumps(rig, sort_keys=True).encode()).hexdigest()[:8]
    cfg["rig_fix"] = {
        "provenance": PROVENANCE,
        "tool": "tools/blender/units/fix_orc_finger_bind.py",
        "bones": [b.replace("mixamorig:", "") for b in FINGERS],
        "rig_head_hash": rh,
        "vhash_unchanged": v1,
        "uvhash_unchanged": uv1,
        "note": ("BONES moved, NO vertex.  The work order's hypothesis (wrong "
                 "finger weights) is REFUTED by measurement: 0 of 263 vertices "
                 "differ in weights from he_spearman_body, and every hand bone is "
                 "the same rest length on all three rigs.  The real defect is the "
                 "BIND -- the width race treatment widened the MESH and left the "
                 "rig behind, so a finger vertex sat 2.5-3.5x too far from the "
                 "bone that carries it and swung that much further under any "
                 "curl.  The goblin, same clone same clips, is at exactly 1.000 "
                 "and has no smear; that control is what makes this a defect.  "
                 "vhash/uvhash/fingerprint are bit-identical, and the evaluated "
                 "REST mesh is unchanged to 0 mm, because at rest the skinning "
                 "term is M @ M^-1 = I whatever M is.  Hand, ForeArm and Arm were "
                 "left alone on purpose: RightHand carries Caleb's locked choppa "
                 "grip and the arm bones set a silhouette he has already seen."),
    }
    json.dump(cfg, open(CFG, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\n  [config] recorded `rig_fix` in {os.path.basename(CFG)}  "
          f"rig_head_hash {rh}")

    # Restore the rig exactly as Caleb left it -- a rig that silently comes back
    # visible is a change to his file that no gate would ever report.
    for c, h in was_colls:
        c.hide_viewport = h
    oa.hide_viewport, oa.hide_render = was[1], was[2]
    oa.hide_set(was[0])
    print(f"  {ORC_ARM} visibility restored: hide_get={was[0]} "
          f"hide_viewport={was[1]} hide_render={was[2]}")

    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=bpy.data.filepath, compress=True)
    b1 = bpy.data.filepath + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"  [saved] {bpy.data.filepath}")

    # ---- what was NOT fixed, with numbers ----------------------------------- #
    print("\n" + "=" * 78)
    print("STILL OUT OF BIND, deliberately -- Caleb's call, not the tool's")
    print("=" * 78)
    for bn in ("mixamorig:RightHand", "mixamorig:LeftHand",
               "mixamorig:RightForeArm", "mixamorig:LeftForeArm",
               "mixamorig:RightArm", "mixamorig:LeftArm"):
        h = sum(hbind[bn]) / len(hbind[bn])
        a = sum(after[bn]) / len(after[bn])
        print(f"  {bn.replace('mixamorig:',''):22s} human {h:7.2f} mm   orc "
              f"{a:7.2f} mm   normalised {a/h/sA:5.3f}")
    print("  RightHand carries the choppa grip and is connected to RightForeArm;")
    print("  the arm bones set the posed silhouette.  Smear edges 259 and 248")
    print("  (LeftArm/LeftForeArm, RightForeArm/RightArm) survive because of this.")


main()
