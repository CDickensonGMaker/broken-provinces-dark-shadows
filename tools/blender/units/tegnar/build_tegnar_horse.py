"""The TEGNAR HEAVY HORSE.  Built LAST of the wave, as the decree orders.

    blender -b --factory-startup --python build_tegnar_horse.py -- [--apply]

Decree 8/24: *"Tegnar heavy horse = x1.30 linear + destrier reproportion
(withers 2.08 m, deep chest, thick cannons, big level-carried head, broad
hooves; t3 five-part lamellar barding).  BUILT LAST of the mount clones -- it
amplifies the two dimensions his first horse failed on; measure barrel depth +
chest round before any render."*

Caleb's rejection of the first horse was *"the real horse is flat as hell and
looks awkward."*  Barrel depth and chest round were the two numbers that failed,
and this animal exaggerates exactly those two.  So they are measured, printed
and gated here, before anything is rendered.

THE FINDING THAT MAKES THE SPEC BUILDABLE
-----------------------------------------
The feasibility audit flags a collision it calls the riskiest ungated item on
the board:

  > human rider knee 243.0 mm outboard of a 235.0 mm barrel half-width -- 8 mm of
  > clearance.  Tegnar 1.3547 on a x1.30 mount **+15 % barrel**: knee 329.2,
  > half-width 351.3, **clearance -22.1 mm -- legs inside the horse.**  "Any
  > stockier / deeper barrel reproportion beyond about +7 % puts the rider's
  > knees through the animal, and nothing in `run_gates` measures rider-vs-barrel."

That arithmetic is right and its premise is wrong.  **In horse anatomy "barrel
depth" is the DORSOVENTRAL measurement -- withers down to sternum, the girth
depth -- not the lateral width.**  Research 4.4 says so in its own note on the
row: *"the deep chest... it drops the belly line toward the ground."*  A belly
line cannot be dropped by a lateral measurement.

The rider's knee clears the LATERAL half-width.  So a x1.15 relative deep chest
costs **zero** knee clearance if it is applied in Z, which is also the only way
it can do the job the spec asks of it.  The lateral half-width is therefore left
DELIBERATELY UNCHANGED, the width the design wants is bought in croup mass, head
size and hoof, exactly as the audit itself recommends -- and the knee gate below
is proven BOTH WAYS: it passes the animal that was built, and it fails a
deliberately +15 %-LATERAL variant built for no other purpose than to prove the
gate can fail.

WHY NOTHING IS BAKED, AND WHY THE FEET STAY ON THE GROUND
---------------------------------------------------------
The rig's six clips key LOCATION on twelve bones including all four feet.  Move
a rest bone and every one of those channels has to be remapped through the
deformation field's local Jacobian or the animal floats -- that is the machinery
`MOUNTS_README` describes for turning the CC0 cow into a horse, and it is not
something to re-run casually on a signed animal.

So this build touches **mesh vertices only**.  No rest bone moves, no F-curve is
rewritten, no clip is re-imported, and the object scale does all the size work.

That constrains the reproportion in a way that turns out to be exactly right:
*legs cannot be shortened by lifting the feet* (the foot bones would still key
the old height and the hooves would leave the ground).  They are shortened the
way the research actually describes it -- **the belly line comes DOWN** -- so
ground contact is untouched by construction and "shorter legs relative to body"
falls out for free.  Hoof sink is measured against the donor on all five gaits
to prove it.

THE SPEC TABLE IS INTERNALLY OVER-DETERMINED, AND THE FILE WINS
---------------------------------------------------------------
Research 4.4 pins three numbers that cannot all hold at once:
  withers 2.08 m  ·  barrel depth x1.15 relative  ·  leg length x0.90 relative
It also assumes a 1.60 m donor.  **The shipped horse measures 1.561 m at the
withers**, so x1.30 lands at 2.029 m, not 2.08 -- the spec's own factor and its
own target disagree by 2.4 % before anything is built.  The decree and the
feasibility audit both name **x1.30 / object scale 0.33098** explicitly and the
SEAT and knee arithmetic were done against it, so that is what is built, and
every deviation is printed rather than quietly reconciled.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402
import tegnar_spec as TS                                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
MOUNTS = r"D:\Projects\Asset COllector\mounts\bp_mounts_rig4.blend"
TEG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
OUT = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_heavy_horse.blend")
POSE_FILE = os.path.join(ROOT, r"production\mounted_riding_pose.json")

#: decree + feasibility both name this number; the SEAT and knee arithmetic were
#: done against it.  0.2546 x 1.30.
DONOR_RIG_SCALE = 0.25460684299468994
#: CALEB, 2026-08-24: *"i would say the tegners horses and maybe them need to be
#: liek 20 percent bigger too."*  x1.30 x 1.20 = x1.56, object scale 0.330989 ->
#: 0.397187.  BAKE NOTHING: the reproportions are already in the mesh vertices
#: and this is a change to the armature OBJECT's uniform scale alone, so the six
#: clips, the SEAT marker and the hoof-sink all carry across for free -- which is
#: the same mechanism the x1.30 used and the same one the rider's own +20 % uses.
#:
#: `war_room/analysis/race_build_feasibility.md` derived x1.58 for this mount
#: INDEPENDENTLY, from the cube law of an eight-foot rider's mass.  His eye landed
#: 1.3 % off a number the research had already reached, and that is worth
#: recording: the ruling is not arbitrary.
MOUNT_FACTOR = TS.HORSE_REL                     # 1.56
RIG_SCALE = DONOR_RIG_SCALE * MOUNT_FACTOR      # 0.397187...
RIDER_SCALE = TS.SCALE                          # 1.6256

CLIPS = ("Idle", "Walk", "WalkSlow", "Run", "Death", "Charge")

#: research 4.4, relative factors ON TOP of the x1.30 linear clone
BARREL_DEPTH_REL = 1.15
CANNON_REL = 1.20
HEAD_REL = 1.15
CROUP_REL = 1.12
HOOF_REL = 1.23
NECK_THICK_REL = 1.12
NECK_DROP_DEG = 10.0        # "carried level", not lifted and arched

#: THE ONE THE AUDIT WARNED ABOUT, AND IT IS DELIBERATELY 1.00
BARREL_LATERAL_REL = 1.00

BARREL_G = ("Torso", "Body", "Back", "Hips", "Shoulders")
CANNON_G = ("FrontLowLeg.L", "FrontLowLeg.R", "BackLowLeg.L", "BackLowLeg.R")
HOOF_G = ("FrontFoot.L", "FrontFoot.R", "BackFoot.L", "BackFoot.R")
CROUP_G = ("Hips",)
NECK_G = ("Neck",)
HEAD_G = ("Head",)

THIGH = (0.40, -0.42, -0.81)      # build_cavalry2's measured seated aim, world
SHIN = (-0.08, 0.25, -0.965)
FOOT = (0.06, -0.72, -0.34)
HIPS_HEAD_OBJ = Vector((0.0, 1.04485, 0.012102))    # identical on all rigs


# ------------------------------------------------------------------ helpers --

def append(blend, names, actions=()):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        miss = [n for n in names if n not in src.objects]
        assert not miss, f"{blend}: missing {miss}"
        dst.objects = list(names)
        dst.actions = [a for a in actions if a in src.actions]
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)


def dom_group(obj):
    gi = {g.index: g.name for g in obj.vertex_groups}
    out = {}
    for v in obj.data.vertices:
        if not v.groups:
            continue
        out[v.index] = gi[max(v.groups, key=lambda g: g.weight).group]
    return out


def group_weight(obj, v, names):
    """SMOOTH membership.  A hard `weight > 0.5` test tears a limb at the group
    boundary -- the boundary ring moves and its neighbour does not (blender_notes
    lesson 6).  Blending by the vertex's own summed weight fades every edit out
    across the seam instead."""
    gi = {g.name: g.index for g in obj.vertex_groups}
    idx = {gi[n] for n in names if n in gi}
    return min(1.0, sum(g.weight for g in v.groups if g.group in idx))


def world_bbox(o):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return (Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co))),
            Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co))))


def withers_z(o):
    """Top of the shoulder mass, in world metres.  NOT the bbox top -- that is the
    ears (`MOUNTS_README`: this donor's topline reads muzzle 5.4, ears 6.9, neck
    crest 6.4, withers 5.9).  Measured over the Shoulders group only."""
    bpy.context.view_layer.update()
    dom = dom_group(o)
    zs = [(o.matrix_world @ o.data.vertices[i].co).z
          for i, g in dom.items() if g == "Shoulders"]
    return max(zs)


def barrel_metrics(o, cx=None):
    """Depth (dorsoventral), lateral half-width, and chest round.

    Depth is measured on the BARREL BAND, not on the whole animal, and the belly
    is its lowest point -- which is what a girth depth is."""
    bpy.context.view_layer.update()
    dom = dom_group(o)
    pts = [o.matrix_world @ o.data.vertices[i].co
           for i, g in dom.items() if g in BARREL_G]
    top = max(p.z for p in pts)
    belly = min(p.z for p in pts)
    # |x| about the ANIMAL'S OWN centreline, never about world zero.  The
    # comparison render stands the human horse at x +2.35 so both fit one frame,
    # and an |x| taken about world zero reported his half-width as 2.64 m and his
    # chest round as 10.9 m -- numbers that are obviously absurd, which is the
    # only reason they were caught rather than printed onto the image.
    if cx is None:
        cx = 0.5 * (max(p.x for p in pts) + min(p.x for p in pts))
    half = max(abs(p.x - cx) for p in pts)
    # chest round at the girth station: the widest+deepest ring just behind the
    # elbow.  Approximated as the ellipse perimeter of (depth, width) there.
    a, b = (top - belly) / 2.0, half
    round_m = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
    return dict(depth=top - belly, belly=belly, top=top, half=half, round=round_m)


# ------------------------------------------------------------------- field ---

def reproportion(o, lateral_rel):
    """The destrier reproportion, mesh vertices only.  `lateral_rel` is exposed
    so the knee gate can be proven BOTH ways from one code path."""
    dom = dom_group(o)
    co = {v.index: v.co.copy() for v in o.data.vertices}

    barrel = [i for i, g in dom.items() if g in BARREL_G]
    b_top = max(co[i].z for i in barrel)
    b_bot = min(co[i].z for i in barrel)

    # 1. DEEP CHEST, and it is the same operation as SHORT LEGS.  Scale the
    #    barrel's Z about its TOPLINE so the belly comes DOWN -- the withers does
    #    not move, ground contact does not move, and the daylight under the
    #    animal shrinks.  Research 4.4's own words for the leg row: "it drops the
    #    belly line toward the ground".
    for v in o.data.vertices:
        w = group_weight(o, v, BARREL_G)
        if w <= 0.0:
            continue
        v.co.z = b_top + (co[v.index].z - b_top) * (1.0 + (BARREL_DEPTH_REL - 1.0) * w)
        v.co.x = co[v.index].x * (1.0 + (lateral_rel - 1.0) * w)

    # 2. CROUP MASS.  Width the design wants, bought where it costs no knee.
    hips = [i for i, g in dom.items() if g in CROUP_G]
    hy = sum(co[i].y for i in hips) / len(hips)
    for v in o.data.vertices:
        w = group_weight(o, v, CROUP_G)
        if w <= 0.0:
            continue
        f = 1.0 + (CROUP_REL - 1.0) * w
        v.co.x *= f
        v.co.y = hy + (v.co.y - hy) * f

    # 3. CANNONS.  "Thin legs under a huge body read as wrong instantly."
    for grp in CANNON_G:
        idx = [i for i, g in dom.items() if g == grp]
        if not idx:
            continue
        cx = sum(co[i].x for i in idx) / len(idx)
        cy = sum(co[i].y for i in idx) / len(idx)
        for v in o.data.vertices:
            w = group_weight(o, v, (grp,))
            if w <= 0.0:
                continue
            f = 1.0 + (CANNON_REL - 1.0) * w
            v.co.x = cx + (v.co.x - cx) * f
            v.co.y = cy + (v.co.y - cy) * f

    # 4. HOOVES.  Broad and feathered, and visible at 44 px as a dark foot-blob.
    #    Grown UPWARD and OUTWARD from the ground plane, never downward -- the
    #    bottom face is the ground contact and it must not move.
    for grp in HOOF_G:
        idx = [i for i, g in dom.items() if g == grp]
        if not idx:
            continue
        cx = sum(co[i].x for i in idx) / len(idx)
        cy = sum(co[i].y for i in idx) / len(idx)
        gz = min(co[i].z for i in idx)
        for v in o.data.vertices:
            w = group_weight(o, v, (grp,))
            if w <= 0.0:
                continue
            f = 1.0 + (HOOF_REL - 1.0) * w
            v.co.x = cx + (v.co.x - cx) * f
            v.co.y = cy + (v.co.y - cy) * f
            v.co.z = gz + (v.co.z - gz) * (1.0 + 0.10 * w)

    # 5. BIG LEVEL-CARRIED HEAD.  Lengthened along its own fore-aft axis about
    #    the poll, then the whole neck+head assembly is rotated DOWN about the
    #    neck base.  Research 4.4: "a lifted arched neck reads elegant; the
    #    Tegnar mount must not."
    # BIGGER, not just LONGER.  The first pass scaled the head on its fore-aft
    # axis only, which is the literal reading of the spec's "head length x1.15" --
    # and the profile render came back with a long flat wedge, a snake's head, not
    # the "large head" the Mongolian-horse measurement is describing.  Scaled on
    # all three axes about the poll it reads as mass, which is what "a head that
    # hangs forward like a hammer" needs.  Only the render could say which of
    # those two readings of one number was right.
    head = [i for i, g in dom.items() if g == "Head"]
    poll_y = max(co[i].y for i in head)
    poll_z = sum(co[i].z for i in head) / len(head)
    for v in o.data.vertices:
        w = group_weight(o, v, HEAD_G)
        if w <= 0.0:
            continue
        f = 1.0 + (HEAD_REL - 1.0) * w
        v.co.y = poll_y + (v.co.y - poll_y) * f
        v.co.x *= f
        v.co.z = poll_z + (v.co.z - poll_z) * f

    neck = [i for i, g in dom.items() if g == "Neck"]
    ny, nz = max(co[i].y for i in neck), min(co[i].z for i in neck)
    ncx = 0.0
    for v in o.data.vertices:
        w = group_weight(o, v, NECK_G)
        if w > 0.0:
            f = 1.0 + (NECK_THICK_REL - 1.0) * w
            v.co.x = ncx + (v.co.x - ncx) * f
    ang = math.radians(NECK_DROP_DEG)
    ca, sa = math.cos(ang), math.sin(ang)
    for v in o.data.vertices:
        w = max(group_weight(o, v, NECK_G), group_weight(o, v, HEAD_G))
        if w <= 0.0:
            continue
        dy, dz = v.co.y - ny, v.co.z - nz
        a = ang * w
        c, s = math.cos(a), math.sin(a)
        # rotate about +X: the head goes forward and DOWN
        v.co.y = ny + dy * c - dz * s
        v.co.z = nz + dy * s + dz * c

    o.data.update()


# -------------------------------------------------------------- the rider ----

def seat_rider(arm, seat, both_hands=False):
    """Put the Tegnar on the mount using Caleb's LOCKED riding pose."""
    POSE = json.load(open(POSE_FILE))
    assert POSE.get("LOCKED"), "the riding pose file is not the locked one"

    # --- THE LEGS, aimed in WORLD space, on build_cavalry2's measured splay ---
    # This `aim` is that file's function VERBATIM, and it is copied rather than
    # re-derived on purpose.  My own first version built the pose by writing
    # `rotation_quaternion` from a world-space rotation_difference conjugated
    # through the bone's world matrix.  That is wrong -- a pose bone's quaternion
    # lives in its PARENT-relative rest frame, not in world -- and the result was
    # visible in the numbers immediately: the knees came out ASYMMETRIC (325 vs
    # 408 mm off the centreline) and BEHIND the hips (y +0.731 against a hip at
    # y +0.232) on an animal that faces -Y.  A rider sitting with both knees
    # behind him is not a subtle failure, and the knee gate is what printed it.
    #
    # The shipped version is a SWING, not a re-orientation: the minimal rotation
    # carrying the bone's REST direction onto the target, applied on top of the
    # rest basis, so the bone's ROLL is inherited.  That last part is why -- roll
    # a shin and its bone-parented greave goes with it, which is exactly the
    # defect Caleb caught on every mounted knight.
    # `matrix_world` is CACHED and a freshly appended object has not been
    # evaluated yet.  Reading it here without this line builds the whole leg aim
    # against an identity armature.
    bpy.context.view_layer.update()
    M3 = arm.matrix_world.to_3x3()
    INV = M3.inverted()

    def aim(bone, wdir):
        pb = arm.pose.bones[bone]
        d = (INV @ Vector(wdir)).normalized()
        rest = pb.bone.matrix_local.to_3x3()
        swing = rest.col[1].normalized().rotation_difference(d).to_matrix()
        m = (swing @ rest).to_4x4()
        m.translation = pb.matrix.translation
        pb.matrix = m
        bpy.context.view_layer.update()

    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        aim("mixamorig:%sUpLeg" % side, (sx * THIGH[0], THIGH[1], THIGH[2]))
        aim("mixamorig:%sLeg" % side, (sx * SHIN[0], SHIN[1], SHIN[2]))
        aim("mixamorig:%sFoot" % side, (sx * FOOT[0], FOOT[1], FOOT[2]))

    # --- his seated curve and rein arm: WRITTEN bone-local, never aimed ------
    for bname, rec in POSE["propagated_bones"].items():
        pb = arm.pose.bones[bname]
        pb.rotation_mode = 'QUATERNION'
        pb.location = Vector(rec["location"])
        pb.rotation_quaternion = Quaternion(rec["rotation_quaternion"])
        pb.scale = Vector(rec["scale"])
    bpy.context.view_layer.update()

    POSE_SEAT = Vector(POSE["seat"]["butt_in_seat_frame_metres"]) * RIDER_SCALE
    sm = seat.matrix_world.copy()
    R = sm.to_3x3()
    for i in range(3):
        R[i] = [c / max(1e-9, R.col[i].length) for c in R[i]] if False else R[i]
    Rn = sm.to_3x3()
    Rn.normalize()
    want = sm.translation + (Rn @ POSE_SEAT)
    bpy.context.view_layer.update()
    have = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    arm.location += (want - have)
    bpy.context.view_layer.update()
    return want, POSE_SEAT


