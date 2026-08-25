"""Arm, armour and tone the two APPROVED horde bodies.  Re-runnable, idempotent.

    blender -b --factory-startup --python arm_horde.py -- [orc|goblin|both] [--apply]

Dry run by default; `--apply` is the only thing that writes a blend.

WHY THIS IS NOT `build_unit.py -- build`
---------------------------------------
`build` DERIVES a unit from its parent and its first act is to DELETE every object
its config names.  Both horde bodies are ACCEPTED by Caleb (8/18, "all the other
basics for each model looks great"): the orc carries 231 moved verts, a hand-fixed
tusk pair and an 18 deg baked hunch, the goblin 261 moved verts, a face object and
a 21 deg baked hunch.  Rebuilding either from the human donor throws all of that
away.  So this script is the gear equivalent of `retexture`: it touches only NEW
objects and materials and asserts the body's fingerprint, vertex hash and UV hash
are bit-identical end to end.  If arming a man moved a vertex, that is a bug.

THE GRIP IS RUNG 2 -- FRACTION-OF-LENGTH, NOT A COPIED BASIS
------------------------------------------------------------
The 8/24 decree's grip ladder: rung 1 copies `matrix_basis` verbatim, and it is
legal only where the rest bones are BIT-IDENTICAL and the weapon geometry is the
same.  Both horde rigs forfeited rung 1 when `armature_apply` baked their hunch,
and this script MEASURES that rather than quoting it -- orc RightHand 9.288 deg /
59.28 mm from the human's, goblin 10.856 deg / 71.91 mm -- and refuses to run if
the divergence is ever found to be zero, because then the unit should be on rung 1
and somebody has rebuilt a body.

Rung 2 transfers the WORLD RELATIONSHIP instead:

  * the hand-relative ANGLES, which is his basis quaternion byte-for-byte (the
    basis is expressed in the bone-parent frame, so the quaternion IS the
    hand-to-weapon rotation and it survives a rest-bone rotation of the hand);
  * the hand's position as a FRACTION of the weapon's own long axis, re-solved
    against the target weapon's own span -- never a copied raw translation, which
    is the trap that carried a halberd across both shoulders like a yoke;
  * his residual hand-to-shaft offset, carried in the BONE-PARENT FRAME, which
    scales itself by the rig's object scale (1.05 orc, 0.70 goblin) so a small
    man gets a proportionally small offset for free.

THE FLOATING-WEAPON LAW (Caleb, 2026-08-24)
-------------------------------------------
"a weapon keeps its angles but its surface must sit AT the fist."  Measured with
`BVHTree.find_nearest` from the hand bone's MIDPOINT -- never nearest-vertex (his
own sword reads 11.17 mm that way against the surface's 9.02, 2.15 mm of pure PSX
artefact) and never point-to-axis.  Out of tolerance, the weapon is SLID ALONG ITS
OWN LONG AXIS -- angles preserved, exactly as he ruled.  His own benchmarks on the
two donor classes are 9.02 mm (arming sword) and 9.63 mm (spear).

THE ARMOUR IS WIRED, NOT MODELLED
---------------------------------
Every piece is one of the 29 orc / 29 goblin pieces the shared library already
holds, cut from that race's OWN body surface pushed along its own normals.  The
bone, tri count, material and oversized flag all come from the library manifest --
a list a human types is a memory test.  Placement is one translation to the bone
head.  `unit_lib.run_gates` re-measures the fit on THIS posed figure anyway.

THE TONE PASS
-------------
`tone_armour_materials.py` holds absolute luminance targets for six `arm_*`
materials and NOT ONE of them is a horde material, so it cannot tone these blends.
The decree forbids a Wave 0 pipeline refactor, so the horde's targets live in the
configs as `armour_tone` -- per-unit data in the per-unit file -- and are applied
here.  Absolute, therefore idempotent: a second run converges instead of darkening
the armour twice.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMORY = r"D:\Projects\Asset COllector\armory\exports"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

#: in-fist tolerance and the register his own hands measure in.
FIST_TOL_MM = 25.0
FIST_TARGET_MM = 12.0

#: A rig that has NOT lost rest bit-identity does not belong on rung 2.  If this
#: ever measures ~0 the body has been rebuilt and the grip law's rung must change,
#: so the script stops instead of quietly producing a worse placement than rung 1.
MIN_REST_DIVERGENCE_DEG = 1.0

#: A unit inherits every hold STATE its donor has, because a weapon has ONE
#: `matrix_basis` and re-placing it for the attack is what overwrote seven signed
#: resting holds once already.  `holds` is (config key, his measured fist mm,
#: gate-on-fist?).  ONLY the hold the figure SHIPS on is gated at the in-fist
#: register: his standing amendment is that a CARRIED weapon must never be gated
#: on grip distance -- his own spear ATTACK hold puts the palm past the butt cap
#: and measures 29.24 mm, which is the correct reading of a rear-hand thrust, not
#: a floating weapon.
UNITS = {
    "orc": dict(
        cfg="4_orc_bruiser.json",
        donor_unit="human_swordsman",           # his hand, LOCKED 2026-08-19
        donor_obj="he_swordsman_sword",
        donor_arm="PSXRig_swordsman",
        donor_cfg="6_human_swordsman.json",
        holds=[("grip", 9.02, True)],
        ship="grip",
        weapon="or_bruiser_choppa",
        glb=os.path.join(ARMORY, "horde", "choppa.glb"),
        bone="mixamorig:RightHand",
        preserve_scale=False,                   # imported fresh at armory size
    ),
    "goblin": dict(
        cfg="34_goblin_spearman.json",
        donor_unit="human_spearman",            # his hand, LOCKED 2026-08-19
        donor_obj="he_spearman_spear",
        donor_arm="PSXRig_spearman",
        donor_cfg="1_human_spearman.json",
        holds=[("grip", 29.24, False), ("grip_shoulder", 9.63, True)],
        ship="grip_shoulder",                   # what the human spearman ships on
        weapon="gb_spearman_spear",
        glb=None,                               # already in the blend; see the config
        bone="mixamorig:RightHand",
        preserve_scale=True,                    # keeps the 2.05 m world length
    ),
}


# ----------------------------------------------------------- instruments ----

def surface_to_fist(obj, arm, bone):
    """Distance from the hand bone's MIDPOINT to the weapon's nearest SURFACE."""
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


def bone_frame(arm, bone):
    """The frame `matrix_basis` is expressed in for a BONE parent.  Carries the
    armature OBJECT scale, which is why a hand-relative offset transfers to a
    0.70 rig at 0.70 of its size with no new number."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))


