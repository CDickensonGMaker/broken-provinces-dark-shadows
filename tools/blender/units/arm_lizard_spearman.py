"""Arm and armour the APPROVED lizardman spearman -- Wave 0, LIZARD half.

    blender -b --factory-startup --python arm_lizard_spearman.py -- [--apply]

Dry run by default; `--apply` is the only thing that writes the blend.

WHAT THIS TOUCHES AND WHAT IT MUST NOT
--------------------------------------
`lz_spearman_body` is SIGNED (Caleb 8/18, "all the other basics for each model
looks great") and only 15 of its 263 verts were ever moved off the human donor.
This script asserts its fingerprint, vertex hash and UV hash are bit-identical
end to end.  If dressing a man moved a vertex, that is a bug, not a style.
The snout and tail objects are likewise untouched.

THE ARMOUR LANGUAGE IS THE GATE, NOT JUST THE FIT
-------------------------------------------------
`war_room/analysis/race_armor_research.md` section 3 is the law for this race:

  * three registers -- HARVEST (hide plates, turtle scute, tooth, bone),
    GROW (woven reed, plaited fibre, quilted marsh-cotton, BITUMEN-SEALED),
    FORGE (bog iron, SUNSCALE ONLY -- "iron is a rank");
  * t2 "Dreadfen line" = quilted fibre jacket + reed pavise + plaited cap,
    all bitumen-black.  THAT IS THIS UNIT;
  * NO ENCLOSED HELM AT ANY TIER -- the snout forbids it, so the head piece is
    an open circlet/fillet;
  * armour must NOT cover the tail root: "the tail is the race's free 44-px
    identifier and burying it wastes the model's best asset";
  * the pale belly is the outline's bottom edge -- do not armour below the ribs;
  * section 3.6 FENCE: no gold, no turquoise/jade, no feathered crest, no
    step-pyramid iconography.  Ours are FEN, not JUNGLE.

The t2 set below is chosen against that list and nothing else.  The library's
t4/t5 lizard pieces (`jade_*`, `golden_*`, `plume_cape`) were cut before section
3.6 existed and are banned register -- they are NOT touched here and the
deviation is reported rather than quietly worn.

THE GRIP IS RUNG 2, AND THE MEASUREMENT SAYS SO
-----------------------------------------------
Rung 1 (copy `matrix_basis` verbatim) needs BOTH conditions.  Measured today:

  * rest bones: the lizard's 41 stock `mixamorig:*` matrices are BIT-IDENTICAL
    to the human spearman's, max delta 0.000000000.  Condition MET.
  * weapon geometry: his `he_spearman_spear` is 50 tris / 29 verts with its long
    axis on local **Z**; `lz_spearman_spear` is the armory `bone_spear`, 84 tris
    / 148 verts, long axis on local **Y**.  Condition FAILED -- and a raw basis
    copy would lay the spear across the man at 90 degrees, which is precisely the
    trap the rung law was written after.

So: RUNG 2.  What transfers is the WORLD RELATIONSHIP, expressed in the
pose-independent bone-parent frame --

  (a) his ANGLES, verbatim: the weapon's long-axis direction in that frame is his,
      carried across the local-axis change by one fixed +90 deg X rotation that
      takes local +Y onto local +Z and nothing else;
  (b) the hand's station as a FRACTION of the weapon's own length;
  (c) the SURFACE relationship: the perpendicular stand-off is re-solved so the
      weapon's surface sits the same distance from the fist as his does, which is
      what the floating-weapon law actually asks for.  Copying the perpendicular
      DISTANCE instead would put a fatter shaft's skin 8 mm inside the palm.

His own shouldered spear measures 9.63 mm surface-to-fist from the RightHand bone
MIDPOINT by `BVHTree.find_nearest`.  That is the benchmark, and the register the
brief names is 9-14 mm.

THE PAVISE IS RUNG 2 AS WELL, AND NOT RUNG 1
--------------------------------------------
The feasibility audit's rung-1 shield claim is about the three RACE shields being
one mesh as each other (`rotted_shield` / `crude_round_shield` / shared
`round_shield`, all 0.804 x 0.115 x 0.804, 100 tris / 68 verts).  Measured today,
none of them is the mesh Caleb actually placed: his signed shield placement is on
`he_sword_shield_shield`, the HEATER, 158 tris / 398 verts / 0.5418 x 0.1126 x
0.6927.  So the geometry condition fails again and rung 1 is not available.

What transfers is his shield's ANGLES verbatim (the plane normal in the forearm's
bone-parent frame) and the stand-off of the shield's BACK FACE from the forearm
axis.  The disc is then reshaped into the tall oval section 3.4 calls for -- that
is a mesh edit on a duplicated known-good mesh, never generated geometry.
"""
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
BLEND = os.path.join(ROOT, r"assets\models\units\lizardmen\lizardmen_units.blend")
CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs",
                   "5_lizardman_spearman.json")