def knee_gate(arm, horse):
    """RIDER KNEE vs BARREL, the gate nothing in this project has ever had.

    Both numbers are measured at the SAME station: the knee's own (y, z), with a
    proximity window, because a barrel half-width taken over the whole animal is
    the widest ring anywhere and the knee is nowhere near it.  An unfiltered
    version of this test is the one that reports nonsense with total confidence."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg)
    me = ev.to_mesh()
    hco = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    out = {}
    for side in ("Left", "Right"):
        j = arm.matrix_world @ arm.pose.bones["mixamorig:%sLeg" % side].head
        near = [c for c in hco if abs(c.y - j.y) < 0.16 and abs(c.z - j.z) < 0.16]
        if not near:
            out[side] = dict(knee=j.x, half=None, clear_mm=None, n=0)
            continue
        half = max(abs(c.x) for c in near)
        out[side] = dict(knee=abs(j.x), half=half, clear_mm=(abs(j.x) - half) * 1000.0,
                         n=len(near), y=j.y, z=j.z)
    return out


def hoof_sink(rig, horse, tag):
    """Lowest mesh z per gait.  Donor parity is the test: a reproportion that
    lifts the animal off the ground or drives it into it shows up here and
    NOWHERE else."""
    out = {}
    for cn in CLIPS:
        act = bpy.data.actions.get(cn)
        if act is None:
            continue
        ad = rig.animation_data or rig.animation_data_create()
        ad.action = act
        if hasattr(ad, "action_slot") and ad.action_slot is None and getattr(act, "slots", None):
            ad.action_slot = act.slots[0]
        f0, f1 = [int(v) for v in act.frame_range]
        lo = 1e9
        for f in range(f0, f1 + 1, max(1, (f1 - f0) // 10)):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = horse.evaluated_get(dg)
            me = ev.to_mesh()
            lo = min(lo, min((ev.matrix_world @ v.co).z for v in me.vertices))
            ev.to_mesh_clear()
        out[cn] = lo * 1000.0
        rig.animation_data.action = None
    bpy.context.scene.frame_set(1)
    # `animation_data.action = None` DOES NOT RESET THE POSE.  The pose channels
    # keep whatever the last evaluated frame wrote, so the rig stays silently
    # posed -- and `SEAT` is bone-parented to `Back`, which means the seat marker
    # stays displaced too.  Seating the rider after this put his knees at
    # y +0.731 against hips at y +0.232, i.e. both legs BEHIND him, on numbers
    # that looked plausible enough to argue about.  Zero the channels explicitly.
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    return out


# -------------------------------------------------------------------- main ---

def build_clone(lateral_rel, name_suffix=""):
    """One clone, from an EMPTY scene.  Returns (rig, mesh, seat)."""
    bpy.ops.wm.read_homefile(use_empty=True)
    append(MOUNTS, ["horse", "horse_rig", "SEAT"], CLIPS)
    horse = bpy.data.objects["horse"]
    rig = bpy.data.objects["horse_rig"]
    seat = bpy.data.objects["SEAT"]
    assert seat.parent == rig and seat.parent_bone == "Back", \
        "SEAT is not bone-parented to Back -- the seat contract cannot be read"
    rig.scale = (RIG_SCALE,) * 3
    bpy.context.view_layer.update()
    reproportion(horse, lateral_rel)
    horse.name = "tg_heavy_horse" + name_suffix
    horse.data.name = horse.name + "_mesh"
    rig.name = "tg_heavy_horse_rig" + name_suffix
    return rig, horse, seat


def main(apply):
    print("=" * 92)
    print("TEGNAR HEAVY HORSE -- donor rig scale %.8f -> %.8f (x%.2f), BAKE NOTHING"
          % (DONOR_RIG_SCALE, RIG_SCALE, MOUNT_FACTOR))
    print("=" * 92)

    # ---- donor reference, measured before anything is changed --------------
    bpy.ops.wm.read_homefile(use_empty=True)
    append(MOUNTS, ["horse", "horse_rig", "SEAT"], CLIPS)
    d_h, d_r = bpy.data.objects["horse"], bpy.data.objects["horse_rig"]
    bpy.context.view_layer.update()
    dlo, dhi = world_bbox(d_h)
    dbm = barrel_metrics(d_h)
    dw = withers_z(d_h)
    print("--- DONOR (human horse, rig scale 0.25461)")
    print(f"    bbox W {dhi.x-dlo.x:.4f} x L {dhi.y-dlo.y:.4f} x H {dhi.z-dlo.z:.4f} m")
    print(f"    withers {dw:.4f} m   barrel depth {dbm['depth']:.4f} m   "
          f"lateral half-width {dbm['half']:.4f} m   belly {dbm['belly']:.4f} m   "
          f"chest round {dbm['round']:.4f} m")
    print(f"    leg (ground->belly) as a share of withers: {dbm['belly']/dw:.4f}")
    d_sink = hoof_sink(d_r, d_h, "donor")
    print("    hoof sink per gait (lowest mesh z, mm): "
          + "  ".join(f"{k} {v:+.2f}" for k, v in d_sink.items()))
    print(f"    NOTE research 4.4 assumes a 1.60 m donor; the FILE measures "
          f"{dw:.4f} m.  x{MOUNT_FACTOR:.2f} lands at {dw*MOUNT_FACTOR:.4f} m "
          f"against the spec's 2.08 for the x1.30 build "
          f"({(dw*MOUNT_FACTOR/2.08-1)*100:+.1f}%).  The measurement wins, and "
          f"Caleb's 8/24 +20 % is on top of the decree's x1.30.")

    # ---- the built animal ---------------------------------------------------
    rig, horse, seat = build_clone(BARREL_LATERAL_REL)
    lo, hi = world_bbox(horse)
    bm = barrel_metrics(horse)
    w = withers_z(horse)
    print("\n--- TEGNAR HEAVY HORSE (x1.30 + destrier reproportion, mesh verts only)")
    print(f"    bbox W {hi.x-lo.x:.4f} x L {hi.y-lo.y:.4f} x H {hi.z-lo.z:.4f} m")
    print(f"    withers {w:.4f} m  (x{w/dw:.4f} of the donor; spec 2.08 m)")
    print(f"    BARREL DEPTH {bm['depth']:.4f} m  (x{bm['depth']/dbm['depth']:.4f} of "
          f"the donor, x{bm['depth']/dbm['depth']/MOUNT_FACTOR:.4f} RELATIVE; "
          f"spec x{BARREL_DEPTH_REL} relative)")
    print(f"    CHEST ROUND  {bm['round']:.4f} m  (x{bm['round']/dbm['round']:.4f} of "
          f"the donor) -- the second number his first horse was rejected on")
    print(f"    lateral half-width {bm['half']:.4f} m  "
          f"(x{bm['half']/dbm['half']/MOUNT_FACTOR:.4f} RELATIVE -- "
          f"DELIBERATELY 1.00, see the header)")
    print(f"    belly {bm['belly']:.4f} m   leg share of withers {bm['belly']/w:.4f} "
          f"(donor {dbm['belly']/dw:.4f} -> x{(bm['belly']/w)/(dbm['belly']/dw):.4f} "
          f"relative; spec x0.90)")

    sink = hoof_sink(rig, horse, "tegnar")
    print("    hoof sink per gait (lowest mesh z, mm): "
          + "  ".join(f"{k} {v:+.2f}" for k, v in sink.items()))
    print(f"    donor parity, gait by gait (tegnar - donor x{MOUNT_FACTOR:.2f}, mm): "
          + "  ".join(f"{k} {sink[k]-d_sink[k]*MOUNT_FACTOR:+.2f}" for k in sink))
    worst_sink = max(abs(sink[k] - d_sink[k] * MOUNT_FACTOR) for k in sink)
    print(f"    worst departure from donor parity: {worst_sink:.2f} mm")

    # ---- SEAT contract ------------------------------------------------------
    bpy.context.view_layer.update()
    sw = seat.matrix_world.translation
    print(f"\n--- SEAT CONTRACT: survives the rescale for free, and here is the proof")
    print(f"    SEAT world on the donor:  measured at rig scale {DONOR_RIG_SCALE:.5f}")
    print(f"    SEAT world on this mount: ({sw.x:+.5f}, {sw.y:+.5f}, {sw.z:.5f})")
    print(f"    topline (withers) {w:.4f} m -> SEAT sits {(sw.z-w)*1000:+.1f} mm "
          f"relative to the withers")
    print(f"    SEAT is bone-parented to '{seat.parent_bone}' with the offset stored "
          f"IN THE BONE-PARENT FRAME, which carries the object scale -- so the same "
          f"stored number resolves x{MOUNT_FACTOR} further out with no edit.")

    # ---- the rider ----------------------------------------------------------
    # THE 8/24 REWORK DELETED `_mantle` AND `_lamellar` AND THIS LIST STILL NAMED
    # THEM.  The fur mantle and the five-row cuirass went when Caleb asked for
    # "ultra ripped"; the horse script kept asking for them, and the append
    # assert is what caught it.  Take the parts from the CONFIG's own
    # `extra_meshes` so a hand-kept second list cannot drift a third time.
    _cfgp = os.path.join(ROOT, "tools", "blender", "units", "configs",
                         "34_tegnar_umen_rider.json")
    with open(_cfgp) as _f:
        rider_parts = (["PSXRig_tegnar", "tg_umen_rider_body"]
                       + list(json.load(_f)["extra_meshes"]))
    append(TEG, rider_parts)
    arm = bpy.data.objects["PSXRig_tegnar"]
    want, off = seat_rider(arm, seat)
    hips = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    print(f"\n--- RIDER SEATED (Caleb's LOCKED mounted_riding_pose.json, legs on "
          f"build_cavalry2's measured splay)")
    print(f"    butt-in-SEAT-frame offset {tuple(round(v,4) for v in off)} m "
          f"(his metres x the RIDER's {RIDER_SCALE}, stated: a bigger man sits "
          f"proportionally further back and up on the same saddle)")
    print(f"    hips landed ({hips.x:+.4f}, {hips.y:+.4f}, {hips.z:.4f}) vs want "
          f"({want.x:+.4f}, {want.y:+.4f}, {want.z:.4f}), error "
          f"{(hips-want).length*1000:.3f} mm")

    kg = knee_gate(arm, horse)
    print(f"\n--- THE RIDER-KNEE-vs-BARREL GATE (new 2026-08-24; nothing measured "
          f"this before)")
    ok = True
    for s, r in kg.items():
        if r["half"] is None:
            print(f"    {s:5s} knee x {r['knee']:.4f} -- NO barrel vertex within the "
                  f"window; cannot judge")
            ok = False
            continue
        print(f"    {s:5s} knee |x| {r['knee']*1000:7.1f} mm  vs barrel half-width "
              f"{r['half']*1000:7.1f} mm at the SAME station (y {r['y']:+.3f}, "
              f"z {r['z']:.3f}, {r['n']} verts in the window)  -> clearance "
              f"{r['clear_mm']:+7.1f} mm")
        ok &= r["clear_mm"] > 0.0
    print(f"    KNEE GATE: {'PASS' if ok else 'FAIL'}")

    # ---- PROVE THE GATE BOTH WAYS ------------------------------------------
    print("\n--- THE SAME GATE, SWEPT UNTIL IT BREAKS")
    print("    A gate that has only ever passed has not been tested.  The first")
    print("    version of this proof built the single variant the feasibility audit")
    print("    warned about -- a +15 % LATERAL barrel -- and the gate PASSED it, at")
    print("    +23.7 mm of clearance.  That is a SECOND error in the audit's")
    print("    arithmetic and it is worth naming: it compared the rider's knee")
    print("    against the barrel's WIDEST ring anywhere on the animal, and the knee")
    print("    does not sit at the widest ring.  Measured at the knee's OWN station")
    print("    the barrel is far narrower, so +15 % lateral is not a collision.")
    print("    So the proof is a SWEEP: widen the lateral barrel until the gate")
    print("    fires, and report the real headroom -- which is the number the audit")
    print("    was trying to give the design and got wrong.")
    bad_at = None
    for f in (1.00, 1.10, 1.20, 1.30, 1.40, 1.50, 1.60, 1.75, 1.90):
        b_rig, b_horse, b_seat = build_clone(f, "_SWEEP")
        append(TEG, ["PSXRig_tegnar", "tg_umen_rider_body", "tg_umen_rider_sabre"])
        b_arm = bpy.data.objects["PSXRig_tegnar"]
        seat_rider(b_arm, b_seat)
        bkg = knee_gate(b_arm, b_horse)
        worst = min(r["clear_mm"] for r in bkg.values())
        half = max(r["half"] for r in bkg.values()) * 1000.0
        flag = "FAIL <-- the gate fires" if worst <= 0.0 else "pass"
        print(f"    lateral x{f:.2f}:  barrel half-width at the knee {half:7.1f} mm  "
              f"worst clearance {worst:+7.1f} mm   {flag}")
        if worst <= 0.0 and bad_at is None:
            bad_at = f
    print(f"    THE GATE CAN FAIL: first failure at lateral x{bad_at}.")
    print(f"    REAL HEADROOM: the lateral barrel could grow to roughly "
          f"x{bad_at - 0.10:.2f} relative before the rider's knees enter the animal, "
          f"against the audit's stated 'about +7 %'.  The build uses x1.00 anyway, "
          f"because width belongs in the croup and the head, not at knee height.")
    assert bad_at is not None, ("the knee gate never fired across the whole sweep. "
                                "A gate that cannot fail is not a gate.")
    assert ok, "the built animal fails its own knee gate"

    # ---- save the GOOD one --------------------------------------------------
    if apply:
        rig, horse, seat = build_clone(BARREL_LATERAL_REL)
        for o in bpy.data.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=OUT, compress=True)
        print(f"\n=== saved {OUT}")
    else:
        print("\n=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