def long_axis(obj):
    """Whichever LOCAL axis has the greatest extent.  Recorded trap (8/19): a
    script that assumed poles run along local +Y measured a spear as 0.03 m long
    and aimed three weapons along world +X.  Measure it."""
    co = [v.co for v in obj.data.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    ax = max(range(3), key=lambda i: hi[i] - lo[i])
    return ax, lo, hi


def axis_anchor(obj, ax, lo, hi, f):
    """The point on the weapon's own long axis at fraction `f` of its length,
    centred on the cross-section."""
    p = Vector(((lo[i] + hi[i]) * 0.5 for i in range(3)))
    p[ax] = lo[ax] + (hi[ax] - lo[ax]) * f
    return p


def slide_along_own_axis(obj, metres):
    """Translate along ITS OWN long axis, in the parent-bone frame.  Angles are
    untouched -- the only correction his floating-weapon ruling permits.
    `matrix_basis` is T @ R @ S, so the axis has to be carried through the basis
    ROTATION before it is added to the basis TRANSLATION, or the weapon slides
    along a BONE axis instead of its own."""
    ax, lo, hi = long_axis(obj)
    v = Vector((0, 0, 0))
    v[ax] = 1.0
    b = obj.matrix_basis.copy()
    b.translation = b.translation + (b.to_quaternion() @ (v * metres))
    obj.matrix_basis = b


def srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * max(x, 0.0) ** (1 / 2.4) - 0.055


def srgb_lum(rgb):
    return sum(c * srgb(v) for c, v in zip((0.2126, 0.7152, 0.0722), rgb)) * 255.0


def solve_tone_scale(rgb, target):
    """One scalar on the LINEAR colour: moves V, leaves H and S alone.  sRGB
    luminance is monotone in it, so bisect rather than invert."""
    lo, hi = 1e-4, 60.0
    for _ in range(90):
        mid = (lo + hi) / 2
        if srgb_lum([c * mid for c in rgb]) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def quat_delta_deg(a, b):
    """By the CHORD, never 2*acos(dot): q and -q are the same rotation and acos is
    ill-conditioned near identity on float32."""
    s = -1.0 if a.dot(b) < 0 else 1.0
    return math.degrees(2.0 * math.asin(min(1.0, (a - b * s).magnitude * 0.5)))


def purge(name):
    """Re-runnability.  Remove the object AND its orphaned mesh, or the next run
    creates `<name>_mesh.001` and the `.00x` name-collision gate fires."""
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


# ------------------------------------------------------------ the donor -----

def part_bbox(body, group, wmin=0.5):
    """World bbox of the verts a vertex group actually owns, on the EVALUATED
    mesh -- the armature modifier is what puts them where they render, and the
    bodies carry an un-applied (1, 1.13, 1) object scale, so a local-space box is
    13 % wrong on one axis."""
    gi = body.vertex_groups[group].index
    idx = [v.index for v in body.data.vertices
           if any(g.group == gi and g.weight > wmin for g in v.groups)]
    assert idx, f"{body.name}: nothing weighted to {group}"
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ me.vertices[i].co for i in idx]
    ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def world_bbox(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    pts = [ev.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def helm_benchmark():
    """Caleb's APPROVED kettle hat, as three ratios against the head it sits on.

    Measured live rather than hardcoded, so if his helm ever moves this follows it.
    The discriminating number is HEIGHT: his helm is 0.656x the head's own height
    with its rim at the BROW, which is what makes it a hat and not a bucket.  The
    library's race helms are deliberately oversized (goblin 1.30-1.70x per the
    feasibility audit) and his eye has already rejected that once -- 'goblin t4/t5
    helms swallow the head'."""
    body = bpy.data.objects["he_spearman_body"]
    helm = bpy.data.objects["he_spearman_helm"]
    hlo, hhi = part_bbox(body, "mixamorig:Head")
    lo, hi = world_bbox(helm)
    hw, hd, hh = hhi.x - hlo.x, hhi.y - hlo.y, hhi.z - hlo.z
    b = dict(w=(hi.x - lo.x) / hw, d=(hi.y - lo.y) / hd, h=(hi.z - lo.z) / hh,
             rim_frac=(lo.z - hlo.z) / hh, crown_mm=(hi.z - hhi.z) * 1000.0)
    print(f"  HELM BENCHMARK (he_spearman_helm, his approved kettle hat): "
          f"w {b['w']:.3f}x  d {b['d']:.3f}x  h {b['h']:.3f}x the head, rim at "
          f"{b['rim_frac']*100:.0f}% up the head, crown +{b['crown_mm']:.0f} mm")
    return b


def fit_head_piece(o, body, bench, mode):
    """Re-seat a library head piece against his kettle hat's own contract.

    Two constraints, exactly solvable: the RIM lands at the brow (his rim_frac up
    the wearer's own head) and the CROWN clears the skull by his crown margin.
    `mode` decides the other two axes, and the separation table (research sec 5)
    is why they differ:
      * `broad`   -- width and depth to his ratios too: a broad-brimmed pot that
                     sits AROUND the skull.  The goblin's 44 px read IS the brim.
      * `flatten` -- width and depth left exactly as the library built them, so the
                     orc keeps a TIGHT flat munition cap.  Giving the orc a brim as
                     well would collapse the one silhouette difference the two
                     horde bodies are supposed to have.
    Returns the scale vector and the world lift, both reported."""
    hlo, hhi = part_bbox(body, "mixamorig:Head")
    lo, hi = world_bbox(o)
    hw, hd, hh = hhi.x - hlo.x, hhi.y - hlo.y, hhi.z - hlo.z
    rim_z = hlo.z + bench["rim_frac"] * hh
    crown_z = hhi.z + bench["crown_mm"] / 1000.0
    sz = (crown_z - rim_z) / (hi.z - lo.z)
    if mode == "browbox":
        # HANDS OFF.  A `browbox` piece is built by
        # tools/blender/units/redesign_race_helms.py and carries its fit in its
        # VERTICES, seated above the wearer's own measured eye row rather than at
        # his kettle's 47.5 % rim -- which is 22 mm below the orc's eyes and only
        # reads on the kettle because a BRIM flares away from the face.  Re-fitting
        # it here would put a brimless box back over the eyes.  See the config's
        # `helm_rebuild` block; that tool must be re-run after this one.
        print(f"      head fit [browbox]: left alone -- owned by "
              f"redesign_race_helms.py")
        return (1.0, 1.0, 1.0), 0.0
    if mode == "broad":
        sx, sy = bench["w"] * hw / (hi.x - lo.x), bench["d"] * hd / (hi.y - lo.y)
    elif mode == "flatten":
        sx = sy = 1.0
    else:
        raise AssertionError(f"unknown head-fit mode {mode!r}")
    b = o.matrix_basis.copy()
    ctr = (lo + hi) * 0.5
    # Scale about the piece's own centre in WORLD space, then translate so the rim
    # lands on the brow.  Doing it about the bone head instead drags the piece down
    # the neck as it shrinks, which is a different defect wearing the same trousers.
    S = Matrix.Diagonal(Vector((sx, sy, sz)).to_4d())
    world = (Matrix.Translation(ctr) @ S @ Matrix.Translation(-ctr)
             @ o.matrix_world.copy())
    o.matrix_basis = (bone_frame(o.parent, o.parent_bone).inverted() @ world)
    bpy.context.view_layer.update()
    lo2, hi2 = world_bbox(o)
    dz = rim_z - lo2.z
    b2 = o.matrix_basis.copy()
    b2.translation = b2.translation + (bone_frame(o.parent, o.parent_bone)
                                       .inverted().to_3x3() @ Vector((0, 0, dz)))
    o.matrix_basis = b2
    bpy.context.view_layer.update()
    lo3, hi3 = world_bbox(o)
    print(f"      head fit [{mode}]: scale ({sx:.4f}, {sy:.4f}, {sz:.4f})  lift "
          f"{dz*1000:+.1f} mm  ->  w {(hi3.x-lo3.x)/hw:.3f}x  d "
          f"{(hi3.y-lo3.y)/hd:.3f}x  h {(hi3.z-lo3.z)/hh:.3f}x the head, rim at "
          f"{(lo3.z-hlo.z)/hh*100:.0f}%, crown {(hi3.z-hhi.z)*1000:+.0f} mm")
    assert abs((lo3.z - hlo.z) / hh - bench["rim_frac"]) < 0.02, "rim did not land"
    assert abs((hi3.z - hhi.z) * 1000 - bench["crown_mm"]) < 3.0, "crown did not land"
    return (sx, sy, sz), dz


def read_donor(spec):
    """Open the human master READ-ONLY and measure the relationship rung 2 moves.

    Nothing is ever written to this file.  Every hold is cross-checked against the
    fist distance it is recorded as measuring, so a drifted blend or a drifted
    config is loud rather than silently authoritative."""
    bpy.ops.wm.open_mainfile(filepath=HUMAN)
    arm = bpy.data.objects[spec["donor_arm"]]
    obj = bpy.data.objects[spec["donor_obj"]]
    cfg = json.load(open(os.path.join(CFG_DIR, spec["donor_cfg"])))
    bench = helm_benchmark()
    print(f"  DONOR {spec['donor_obj']} ({spec['donor_unit']}, his hand, LOCKED 8/19)")
    out = {"__helm_benchmark__": bench}
    for key, expect_mm, gated in spec["holds"]:
        g = cfg[key][spec["donor_obj"]]
        his_quat = Quaternion(g["quat"])

        # Put the donor ON the hold being measured.  The object in the file sits on
        # ONE of its recorded holds -- he_spearman_spear ships on `grip_shoulder`,
        # 436.6 mm and 49.8 deg from `grip` -- and measuring whatever happens to be
        # loaded is how the wrong hold gets propagated to a whole race.
        obj.rotation_mode = 'QUATERNION'
        obj.parent_bone = g["bone"]
        obj.matrix_basis = (Matrix.Translation(Vector(g["loc"]))
                            @ his_quat.to_matrix().to_4x4()
                            @ Matrix.Diagonal(obj.matrix_basis.to_scale().to_4d()))
        bpy.context.view_layer.update()

        d, mid, _ = surface_to_fist(obj, arm, g["bone"])
        F = bone_frame(arm, g["bone"])
        m_local = F.inverted() @ mid                 # hand midpoint in the bone frame
        ax, lo, hi = long_axis(obj)
        span = hi[ax] - lo[ax]

        # Where along the shaft his hand sits, and the residual off-axis offset --
        # the two quantities rung 2 transfers.  The fraction is solved in the
        # weapon's own local space so it is a property of the weapon; the residual
        # is expressed in the BONE frame so it scales with the target rig.
        w_local = obj.matrix_basis.inverted() @ m_local
        f = (w_local[ax] - lo[ax]) / span
        residual = m_local - (obj.matrix_basis @ axis_anchor(obj, ax, lo, hi, f))

        print(f"    `{key}`: long axis {'XYZ'[ax]}, local span {span:.4f} m, "
              f"axial fraction f = {f:+.5f}")
        print(f"      residual (bone frame) {tuple(round(v, 5) for v in residual)}"
              f"   surface-to-fist {d*1000:6.2f} mm"
              f"{'   [GATED: this is the shipped hold]' if gated else '   [carried hold -- never gated on fist distance]'}")
        assert abs(d * 1000 - expect_mm) < 1.0, (
            f"his `{key}` hold measures {d*1000:.2f} mm, not the recorded "
            f"{expect_mm} mm -- the human master or the config has moved")
        out[key] = dict(quat=his_quat, f=f, residual=residual, fist_mm=d * 1000.0,
                        bone=g["bone"], span=span, gated=gated)
    return out


def rest_divergence(arm, human_rest):
    """Worst rest-bone rotation delta against the human, and the grip bone's own.
    This is the GATE ON THE RUNG, measured on the file, every run."""
    worst, worst_n = 0.0, None
    per = {}
    for b in arm.data.bones:
        h = human_rest[b.name]
        dd = quat_delta_deg(b.matrix_local.to_quaternion(), h.to_quaternion())
        dt = (b.matrix_local.translation - h.translation).length * 1000.0
        per[b.name] = (dd, dt)
        if dd > worst:
            worst, worst_n = dd, b.name
    return worst, worst_n, per


# --------------------------------------------------------------- the job ----

def arm_unit(tag, apply):
    spec = UNITS[tag]
    cfg = L.load_config(os.path.join(CFG_DIR, spec["cfg"]))
    blend = os.path.join(ROOT, cfg["blend"])
    print("=" * 78)
    print(f"=== {cfg['name']}  ({cfg['blend']})   {'APPLY' if apply else 'DRY RUN'}")
    print("=" * 78)

    donor = read_donor(spec)
    bench = donor.pop("__helm_benchmark__")
    human_rest = {b.name: b.matrix_local.copy()
                  for b in bpy.data.objects["PSXRig_spearman"].data.bones}

    bpy.ops.wm.open_mainfile(filepath=blend)
    body = bpy.data.objects[cfg["body"]]
    arm = bpy.data.objects[cfg["armature"]]
    bone = spec["bone"]

    fp0, v0, uv0 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    print(f"\nBEFORE  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")
    assert fp0 == L.FINGERPRINT, f"the shipped body is already off-fingerprint: {fp0}"

    # ---- the rung gate ---------------------------------------------------- #
    worst, worst_n, per = rest_divergence(arm, human_rest)
    gd, gt = per[bone]
    print(f"  REST-BONE DIVERGENCE vs the human: worst {worst:.3f} deg ({worst_n}), "
          f"{bone.split(':')[-1]} {gd:.3f} deg / {gt:.2f} mm")
    assert worst > MIN_REST_DIVERGENCE_DEG, (
        f"{cfg['name']}: rest bones are within {worst:.4f} deg of the human -- this "
        f"rig QUALIFIES FOR RUNG 1 and must copy the basis verbatim, not re-solve it")
    print(f"  => rung 1 correctly unavailable; rung 2 (fraction-of-length) it is")

    # ---- the weapon ------------------------------------------------------- #
    if spec["glb"]:
        purge(spec["weapon"])
        w = L.import_gear(spec["glb"], spec["weapon"])
    else:
        w = bpy.data.objects[spec["weapon"]]
        print(f"    reusing the in-blend {w.name} "
              f"({len(w.data.vertices)}v, mats {[m.name for m in w.data.materials]}) "
              f"-- re-importing would cost its sheet UVs")
    w_v0 = L.vhash(w)

    scale = w.matrix_basis.to_scale() if spec["preserve_scale"] else Vector((1, 1, 1))
    ax, lo, hi = long_axis(w)
    F = bone_frame(arm, bone)
    pb = arm.pose.bones[bone]
    mid_world = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    m_local = F.inverted() @ mid_world

    w.rotation_mode = 'QUATERNION'
    w.parent = arm
    w.parent_type = 'BONE'
    w.parent_bone = bone
    w.matrix_parent_inverse = Matrix.Identity(4)
    for m in list(w.modifiers):
        if m.type == 'ARMATURE':
            w.modifiers.remove(m)

    print(f"\n  RUNG 2 SOLVE on a {hi[ax]-lo[ax]:.4f} m local span "
          f"(long axis {'XYZ'[ax]}), his quaternions verbatim")
    solved = {}
    for key, dn in donor.items():
        R = dn["quat"].to_matrix().to_4x4() @ Matrix.Diagonal(scale.to_4d())
        t = (m_local - dn["residual"]) - (R @ axis_anchor(w, ax, lo, hi, dn["f"]))
        w.matrix_basis = Matrix.Translation(t) @ R
        bpy.context.view_layer.update()
        d, mid, hit = surface_to_fist(w, arm, bone)

        if dn["gated"] and d * 1000 > FIST_TOL_MM:
            # Bisect on the SLIDE, do not solve it: the surface distance is not
            # linear in the slide (the fist is off the axis), so an algebraic
            # answer is a confident wrong one.  Measure at each step.
            base = w.matrix_basis.copy()
            best, best_s = d, 0.0
            for i in range(81):
                s = -0.20 + 0.40 * i / 80.0
                w.matrix_basis = base.copy()
                slide_along_own_axis(w, s)
                bpy.context.view_layer.update()
                dd, _, _ = surface_to_fist(w, arm, bone)
                if abs(dd * 1000 - FIST_TARGET_MM) < abs(best * 1000 - FIST_TARGET_MM):
                    best, best_s = dd, s
            w.matrix_basis = base.copy()
            if best_s:
                slide_along_own_axis(w, best_s)
            bpy.context.view_layer.update()
            d, mid, hit = surface_to_fist(w, arm, bone)
            print(f"    slid {best_s*1000:+.1f} mm along its own long axis -> "
                  f"{d*1000:.2f} mm (angles untouched)")

        b = w.matrix_basis.copy()
        solved[key] = dict(loc=[round(v, 5) for v in b.translation],
                           quat=[round(v, 5) for v in b.to_quaternion()],
                           fist=d * 1000.0)
        print(f"    `{key}`  f={dn['f']:+.5f}  surface-to-fist {d*1000:7.2f} mm  "
              f"(his {dn['fist_mm']:.2f} mm)"
              f"{'   GATED' if dn['gated'] else '   carried, ungated'}")
        print(f"      loc {tuple(solved[key]['loc'])}  quat {tuple(solved[key]['quat'])}")
        if dn["gated"]:
            assert d * 1000 <= FIST_TOL_MM, (
                f"FLOATING WEAPON on `{key}`: {d*1000:.1f} mm from the fist, "
                f"tolerance {FIST_TOL_MM} mm")

    # Ship on the state the unit's roster row is judged in.
    ship = spec["ship"]
    b = solved[ship]
    w.matrix_basis = (Matrix.Translation(Vector(b["loc"]))
                      @ Quaternion(b["quat"]).to_matrix().to_4x4()
                      @ Matrix.Diagonal(scale.to_4d()))
    bpy.context.view_layer.update()
    d, mid, hit = surface_to_fist(w, arm, bone)
    print(f"    SHIPS ON `{ship}`: {d*1000:.2f} mm, hand midpoint "
          f"{tuple(round(v,4) for v in mid)}, nearest surface "
          f"{tuple(round(v,4) for v in hit)}")
    print(f"    world length {max(w.dimensions):.4f} m   "
          f"{sum(len(p.vertices)-2 for p in w.data.polygons)} tris   "
          f"basis scale {tuple(round(v,5) for v in w.matrix_basis.to_scale())}")
    assert L.vhash(w) == w_v0, "the grip solve moved a weapon vertex"

    # The config is the record; the script is the derivation.  If they ever
    # disagree, say so loudly rather than letting the script quietly win.
    for key in solved:
        rec = (cfg.get(key) or {}).get(spec["weapon"])
        if not rec:
            print(f"    [NOTE] config has no `{key}` block for {spec['weapon']} -- "
                  f"record it: {json.dumps(solved[key])}")
            continue
        dl = (Vector(solved[key]["loc"]) - Vector(rec["loc"])).length * 1000.0
        dd = quat_delta_deg(Quaternion(solved[key]["quat"]), Quaternion(rec["quat"]))
        print(f"    config `{key}` agrees with the solve: {dl:.4f} mm / {dd:.4f} deg")
        assert dl < 0.02 and dd < 0.02, (
            f"{spec['weapon']}: the solve and the recorded config `{key}` disagree "
            f"({dl:.3f} mm / {dd:.3f} deg).  Update the config, do not ignore this.")

    # ---- the armour ------------------------------------------------------- #
    print(f"\n  ARMOUR from the shared library (bone, tris, material and the "
          f"oversized flag all come FROM THE MANIFEST)")
    total = 0
    head_fit = cfg.get("armour_head_fit") or {}
    for name, r in L.armour_pieces(cfg):
        purge(name)
        o = L.import_gear(os.path.join(L.ARMOUR_ROOT, r["glb"].replace("/", os.sep)),
                          name, verbose=False)
        L.place_armour(o, arm, r["bone"])
        total += r["tris"]
        fit = L.armour_fit(o, body)
        print(f"    {name:28s} t{r['tier']} {r['tris']:3d} tris {r['material']:16s} "
              f"{r['bone'].split(':')[-1]:13s} inside {fit['inside']}/{fit['near']} of "
              f"{fit['verts']}  standoff {fit['worst_out_mm']:6.1f} mm"
              f"{'  [oversized]' if r['oversized'] else ''}")
        if r["piece"] in head_fit:
            fit_head_piece(o, body, bench, head_fit[r["piece"]])
            fit = L.armour_fit(o, body)
            print(f"      after fit: inside {fit['inside']}/{fit['near']} of "
                  f"{fit['verts']}  standoff {fit['worst_out_mm']:6.1f} mm")
    # Nothing may sit on the Head bone without a fit rule: the library's race
    # helms are deliberately oversized and an unfitted one is the exact defect
    # Caleb has already rejected once.
    unruled = [r["piece"] for _, r in L.armour_pieces(cfg)
               if r["bone"] == "mixamorig:Head" and r["piece"] not in head_fit]
    assert not unruled, (
        f"{cfg['name']}: head pieces {unruled} carry no `armour_head_fit` rule -- "
        f"the library builds race helms oversized (goblin 1.30-1.70x) and his eye "
        f"has already ruled that they swallow the head")

    # ---- the tone pass ---------------------------------------------------- #
    print(f"\n  TONE PASS (absolute targets from the config -- idempotent)")
    tone = {k: v for k, v in (cfg.get("armour_tone") or {}).items()
            if isinstance(v, (int, float))}
    assert tone, f"{cfg['name']}: no numeric `armour_tone` targets in the config"
    seen = set()
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if not m.name.startswith("arm_"):
            continue
        assert m.name in tone, (
            f"{m.name} is on this figure and has NO tone target -- an untoned "
            f"library material reads as a white slab (arm_steel shipped at L 194.5 "
            f"against a body benchmark of 89.1)")
        seen.add(m.name)
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        assert bsdf, f"{m.name} has no Principled node"
        inp = bsdf.inputs["Base Color"]
        assert not inp.is_linked, (
            f"{m.name}: Base Color is LINKED, so `default_value` is inert and "
            f"setting it changes nothing (global ledger, 2026-08-14 lesson 8)")
        rgb = list(inp.default_value[:3])
        before = srgb_lum(rgb)
        k = solve_tone_scale(rgb, tone[m.name])
        new = [min(1.0, c * k) for c in rgb]
        after = srgb_lum(new)
        inp.default_value = (*new, 1.0)
        # Workbench TEXTURE shading reads the VIEWPORT colour for an untextured
        # slot, so without this every review render keeps showing the old value.
        m.diffuse_color = (*new, 1.0)
        print(f"    {m.name:18s} L {before:6.1f} -> {after:6.1f}  (target "
              f"{tone[m.name]:.1f}, scale {k:.3f})  users {m.users}")
        assert abs(after - tone[m.name]) < 0.6, (
            f"{m.name} landed at {after:.1f}, wanted {tone[m.name]}")
    missing = set(tone) - seen
    if missing:
        print(f"    [note] not on this figure, nothing to do: {sorted(missing)}")

    # ---- the body must be untouched --------------------------------------- #
    fp1, v1, uv1 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    assert (fp1, v1, uv1) == (fp0, v0, uv0), (
        f"arming the man changed the BODY: {fp0}/{v0}/{uv0} -> {fp1}/{v1}/{uv1}")
    print(f"\nAFTER   fingerprint {fp1}  vhash {v1}  uvhash {uv1}  (all unchanged)")

    body_tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    extra = sum(sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
                for n in cfg.get("extra_meshes", []) if n in bpy.data.objects)
    print(f"  WHOLE MAN: {body_tris} body + {extra} extra meshes + {total} armour "
          f"= {body_tris + extra + total} tris  (roster register 434-903)")

    print("\n--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)

    print("\n--- embedded images (texture budget law: none over 1 MB)")
    for img in sorted(bpy.data.images, key=lambda i: i.name):
        if img.packed_file is None:
            continue
        mb = img.packed_file.size / 1024 / 1024
        print(f"  {'OVER' if mb > 1.0 else '    '}  {img.name:26s} {tuple(img.size)} "
              f"{img.packed_file.size:>9,d} B  {mb:.3f} MB")

    # SHIPPING STATE: selection is saved in the .blend and these renders go to his
    # phone.  Deselect everything rather than remembering to tidy up per run.
    for x in bpy.data.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        bpy.context.preferences.filepaths.save_version = 0      # no .blend1
        bpy.ops.wm.save_mainfile(filepath=blend, compress=True)
        b1 = blend + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print(f"=== saved {blend}")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return True


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    apply = "--apply" in argv
    which = [a for a in argv if a in UNITS] or ["orc", "goblin"]
    for tag in which:
        arm_unit(tag, apply)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