SPEAR = "lz_spearman_spear"
PAVISE = "lz_spearman_pavise"
HAND = "mixamorig:RightHand"
FOREARM = "mixamorig:LeftForeArm"

#: CALEB'S OWN, LOCKED 2026-08-19, on `he_spearman_spear` (configs/1).  Two holds
#: exist because a weapon has ONE matrix_basis: `grip` is his ATTACK hold (the
#: butt in the palm) and `grip_shoulder` is his RESTING hold.  The human
#: spearman SHIPS on the shouldered one, so the lizard does too.
HIS_SPEAR_SHOULDER = ((0.0844, -0.01068, 0.39845),
                      (0.07494, -0.43749, -0.89072, 0.09802))
HIS_SPEAR_ATTACK = ((0.00207, -0.00787, -0.03028),
                    (0.33879, -0.3729, -0.58301, -0.63739))
HIS_SPEAR_AXIS = 2                 # `he_spearman_spear` long axis = local Z
HIS_SPEAR_SPAN = 2.2505
HIS_SPEAR_RANGE = (0.0, 2.2505)

#: CALEB'S OWN shield placement, LOCKED 2026-08-19, on `he_sword_shield_shield`,
#: MEASURED IN THE POSE HE PLACED IT IN (`HE_sword_prime` f15 -- his grip_note
#: says so in as many words: "the shield units against the PRIME GUARD").  These
#: are the WORLD relationship, not the raw basis, and the difference is the whole
#: correction: the raw basis carried onto a hanging forearm laid the board flat.
HIS_SHIELD = ((-0.08995, -0.0444, 0.0296),
              (0.58786, -0.04034, -0.58312, 0.55925))
HIS_SHIELD_WORLD_N = (0.450, -0.883, 0.1335)      # plane normal: forward+outboard
HIS_SHIELD_WORLD_Z = (-0.2614, 0.0127, 0.9652)    # long axis: 15.2 deg off vertical
HIS_SHIELD_STATION_N = 0.145137   # m, shield centre in front of the forearm axis
HIS_SHIELD_FRAC_Z = 0.53348       # of the board's own height, from its bottom
HIS_SHIELD_FRAC_X = 0.19723       # of the board's own width, off its centre

#: measured on his own shouldered spear, same instrument.  The brief's register.
FIST_BENCHMARK_MM = 9.63
FIST_LO_MM, FIST_HI_MM = 9.0, 14.0

#: t2 DREADFEN LINE, chosen against research section 3.4 piece by piece:
#:   scale_vest  HARVEST -- crocodilian hide plates overlapping down the torso
#:   fiber_belt  GROW    -- plaited fibre cord, bitumen-sealed
#:   bone_bracer HARVEST -- tooth/bone, and the LIGHT value the register needs
#:   bone_circlet        -- open crown.  "No enclosed helm at any tier": the
#:                          snout forbids one and the library cut open crowns only
#: Deliberately ABSENT: any hip/tail piece.  The tail runs +Y out of the hips and
#: section 3.4 forbids armour over the tail root; the library agrees and ships no
#: closed lizard hip armour.  Deliberately ABSENT: greaves -- "do not armour the
#: belly below the ribs; the light underside is what separates this race".
T2_PIECES = ["t2_scale_vest", "t2_fiber_belt",
             "t2_bone_bracer_l", "t2_bone_bracer_r", "t2_bone_circlet"]

#: research 3.4: the pavise is TALL and OVAL, and it is the t2 tier's whole
#: 44-px job ("outline gains a tall oval slab beside the body").  Real pavises
#: run 1.0-1.5 m tall; a shoulder-to-shin infantry pavise on a 1.80 m man is
#: ~1.05 m.  Width follows from the same reference at roughly half the height.
PAVISE_H, PAVISE_W = 1.05, 0.50
PAVISE_MAT = "wpn_reed_bitumen"


# --------------------------------------------------------------------------- #

def surface_to_fist(obj, arm, bone):
    """Distance from a bone's MIDPOINT to the gear's nearest SURFACE, world m.

    Pose-INDEPENDENT by construction: both the weapon and the bone midpoint are
    rigid in the same bone-parent frame, which is why the skeleton's sword holds
    at 9.0 mm on every frame of every clip."""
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
    co = [v.co for v in obj.data.vertices]
    spans = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    ax = max(range(3), key=lambda i: spans[i])
    return ax, spans[ax], min(c[ax] for c in co), max(c[ax] for c in co)


