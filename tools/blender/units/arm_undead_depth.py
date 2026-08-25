"""Build the UNDEAD DEPTH slice into the undead roster blend.  Re-runnable.

    blender -b --factory-startup --python arm_undead_depth.py -- [--apply]

Dry run by default; `--apply` is the only thing that writes the blend.

WHAT IT ADDS (five figures, ZERO new geometry -- Wave 0 is wiring)
-----------------------------------------------------------------
  undead_skeleton_t1        Risen              armour only, on the SIGNED body
  undead_skeleton_t2        Barrow-Sworn       armour only, on the SIGNED body
  undead_barrowward         Barrow Wardens     new object set off the CUT revenant
  undead_vespera_risen      western dead t1    new object set off the SIGNED skeleton
  undead_vespera_shrouded   western dead t2    armour only, on the Vespera body

Every plate comes out of `D:\\Projects\\Asset COllector\\armor` -- 34 undead pieces
that had been built and attached to nobody -- and every one of them is checked
against the undead ARMOUR LANGUAGE in `production/war_room/analysis/
race_armor_research.md` section 1, not merely bolted on.

WHY THIS IS NOT `build_unit.py -- build` OR `build_tier_armour.py`
------------------------------------------------------------------
`build` derives a figure and its FIRST ACT is to delete the objects its config
names; two of these five configs name `ud_skeleton_body`, which Caleb signed off
on 2026-08-18 and whose vertex hash is `9ac4ce3b`.  `build_tier_armour.py` is the
right shape but it is pinned to the human roster blend and knows nothing about
per-piece materials or over-sizing.  So this is the undead's own pass, in the
line of `arm_undead_skeleton.py`, and it holds itself to the same standard that
script set: record the fingerprint, vertex hash and UV hash of EVERY body in the
file before it runs, and assert them bit-identical after.  If dressing a man
moved a vertex, that is a bug.

THE THREE THINGS THAT MUST NOT MOVE, and how each is watched
------------------------------------------------------------
  1. `ud_skeleton_body` vhash 9ac4ce3b  -- asserted, plus fingerprint and uvhash.
  2. `ud_revenant_body` -- the figure he CUT.  Fossil law: not touched, not
     renamed, not deleted.  The barrow warden is a DUPLICATE of it, so his
     half-rotted mass survives while the cut figure stays cut.  Both hashes are
     asserted, and the duplicate's vhash is asserted EQUAL to it (proving the
     mass was preserved) while its uvhash is asserted equal to the SKELETON's
     (proving it landed on the compact 256x256 atlas and not the 2.04 MB legacy
     sheet the cut revenant still addresses).
  3. `ud_skeleton_sword` `matrix_basis` -- his hand, transplanted 8/24.  Two of
     the five configs SHARE that datablock, so anything here that reached for a
     weapon would move it on the signed unit too, silently and everywhere at
     once.  Recorded before, asserted bit-identical after.

THE FLOATING-WEAPON LAW (Caleb, 2026-08-24)
-------------------------------------------
"a weapon keeps its angles but its surface must sit AT the fist."  Measured with
`BVHTree.find_nearest` from the parent bone's MIDPOINT -- never nearest-vertex,
never point-to-axis.  A correction is TRANSLATION ONLY.  For the sword that is a
slide along the blade's own long axis; for a SHIELD the equivalent axis is the
boss normal, i.e. the shield's SHORTEST local axis -- sliding a shield along its
long axis would drag it across the arm instead of onto it.  Both directions are
measured, never assumed (recorded trap 8/19: assuming poles run along local +Y
measured a spear as 0.03 m long).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402
import grip_law as GL                                                # noqa: E402
import tone_armour_materials as TONE                                 # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMORY = r"D:\Projects\Asset COllector\armory\exports"
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
CFG_DIR = os.path.join(HERE, "configs")

CONFIGS = ["34_undead_skeleton_t1.json", "35_undead_skeleton_t2.json",
           "36_undead_barrowward.json", "37_undead_vespera_risen.json",
           "38_undead_vespera_shrouded.json"]

#: the signed figures this pass is forbidden to move
FROZEN_VHASH = {"ud_skeleton_body": "9ac4ce3b", "ud_revenant_body": "642da34d"}

#: Caleb's own measured distances on the same instrument, from
#: production/WEAPON_GRIPS_MANIFEST.json.  These are BENCHMARKS, not zero.
HIS_SWORD_MM = 9.02          # he_swordsman_sword, RightHand midpoint
HIS_SHIELD_MM = 16.66        # he_town_shieldmen_shield, LeftForeArm midpoint
FIST_TOL_MM = 25.0

#: research section 1.3: "Verdigris (approx. RGB 92 128 112) is the undead's only
#: chroma and it appears on fittings, never on a garment."  Stated in sRGB.
VERDIGRIS_SRGB = (92, 128, 112)

#: research section 1.3, the Illerup bog deposits: undead metal is "a shell of a
#: thing that was iron, hollow, OCHRE, structurally gone.  Not 'brown metal
#: texture' -- a described material."  The library ships these pieces on
#: `arm_blacked_iron`, a neutral blue-black, and blue-black harness is the
#: Vampire-Counts register section 1.4 bans outright.  Hue set here; the VALUE is
#: `tone_armour_materials.TARGET_L["arm_rust_shell"]` and lands at L 65.
RUST_SHELL_SRGB = (128, 78, 46)

#: the 8 bone cells of the compact atlas, for the tone-match standing law.  The
#: skull's own FACE cell is the datum every other bone cell is judged against.
BONE_CELLS = ("RIBCAGE_FRONT", "RIBCAGE_BACK", "PELVIS", "SKULL_CAP", "ARM_BONE",
              "LEG_BONE", "IVORY", "GREY_BONE")


# --------------------------------------------------------------- measure ----

def surface_to_bone(obj, arm, bone):
    """Distance from a bone's MIDPOINT to the object's nearest SURFACE, world m.

    `BVHTree.FromPolygons` over the EVALUATED mesh.  Nearest-VERTEX is the wrong
    instrument on a 148-vertex PSX prop -- it reported 11.17 mm against the
    surface's 9.02 on the skeleton's sword, 2.15 mm of pure tessellation
    artefact."""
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
    return dist


def axis_local(obj, longest=True):
    """The object's longest (or shortest) LOCAL axis, measured -- never assumed."""
    co = [v.co for v in obj.data.vertices]
    spans = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    ax = (max if longest else min)(range(3), key=lambda i: spans[i])
    v = Vector((0, 0, 0))
    v[ax] = 1.0
    return ax, v, spans[ax]


