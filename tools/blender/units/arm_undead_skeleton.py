"""Arm the APPROVED skeleton lord with the armory's rusted sword.  Re-runnable.

    blender -b --factory-startup --python arm_undead_skeleton.py -- [--apply]

Dry run by default; `--apply` is the only thing that writes the blend.

WHY THIS IS NOT `build_unit.py -- build`
---------------------------------------
`build` DERIVES a unit from its parent, and `2_undead_skeleton.json` says in as
many words: do NOT rebuild this figure from the human donor, 205 of its 263 verts
carry approved limb work, and Caleb signed the silhouette off on 2026-08-18
("skeleton lord guy looks good").  So this script is the gear equivalent of
`retexture`: it touches ONE new object and asserts the body's vertex hash, UV
hash and fingerprint are bit-identical end to end.  If arming a man moved a
vertex, that is a bug.

THE GRIP IS CALEB'S, TRANSPLANTED -- NOT SOLVED
-----------------------------------------------
`he_swordsman_sword` carries his own hand placement (configs/6, `grip`, LOCKED
2026-08-19).  `matrix_basis` is the offset from the hand bone and is
POSE-INDEPENDENT, so it transfers exactly to any unit on this rig -- and the rig
is the same rig: measured, the skeleton's 41 rest-bone matrices are
BIT-IDENTICAL to the human's (max delta 0.000000).

It normally does NOT transfer between different weapons, because the basis
encodes where along the shaft the hand sits.  Measured, these two are the same
weapon: `arming_sword` and `rusted_sword` are both 84 tris / 148 verts, both put
the pommel at local y -0.190 and the crossguard band at y -0.09..+0.10, and both
have their ORIGIN at y = 0 inside the grip.  The rusted variant is only shorter
(0.958 vs 0.990 m) and narrower.  So the transplant is legitimate here and the
FIST MEASUREMENT below is what proves it, not the argument.

THE FLOATING-WEAPON LAW (Caleb, 2026-08-24)
-------------------------------------------
"a weapon keeps its angles but its surface must sit AT the fist."  Measured with
`BVHTree.find_nearest` from the hand bone's MIDPOINT -- never nearest-vertex (a
PSX weapon has ~50 verts and the nearest one can be 100 mm from the nearest
SURFACE), and never point-to-axis (meaningless on a 0.96 m sword whose axis runs
straight through the man).  If the surface is further out than the tolerance the
weapon is SLID ALONG ITS OWN LONG AXIS -- angles preserved, exactly as he ruled.

His own arming sword measures 13.76 mm from the right-hand midpoint; that is the
benchmark this unit is held to, not zero.
"""
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMORY = r"D:\Projects\Asset COllector\armory\exports"
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs",
                   "2_undead_skeleton.json")

WEAPON = "ud_skeleton_sword"
GLB = os.path.join(ARMORY, "undead", "rusted_sword.glb")
BONE = "mixamorig:RightHand"
LENGTH = 0.958                       # armory manifest, undead/rusted_sword

#: Caleb's own placement of the arming sword on `he_swordsman_sword`
#: (configs/6_human_swordsman.json, `grip`).  Transplanted, not re-solved.
HIS_GRIP_LOC = (0.00033, -0.04608, -0.01952)
HIS_GRIP_QUAT = (0.78616, -0.25377, 0.02749, -0.56285)

#: house placement before his grip overrides it -- figure-local, x_offset added.
HOUSE_LOC = (-0.6384, 0.0141, 1.2475)
HOUSE_ROT = (90, 0, 0)

#: measured on his own arming sword, same instrument.  A weapon that sits further
#: out than this is FLOATING and gets slid down its own axis.
FIST_BENCHMARK_MM = 13.76
FIST_TOL_MM = 25.0


# --------------------------------------------------------------------------- #

def surface_to_fist(obj, arm, bone):
    """Distance from the hand bone's MIDPOINT to the weapon's nearest SURFACE.

    `BVHTree.FromPolygons` over the EVALUATED mesh in WORLD space.  Bone-parented
    gear has no armature modifier so the evaluated mesh is the raw one, but going
    through the depsgraph anyway means this instrument does not quietly become
    wrong the day something grows a modifier."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                                [list(p.vertices) for p in me.polygons],
                                all_triangles=False)
    ev.to_mesh_clear()
    pb = arm.pose.bones[bone]
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    hit, nrm, idx, dist = tree.find_nearest(mid)
    return dist, mid, hit


def long_axis_local(obj):
    """Whichever LOCAL axis has the greatest extent, and the tip end.

    Recorded trap (8/19 late-10): assuming poles run along local +Y measured a
    spear as 0.03 m long and aimed three weapons along world +X.  Measure it."""
    co = [v.co for v in obj.data.vertices]
    spans = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    ax = max(range(3), key=lambda i: spans[i])
    v = Vector((0, 0, 0))
    v[ax] = 1.0
    return ax, v, spans[ax]


def slide_along_own_axis(obj, metres):
    """Translate the weapon along ITS OWN long axis, in the parent-bone frame.

    Angles are untouched -- this is the only correction his floating-weapon
    ruling permits.  `matrix_basis` is (translation @ rotation), so the axis has
    to be carried through the basis ROTATION before it is added to the basis
    TRANSLATION, or the weapon slides along a bone axis instead of its own."""
    ax, v, _ = long_axis_local(obj)
    b = obj.matrix_basis.copy()
    d = (b.to_quaternion() @ (v * metres))
    b.translation = b.translation + d
    obj.matrix_basis = b
    return ax, d


def purge(name):
    """Re-runnability.  Remove BOTH the object and its orphaned mesh datablock --
    leaving the mesh behind makes the next run create `<name>_mesh.001` and the
    library's name-collision gate fires (recorded 8/19 late-3)."""
    o = bpy.data.objects.get(name)
    if o is not None:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            bpy.data.meshes.remove(d)
        return True
    m = bpy.data.meshes.get(name + "_mesh")
    if m is not None and m.users == 0:
        bpy.data.meshes.remove(m)
    return False