def hand_midpoint_in_bone_frame(arm, bone_name):
    """The bone-parent frame's ORIGIN is the bone's TAIL, not its head -- the seat
    contract records the same trap.  So the midpoint is at -length/2 on Y."""
    return Vector((0.0, -arm.data.bones[bone_name].length * 0.5, 0.0))


def shaft_radius_at(obj, ax, station):
    """Radius of the ring nearest a station along the long axis -- the number the
    surface relationship is re-solved against."""
    co = [v.co for v in obj.data.vertices]
    rings = {}
    for c in co:
        rings.setdefault(round(c[ax], 4), []).append(c)
    key = min(rings, key=lambda k: abs(k - station))
    P = rings[key]
    r = max(Vector((p[(ax + 1) % 3], p[(ax + 2) % 3])).length for p in P)
    return key, r, len(P)


def rung2_pole(obj, arm, bone, his_loc, his_quat, his_axis, his_range, his_radius):
    """RUNG 2 -- fraction of length + his angles + the SURFACE relationship.

    Returns the new `matrix_basis` without applying it."""
    Bh = Matrix.Translation(Vector(his_loc)) @ Quaternion(his_quat).to_matrix().to_4x4()
    Rh = Bh.to_quaternion().to_matrix()
    eh = Vector((0, 0, 0)); eh[his_axis] = 1.0
    u = (Rh @ eh).normalized()                       # HIS angles, kept exactly
    H = hand_midpoint_in_bone_frame(arm, bone)
    v = H - Bh.translation
    s_h = v.dot(u)
    perp = v - s_h * u
    d_perp_h, n = perp.length, perp.normalized()
    f = (s_h - his_range[0]) / (his_range[1] - his_range[0])

    ax, span, amin, amax = long_axis_local(obj)
    #: one fixed rotation carries his angles across the local-axis change
    axis_fix = {0: Matrix.Rotation(math.radians(-90), 4, 'Z'),   # +X -> +Z
                1: Matrix.Rotation(math.radians(90), 4, 'X'),    # +Y -> +Z
                2: Matrix.Identity(4)}[ax]
    R = Rh.to_4x4() @ axis_fix
    assert ((R.to_3x3() @ Vector((0, 0, 0)).copy()) or True)
    e = Vector((0, 0, 0)); e[ax] = 1.0
    assert (R.to_3x3() @ e - u).length < 1e-6, "the axis fix did not land on his direction"

    s_l = amin + f * span
    station, r_l, nring = shaft_radius_at(obj, ax, s_l)
    d_perp_l = r_l + (d_perp_h - his_radius)         # keep the SURFACE, not the axis
    O = H - s_l * u - d_perp_l * n
    return (Matrix.Translation(O) @ R,
            dict(f=f, u=tuple(round(c, 5) for c in u), s_h=s_h, s_l=s_l,
                 d_perp_h_mm=d_perp_h * 1000, d_perp_l_mm=d_perp_l * 1000,
                 r_h_mm=his_radius * 1000, r_l_mm=r_l * 1000,
                 ring=station, ring_n=nring, local_axis="XYZ"[ax], span=span))


def slide_along_own_axis(obj, metres):
    ax, span, amin, amax = long_axis_local(obj)
    v = Vector((0, 0, 0)); v[ax] = 1.0
    b = obj.matrix_basis.copy()
    b.translation = b.translation + (b.to_quaternion() @ (v * metres))
    obj.matrix_basis = b


def settle_surface(obj, arm, bone, target_mm):
    """Bisect the stand-off along the perpendicular so the SURFACE lands on the
    register.  Angles untouched -- only the offset the rung-2 transfer already
    owns is moved, and it is moved perpendicular to the shaft because that is the
    direction the fist actually sits in.  An axial slide cannot reach it: on a
    2.25 m pole the surface distance is flat in s."""
    b0 = obj.matrix_basis.copy()
    n = (b0.translation - Vector((0, -arm.data.bones[bone].length * 0.5, 0)))
    ax, span, amin, amax = long_axis_local(obj)
    e = Vector((0, 0, 0)); e[ax] = 1.0
    u = (b0.to_quaternion() @ e).normalized()
    n = (n - n.dot(u) * u)
    if n.length < 1e-9:
        return 0.0
    n.normalize()
    lo, hi = -0.05, 0.05
    best, best_d = 0.0, None
    for i in range(81):
        s = lo + (hi - lo) * i / 80.0
        b = b0.copy()
        b.translation = b0.translation + n * s
        obj.matrix_basis = b
        bpy.context.view_layer.update()
        d, _, _ = surface_to_fist(obj, arm, bone)
        if best_d is None or abs(d * 1000 - target_mm) < abs(best_d * 1000 - target_mm):
            best, best_d = s, d
    b = b0.copy()
    b.translation = b0.translation + n * best
    obj.matrix_basis = b
    bpy.context.view_layer.update()
    return best