def slide_along(obj, v_local, metres):
    """Translate along a LOCAL direction, in the parent-bone frame.

    `matrix_basis` is (translation @ rotation), so the direction has to be
    carried through the basis ROTATION before it is added to the basis
    TRANSLATION -- otherwise the object slides along a BONE axis instead of its
    own and the correction is silently the wrong one."""
    b = obj.matrix_basis.copy()
    b.translation = b.translation + (b.to_quaternion() @ (v_local * metres))
    obj.matrix_basis = b


def snap_translation_only(obj, arm, bone, v_local, target_mm, span=0.30, steps=121):
    """Bisect-free scan for the translation along `v_local` that lands the
    SURFACE at `target_mm` from the bone midpoint.  Angles untouched.

    Scanned rather than solved because the surface distance is not linear in the
    offset (the bone midpoint is off the axis), and solving it algebraically is
    how you get a confident wrong answer.  Measured at every step instead."""
    base = obj.matrix_basis.copy()
    best_s, best_d = 0.0, None
    for i in range(steps):
        s = -span + 2 * span * i / (steps - 1)
        obj.matrix_basis = base.copy()
        slide_along(obj, v_local, s)
        bpy.context.view_layer.update()
        d = surface_to_bone(obj, arm, bone) * 1000.0
        if best_d is None or abs(d - target_mm) < abs(best_d - target_mm):
            best_s, best_d = s, d
    obj.matrix_basis = base.copy()
    if best_s:
        slide_along(obj, v_local, best_s)
    bpy.context.view_layer.update()
    return best_s * 1000.0, surface_to_bone(obj, arm, bone) * 1000.0