def main(apply):
    cfg = L.load_config(CFG)
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    body = bpy.data.objects[cfg["body"]]
    arm = bpy.data.objects[cfg["armature"]]
    dx = cfg.get("x_offset", 0.0)

    fp0, v0, uv0 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    print(f"BEFORE  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")
    assert fp0 == L.FINGERPRINT, f"the shipped body is already off-fingerprint: {fp0}"

    if purge(WEAPON):
        print(f"  removed the prior {WEAPON} (re-run)")

    o = L.import_gear(GLB, WEAPON)
    was, now, f = L.set_weapon_length(o, LENGTH)
    print(f"  length {was:.4f} -> {now:.4f} m (x{f:.5f})")

    L.place_gear(o, arm, BONE, (HOUSE_LOC[0] + dx, HOUSE_LOC[1], HOUSE_LOC[2]), HOUSE_ROT)
    d_house, _, _ = surface_to_fist(o, arm, BONE)
    print(f"  house placement:      surface-to-fist {d_house*1000:8.2f} mm")

    # --- his grip, transplanted whole ------------------------------------- #
    o.parent_bone = BONE
    o.matrix_basis = (Matrix.Translation(Vector(HIS_GRIP_LOC))
                      @ Quaternion(HIS_GRIP_QUAT).to_matrix().to_4x4())
    bpy.context.view_layer.update()
    d_grip, mid, hit = surface_to_fist(o, arm, BONE)
    print(f"  CALEB'S GRIP:         surface-to-fist {d_grip*1000:8.2f} mm "
          f"(his own arming sword measures {FIST_BENCHMARK_MM} mm)")

    slid = 0.0
    if d_grip * 1000 > FIST_TOL_MM:
        # Bisect on the slide distance: the surface distance is not linear in the
        # slide (the fist is off the axis), so solving it algebraically is how you
        # get a confident wrong answer.  Measure at each step instead.
        lo, hi = -0.20, 0.20
        base = o.matrix_basis.copy()
        best, best_s = d_grip, 0.0
        for i in range(41):
            s = lo + (hi - lo) * i / 40.0
            o.matrix_basis = base.copy()
            slide_along_own_axis(o, s)
            bpy.context.view_layer.update()
            d, _, _ = surface_to_fist(o, arm, BONE)
            if d < best:
                best, best_s = d, s
        o.matrix_basis = base.copy()
        if best_s:
            slide_along_own_axis(o, best_s)
        bpy.context.view_layer.update()
        d_grip, mid, hit = surface_to_fist(o, arm, BONE)
        slid = best_s
        print(f"  slid {best_s*1000:+.1f} mm along its own long axis "
              f"-> {d_grip*1000:.2f} mm (angles untouched)")

    print(f"  hand midpoint {tuple(round(v,4) for v in mid)}  "
          f"nearest surface {tuple(round(v,4) for v in hit)}")
    assert d_grip * 1000 <= FIST_TOL_MM, (
        f"FLOATING WEAPON: {d_grip*1000:.1f} mm from the fist, tolerance "
        f"{FIST_TOL_MM} mm")

    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    body_tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(f"  {WEAPON}: {tris} tris on {BONE}, basis "
          f"{tuple(round(v,5) for v in o.matrix_basis.translation)}")
    print(f"  WHOLE MAN: {body_tris} body + {tris} sword = {body_tris + tris} tris")

    # --- the body must be untouched --------------------------------------- #
    fp1, v1, uv1 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    assert (fp1, v1, uv1) == (fp0, v0, uv0), (
        f"arming the man changed the BODY: {fp0}/{v0}/{uv0} -> {fp1}/{v1}/{uv1}")
    print(f"AFTER   fingerprint {fp1}  vhash {v1}  uvhash {uv1}  (all unchanged)")

    print("--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)

    print("--- embedded images (texture budget law: none over 1 MB)")
    for img in sorted(bpy.data.images, key=lambda i: i.name):
        if img.packed_file is None:
            continue
        mb = img.packed_file.size / 1024 / 1024
        print(f"  {'OVER' if mb > 1.0 else '    '}  {img.name:28s} {tuple(img.size)} "
              f"{img.packed_file.size:>9,d} B  {mb:.3f} MB")

    for x in bpy.data.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        print(f"=== saved {BLEND}")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