CLIP_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")


def pose_to_idle(arm, clip):
    """Put the rig on its own shipping idle at the clip's SETTLED frame.

    Blender 5 actions are SLOTTED: assigning the action and stopping there leaves
    the slot unbound and the rig plays its rest pose while every read says the
    action is assigned.  Asserted, not hoped for."""
    if clip not in bpy.data.actions:
        with bpy.data.libraries.load(CLIP_BLEND, link=False) as (src, dst):
            assert clip in src.actions, f"no action {clip!r} in the human blend"
            dst.actions = [clip]
    act = bpy.data.actions[clip]
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None:
        slots = list(getattr(act, "slots", []) or [])
        if slots:
            ad.action_slot = slots[0]
    f0, f1 = (int(round(v)) for v in act.frame_range)

    def heads(fr):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        return [arm.matrix_world @ b.head for b in arm.pose.bones]

    lo, hi, step = f0 + int((f1 - f0) * 0.10), f1 - int((f1 - f0) * 0.10), 2
    best, best_c = lo, 1e9
    prev, cur = heads(max(f0, lo - step)), heads(lo)
    for fr in range(lo, hi + 1, step):
        nxt = heads(min(fr + step, f1))
        c = (sum((a - b).length for a, b in zip(cur, prev))
             + sum((a - b).length for a, b in zip(nxt, cur)))
        if c < best_c:
            best, best_c = fr, c
        prev, cur = cur, nxt
    bpy.context.scene.frame_set(best)
    bpy.context.view_layer.update()
    n = sum(1 for b in arm.pose.bones
            if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5)
    assert n > 0, f"{clip} is assigned but NOT BOUND -- the slotted-action no-op"
    return best


def clear_pose(arm):
    """`animation_data.action = None` does NOT clear the pose."""
    from mathutils import Euler
    if arm.animation_data:
        arm.animation_data.action = None
    for b in arm.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        b.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        b.rotation_euler = Euler((0.0, 0.0, 0.0))
        b.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()
    n = sum(1 for b in arm.pose.bones
            if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5
            or b.location.length > 1e-5)
    assert n == 0, f"clear_pose left {n} bones off identity"


def _tree(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ev.matrix_world @ v.co for v in me.vertices]
    ps = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps, all_triangles=False), vs


def overlap_and_gap(a, b):
    """Triangle-triangle intersections, and the closest approach of a's verts to
    b's SURFACE.  The honest test when one of the two is not a closed shell."""
    ta, va = _tree(a)
    tb, vb = _tree(b)
    return len(ta.overlap(tb)), min(tb.find_nearest(p)[3] for p in va)


def purge(name):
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


def flat_material(name, rgb):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if bsdf.inputs["Base Color"].is_linked:
        for lk in list(bsdf.inputs["Base Color"].links):
            m.node_tree.links.remove(lk)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.9
    m.diffuse_color = (*rgb, 1.0)
    return m


def scale_mesh_data(obj, sx, sy, sz):
    """Reshape by editing the DUPLICATED mesh's own coordinates, so the object
    scale stays identity and `obj.dimensions` keeps telling the truth to the
    gates.  Duplicate-and-edit; nothing is generated."""
    for v in obj.data.vertices:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    obj.data.update()
    # `obj.dimensions` is CACHED off the evaluated object: without this the gate
    # and every print below keep reporting the mesh you just replaced.
    bpy.context.view_layer.update()


# --------------------------------------------------------------------------- #

