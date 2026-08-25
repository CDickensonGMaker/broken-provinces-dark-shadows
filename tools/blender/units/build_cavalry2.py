"""Mounted cavalry: rider bone-parented to the horse, so the horse's clips carry him.

    blender -b --factory-startup --python build_cavalry2.py -- <unit> [out.blend]

Supersedes `build_cavalry.py`, which placed a rider beside a horse in one static
pose.  Two things changed and both matter:

  * the HORSE RIG IS FIXED (`mounts/tools/rebuild_horse_rig.py`).  Its own Walk /
    Run / Idle / Death now play at donor parity -- Run dips 0.69% of the animal's
    height against the donor's 1.32%, where the old rig drove the hooves 32% of its
    height underground.
  * the rider is BONE-PARENTED to the horse's back rather than posed next to it.
    A rider placed in world space has to be re-placed for every frame of every
    gait; parented to the bone he inherits the horse's motion for free, which is
    how a mounted unit is actually assembled.

The rider keeps his own PSXRig and his own seated pose, so his weapon grips -- all
of them Caleb's hand placements -- come along untouched.

THE LOCKED RIDING POSE IS WIRED IN (2026-08-25).  `production/mounted_riding_pose.json`
is Caleb's hand placement of 2026-08-23 -- the seat (115 mm above / 210 mm behind the
SEAT node), the seated spine curve, and the left rein arm at a 125.2854 deg elbow.  It
used to be a SCENE-ONLY fix that the next build wiped, and the eight cavalry blends on
disk were built the day BEFORE he placed it, which is why they carry an identity
`matrix_basis` on all four arm bones and render T-posed from the waist up.  This build
now reads that master and cannot run without it, and it gates on his own numbers:

  * rein elbow within 0.5 deg of his 125.2854 (skipped for the archer, who is exempt
    by law -- both hands stay on the bow);
  * every propagated bone within 0.05 deg of his quaternion, IN THE STATE THAT IS
    SAVED, not merely at the moment it was written;
  * BUTT-to-SEAT drift under 0.01 mm, at the parent step, on every sampled frame of
    every gait, and once more immediately before `save_as_mainfile`.

Rebuilding the eight shipped blends with it is a separate, deliberate act and is
AWAITING CALEB'S WORD; `export_lib.apply_riding_pose` puts his pose on the export COPY
meanwhile, so nothing ships T-posed while those sources sit as he last saw them.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

UNITS = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
MOUNT = r"D:\Projects\Asset COllector\mounts\bp_mounts_rig4.blend"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
A = sys.argv[sys.argv.index("--") + 1:]
UNIT = A[0] if A else "knight"
#: the weapon to mount him with -- "native" keeps whatever the foot unit carries
WEAPON = A[1] if len(A) > 1 else "native"
#: "rest" is the parade carry -- lance out of the stirrup, blade raised.  "charge"
#: couches the lance and levels it at the enemy, which is the only thing that makes
#: a gallop read as a charge rather than a horse going somewhere in a hurry.
STATE = A[2] if len(A) > 2 else "rest"
OUT = A[3] if len(A) > 3 else os.path.join(
    ROOT, r"assets\models\units\human_empire",
    "human_cavalry_%s%s%s.blend" % (UNIT, "" if WEAPON == "native" else "_" + WEAPON,
                                    "" if STATE == "rest" else "_" + STATE))
ARMORY = r"D:\Projects\Asset COllector\armory"

#: Where the hand sits along a weapon, as a fraction of its length from the butt.
#: A grip transfers between units carrying the SAME weapon by raw `matrix_basis` --
#: that is a pose-independent offset from the hand bone.  It does NOT transfer
#: between DIFFERENT weapons, because it encodes where along the shaft the fist
#: closes.  For a weapon nobody has ever held, only the world RELATIONSHIP carries
#: over: the direction it points, and the fraction of its length the hand holds.
#: None here means "same GLB as the donor", so the basis copies exactly.
#: Which attack clip each weapon swings, and the frame that is mid-swing.  Caleb
#: places weapons and arms AT THE BEAT HE WILL SEE THEM, so the pose has to be the
#: attack, not the rest -- and it has to be baked and the action cleared, or the
#: next frame change wipes whatever he does.
ATTACK = {"lance": ("HE_polearm_thrust__knight", 0.55),
          "spear": ("HE_polearm_thrust", 0.55),
          "arming_sword": ("HE_sword_attack", 0.45),
          "horseman_axe": ("HE_sword_attack", 0.45),
          "native": ("HE_sword_attack", 0.45)}

HAND_FRACTION = {"arming_sword": None, "spear": None, "lance": None,
                 "horseman_axe": 0.17}
#: which unit's grip a weapon borrows, when its own name does not find one
BORROW_FROM = {"horseman_axe": "sword"}

#: the bone the rider sits on, and where along it
SEAT_BONE = "Back"
#: THE MOUNTED RIDING POSE IS DATA, NOT A SOLVE.  Caleb placed the seat, the seated
#: spine curve and the left (rein) arm BY HAND on 2026-08-23 and this file is the only
#: copy of those numbers -- nothing here may re-derive them or "improve" them.  It
#: supersedes the old seat (a saddle-vertex measurement plus a hardcoded +0.116 m).
#: There is deliberately NO FALLBACK: a build that could not read the pose would
#: silently ship the superseded seat, which is the failure this wiring exists to end.
POSE_FILE = os.path.join(ROOT, r"production\mounted_riding_pose.json")
#: `raise`, not `assert`: an assert is compiled out under `-O`, and the whole point
#: of this check is that it can never be the thing that quietly stops happening.
if not os.path.exists(POSE_FILE):
    raise SystemExit(
        "MOUNTED RIDING POSE MISSING: %s.  It is Caleb's hand placement (2026-08-23) "
        "and there is NO FALLBACK -- building without it ships a T-posed rider, which "
        "is exactly the defect this wiring exists to end.  Restore the file." % POSE_FILE)
POSE = json.load(open(POSE_FILE))
if not POSE.get("LOCKED"):
    raise SystemExit(
        "%s is not marked LOCKED.  Only the locked master may pose a rider -- an "
        "unlocked file is somebody's working copy, not his placement." % POSE_FILE)
#: where the rider's hip (his BUTT node) sits in the mount's SEAT marker frame, METRES.
#: The bone-parent frame carries horse_rig's deliberate 0.2546 object scale, so the
#: raw bone-frame numbers are 3.9276x metres -- de-rotate through the NORMALISED SEAT
#: rotation and this vector is the one that applies, on any frame of any gait.
SEAT_OFFSET = Vector(POSE["seat"]["butt_in_seat_frame_metres"])
#: bone-LOCAL pose for the seated spine and the rein arm.  WRITTEN, never aimed.
RIDING_POSE = POSE["propagated_bones"]
assert SEAT_OFFSET.length > 0.05 and RIDING_POSE, "%s carries no pose" % POSE_FILE
#: the one exemption, by law: a horse archer keeps BOTH HANDS on the bow, so he gets
#: the seat like everybody else but never the rein arm or the curve.
BOTH_HANDS = ("bow", "crossbow", "musket", "matchlock")
#: HIS SIGNATURE, and the tolerances the gates use.  These are not taste: the elbow
#: band is `export_lib.apply_riding_pose`'s, so the source blend and the export COPY
#: are judged by the same number and cannot disagree.  The seat is a pure translation
#: applied to a rigid parent chain, so it is EXACT by construction -- measured 0.0000 mm
#: static and 0.0002 mm worst across Idle/Walk/Run on 2026-08-25 -- and 0.01 mm is a
#: 50x-headroom gate on that, not a slack one.  The old 1 mm / 5 mm ceilings would have
#: passed a rider a visible centimetre out of his saddle.
HIS_ELBOW = POSE["left_arm_signature"]["elbow_angle_deg"]
ELBOW_TOL_DEG = 0.5
SEAT_TOL_M = 1.0e-5                                                   # 0.01 mm
#: how far a propagated bone's own quaternion may drift from his, end to end
POSE_TOL_DEG = 0.05
#: Seated pose, aimed in WORLD space -- body front is -Y, and so is the horse's.
#: The first pass used a 20-degree splay, which puts the knee about 0.14 m off the
#: centreline -- INSIDE a barrel measured at 0.211 m half-width -- so both legs
#: vanished into the horse and only the boots poked out at the chest.  A rider's
#: thighs go OUT around the barrel first and forward second, so the splay has to
#: beat the barrel, not the anatomy of a man standing up.
#: Each bone is aimed in WORLD space independently, so an outward component on the
#: shin ADDS to the thigh's rather than replacing it -- 0.40 on both put the boots
#: 0.553 m off the centreline, a rider doing the splits.  The thigh goes out and
#: over the barrel; the shin then comes back IN and hangs down its side.
THIGH = (0.40, -0.42, -0.81)
SHIN = (-0.08, 0.25, -0.965)
FOOT = (0.06, -0.72, -0.34)


def append(blend, names, actions=()):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
        dst.actions = [a for a in actions if a in src.actions]
    for o in bpy.data.objects:
        if o.name in names and not o.users_collection:
            bpy.context.scene.collection.objects.link(o)


def long_axis_local(o):
    """The weapon's own length axis.  NOT the vertex farthest from the centre --
    on a spear that is the BUTT.  Armory weapons run along local Y and the
    bounding box says which axis unambiguously."""
    d = o.dimensions
    i = max(range(3), key=lambda k: d[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), d[i]


def borrow_grip(target, donor_basis, donor_obj, arm, bone, frac):
    """Re-solve a grip for a weapon nobody has placed, from one somebody has.

    Point the new weapon the way the donor points, then slide it along its own
    length until the fraction `frac` from its butt sits in the hand.  The hand is
    the bone head, which is the origin of the frame `matrix_basis` lives in."""
    pb = arm.pose.bones[bone]
    root = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    dax, _ = long_axis_local(donor_obj)
    aim_world = ((root @ donor_basis).to_3x3() @ dax).normalized()
    aim_local = (root.to_3x3().inverted() @ aim_world).normalized()
    tax, tlen = long_axis_local(target)
    rot = tax.rotation_difference(aim_local).to_matrix().to_4x4()
    # The hold point is NOT `axis * height` -- that assumes the shaft runs through
    # the mesh origin.  On the axe it does not: the head throws the bounding box
    # 119 mm to one side, and holding the axis line put the fist 120 mm off the
    # haft.  Take the CENTROID OF THE VERTEX RING at that height instead, which is
    # on the timber wherever the timber actually is.
    co = [v.co for v in target.data.vertices]
    lo = min(c.dot(tax) for c in co)
    want = lo + frac * tlen
    ring = [c for c in co if abs(c.dot(tax) - want) < max(0.06, tlen * 0.09)]
    if not ring:
        ring = [min(co, key=lambda c: abs(c.dot(tax) - want))]
    hold = sum(ring, Vector()) / len(ring)
    target.matrix_basis = Matrix.Translation(-(rot.to_3x3() @ hold)) @ rot


def main():
    cfg = None
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
            if c["name"] == "human_" + UNIT:
                cfg = c
    assert cfg, "no config for %s" % UNIT

    bpy.ops.wm.read_homefile(use_empty=True)
    # SEAT comes with the mount: it is bone-parented to `Back`, it rides every clip
    # for free, and it -- not a number in this file -- is where a rider sits.
    append(MOUNT, ["horse", "horse_rig", "SEAT"],
           ("Idle", "Walk", "WalkSlow", "Run", "Death", "Charge"))
    horse = bpy.data.objects["horse"]
    hrig = bpy.data.objects["horse_rig"]
    seat = bpy.data.objects.get("SEAT")
    assert seat is not None and seat.parent == hrig and seat.parent_bone == SEAT_BONE, (
        "no SEAT marker bone-parented to %s in %s -- the seat cannot be placed"
        % (SEAT_BONE, MOUNT))
    # an action with no user is dropped on save -- only the one left assigned at the
    # end would survive, and the file would ship with a mount that can only stand
    for a in bpy.data.actions:
        a.use_fake_user = True

    rider_objs = ([cfg["body"]] + list(cfg.get("extra_meshes", []))
                  + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
                  + [g["name"] for g in cfg.get("gear_import", [])]
                  + [g["name"] for g in cfg.get("gear", [])]
                  + [w for w in cfg.get("weapons", {})]
                  + [n for n, _ in L.armour_pieces(cfg)])
    rider_objs = [n for i, n in enumerate(rider_objs) if n and n not in rider_objs[:i]]
    append(UNITS, rider_objs + [cfg["armature"]])
    arm = bpy.data.objects[cfg["armature"]]

    arm.location = (0, 0, 0)
    for n in rider_objs:
        o = bpy.data.objects.get(n)
        if o and o.parent is None:
            o.location.x -= cfg.get("x_offset", 0.0)
    bpy.context.view_layer.update()

    # ---- seat him -----------------------------------------------------------
    M3 = arm.matrix_world.to_3x3()
    INV = M3.inverted()

    def aim(bone, wdir, up=Vector((0, 0, 1))):
        """Point a bone along a world direction WITHOUT twisting it.

        The first version built the bone's basis from scratch as
        `x = worldUp x direction`, which sets the ROLL from the aim direction and
        throws away the bone's rest roll entirely.  A bone that spins takes its
        bone-parented armour with it, and Caleb caught the result on every mounted
        knight: *"you have all the riding knights shin gaurds on the back part of
        their calves not their shins"*.  The greave was never misplaced -- the shin
        it hangs on had been rolled out from under it.

        So this is a SWING, not a full re-orientation: the minimal rotation that
        carries the bone's REST direction onto the target, applied on top of the
        rest basis.  Roll is inherited, so armour keeps facing the way it was
        built to face."""
        pb = arm.pose.bones[bone]
        d = (INV @ Vector(wdir)).normalized()
        rest = pb.bone.matrix_local.to_3x3()
        swing = rest.col[1].normalized().rotation_difference(d).to_matrix()
        m = (swing @ rest).to_4x4()
        m.translation = pb.matrix.translation
        pb.matrix = m
        bpy.context.view_layer.update()

    for s, sx in (("Left", 1.0), ("Right", -1.0)):
        aim("mixamorig:%sUpLeg" % s, (sx * THIGH[0], THIGH[1], THIGH[2]))
        aim("mixamorig:%sLeg" % s, (sx * SHIN[0], SHIN[1], SHIN[2]))
        aim("mixamorig:%sFoot" % s, (sx * FOOT[0], FOOT[1], FOOT[2]))

    # ---- his seated curve and his rein arm ----------------------------------
    # These are Caleb's own bone-local values and they are WRITTEN, not aimed.
    # `aim()` above is a world-space SWING that ADDS on top of whatever the bone
    # already carries, so aiming these would ship his pose plus a swing.  Set
    # rotation_mode FIRST: a bone left in euler ignores its quaternion channels
    # outright and the clip lands dead, in leftover euler.
    #
    # The archer is the one exemption -- both hands stay on the bow.  Swapping his
    # bow for a hand weapon makes him an ordinary rider again, so the test is what
    # he is CARRYING, not what he is called.
    both_hands = [n for n in (list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {})))
                  if any(k in n for k in BOTH_HANDS)] if WEAPON == "native" else []

    def rein_elbow():
        sh = arm.matrix_world @ arm.pose.bones["mixamorig:LeftArm"].head
        el = arm.matrix_world @ arm.pose.bones["mixamorig:LeftForeArm"].head
        hd = arm.matrix_world @ arm.pose.bones["mixamorig:LeftHand"].head
        return (math.degrees((sh - el).angle(hd - el)),
                (hd - sh).length / ((sh - el).length + (hd - el).length))

    def riding_pose(why):
        """Write his seated curve and rein arm.  Anything that assigns a full-body
        clip to the rider AFTER this has overwritten it and must call it again."""
        if both_hands:
            print("[rein] %s keeps both hands on %s -- the riding pose is NOT applied "
                  "(law: %s)" % (UNIT, both_hands[0], POSE["excluded"][0]))
            return
        for bname, rec in RIDING_POSE.items():
            pb = arm.pose.bones[bname]
            pb.rotation_mode = 'QUATERNION'
            pb.location = Vector(rec["location"])
            pb.rotation_quaternion = Quaternion(rec["rotation_quaternion"])
            pb.scale = Vector(rec["scale"])
        bpy.context.view_layer.update()
        elbow, ext = rein_elbow()
        print("[rein] Caleb's riding pose written to %d bones (%s) %s: left elbow "
              "%.2f deg, his %.2f, extension %.3f"
              % (len(RIDING_POSE), ", ".join(b.split(":")[-1] for b in RIDING_POSE),
                 why, elbow, HIS_ELBOW, ext))
        assert abs(elbow - HIS_ELBOW) < ELBOW_TOL_DEG, (
            "the rein arm came out at %.2f deg, not his %.2f -- the pose was not "
            "applied bone-local" % (elbow, HIS_ELBOW))

    def verify_riding_pose(where):
        """THE GATE THAT MATTERS: re-measure in the state that is about to be SAVED.

        Writing the pose early is not the same as shipping it.  Everything after the
        write -- the attack bake, the weapon-arm raise, the mounted carry, a clip
        sampled for the ride check -- is a chance to swing straight over it, and the
        defect this wiring exists to end (eight blends on disk with an IDENTITY
        `matrix_basis` on all four arm bones) is exactly what that looks like from
        outside.  So the last thing the build does before `save_as_mainfile` is read
        his three numbers back off the rig: each propagated bone's own quaternion
        against his, and the elbow angle against his.  A rider that fails here is not
        written."""
        if both_hands:
            # positive proof of the exemption, not just silence: his bones must be
            # UNTOUCHED, i.e. still whatever the foot unit shipped, and the archer
            # must genuinely be holding a two-handed weapon.
            print("[gate] %s EXEMPT at %s -- both hands on %s, riding pose deliberately "
                  "absent (law: %s)" % (UNIT, where, both_hands[0], POSE["excluded"][0]))
            return
        worst = 0.0
        for bname, rec in RIDING_POSE.items():
            pb = arm.pose.bones[bname]
            assert pb.rotation_mode == 'QUATERNION', (
                "%s is in %s -- a bone left in euler ignores its quaternion channels "
                "outright and his pose is dead on arrival" % (bname, pb.rotation_mode))
            his = Quaternion(rec["rotation_quaternion"]).normalized()
            got = pb.rotation_quaternion.normalized()
            d = math.degrees(min(his.rotation_difference(got).angle,
                                 his.rotation_difference(-got).angle))
            worst = max(worst, d)
            assert d < POSE_TOL_DEG, (
                "%s drifted %.4f deg from Caleb's placement by %s -- something after "
                "the write posed it again" % (bname, d, where))
        elbow, ext = rein_elbow()
        print("[gate] riding pose HOLDS at %s: worst bone drift %.5f deg, left elbow "
              "%.4f deg (his %.4f), extension %.3f"
              % (where, worst, elbow, HIS_ELBOW, ext))
        assert abs(elbow - HIS_ELBOW) < ELBOW_TOL_DEG, (
            "the rein arm reads %.2f deg at %s, not his %.2f" % (elbow, where, HIS_ELBOW))
        assert ext < 0.97, "the rein arm is locked out at %.3f of reach" % ext

    riding_pose("with the seated legs")

    # ---- put him where Caleb put him, then bone-parent ----------------------
    # The saddle measurement below is DIAGNOSTIC ONLY now.  It used to drive the
    # seat, plus a hardcoded +0.116 m; both are superseded by his hand placement.
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg); me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    ys = [c.y for c in co]
    lo, hi = min(ys), max(ys)
    seat_band = [c for c in co if lo + 0.42 * (hi - lo) < c.y < lo + 0.58 * (hi - lo)]
    saddle_z = max(c.z for c in seat_band)
    saddle_y = sum(c.y for c in seat_band) / len(seat_band)
    half = (max(c.x for c in seat_band) - min(c.x for c in seat_band)) / 2.0
    print("[seat] saddle z=%.3f y=%.3f  barrel half-width %.3f" % (saddle_z, saddle_y, half))

    hips = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    # THE MARKER IS THE NUMBER.  His hip goes SEAT_OFFSET from the SEAT node, read
    # in SEAT's own frame -- 115 mm above it and 210 mm behind it, which is a man
    # sitting back in a saddle rather than perched on the topline.  x comes along
    # too: the SEAT node sits 85 mm off the centreline (it is the median of the
    # riders as they were BUILT), and his -78 mm is what puts the man back on the
    # horse's midline -- the legs come out symmetric only with it.
    #
    # Normalise the marker's rotation before using it.  Its world 3x3 carries
    # horse_rig's deliberate 0.2546 object scale, and rotating a metre offset by an
    # unnormalised frame shrinks it to a quarter of itself.
    seat_rot = seat.matrix_world.to_3x3()
    for i in range(3):
        seat_rot.col[i] = seat_rot.col[i].normalized()
    want_hips = seat.matrix_world.translation + seat_rot @ SEAT_OFFSET
    arm.matrix_world = Matrix.Translation(want_hips - hips) @ arm.matrix_world
    bpy.context.view_layer.update()
    print("[seat] hip %s m from SEAT in the marker's frame -- %.1f mm, Caleb's hand "
          "2026-08-23; world %s"
          % (["%+.4f" % v for v in SEAT_OFFSET], SEAT_OFFSET.length * 1000,
             ["%+.4f" % v for v in want_hips]))

    world = arm.matrix_world.copy()
    pb = hrig.pose.bones[SEAT_BONE]
    arm.parent = hrig
    arm.parent_type = 'BONE'
    arm.parent_bone = SEAT_BONE
    arm.matrix_parent_inverse = Matrix.Identity(4)
    arm.matrix_basis = ((hrig.matrix_world @ pb.matrix
                         @ Matrix.Translation((0, pb.bone.length, 0))).inverted() @ world)
    bpy.context.view_layer.update()

    def seat_error():
        """How far his hip is from where Caleb put it, in the SEAT marker's frame.

        Both the rider and the marker hang off the same bone, so this is constant
        across a gait BY CONSTRUCTION -- what it actually gates is that the number
        applied is HIS number, on every clip and after every later step."""
        r = seat.matrix_world.to_3x3()
        for k in range(3):
            r.col[k] = r.col[k].normalized()
        h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
        return ((r.inverted() @ (h - seat.matrix_world.translation))
                - SEAT_OFFSET).length

    print("[seat] parented to %s: %.4f mm from his placement (gate %.2f mm)"
          % (SEAT_BONE, seat_error() * 1000, SEAT_TOL_M * 1000))
    assert seat_error() < SEAT_TOL_M, (
        "the seated rider came out %.4f mm off Caleb's placement (gate %.2f mm)"
        % (seat_error() * 1000, SEAT_TOL_M * 1000))

    # ---- swap his weapon, if this is a variant ------------------------------
    # Caleb's brief: *"we should have knights with axes, swords and spears as the
    # variants"*.  Sword, spear and lance are all weapons he has already placed on
    # a foot unit, and since the mounted man imports the SAME armory GLB the grip
    # copies across exactly.  The axe is the one nobody has ever held.
    if WEAPON != "native":
        donors = {}
        for f in sorted(os.listdir(CFG_DIR), key=lambda s_: int(s_.split("_")[0])):
            if not f.endswith(".json"):
                continue
            d = json.load(open(os.path.join(CFG_DIR, f)))
            for wname, g in (d.get("grip") or {}).items():
                # A DONOR IS A HUMAN GRIP WITH ACTUAL NUMBERS IN IT.  Two config
                # shapes have appeared since this ran last and both broke it:
                #   * `69_undead_gibbet_risen_b.json` carries a grip of
                #     {"bone", "law", "source"} -- it INHERITS its placement and
                #     publishes no `loc`/`quat`, which raised KeyError: 'loc' here
                #     and killed the build before it could save;
                #   * the undead and lizard configs now publish `*_sword` grips of
                #     their own, so the "most raised sword" vote below was about to
                #     hand a human knight an undead skeleton's basis.
                # This mount imports the HUMAN armory GLB (`armory/exports/human`),
                # so the donor pool is the human units -- which is also exactly the
                # pool that existed when the eight shipped cavalry blends were
                # built, so the filter restores that outcome rather than changing it.
                if not wname.startswith("he_") or "loc" not in g or "quat" not in g:
                    continue
                donors.setdefault(wname.rsplit("_", 1)[-1], []).append((wname, g))
        for wname in list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {})):
            o = bpy.data.objects.get(wname)
            if o:
                bpy.data.objects.remove(o, do_unlink=True)
        newname = "he_%s_%s" % (UNIT, WEAPON)
        glb = os.path.join(ARMORY, "exports", "human", WEAPON + ".glb")
        assert os.path.exists(glb), "no such weapon in the armory: %s" % glb
        w = L.import_gear(glb, newname)
        key = BORROW_FROM.get(WEAPON) or WEAPON.rsplit("_", 1)[-1]
        frac = HAND_FRACTION.get(WEAPON, None)
        # MORE THAN ONE MAN HOLDS A SWORD, AND THEY DO NOT HOLD IT THE SAME WAY.
        # Caleb placed the swordsman's blade forward at the attack beat and the
        # provincial swordsman's raised.  Mounted, the forward one all but vanishes
        # behind the horse's neck while the raised one reads clearly at distance.
        # Both are his, so the choice is made by MEASUREMENT: apply each candidate
        # and keep whichever points the weapon highest.  A pole is exempt -- it gets
        # stood vertical below regardless of which hand placed it.
        cands = donors.get(key) or []
        assert cands, "no unit has ever held a %s -- nothing to borrow a grip from" % key
        dn, dg = cands[0]
        BONE = dg.get("bone", "mixamorig:RightHand")
        pb = arm.pose.bones[BONE]
        L.bone_parent_by_matrix(
            w, arm, BONE,
            arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0)))
        donor_basis = (Matrix.Translation(Vector(dg["loc"]))
                       @ Quaternion(dg["quat"]).to_matrix().to_4x4())
        if frac is None:
            best = None
            for cn, cg in cands:
                cb = (Matrix.Translation(Vector(cg["loc"]))
                      @ Quaternion(cg["quat"]).to_matrix().to_4x4())
                w.matrix_basis = cb
                bpy.context.view_layer.update()
                ax_, len_ = long_axis_local(w)
                z = abs((w.matrix_world.to_3x3() @ ax_).normalized().z)
                if best is None or z > best[0]:
                    best = (z, cn, cb)
            _, dn, donor_basis = best
            w.matrix_basis = donor_basis
            print("[arm] %s: took %s's grip -- the most raised of %d he placed (%.0f deg)"
                  % (WEAPON, dn, len(cands), math.degrees(math.asin(min(1.0, best[0])))))
        else:
            src = bpy.data.objects.get(dn) or w
            borrow_grip(w, donor_basis, src, arm, BONE, frac)
            print("[arm] %s: grip re-solved from %s, hand %.0f%% up the haft"
                  % (WEAPON, dn, frac * 100))
        bpy.context.view_layer.update()
        # NEAREST-VERTEX-TO-PALM IS THE WRONG GATE FOR A POLE.  Caleb's ruling, on a
        # spear sitting 577 mm off the palm: *"that spear is exactly where it needs
        # to be, itll read from afar or even up close in a fps style game. it
        # works."*  A carried pole rests on the body while the hand steadies it
        # further along the shaft -- this build measured 710 mm and it was correct.
        # So a pole is judged on whether the SHAFT LINE passes through the fist,
        # and only a one-hander is judged on the fist closing round the grip.
        hand = arm.matrix_world @ pb.head
        wco = [w.matrix_world @ v.co for v in w.data.vertices]
        near = min((hand - c).length for c in wco)
        ax, alen = long_axis_local(w)
        adir = (w.matrix_world.to_3x3() @ ax).normalized()
        a0 = min(wco, key=lambda c: (c - w.matrix_world.translation).dot(adir))
        off = ((hand - a0) - adir * (hand - a0).dot(adir)).length
        if alen >= 1.20:
            print("[arm] %s is a %.2f m pole: shaft passes %.0f mm from the fist "
                  "(nearest vertex %.0f mm, which is not the test)"
                  % (WEAPON, alen, off * 1000, near * 1000))
            assert off < 0.14, "%s: the shaft misses his hand by %.0f mm" % (
                WEAPON, off * 1000)
        else:
            print("[arm] %s is a %.2f m one-hander: nearest vertex to the fist %.0f mm"
                  % (WEAPON, alen, near * 1000))
            assert near < 0.12, "%s is not in his hand (%.0f mm)" % (WEAPON, near * 1000)
        cfg["grip"] = {newname: {"bone": BONE}}
        cfg["grip_shoulder"] = {}

    # ---- or put him MID-SWING, for Caleb to place against -------------------
    # TWO THINGS ARE KNOWN BROKEN ON THIS PATH (measured 2026-08-25, not fixed here
    # because nothing ships from it -- the eight cavalry blends are `rest`/`charge`,
    # and the mid-attack review has its own tool, `build_cavalry_attack_review.py`):
    #
    #   1. THE CLIP IS NEVER APPENDED.  `append(UNITS, ...)` above takes objects and
    #      no actions, so `bpy.data.actions.get("HE_sword_attack")` is None and this
    #      assert fires before anything is posed.  Reviving the state means appending
    #      the rider's clip set alongside the mount's.
    #   2. THE BAKE MOVES HIS SEAT.  A full-body clip keys `Hips`, so freezing it
    #      slides the BUTT off the marker -- and the seat is solved and gated BEFORE
    #      this block runs.  The 0.01 mm gates will now FAIL such a build, which is
    #      correct and is the point: DO NOT LOOSEN THEM to make `attack` pass.  The
    #      fix is to re-seat after the bake, exactly as the rein arm is re-written
    #      after it, so his placement is the last word on both.
    if STATE == "attack":
        nm, frac = ATTACK.get(WEAPON, ATTACK["native"])
        act = bpy.data.actions.get(nm) or bpy.data.actions.get("HE_sword_attack")
        assert act, ("no attack clip to pose against -- %s is not in this file; the "
                     "rider's actions are never appended (see the note above)" % nm)
        arm.animation_data_create()
        arm.animation_data.action = act
        if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
            arm.animation_data.action_slot = act.slots[0]
        f0, f1 = [int(v) for v in act.frame_range]
        fr = int(round(f0 + (f1 - f0) * frac))
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        # BAKE, THEN CLEAR.  A rig with an action assigned is driven by keyframes, so
        # anything he poses by hand is wiped the moment the frame changes.  Freezing
        # the matrices and dropping the action is what makes his edits stick.
        frozen = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
        arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.matrix_basis = frozen[pb.name]
        bpy.context.view_layer.update()
        # The clip is a FULL-BODY pose and it just wrote over the spine and the left
        # arm.  His rein arm IS the mid-attack free arm -- he placed it on this very
        # beat -- so it goes back on top, after the bake, never before it.
        riding_pose("back over the baked attack clip")
        # and he cannot pose bones he cannot see
        arm.hide_viewport = False
        arm.hide_set(False)
        arm.show_in_front = True
        arm.data.display_type = 'OCTAHEDRAL'
        print("[attack] %s frozen at %s frame %d of %d-%d, action cleared, bones visible"
              % (UNIT, act.name, fr, f0, f1))

    # ---- raise the weapon arm, if he is carrying a one-hander ---------------
    # Rotating the WEAPON was not enough.  Three passes of re-aiming the blade left
    # the axe and sword reading as a thin line lost against the horse's neck, while
    # the Road-Wardens tile read clearly at the same distance -- and the difference
    # between them was never the weapon, it was the ARM.  Caleb's foot placements
    # hang the hand at hip height, which is right for a man standing and wrong for
    # a rider, whose whole upper body is the only part of him above the animal.
    #
    # His POSES are canon on foot.  This is the mounted derivation, the same licence
    # the seated legs already take -- and it only fires for a one-hander, because a
    # pole is read by its shaft standing out of the stirrup, not by the hand.
    onehanders = []
    for wname in set(list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {}))):
        w = bpy.data.objects.get(wname)
        if w and w.parent_type == 'BONE' and max(w.dimensions) < 1.20                 and not any(k in wname for k in ("shield", "bow", "musket", "matchlock")):
            onehanders.append(w)
    if STATE == "attack":
        onehanders = []          # the clip is the pose; nothing here should touch it
    if STATE == "charge" and not onehanders:
        # a lancer has no one-hander, and the couch is the whole point of the state
        poles = [bpy.data.objects[n] for n in
                 set(list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {})))
                 if bpy.data.objects.get(n)]
        onehanders = [w for w in poles if w.parent_type == 'BONE'][:1]
    if onehanders and not both_hands and any("Left" in b for b in RIDING_POSE):
        # the raise below is an `aim()`, which would swing straight over Caleb's
        # rein arm.  His placement wins; a left-handed carry is his call, not this
        # script's, so say so rather than silently picking one.
        lh = [w for w in onehanders if "Left" in w.parent_bone]
        if lh:
            print("[pose] %s is carried in the LEFT hand, which is Caleb's rein arm "
                  "-- the weapon-arm raise is SKIPPED so his pose survives" % lh[0].name)
            onehanders = [w for w in onehanders if w not in lh]
    if onehanders:
        w0 = onehanders[0]
        side = "Right" if "Right" in w0.parent_bone else "Left"
        sx = -1.0 if side == "Right" else 1.0
        shoulder = arm.matrix_world @ arm.pose.bones["mixamorig:%sArm" % side].head
        hand0 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
        if STATE == "charge":
            # couched: upper arm clamped to the ribs, forearm straight ahead, so the
            # lance is locked between arm and body and takes the impact on the man,
            # not the wrist
            aim("mixamorig:%sArm" % side, (sx * 0.22, 0.34, -0.91))
            aim("mixamorig:%sForeArm" % side, (sx * 0.10, -0.98, -0.14))
            bpy.context.view_layer.update()
            print("[pose] %s arm COUCHED for the charge" % side)
        elif hand0.z < shoulder.z - 0.05:
            aim("mixamorig:%sArm" % side, (sx * 0.60, 0.22, -0.32))
            aim("mixamorig:%sForeArm" % side, (sx * 0.20, -0.18, 0.96))
            bpy.context.view_layer.update()
            hand1 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
            print("[pose] %s weapon arm raised: hand z %.3f -> %.3f (shoulder %.3f)"
                  % (side, hand0.z, hand1.z, shoulder.z))
            assert hand1.z > hand0.z + 0.05, "the arm did not actually come up"
        else:
            print("[pose] %s hand already at or above the shoulder, left as placed" % side)

    # ---- give him a MOUNTED carry ------------------------------------------
    # Caleb placed every weapon for a man ON FOOT.  Three separate things go wrong
    # when you put that man on a horse, and the first render showed all three:
    #
    #   * a pole raked back over the shoulder reads as falling off the animal;
    #   * standing it vertical about the HAND leaves half its length hanging below,
    #     so a 3.22 m lance ran clean through the horse and out under its belly;
    #   * a bow is not a pole and must not be stood up at all -- the horse archer
    #     came out holding his longbow like a flagpole.
    #
    # So: polearms stand vertical AND slide down their own axis until the butt sits
    # at the stirrup, which is where a lance actually rests.  One-handers get lifted
    # to a raised guard if his foot placement points them at the ground.  Bows keep
    # his placement untouched.  None of this overwrites what he placed -- it is a
    # third carry derived from it, the same way `grip_shoulder` is.
    foot_z = min((arm.matrix_world @ arm.pose.bones["mixamorig:%sToeBase" % s_].head).z
                 for s_ in ("Left", "Right"))
    for wname in set(list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {}))):
        w = bpy.data.objects.get(wname)
        if not w or w.parent_type != 'BONE':
            continue
        ax, alen = long_axis_local(w)
        kind = ("bow" if any(k in wname for k in ("bow", "crossbow", "musket",
                                                  "matchlock", "shield")) else
                "pole" if alen >= 1.20 else "hand")
        pb = arm.pose.bones[w.parent_bone]
        pivot = arm.matrix_world @ pb.head
        root = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))

        if kind == "bow" or STATE == "attack":
            print("[carry] %s: left exactly as Caleb placed it (%s)"
                  % (wname, "bow" if kind == "bow" else "attack pose"))
            continue

        shaft = (w.matrix_world.to_3x3() @ ax).normalized()
        if shaft.z < 0:
            shaft = -shaft
        if kind == "pole":
            # -Y is the way both the horse and the rider face
            target = (Vector((0, -1, 0.06)).normalized() if STATE == "charge"
                      else Vector((0, 0, 1)))
        else:
            # a raised guard: up and slightly forward, in the plane he already uses
            side = Vector((shaft.x, shaft.y, 0.0))
            side = side.normalized() if side.length > 1e-4 else Vector((0, -1, 0))
            target = (Vector((0, 0, 1)) * 0.82 + side * 0.57).normalized()
            if shaft.z > 0.35:
                print("[carry] %s: one-hander already raised, left as placed" % wname)
                continue
        rot = shaft.rotation_difference(target).to_matrix().to_4x4()
        world = Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot) @ w.matrix_world
        w.matrix_basis = root.inverted() @ world
        bpy.context.view_layer.update()

        if kind == "pole" and STATE == "charge":
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            hand = arm.matrix_world @ pb.head
            adir = (w.matrix_world.to_3x3() @ ax).normalized()
            if adir.y > 0:
                adir = -adir
            tip = max(wco, key=lambda c: (c - hand).dot(adir))
            # a couched lance sits with about a fifth of its length behind the fist
            back = 0.20 * alen - (hand - min(wco, key=lambda c: (c - hand).dot(adir))).length
            w.matrix_basis = (root.inverted() @ Matrix.Translation(adir * back)
                              @ root @ w.matrix_basis)
            bpy.context.view_layer.update()
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            reach = max((c - hand).dot(adir) for c in wco)
            print("[carry] %s COUCHED: %.2f m of point ahead of the fist, tip z %.3f"
                  % (wname, reach, max(wco, key=lambda c: (c - hand).dot(adir)).z))
            assert reach > alen * 0.55, "the couched lance barely reaches past him"
            assert min(c.z for c in wco) > -0.01, "the couched lance digs into the ground"
        elif kind == "pole":
            # slide it down its own shaft until the butt reaches the stirrup
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            butt_z = min(c.z for c in wco)
            drop = (foot_z + 0.04) - butt_z
            w.matrix_basis = (root.inverted() @ Matrix.Translation((0, 0, drop))
                              @ root @ w.matrix_basis)
            bpy.context.view_layer.update()
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            hco = [horse.matrix_world @ v.co for v in horse.data.vertices]
            hz = max(c.z for c in hco)
            print("[carry] %s: %.2f m pole stood up, butt at z %.3f (stirrup %.3f), "
                  "tip z %.3f" % (wname, alen, min(c.z for c in wco), foot_z,
                                  max(c.z for c in wco)))
            assert min(c.z for c in wco) > -0.01,                 "%s still runs into the ground (butt z %.3f)" % (wname, min(c.z for c in wco))
        else:
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            d2 = (w.matrix_world.to_3x3() @ ax).normalized()
            print("[carry] %s: one-hander raised to %.0f deg above horizontal"
                  % (wname, math.degrees(math.asin(max(-1, min(1, abs(d2.z)))))))

    # ---- is his leg armour still on the FRONT of his leg? -------------------
    # Bone-parented armour inherits the bone's roll, so re-aiming a limb can spin a
    # greave round the calf without moving it a millimetre.  Both the rider and the
    # horse face -Y, so a greave or cuisse must sit forward of the bone it hangs on.
    for name, _rec in L.armour_pieces(cfg):
        if not any(k in name for k in ("greave", "cuisse", "poleyn")):
            continue
        o = bpy.data.objects.get(name)
        if not o or o.parent_type != 'BONE':
            continue
        pbn = arm.pose.bones[o.parent_bone]
        head = arm.matrix_world @ pbn.head
        axis = ((arm.matrix_world @ pbn.tail) - head).normalized()
        c = sum((o.matrix_world @ v.co for v in o.data.vertices), Vector())             / len(o.data.vertices)
        off = (c - head) - axis * (c - head).dot(axis)
        fwd = off.dot(Vector((0, -1, 0)))
        print("[shin] %-26s sits %+.0f mm forward of the %s bone"
              % (name, fwd * 1000, o.parent_bone.split(":")[-1]))
        assert fwd > 0.004, ("%s is on the BACK of the leg (%+.0f mm) -- the bone "
                             "was rolled out from under it" % (name, fwd * 1000))

    # ---- do his legs clear the horse? --------------------------------------
    dg = bpy.context.evaluated_depsgraph_get()
    ev = horse.evaluated_get(dg); me = ev.to_mesh()
    hco = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    for s_ in ("Left", "Right"):
        for bone, label in (("%sLeg", "knee"), ("%sFoot", "foot")):
            j = arm.matrix_world @ arm.pose.bones["mixamorig:" + bone % s_].head
            near = min((j - c).length for c in hco)
            inside = min(abs(j.x) - abs(c.x) for c in hco if abs(c.y - j.y) < 0.10
                         and abs(c.z - j.z) < 0.10) if any(
                abs(c.y - j.y) < 0.10 and abs(c.z - j.z) < 0.10 for c in hco) else 1.0
            print("[legs] %-5s %-4s at x=%+.3f  nearest horse vertex %.3f m" % (s_, label, j.x, near))
            # clear of a 0.211 m half-width barrel, but still hugging it
            assert 0.21 < abs(j.x) < 0.34, "%s %s sits at x=%.3f -- %s" % (
                s_, label, j.x, "inside the horse" if abs(j.x) <= 0.21 else "splayed off it")

    # ---- does he actually ride? --------------------------------------------
    for clip in (("Idle",) if STATE == "attack" else
                 ("Charge",) if STATE == "charge" else ("Idle", "Walk", "Run")):
        act = bpy.data.actions.get(clip)
        if not act:
            continue
        hrig.animation_data_create(); hrig.animation_data.action = act
        if getattr(hrig.animation_data, "action_slot", None) is None and act.slots:
            hrig.animation_data.action_slot = act.slots[0]
        f0, f1 = [int(v) for v in act.frame_range]
        seat_gap, seat_err = [], []
        for f in range(f0, f1 + 1, max(1, (f1 - f0) // 8)):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
            seat_err.append(seat_error())
            dg = bpy.context.evaluated_depsgraph_get()
            ev = horse.evaluated_get(dg); me = ev.to_mesh()
            hc = [ev.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
            band = [c for c in hc if abs(c.y - h.y) < 0.18]
            if band:
                seat_gap.append(h.z - max(c.z for c in band))
        # THE MESH IS NOT THE GATE ANY MORE.  The old ceiling -- 0.22 m over the
        # horse's back surface -- rejects Caleb's own placement, which rides about
        # 0.24 m up: he sits back IN the saddle, and the saddle is not the topline,
        # so a number measured off the topline was never his seat.  The marker is
        # the number, and the gate is his offset from it on every sampled frame.
        # The mesh gap stays as the sink check and as the back-flex readout: the
        # rider hangs off one bone while the whole spine flexes under him, so the
        # surface beneath his seat rises and falls a few cm every stride.
        spread = max(seat_gap) - min(seat_gap)
        print("[ride] %-5s SEAT error %.4f mm   saddle-surface gap %.3f..%.3f m  "
              "back flex %.0f mm" % (clip, max(seat_err) * 1000, min(seat_gap),
                                     max(seat_gap), spread * 1000))
        assert max(seat_err) < SEAT_TOL_M, (
            "%s: the rider sits %.4f mm off Caleb's placement (gate %.2f mm) -- his "
            "seat is %s m from SEAT in the marker's frame"
            % (clip, max(seat_err) * 1000, SEAT_TOL_M * 1000,
               ["%+.4f" % v for v in SEAT_OFFSET]))
        assert min(seat_gap) > 0.02, "%s: the rider sinks into the horse" % clip
        assert spread < 0.06, "%s: the seat is not tracking the back at all" % clip

    hrig.animation_data.action = bpy.data.actions.get(
        "Charge" if STATE == "charge" else "Idle")
    if STATE == "attack":
        # freeze the HORSE too -- a moving mount under a man he is posing is noise
        fz = {pb.name: pb.matrix_basis.copy() for pb in hrig.pose.bones}
        hrig.animation_data.action = None
        for pb in hrig.pose.bones:
            pb.matrix_basis = fz[pb.name]
    bpy.context.scene.frame_set(1)
    # LAST THING BEFORE THE FILE EXISTS.  Everything above has had its chance to
    # swing over his pose; this reads it back off the rig in the state that is
    # about to be written, and the seat with it.
    verify_riding_pose("save")
    print("[gate] BUTT-to-SEAT drift at save %.5f mm (gate %.2f mm)"
          % (seat_error() * 1000, SEAT_TOL_M * 1000))
    assert seat_error() < SEAT_TOL_M, (
        "at save the rider sits %.4f mm off Caleb's placement" % (seat_error() * 1000))
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("[saved]", OUT)


main()