def cell_mean_rgb(img, rect):
    """Mean RGB of an atlas cell, read from the image PACKED IN THE BLEND.

    Through `unit_lib.packed_rgb`, which already carries the two traps: row 0 of
    `image.pixels` is the BOTTOM while a rect is quoted top-left, and a BYTE
    image's buffer is ALREADY sRGB (applying a transfer to it a second time
    corrupted every luminance number this pipeline printed before 8/18)."""
    import numpy as np
    a = L.packed_rgb(img)
    x0, y0, x1, y1 = rect
    sub = a[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    return sub.mean(0)


def srgb_lum_255(rgb255):
    return float(sum(c * v for c, v in zip((0.2126, 0.7152, 0.0722), rgb255)))


# ------------------------------------------------------------- materials ----

def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def ensure_material(name, srgb=None, clone_of=None):
    """Get-or-create a flat Principled material, in the ROSTER blend only.

    The armour library at `Asset COllector\\armor` is read-only and is not
    touched; §1's palette is a property of THIS race in THIS file."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, False
    if clone_of is not None:
        src = bpy.data.materials[clone_of]
        m = src.copy()
        m.name = name
        return m, True
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    lin = tuple(srgb_to_linear(c) for c in srgb)
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.75
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    m.diffuse_color = (*lin, 1.0)
    return m, True


def tone_arm_materials():
    """Apply `tone_armour_materials.TARGET_L` to whatever `arm_*` materials are
    in this blend.  ABSOLUTE targets, therefore idempotent -- re-running
    converges instead of darkening twice."""
    rows = []
    for name, target in sorted(TONE.TARGET_L.items()):
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        assert bsdf, "%s has no Principled node" % name
        inp = bsdf.inputs["Base Color"]
        assert not inp.is_linked, (
            "%s: Base Color is LINKED, so default_value is inert" % name)
        rgb = list(inp.default_value[:3])
        before = TONE.srgb_lum(rgb)
        k = TONE.solve_scale(rgb, target)
        new = [min(1.0, c * k) for c in rgb]
        after = TONE.srgb_lum(new)
        inp.default_value = (*new, 1.0)
        # Workbench TEXTURE shading reads the VIEWPORT colour for an untextured
        # slot, not the node graph.
        m.diffuse_color = (*new, 1.0)
        rows.append((name, m.users, before, after))
        assert abs(after - target) < 0.6, "%s landed at %.1f, wanted %.1f" % (
            name, after, target)
    return rows


# ----------------------------------------------------------------- build ----

def purge_object(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return False
    d = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if d is not None and d.users == 0:
        (bpy.data.meshes if isinstance(d, bpy.types.Mesh)
         else bpy.data.armatures).remove(d)
    return True


def copy_uv_layer(src, dst):
    """Loop-for-loop UV copy between two bodies of IDENTICAL topology.

    This is `sync_uv.py`'s operation, used here for the reason that tool exists:
    the barrow warden must carry the SKELETON's approved wrap (compact 256x256
    bone atlas) on the REVENANT's mass.  Refuses unless the fingerprints match --
    a loop-index copy between different topologies is silent nonsense."""
    assert L.fingerprint(src) == L.fingerprint(dst), (
        "UV copy refused: %s %s != %s %s"
        % (src.name, L.fingerprint(src), dst.name, L.fingerprint(dst)))
    a, b = src.data.uv_layers[0].data, dst.data.uv_layers[0].data
    assert len(a) == len(b)
    for i, l in enumerate(a):
        b[i].uv = (l.uv.x, l.uv.y)
    dst.data.update()
    assert L.uvhash(dst) == L.uvhash(src)
    assert L.degenerate_uv_polys(dst) == 0, "degenerate UV polys after the copy"


def body_outward_normal(obj, body):
    """Mean outward surface normal of the BODY under this plate, world space.

    Area of the failure this exists to fix: a plate that pokes has to move ALONG
    THE SURFACE IT IS POKING, and nothing else in the file knows which way that
    is.  Proximity-filtered exactly as `armour_fit` is -- a vertex 40 cm away is a
    different body part, and an unfiltered average would point at the mean of two
    opposite sides of a torso, i.e. at nothing."""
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


def place_armour_piece(obj, arm, bone_name, oversize=1.0, push=None, drop_mm=0.0):
    """The library's own attach rule -- origin on the bone HEAD -- plus, where a
    config asks for one, the TWO corrections this race needs.  Both are object
    transforms on an imported mesh; neither edits a vertex.

    `oversize` -- scale ABOUT THE BONE HEAD, scalar or per-axis.  Correct ONLY
    where the attach bone's axis actually runs through the body's centre, which
    is true of Spine/Spine1/Hips and false of a limb.  On the torso it is a true
    radial widening and it is the lever research SEC.1 asks for by name: the
    armour was 'cut for a living man and there is no longer a man inside it', so
    the outline WIDENS AT THE CHEST.  Given per-axis it widens without dropping
    the hem -- measured, a uniform 1.09 on the cuirass pushed the bottom rim 5
    verts INTO the belly, because scaling about a point above the hem drags the
    hem down as well as out.  The same lever Caleb asked for by name on the
    goblin helms ('one scale number per helm').

    `push` -- millimetres along the BODY's own outward normal under the plate.
    This is the clearance lever, and it is the right one on a limb: a knee cop on
    a thigh that is 25 mm thicker than the thigh the library cut it for needs to
    move OFF THE THIGH, and 'off the thigh' is a direction no scale about a hip
    joint 400 mm away can express.  Translation only, so the plate keeps its
    angles."""
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.data.bones[bone_name].head_local
    s = Vector((oversize, oversize, oversize)) if isinstance(oversize, (int, float)) \
        else Vector(oversize)
    world = Matrix.Translation(head)
    if tuple(s) != (1.0, 1.0, 1.0):
        world = world @ Matrix.Diagonal(s.to_4d())
    L.bone_parent_by_matrix(obj, arm, bone_name, world)
    if drop_mm:
        # THE HANG.  A belt-hung skirt on a broader pelvis sits LOWER -- it is not
        # a fudge, it is what a tasset physically does, and it is the only lever
        # that reaches the two verts that defeated both of the others.  Measured:
        # on the barrow warden's hips the poking verts sit within 12 mm of the
        # Hips bone AXIS, where a scale about that axis has essentially no
        # leverage (a 6% scale moved them 0.7 mm against a 1.1 mm poke), and the
        # mean outward normal of a wrapping plate points at its own back, not at
        # them.  Dropping the whole plate 7.5 mm clears it at 24.3 mm standoff.
        bpy.context.view_layer.update()
        L.bone_parent_by_matrix(
            obj, arm, bone_name,
            Matrix.Translation(Vector((0, 0, -drop_mm / 1000.0))) @ obj.matrix_world)
    if push:
        bpy.context.view_layer.update()
        nrm = body_outward_normal(obj, push["body"])
        if nrm.length > 1e-9:
            L.bone_parent_by_matrix(
                obj, arm, bone_name,
                Matrix.Translation(nrm * (push["mm"] / 1000.0)) @ obj.matrix_world)
    return head


#: run_gates caps a non-`oversized` plate at 60 mm off the body; solve to a margin
#: under it so a later library rebuild does not tip a shipped number over the line.
SOLVE_FLOAT_CAP_MM = 55.0
SOLVE_MAX_PUSH_MM = 20.0
SOLVE_MAX_SCALE = 1.30


def solve_xy_scale(obj, arm, body, rec, start):
    """Smallest XY-only scale about the attach bone head that clears the body.

    Z is pinned at whatever the config authored (1.0 by default) because scaling
    about a point ABOVE a hem drags the hem down into the body -- measured, that
    is exactly how a uniform 1.09 on the cuirass put 5 verts in the belly."""
    sx = start if isinstance(start, (int, float)) else start[0]
    sz = 1.0 if isinstance(start, (int, float)) else start[2]
    while sx <= SOLVE_MAX_SCALE + 1e-9:
        s = [round(sx, 3), round(sx, 3), sz]
        place_armour_piece(obj, arm, rec["bone"], s)
        f = L.armour_fit(obj, body)
        cap = 1e9 if rec.get("oversized") else SOLVE_FLOAT_CAP_MM
        if f["inside"] == 0 and f["worst_out_mm"] <= cap and f["near"] == f["verts"]:
            return s, f
        sx = round(sx + 0.005, 3)
    place_armour_piece(obj, arm, rec["bone"], start)
    return start, L.armour_fit(obj, body)


def solve_push(obj, arm, body, rec, oversize, start_mm):
    """Smallest outward push, in 0.5 mm steps, that clears the body.  MEASURED.

    Three of the barrow warden's plates need one, for a reason worth writing
    down: the library cut every undead plate against the SKELETON body, and the
    barrow warden wears them on the REVENANT's -- 32 verts thicker, by up to
    25 mm, in exactly the hips and limbs the poleyns and the tasset hang on.  A
    plate conformed to one body is not conformed to another.  That is a fact
    about the library, not a mistake in this build, and the honest answer is to
    measure how much clearance THIS body needs rather than to eyeball a number.

    Never LOWERS an authored push.  Returns (mm, fit)."""
    p = start_mm
    while p <= SOLVE_MAX_PUSH_MM + 1e-9:
        place_armour_piece(obj, arm, rec["bone"], oversize,
                           push={"body": body, "mm": p} if p else None)
        f = L.armour_fit(obj, body)
        cap = 1e9 if rec.get("oversized") else SOLVE_FLOAT_CAP_MM
        if f["inside"] == 0 and f["worst_out_mm"] <= cap and f["near"] == f["verts"]:
            return p, f
        p = round(p + 0.5, 2)
    place_armour_piece(obj, arm, rec["bone"], oversize,
                       push={"body": body, "mm": start_mm} if start_mm else None)
    return start_mm, L.armour_fit(obj, body)


def main(apply):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0
    cfgs = [L.load_config(os.path.join(CFG_DIR, f), ROOT) for f in CONFIGS]
    by_name = {c["name"]: c for c in cfgs}

    # ---- 0. the preconditions, ASSERTED rather than assumed ----------------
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
    assert not posed, ("rigs are not at rest -- every armour standoff below would "
                       "be measured against a man mid-stride: %s" % posed)
    print("[rest] all %d rigs at rest"
          % sum(1 for o in bpy.data.objects if o.type == 'ARMATURE'))

    bodies = [o.name for o in bpy.data.objects
              if o.type == 'MESH' and o.name.endswith("_body")]
    before = {n: (L.fingerprint(bpy.data.objects[n]), L.vhash(bpy.data.objects[n]),
                  L.uvhash(bpy.data.objects[n])) for n in bodies}
    for n, v in FROZEN_VHASH.items():
        assert before[n][1] == v, ("%s arrived at vhash %s, expected the signed %s "
                                   "-- the file changed underneath this script"
                                   % (n, before[n][1], v))
    print("[baseline] %d bodies fingerprinted; signed hashes confirmed %s"
          % (len(before), {k: before[k][1] for k in FROZEN_VHASH}))

    sword = bpy.data.objects["ud_skeleton_sword"]
    sword_before = (sword.matrix_basis.copy(), sword.parent_bone)
    print("[baseline] ud_skeleton_sword basis recorded (SHARED by 2 of the 5 configs)")

    # ---- 1. re-runnability -------------------------------------------------
    made = []
    for c in cfgs:
        made += [n for n, _ in L.armour_pieces(c)]
        made += [g["name"] for g in c.get("gear_import", [])]
        if not c.get("variant_of") and c.get("derive_from"):
            made += [c["body"], c["armature"]]
    made = [n for n in dict.fromkeys(made) if n not in ("ud_skeleton_sword",)]
    gone = [n for n in made if purge_object(n)]
    if gone:
        print("[rerun] removed %d objects from a prior run" % len(gone))

    # ---- 2. the two NEW bodies, both by DUPLICATION ------------------------
    for c in cfgs:
        if c.get("variant_of") or not c.get("derive_from"):
            continue
        src = c["derive_from"]
        sb, sa = bpy.data.objects[src["body"]], bpy.data.objects[src["armature"]]
        body, arm = L.duplicate_unit(sb, sa, c["body"], c["armature"],
                                     x_offset=c.get("x_offset", 0.0))
        note = ""
        if c.get("uv_from"):
            uvsrc = bpy.data.objects[c["uv_from"]]
            copy_uv_layer(uvsrc, body)
            note = "  UVs <- %s (uvhash %s)" % (c["uv_from"], L.uvhash(body))
        mat, img = L.make_material(c["material"], os.path.join(ROOT, c["sheet"]))
        body.data.materials.clear()
        body.data.materials.append(mat)
        assert L.vhash(body) == L.vhash(sb), "duplication moved a vertex"
        print("[body] %-24s <- %s  vhash %s (mass preserved)  %s %s%s"
              % (c["body"], src["body"], L.vhash(body), mat.name,
                 tuple(img.size), note))

    # ---- 3. weapons, through THE GRIP LAW ----------------------------------
    grip_rows = []
    for c in cfgs:
        if c.get("variant_of"):
            continue                      # a variant SHARES its base's datablock
        arm = bpy.data.objects[c["armature"]]
        for g in c.get("gear_import", []):
            if g["name"] == "ud_skeleton_sword":
                continue
            o = L.import_gear(os.path.join(ARMORY, g["glb"]), g["name"], verbose=False)
            was, now, f = L.set_weapon_length(o, g["length"])
            e = c["grip"][g["name"]]
            o.rotation_mode = 'QUATERNION'
            o.parent = arm
            o.parent_type = 'BONE'
            o.parent_bone = e["bone"]
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.matrix_basis = (Matrix.Translation(Vector(e["loc"]))
                              @ Quaternion(e["quat"]).to_matrix().to_4x4())
            for m in list(o.modifiers):
                if m.type == 'ARMATURE':
                    o.modifiers.remove(m)
            bpy.context.view_layer.update()

            # THE INHERITANCE IS ASSERTED, NOT TRUSTED.  The config quotes a
            # master by name; go and read that master out of the manifest and
            # prove the numbers are the same ones, or the `source` note is
            # decoration.
            donor = e["source"].split()[0]
            m = GL.master(donor)
            d_mm = (Vector(m["loc"]) - Vector(e["loc"])).length * 1000.0
            q1, q2 = Quaternion(m["quat"]), Quaternion(e["quat"])
            s = -1.0 if q1.dot(q2) < 0 else 1.0
            d_deg = math.degrees(2 * math.asin(min(1.0, (q1 - q2 * s).magnitude * .5)))
            assert d_mm < 0.01 and d_deg < 0.01 and m["bone"] == e["bone"], (
                "%s claims to inherit %s but differs by %.4f mm / %.4f deg"
                % (g["name"], donor, d_mm, d_deg))

            d0 = surface_to_bone(o, arm, e["bone"]) * 1000.0
            ax, v, span = axis_local(o, longest=False)
            snap, d1 = 0.0, d0
            target = HIS_SHIELD_MM if "shield" in g["name"] else HIS_SWORD_MM
            if abs(d0 - target) > 2.0:
                snap, d1 = snap_translation_only(o, arm, e["bone"], v, target)
            tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
            print("[weapon] %-24s %3d tris on %-22s len %.4f m\n"
                  "         basis <- %s VERBATIM (%.4f mm / %.4f deg from the master)\n"
                  "         surface-to-bone-midpoint %7.2f mm -> %7.2f mm "
                  "(his own: %.2f mm)%s"
                  % (g["name"], tris, e["bone"].split(":")[-1], max(o.dimensions),
                     donor, d_mm, d_deg, d0, d1, target,
                     "" if not snap else
                     "\n         translation-only snap %+.1f mm along local axis %d "
                     "(span %.3f m -- the boss normal, measured not assumed)"
                     % (snap, ax, span)))
            assert d1 <= FIST_TOL_MM, (
                "FLOATING WEAPON: %s sits %.1f mm from the %s midpoint, tolerance "
                "%.1f mm" % (g["name"], d1, e["bone"], FIST_TOL_MM))
            grip_rows.append((c["name"], g["name"], donor, d0, d1, snap))

    # the shared sword, measured on its own rig for the same table
    d_sw = surface_to_bone(sword, bpy.data.objects["PSXRig_skeleton"],
                           "mixamorig:RightHand") * 1000.0
    grip_rows.insert(0, ("undead_skeleton (+t1,+t2)", "ud_skeleton_sword",
                         "he_swordsman_sword", d_sw, d_sw, 0.0))

    # ---- 4. the armour ------------------------------------------------------
    fits, solved = [], {}
    for c in cfgs:
        arm = bpy.data.objects[c["armature"]]
        body = bpy.data.objects[c["body"]]
        blk = c["armour"]
        over, pushes = blk.get("oversize", {}), blk.get("push_mm", {})
        drops = blk.get("drop_mm", {})
        print("[armour] %-26s t%d  %d pieces on %s"
              % (c["name"], blk["tier"], len(L.armour_pieces(c)), c["armature"]))
        for name, rec in L.armour_pieces(c):
            o = L.import_gear(
                os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                name, verbose=False)
            s = over.get(rec["piece"], 1.0)
            p = pushes.get(rec["piece"], 0.0)
            dz = drops.get(rec["piece"], 0.0)
            d_flat = None
            if s != 1.0 or p or dz:
                place_armour_piece(o, arm, rec["bone"], 1.0)
                d_flat = L.armour_fit(o, body)
            place_armour_piece(o, arm, rec["bone"], s,
                               push={"body": body, "mm": p} if p else None,
                               drop_mm=dz)
            fit = L.armour_fit(o, body)
            if SOLVE and fit["inside"]:
                p2, fit2 = solve_push(o, arm, body, rec, s, p)
                if fit2["inside"] == 0 and abs(p2 - p) > 1e-9:
                    solved.setdefault(c["name"], {}).setdefault("push_mm", {})[
                        rec["piece"]] = p2
                    print("   [solve] %-26s push %.1f -> %.1f mm  inside %d -> %d  "
                          "standoff %.1f -> %.1f mm"
                          % (name, p, p2, fit["inside"], fit2["inside"],
                             fit["worst_out_mm"], fit2["worst_out_mm"]))
                    p, fit = p2, fit2
                else:
                    # THE PUSH LEVER CANNOT REACH THIS PIECE.  That is information,
                    # not a failure: a plate that WRAPS has outward normals on
                    # opposite sides that cancel, so the mean direction is
                    # meaningless and no translation clears it.  Fall to the XY
                    # scale about the attach bone head, which is the wrapping
                    # case's own lever.
                    s2, fit2 = solve_xy_scale(o, arm, body, rec, s)
                    if fit2["inside"] == 0:
                        solved.setdefault(c["name"], {}).setdefault(
                            "oversize", {})[rec["piece"]] = s2
                        print("   [solve] %-26s push cannot reach it (wrapping "
                              "plate); XY scale %s -> %s  inside %d -> %d  "
                              "standoff %.1f -> %.1f mm"
                              % (name, s, s2, fit["inside"], fit2["inside"],
                                 fit["worst_out_mm"], fit2["worst_out_mm"]))
                        s, fit = s2, fit2
            fits.append((c["name"], name, rec, s, p, dz, fit))
            print("   %-30s %3d tris %-13s %-26s inside %d/%d  standoff %6.1f mm"
                  "%s%s" % (name, rec["tris"], rec["bone"].split(":")[-1],
                            ("x%s" % (round(s, 3) if isinstance(s, float) else s))
                            + ("" if not p else " push %.1f" % p)
                            + ("" if not dz else " drop %.1f" % dz),
                            fit["inside"], fit["near"], fit["worst_out_mm"],
                            "  [library: oversized]" if rec["oversized"] else "",
                            "" if d_flat is None else
                            "   (as the library cut it: %d inside, %.1f mm off -- "
                            "the gap is what the correction buys)"
                            % (d_flat["inside"], d_flat["worst_out_mm"])))
    if SOLVE and solved:
        print("[solve] paste these `armour.oversize` blocks into the configs:")
        print(json.dumps(solved, indent=1))

    # ---- 5. the §1 palette --------------------------------------------------
    v_mat, v_new = ensure_material("arm_verdigris", srgb=VERDIGRIS_SRGB)
    r_mat, r_new = ensure_material("arm_rust_shell", srgb=RUST_SHELL_SRGB)
    l_mat, l_new = ensure_material("arm_linen_pale", clone_of="arm_rag")
    print("[palette] arm_verdigris %s sRGB%s | arm_rust_shell %s sRGB%s | "
          "arm_linen_pale %s (hue from arm_rag)"
          % ("created" if v_new else "reused", VERDIGRIS_SRGB,
             "created" if r_new else "reused", RUST_SHELL_SRGB,
             "created" if l_new else "reused"))

    for c in cfgs:
        for name, rec in L.armour_pieces(c):
            want = c["armour"].get("materials", {}).get(rec["piece"])
            if not want:
                continue
            m = bpy.data.materials.get(want)
            assert m is not None, "%s: no material %r in this blend" % (name, want)
            o = bpy.data.objects[name]
            if [x.name for x in o.data.materials] != [want]:
                o.data.materials.clear()
                o.data.materials.append(m)

    rows = tone_arm_materials()
    print("[tone] %-16s %3s %9s %8s" % ("material", "use", "L before", "L after"))
    for n, u, b, a in rows:
        print("       %-16s %3d %9.1f %8.1f" % (n, u, b, a))

    for m in list(bpy.data.materials):
        if m.name.startswith("arm_") and m.users == 0:
            print("[tone] purged unused %s" % m.name)
            bpy.data.materials.remove(m)

    # ---- 6. the tone-match standing law: bone cells vs the skull's FACE -----
    with open(os.path.join(ROOT, cfgs[0]["atlas"])) as f:
        atlas = json.load(f)
    img = bpy.data.images["ud_units_sheet"]
    face = cell_mean_rgb(img, atlas["cells"]["FACE"])
    print("[tone-match] bone cells vs the skull's own FACE cell "
          "%s  (L %.1f)" % (tuple(face.round(1)), srgb_lum_255(face)))
    tone_rows = []
    for cell in BONE_CELLS:
        mu = cell_mean_rgb(img, atlas["cells"][cell])
        d = float(max(abs(mu - face)))
        tone_rows.append((cell, mu, d))
        print("             %-14s %s  L %5.1f  max delta %5.1f/255%s"
              % (cell, tuple(mu.round(1)), srgb_lum_255(mu), d,
                 "   <-- the known 8/24 open item" if cell == "IVORY" else ""))

    # ---- 7. NOTHING SIGNED MOVED -------------------------------------------
    moved = []
    for n, (fp, vh, uh) in before.items():
        o = bpy.data.objects[n]
        now = (L.fingerprint(o), L.vhash(o), L.uvhash(o))
        if now != (fp, vh, uh):
            moved.append((n, (fp, vh, uh), now))
    assert not moved, "this pass changed an existing BODY: %s" % moved
    print("[assert] all %d pre-existing bodies bit-identical "
          "(fingerprint, vhash, uvhash)" % len(before))

    d_mm = (sword.matrix_basis.translation - sword_before[0].translation).length * 1e3
    assert d_mm < 1e-9 and sword.parent_bone == sword_before[1], (
        "the depth pass MOVED his hand-placed sword by %.9f mm -- and two configs "
        "share that datablock, so it would have moved on the SIGNED unit too" % d_mm)
    print("[assert] ud_skeleton_sword grip bit-identical (his hand, 8/24)")

    bw = bpy.data.objects.get("ud_barrowward_body")
    if bw:
        assert L.vhash(bw) == before["ud_revenant_body"][1], "barrowward lost the mass"
        assert L.uvhash(bw) == before["ud_skeleton_body"][2], "barrowward UV wrap wrong"
        print("[assert] ud_barrowward_body: revenant MASS (%s) + skeleton WRAP (%s)"
              % (L.vhash(bw), L.uvhash(bw)))
    vp = bpy.data.objects.get("ud_vespera_body")
    if vp:
        assert L.vhash(vp) == before["ud_skeleton_body"][1]
        print("[assert] ud_vespera_body: the signed skeleton mass (%s), bit for bit"
              % L.vhash(vp))

    stray = [o.name for o in bpy.data.objects
             if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not stray, "name collisions created: %s" % stray

    # ---- 8. gates -----------------------------------------------------------
    allok = True
    totals = {}
    for c in cfgs:
        print("--- gates: %s" % c["name"])
        ok, grows = L.run_gates(c)
        allok &= ok
        keep = ({c["body"]} | {g["name"] for g in c.get("gear_import", [])}
                | {n for n, _ in L.armour_pieces(c)} | set(c.get("extra_meshes", [])))
        t = sum(sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
                for n in keep if n in bpy.data.objects)
        totals[c["name"]] = (t, len(keep), sum(1 for r in grows if r[1]), len(grows))
        print("    %s: %s (%d/%d checks)  WHOLE FIGURE %d tris across %d meshes"
              % (c["name"], "PASS" if ok else "FAIL",
                 sum(1 for r in grows if r[1]), len(grows), t, len(keep)))
    assert allok, "gates FAILED -- refusing to save"

    # DEFECT THIS PASS CAUSED, AND THE GATE THAT DID NOT SEE IT.  `import_gear`
    # de-duplicates MATERIALS back onto their canonical names but not IMAGES, so
    # importing the sword and the shield left `weapon_atlas.001` and `.002`
    # behind -- two more packed copies of the same 26 KB atlas.  `run_gates`'
    # `.00x` check watches OBJECT names only, so it passed them, and the texture
    # budget law is per-image so 26 KB never trips it either.  Purge them by
    # measurement (same pixels, zero users), and print what went.
    dropped = []
    for img in list(bpy.data.images):
        base = img.name.rsplit(".", 1)[0]
        if (img.name[-4:-3] == "." and img.name[-3:].isdigit()
                and img.users == 0 and base in bpy.data.images):
            dropped.append(img.name)
            bpy.data.images.remove(img)
    if dropped:
        print("[purge] orphaned duplicate image datablocks removed: %s" % dropped)

    print("--- embedded images (texture budget law: nothing this pass adds over 1 MB)")
    for i in sorted(bpy.data.images, key=lambda x: x.name):
        if i.packed_file is None:
            continue
        mb = i.packed_file.size / 1024 / 1024
        print("  %s  %-26s %-12s %9d B  %.3f MB%s"
              % ("OVER" if mb > 1.0 else "    ", i.name, str(tuple(i.size)),
                 i.packed_file.size, mb,
                 "   <- pre-existing legacy sheet, KEPT (fossil law)"
                 if "legacy" in i.name else ""))

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    print("=== TRI REGISTER")
    for n, (t, k, p, q) in totals.items():
        print("    %-26s %4d tris  %d meshes  %d/%d gates" % (n, t, k, p, q))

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
    #: `--solve` PRINTS the clearance scales it measures and does not save them.
    #: They go into the configs by hand, so a run is deterministic and a later
    #: library rebuild that changes a fit FAILS THE GATE instead of being quietly
    #: absorbed by a solver -- a silent auto-fix is how a design number becomes
    #: whatever the geometry happened to need that day.
    SOLVE = "--solve" in argv
    sys.exit(main("--apply" in argv))