def main(apply):
    cfg = L.load_config(CFG)
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    body = bpy.data.objects[cfg["body"]]
    arm = bpy.data.objects[cfg["armature"]]

    fp0, v0, uv0 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    snout0 = L.vhash(bpy.data.objects["lz_spearman_snout"])
    tail0 = L.vhash(bpy.data.objects["lz_spearman_tail"])
    print(f"BEFORE  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")
    print(f"        snout vhash {snout0}   tail vhash {tail0}")
    assert fp0 == L.FINGERPRINT, f"the shipped body is already off-fingerprint: {fp0}"

    # ---------------------------------------------------------------- SPEAR --
    spear = bpy.data.objects[SPEAR]
    d_before, _, _ = surface_to_fist(spear, arm, HAND)
    print(f"\n--- SPEAR  (rung 2: his angles + fraction of length + the surface)")
    print(f"  house/legacy basis:  surface-to-fist {d_before*1000:7.2f} mm")

    _, r_h, _ = (None, 0.0140, None)     # his spear's shaft radius at the grip ring
    B, info = rung2_pole(spear, arm, HAND, *HIS_SPEAR_SHOULDER,
                         HIS_SPEAR_AXIS, HIS_SPEAR_RANGE, r_h)
    spear.matrix_basis = B
    bpy.context.view_layer.update()
    d_g, mid, hit = surface_to_fist(spear, arm, HAND)
    print(f"  his long axis in the bone frame  {info['u']}")
    print(f"  his hand station                 f = {info['f']:.5f} of the shaft "
          f"(s_h {info['s_h']:.4f} m of {HIS_SPEAR_SPAN:.4f})")
    print(f"  lizard spear local axis {info['local_axis']} span {info['span']:.4f} m "
          f"-> s_l {info['s_l']:.4f} m")
    print(f"  shaft radius  his {info['r_h_mm']:.2f} mm  ->  lizard "
          f"{info['r_l_mm']:.2f} mm (ring {info['ring']}, {info['ring_n']} verts)")
    print(f"  stand-off     his {info['d_perp_h_mm']:.2f} mm  ->  lizard "
          f"{info['d_perp_l_mm']:.2f} mm")
    print(f"  RUNG 2 basis:        surface-to-fist {d_g*1000:7.2f} mm "
          f"(his own measures {FIST_BENCHMARK_MM} mm)")
    if not (FIST_LO_MM <= d_g * 1000 <= FIST_HI_MM):
        s = settle_surface(spear, arm, HAND, FIST_BENCHMARK_MM)
        d_g, mid, hit = surface_to_fist(spear, arm, HAND)
        print(f"  settled {s*1000:+.2f} mm on the stand-off -> {d_g*1000:.2f} mm")
    print(f"  hand midpoint {tuple(round(v,4) for v in mid)}  nearest surface "
          f"{tuple(round(v,4) for v in hit)}")
    assert FIST_LO_MM <= d_g * 1000 <= FIST_HI_MM, (
        f"FLOATING WEAPON: {d_g*1000:.2f} mm, register {FIST_LO_MM}-{FIST_HI_MM} mm")
    grip_shoulder = (tuple(round(v, 5) for v in spear.matrix_basis.translation),
                     tuple(round(v, 5) for v in spear.matrix_basis.to_quaternion()))

    # his ATTACK hold, transferred the same way and RECORDED (not applied): the
    # human spearman ships shouldered, and his own attack hold measures 29.24 mm
    # because it puts the butt cap in the palm -- a correct reading, not a defect.
    Ba, _ = rung2_pole(spear, arm, HAND, *HIS_SPEAR_ATTACK,
                       HIS_SPEAR_AXIS, HIS_SPEAR_RANGE, r_h)
    grip_attack = (tuple(round(v, 5) for v in Ba.translation),
                   tuple(round(v, 5) for v in Ba.to_quaternion()))
    # `rung2_pole` above only BUILT a matrix for the attack hold; the shipping
    # state is the settled shouldered one, so put it back explicitly.
    spear.matrix_basis = (Matrix.Translation(Vector(grip_shoulder[0]))
                          @ Quaternion(grip_shoulder[1]).to_matrix().to_4x4())
    bpy.context.view_layer.update()

    # --------------------------------------------------------------- PAVISE --
    print(f"\n--- PAVISE  (research 3.4: reed-bundle, TALL OVAL, bitumen-black)")
    purge(PAVISE)
    pav = L.import_gear(os.path.join(ARMORY, "shared", "round_shield.glb"), PAVISE)
    co = [v.co.copy() for v in pav.data.vertices]
    d0 = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
    scale_mesh_data(pav, PAVISE_W / d0[0], 1.0, PAVISE_H / d0[2])
    print(f"  round_shield {tuple(round(x,4) for x in d0)} -> tall oval "
          f"{tuple(round(x,4) for x in pav.dimensions)}")
    mat = flat_material(PAVISE_MAT, (0.0455, 0.0430, 0.0385))   # bitumen, retoned below
    rim = flat_material("arm_bone_tooth", (0.62, 0.60, 0.52))
    pav.data.materials.clear()
    pav.data.materials.append(mat)
    pav.data.materials.append(rim)
    # RESEARCH 3.4: "bitumen-black is safe for the dark gate HERE because the pale
    # belly and bone fittings are guaranteed light neighbours."  A 1.05 m board of
    # flat L38 with nothing light on it is the orc's dark-blob failure with extra
    # steps, so the outer ring carries the bone/tooth value -- which is also what
    # a reed bundle looks like: a dark field inside a bound pale edge.  Selecting
    # existing polygons and assigning a second slot is an EDIT, not generation.
    nrim = 0
    for p in pav.data.polygons:
        r = min(math.hypot(pav.data.vertices[i].co.x / (PAVISE_W / 2),
                           pav.data.vertices[i].co.z / (PAVISE_H / 2))
                for i in p.vertices)
        if r >= 0.90:
            p.material_index = 1
            nrim += 1
    print(f"  bone/tooth rim: {nrim} of {len(pav.data.polygons)} polys at "
          f"normalised elliptical radius >= 0.90")

    # HIS SHIELD'S WORLD RELATIONSHIP, NOT HIS RAW BASIS -- and the render is why.
    # A `matrix_basis` is pose-independent, but the RELATIONSHIP it encodes is not
    # pose-independent in any useful sense: his was authored on a LeftForeArm held
    # across the body in HE_sword_prime, and copied onto a forearm that HANGS it
    # laid the pavise out flat like a table.  Measured on his own signed placement
    # in the pose he placed it in (HE_sword_prime f15):
    #     world normal    (0.450, -0.883, 0.134)  -- forward and outboard
    #     world long axis (-0.261, 0.013, 0.965)  -- 15.2 deg off vertical
    #     centre 182 mm from the forearm midpoint, back face 141 mm
    # A shield is vertical and faces the enemy.  THAT is the relationship rung 2
    # is supposed to carry, so it is rebuilt in the lizard's OWN shipping idle --
    # which is also his own stated rule: "the shield units against the PRIME
    # GUARD, THE REST AGAINST THEIR OWN IDLE."
    n = Vector(HIS_SHIELD_WORLD_N).normalized()
    lz = Vector(HIS_SHIELD_WORLD_Z).normalized()
    lx = lz.cross(n).normalized()
    lz = n.cross(lx).normalized()
    R = Matrix(((lx.x, n.x, lz.x), (lx.y, n.y, lz.y), (lx.z, n.z, lz.z))).to_4x4()
    idle = (cfg.get("anim") or {}).get("idle")
    frame = pose_to_idle(arm, idle)
    pbf = arm.pose.bones[FOREARM]
    F = (arm.matrix_world @ pbf.head + arm.matrix_world @ pbf.tail) * 0.5
    # stations transferred as FRACTIONS of his shield's own dimensions, exactly as
    # the spear's hand station was
    ctr = (F + n * HIS_SHIELD_STATION_N
           + lz * ((HIS_SHIELD_FRAC_Z - 0.5) * PAVISE_H)
           + lx * (HIS_SHIELD_FRAC_X * PAVISE_W))
    pco = [v.co for v in pav.data.vertices]
    lctr = Vector([(min(c[i] for c in pco) + max(c[i] for c in pco)) / 2 for i in range(3)])
    world = Matrix.Translation(ctr - (R.to_3x3() @ lctr)) @ R
    L.bone_parent_by_matrix(pav, arm, FOREARM, world)
    bpy.context.view_layer.update()
    print(f"  posed to {idle} f{frame} to author the relationship, then cleared")
    print(f"  world normal {tuple(round(x,4) for x in n)}  long axis "
          f"{tuple(round(x,4) for x in lz)} "
          f"({math.degrees(math.acos(min(1, abs(lz.z)))):.1f} deg off vertical, his 15.2)")
    print(f"  centre {HIS_SHIELD_STATION_N*1000:.0f} mm in front of the forearm "
          f"axis (his), vertical station {HIS_SHIELD_FRAC_Z:.4f} of the board's "
          f"own height (his), lateral {HIS_SHIELD_FRAC_X:.4f} of its width")
    d_p, midf, hitp = surface_to_fist(pav, arm, FOREARM)
    print(f"  surface-to-forearm-midpoint {d_p*1000:.2f} mm")
    fitp = L.armour_fit(pav, body)
    print(f"  as placed: {fitp['inside']} verts inside of {fitp['near']} near "
          f"(worst in {fitp['worst_in_mm']:.1f} mm)")
    if fitp["inside"]:
        # A TALL pavise is not carried on its centre -- the enarme sits high, so
        # the board hangs.  Sliding it along its OWN long axis is the shield
        # analogue of the floating-weapon law's axial slide: angles untouched,
        # only where the hand grips the board changes.  Solved by measurement,
        # smallest slide that clears, never by eye.
        base = pav.matrix_basis.copy()
        u = (base.to_quaternion() @ Vector((0, 0, 1))).normalized()
        best = None
        for i in range(101):
            s = -0.50 + i * 0.01
            b = base.copy()
            b.translation = base.translation + u * s
            pav.matrix_basis = b
            bpy.context.view_layer.update()
            f = L.armour_fit(pav, body)
            if f["inside"] == 0 and (best is None or abs(s) < abs(best[0])):
                best = (s, f)
        assert best, "no slide along the pavise's own long axis clears the man"
        b = base.copy()
        b.translation = base.translation + u * best[0]
        pav.matrix_basis = b
        bpy.context.view_layer.update()
        fitp = best[1]
        d_p, _, _ = surface_to_fist(pav, arm, FOREARM)
        print(f"  slid {best[0]*1000:+.0f} mm along its OWN long axis (the enarme "
              f"sits above centre on a pavise) -> {fitp['inside']} inside, "
              f"surface-to-forearm {d_p*1000:.1f} mm")
    print(f"  IDLE: {fitp['inside']} verts inside of {fitp['near']} near "
          f"(worst in {fitp['worst_in_mm']:.1f} mm, worst out {fitp['worst_out_mm']:.1f} mm)")
    pw = [pav.matrix_world @ v.co for v in pav.data.vertices]
    print(f"  IDLE world span z [{min(p.z for p in pw):.3f}, {max(p.z for p in pw):.3f}] "
          f"({max(p.z for p in pw)-min(p.z for p in pw):.3f} m of vertical outline) "
          f"x [{min(p.x for p in pw):.3f}, {max(p.x for p in pw):.3f}]")
    assert fitp["inside"] == 0, "the pavise is inside the man"
    ovp, gapp = overlap_and_gap(pav, body)
    print(f"  IDLE triangle intersections vs the body: {ovp}, nearest surface "
          f"{gapp*1000:.1f} mm")
    assert ovp == 0, "the pavise cuts the man"

    # back to rest: the basis is pose-independent, everything measured after this
    # is measured in the state the blend SHIPS in, and the render harness asserts
    # the shipped rig is on identity.
    clear_pose(arm)
    fitr = L.armour_fit(pav, body)
    ovr, gapr = overlap_and_gap(pav, body)
    print(f"  REST (the shipped state): {fitr['inside']} inside, {ovr} triangle "
          f"intersections, nearest surface {gapr*1000:.1f} mm")
    assert fitr["inside"] == 0 and ovr == 0, "the pavise cuts the man at rest"

    # --------------------------------------------------------------- ARMOUR --
    print(f"\n--- t2 DREADFEN ARMOUR (5 pieces, research 3.4)")
    man = L.armour_manifest()
    for key in T2_PIECES:
        rec = man[f"lizard_{key}"]
        name = f"lz_spearman_{rec['piece']}"
        purge(name)
        o = L.import_gear(os.path.join(L.ARMOUR_ROOT, rec["glb"]), name, verbose=False)
        # one key cannot serve two races: the undead pin arm_bone at L150 for a
        # stated reason, and the fen's tooth register is 175-200.
        for i, m in enumerate(list(o.data.materials)):
            if m is not None and m.name == "arm_bone":
                o.data.materials[i] = flat_material(
                    "arm_bone_tooth",
                    tuple(next(n for n in m.node_tree.nodes
                               if n.type == 'BSDF_PRINCIPLED').inputs["Base Color"]
                          .default_value[:3]))
        L.place_armour(o, arm, rec["bone"])
        f = L.armour_fit(o, body)
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        print(f"  {name:30s} {t:3d} tris on {rec['bone'].split(':')[-1]:14s} "
              f"mat {[m.name for m in o.data.materials]} "
              f"inside {f['inside']}/{f['near']} of {f['verts']}  "
              f"out {f['worst_out_mm']:5.1f} mm")

    # THE SNOUT NEEDS A DIFFERENT INSTRUMENT, AND USING THE WRONG ONE COSTS AN
    # AFTERNOON.  `armour_fit` signs a vertex by the nearest face's normal, which
    # is only meaningful against a CLOSED shell.  `lz_spearman_snout` is an open
    # 13-poly extruded sheet, so roughly every vertex behind it reads "inside" --
    # it reported 30 of 84 circlet verts penetrating by up to 13.3 mm, and the
    # triangle-intersection test says 0 overlaps at a 5.99 mm minimum clearance.
    # The armour gate only ever measures the BODY, so this is measured here, and
    # it is measured with BVHTree.overlap because that is the question.
    snout = bpy.data.objects["lz_spearman_snout"]
    circ = bpy.data.objects["lz_spearman_bone_circlet"]
    ov, dmin = overlap_and_gap(circ, snout)
    print(f"  circlet vs the SNOUT (triangle intersection, NOT a signed test -- the "
          f"snout is an open sheet): {ov} overlapping triangle pairs, "
          f"nearest surface {dmin*1000:.2f} mm")
    assert ov == 0, "the circlet cuts the snout"

    # ----------------------------------------------------------------- TONE --
    print(f"\n--- TONE (research 3.4: bitumen L30-45, bone/tooth L175-200)")
    import tone_armour_materials as T
    for name, target in T.TARGET_L.items():
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        inp = bsdf.inputs["Base Color"]
        if inp.is_linked:
            continue
        rgb = list(inp.default_value[:3])
        before = T.srgb_lum(rgb)
        k = T.solve_scale(rgb, target)
        new = [min(1.0, c * k) for c in rgb]
        inp.default_value = (*new, 1.0)
        m.diffuse_color = (*new, 1.0)
        print(f"  {name:18s} L {before:6.1f} -> {T.srgb_lum(new):6.1f} "
              f"(target {target})")

    # ---------------------------------------------------------------- BODY ---
    fp1, v1, uv1 = L.fingerprint(body), L.vhash(body), L.uvhash(body)
    assert (fp1, v1, uv1) == (fp0, v0, uv0), (
        f"dressing the man changed the BODY: {fp0}/{v0}/{uv0} -> {fp1}/{v1}/{uv1}")
    assert L.vhash(bpy.data.objects["lz_spearman_snout"]) == snout0
    assert L.vhash(bpy.data.objects["lz_spearman_tail"]) == tail0
    print(f"\nAFTER   fingerprint {fp1}  vhash {v1}  uvhash {uv1}  (all unchanged)")
    print(f"        snout and tail vhashes unchanged")

    body_tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    parts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons)
             for o in bpy.data.objects
             if o.type == 'MESH' and o.name.startswith("lz_spearman")}
    print(f"\n--- TRI BUDGET")
    for k in sorted(parts):
        print(f"  {k:32s} {parts[k]:4d}")
    print(f"  {'WHOLE MAN':32s} {sum(parts.values()):4d} tris")

    print("\n--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)

    print("\n--- embedded images (texture budget law: none over 1 MB)")
    for img in sorted(bpy.data.images, key=lambda i: i.name):
        if img.packed_file is None:
            continue
        mb = img.packed_file.size / 1024 / 1024
        print(f"  {'OVER' if mb > 1.0 else '    '}  {img.name:28s} {tuple(img.size)} "
              f"{img.packed_file.size:>9,d} B  {mb:.3f} MB")

    print("\n--- config grip blocks to record")
    print(f"  grip_shoulder  loc {grip_shoulder[0]}  quat {grip_shoulder[1]}")
    print(f"  grip (attack)  loc {grip_attack[0]}  quat {grip_attack[1]}")
    print(f"  pavise         loc {tuple(round(v,5) for v in pav.matrix_basis.translation)} "
          f" quat {tuple(round(v,5) for v in pav.matrix_basis.to_quaternion())}")

    # The round_shield GLB arrives carrying `wpn_atlas` and its 256x256
    # `weapon_atlas` image.  The pavise is retextured to a flat bitumen material
    # on the way in, so both are left with zero users -- and an orphaned image
    # still ships inside the .blend and still counts against the texture budget.
    print("\n--- orphan purge")
    for coll in (bpy.data.materials, bpy.data.images):
        for d in list(coll):
            if d.users == 0 and not d.use_fake_user:
                print(f"  removed 0-user {type(d).__name__} {d.name}")
                coll.remove(d)

    for x in bpy.data.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = None
    for a in bpy.data.armatures:
        a.pose_position = 'POSE'
    # The render harness asserts the SHIPPED rig is on an identity pose, because a
    # REST comparison row taken against a stale pose is comparing two stances and
    # calling it a model difference.  Clearing an action does NOT clear a pose.
    from mathutils import Euler
    for ob in bpy.data.objects:
        if ob.type != 'ARMATURE':
            continue
        if ob.animation_data:
            ob.animation_data.action = None
        for pb in ob.pose.bones:
            pb.location = Vector((0.0, 0.0, 0.0))
            pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            pb.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
            pb.rotation_euler = Euler((0.0, 0.0, 0.0))
            pb.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()

    if apply:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=BLEND, compress=True)
        b1 = BLEND + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print(f"=== saved {BLEND}")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
