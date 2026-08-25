"""THE MOUNTED WAVE -- undead / lizard / tegnar, derived from the human masters.

    blender -b --factory-startup --python build_race_cavalry.py -- <race> [--apply]
    race = undead | lizard | tegnar | all

CALEB'S RIDERS LAW, 2026-08-24, verbatim:
    *"any rider unit gets the same placements that the horse knights we already
    made do ... all work is derived from that original work we did with the human
    empires ... that scales with the units sizes etc."*

So this file is `build_cavalry2.py`'s mechanism, parameterised, with exactly three
things allowed to differ per race:

  1. **the SEAT VALUE scales.**  `mounted_riding_pose.json`'s
     `butt_in_seat_frame_metres` is multiplied by the RIDER's own scale factor.
     The MECHANISM (bone-parent frame carries the mount rig's object scale) is
     identical on every animal -- `drake_seat.json` proved that on the first
     reproportioned clone and the finding is reused here rather than re-derived.
  2. **the ANGLES do not scale.**  His rein elbow is 125.2854 deg on a 1.0 figure
     and 125.2854 deg on a 1.6256 figure, because an angle has no length in it.
     The pose is written BONE-LOCAL, which is what makes that true for free.
  3. **the leg SPLAY is re-solved per ANIMAL, and only the splay.**  The legs are
     build output, not his hand -- `mounted_riding_pose.json` says so in as many
     words -- and a drake is 1.45x the track width of a horse at three-fifths its
     leg length.  Everything Caleb touched (seat, spine curve, rein arm, every
     grip `matrix_basis`) is copied and never re-solved.

WHAT THE HUMAN MASTER BLENDS ON DISK ACTUALLY CARRY -- READ THIS BEFORE COMPARING
--------------------------------------------------------------------------------
`measure_cavalry_benchmark.py` found all eight
`assets/models/units/human_empire/human_cavalry_*.blend` sitting with the hip
exactly ON the SEAT marker (butt-in-seat 0,0,0 -- seat error 255.70 mm, which is
the full magnitude of Caleb's offset) and every rein elbow at **179.08 deg**, the
foot unit's hanging idle.  That is the pre-wiring state
`mounted_riding_pose.json:TODO_WIRE_INTO_THE_BUILD` describes.  The wiring EXISTS
in `build_cavalry2.py` today; it has never been re-run to disk.

**The shipped human master blends are therefore STALE and are not the benchmark.**
His placement lives in `production/cavalry_attack_review.blend`, measured by
`measure_cavalry_scene.py` -> `production/cavalry_benchmark_scene.json`:
seat error <= 0.004 mm, rein elbow 125.285 on all seven non-archer riders, knee
clearance +74.9 / +40.3 mm on the standard seat and **-37.7 / +149.6 mm on his own
signed CHARGE riders**.  That negative number is the calibration point for the
knee gate: an instrument that fails his accepted figures is measuring itself.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                 # noqa: E402
import cavalry_lib as C                                              # noqa: E402

ROOT = C.ROOT
MOUNTS = r"D:\Projects\Asset COllector\mounts"
RIG4 = os.path.join(MOUNTS, "bp_mounts_rig4.blend")
TACK = os.path.join(MOUNTS, "bp_mounts_tack.blend")
DRAKE = os.path.join(MOUNTS, "bp_mounts_drake.blend")
TGHORSE = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_heavy_horse.blend")
BEATS_SCENE = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHICH = ARGS[0] if ARGS else "all"
APPLY = "--apply" in ARGS

# -----------------------------------------------------------------------------
# THE THREE RACES.  Everything race-specific is DATA in this table; the build
# below has no `if race ==` in it.
# -----------------------------------------------------------------------------
RACES = {
    # ---------------------------------------------------------------- UNDEAD --
    "undead": dict(
        unit="undead_skeleton", cfg="2_undead_skeleton.json", scale=1.0,
        # MOUNTS_README: `bp_mounts_rig4.blend` IS THE SHIPPING FILE and
        # `bp_mounts.blend` is source-only (its undead horse drives the hooves 27%
        # of the animal's height underground on Run).  `bp_mounts_tack.blend`
        # APPENDS from rig4, so it carries the fixed rig AND the worn tack -- and
        # a rotted strap set is exactly research 1.3's grave-goods restraint:
        # worn leather and dark iron, no shining plate, no new geometry invented.
        mount_blend=TACK, mount="undead_horse", mount_rig="undead_horse_rig",
        extra_mount=["tack_saddle_undead", "tack_blanket_undead", "tack_girth_undead",
                     "tack_bridle_undead", "tack_reins_undead",
                     "tack_stirrup_l_undead", "tack_stirrup_r_undead",
                     "REIN_GRIP_undead"],
        clips={"Idle": "undead_Idle", "Walk": "undead_Walk",
               "WalkSlow": "undead_WalkSlow", "Run": "undead_Run",
               "Death": "undead_Death"},
        seat="derive_from_saddle",
        beat="CAV_BEAT_knight_horseman_axe_rider",
        weapon_kinds={"ud_skeleton_sword": "hand"},
        out=os.path.join(ROOT, r"assets\models\units\undead_army\undead_cavalry_skeleton.blend"),
        title="Undead cavalry -- skeleton on the undead horse",
        flags=["the undead horse has a KNOWN OPEN DEFECT: rotation-channel hoof "
               "sink, ~6% of its height worst case, unfixable by any scalar on "
               "the translation channels (MOUNTS_README 8/20).  Ridden as-is.",
               "the undead horse owns NO Charge clip -- rig4 carries undead_Idle "
               "/ Walk / WalkSlow / Run / Death only."],
    ),
    # --------------------------------------------------------------- LIZARDS --
    "lizard": dict(
        unit="lizardman_spearman", cfg="5_lizardman_spearman.json", scale=1.0,
        mount_blend=DRAKE, mount="fen_drake", mount_rig="drake_rig",
        extra_mount=[],
        clips={"Idle": "Idle", "Walk": "Walk", "WalkSlow": "WalkSlow",
               "Run": "Run", "Charge": "Charge", "Death": "Death"},
        seat="own_marker",
        beat="CAV_BEAT_knight_spear_rider",
        weapon_kinds={"lz_spearman_spear": "pole", "lz_spearman_pavise": "back"},
        out=os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake.blend"),
        title="Lizard drake rider -- Dreadfen Line on the fen-drake",
        # THE SECTION 3 JUDGMENT, TAKEN BY MEASUREMENT.  The pavise is a LEFT-hand
        # piece and the rein-hand law owns that hand, so it is either dropped or
        # re-stationed.  Both are built and the 44-px read decides.
        variants={
            "pavise_back": dict(),
            "spear_only": dict(
                drop_objects=["lz_spearman_pavise"],
                weapon_kinds={"lz_spearman_spear": "pole"},
                out=os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake_spearonly.blend")),
        },
        flags=["the drake's `Death` clip clears its gate only because its TRUNK "
               "rotation is scaled to 0 -- a long low animal collapses differently "
               "from a horse and needs its own Death (MOUNTS_README 8/24).",
               "research 3.5: NO BARDING on the drake at any tier."],
    ),
    # ---------------------------------------------------------------- TEGNAR --
    "tegnar": dict(
        unit="tegnar_umen_rider", cfg="34_tegnar_umen_rider.json", scale=1.6256,
        mount_blend=TGHORSE, mount="tg_heavy_horse", mount_rig="tg_heavy_horse_rig",
        extra_mount=[],
        # tegnar_heavy_horse.blend SHIPS ONLY 4 CLIPS.  `build_tegnar_horse.py`
        # appends six and never sets `use_fake_user`, so Run and Charge -- the two
        # with no user at save time -- were dropped.  The clips bind by BONE NAME
        # and the rig is the donor's, so they are re-appended here from rig4,
        # which is where they are canon anyway.
        clips={"Idle": "Idle", "Walk": "Walk", "WalkSlow": "WalkSlow",
               "Run": "Run", "Charge": "Charge", "Death": "Death"},
        clip_source=RIG4,
        seat="own_marker",
        beat="CAV_BEAT_knight_horseman_axe_rider",
        # A 2.49 m WAR SABRE IS NOT A POLE.  build_cavalry2 classifies by raw
        # length >= 1.20 m, which on a x1.6256 race calls his sword a lance and
        # stands it vertical in the stirrup.  The class comes from the grip
        # master's own `weapon_class`, not from a number that does not scale.
        weapon_kinds={"tg_umen_rider_sabre": "hand"},
        out=os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_cavalry_umen_rider.blend"),
        title="Tegnar Umen Rider on the heavy horse",
        flags=["tegnar_heavy_horse.blend on disk carries 4 of its 6 clips (Run and "
               "Charge were dropped for want of a fake user at save time in "
               "build_tegnar_horse.py).  Re-appended here from bp_mounts_rig4.blend."],
    ),
}

BOTH_HANDS = C.BOTH_HANDS
REPORT = os.path.join(ROOT, r"production\race_cavalry_report.json")


# ------------------------------------------------------------------ helpers --

def long_axis_local(o):
    d = o.dimensions
    i = max(range(3), key=lambda k: d[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), d[i]


def world_bbox_centre(obj):
    """The saddle transform datum.

    THE FIRST VERSION OF THIS TOOK THE TOP OF THE SEAT PAN and it was wrong by
    258 mm in y.  `tack_saddle` and `tack_saddle_undead` are the SAME 47-vertex
    mesh placed on two animals, so what separates them is a rigid transform --
    but a max-z reading lands on the POMMEL on one and on the CANTLE on the other
    (their toplines differ), so it measured two different features and reported
    dy -487.5 mm against the truth of -230.0.  It put the rider on the undead's
    neck and the saddle-gap check went NEGATIVE on every gait, which is the only
    reason it was caught.  A bbox centre is symmetric and cannot pick a feature."""
    co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = Vector([min(c[i] for c in co) for i in range(3)])
    mx = Vector([max(c[i] for c in co) for i in range(3)])
    return (mn + mx) * 0.5


def make_seat_marker(rig, world, name="SEAT"):
    """An empty bone-parented to `Back`, built to `bp_mounts_rig4.blend`'s own
    SEAT contract: **identity rotation in the bone-parent frame**, translation
    only (`seat_contract.json`: *"SEAT is bone-parented to horse_rig 'Back' with
    identity rotation and basis translation"*).

    Getting that wrong is silent.  A marker whose WORLD rotation is identity
    instead applies Caleb's offset in a different frame from the one it was
    measured in, and every number downstream still looks plausible."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.12
    bpy.context.scene.collection.objects.link(e)
    pb = rig.pose.bones[C.SEAT_BONE]
    frame = (rig.matrix_world @ pb.matrix
             @ Matrix.Translation((0, pb.bone.length, 0)))
    e.parent = rig
    e.parent_type = 'BONE'
    e.parent_bone = C.SEAT_BONE
    e.matrix_parent_inverse = Matrix.Identity(4)
    e.matrix_basis = Matrix.Translation(frame.inverted() @ world)
    bpy.context.view_layer.update()
    return e


def derive_undead_seat(rig):
    """The undead horse has no SEAT of its own -- no undead cavalry has ever
    existed.  Derive it the way `build_tack.py` derived `REIN_GRIP_undead`: by the
    DIFFERENCE BETWEEN THE TWO SADDLE SEATS, because both saddles were placed by
    the same rule on each animal's own back, and the two animals are NOT the same
    animal shifted (the undead's skull is 0.30 m longer, so its whole body sits
    forward in y and its flat back is a different band).

    Measured here, live, rather than read out of the README."""
    ref = {}
    bpy.ops.wm.read_homefile(use_empty=True)
    C.append(RIG4, ["horse", "horse_rig", "SEAT"])
    C.rest_pose(bpy.data.objects["horse_rig"])
    ref["seat_world"] = bpy.data.objects["SEAT"].matrix_world.translation.copy()
    C.append(TACK, ["tack_saddle", "tack_saddle_undead", "horse_rig",
                    "undead_horse_rig", "horse", "undead_horse",
                    "REIN_GRIP", "REIN_GRIP_undead"])
    C.rest_pose(bpy.data.objects["horse_rig"])
    C.rest_pose(bpy.data.objects["undead_horse_rig"])
    bpy.context.view_layer.update()
    a = world_bbox_centre(bpy.data.objects["tack_saddle"])
    b = world_bbox_centre(bpy.data.objects["tack_saddle_undead"])
    ref["saddle_living"] = a
    ref["saddle_undead"] = b
    ref["delta"] = b - a
    ref["seat_world_undead"] = ref["seat_world"] + ref["delta"]
    # cross-check: `build_tack.py` moved REIN_GRIP between the two animals by the
    # SAME rule, and it published its answer.  Two independent derivations of one
    # translation that agree is worth more than either alone.
    rg = bpy.data.objects["REIN_GRIP"].matrix_world.translation
    rgu = bpy.data.objects["REIN_GRIP_undead"].matrix_world.translation
    ref["rein_grip_delta"] = rgu - rg
    ref["delta_vs_rein_grip_mm"] = (ref["delta"] - ref["rein_grip_delta"]).length * 1000.0
    # and against each animal's own back at the marker's station
    for tag, mname, w in (("living", "horse", ref["seat_world"]),
                          ("undead", "undead_horse", ref["seat_world_undead"])):
        m = bpy.data.objects[mname]
        co = [m.matrix_world @ v.co for v in m.data.vertices]
        band = [c for c in co if abs(c.y - w.y) < 0.09 and abs(c.x) < 0.16]
        ref["%s_back_z_under_seat" % tag] = max(c.z for c in band) if band else None
        ref["%s_seat_above_back_mm" % tag] = (
            (w.z - max(c.z for c in band)) * 1000.0 if band else None)
    return ref


# ------------------------------------------------------------------- splay ---

def solve_splay(arm, mount, base=C.THIGH, target_mm=40.0, scale=1.0):
    """Re-solve the thigh's OUTWARD component so the knee clears THIS animal's
    barrel at the knee's own station by `target_mm` x scale.

    Only the outward component moves, and only because the animal changed.  His
    seat, his spine curve and his rein arm are untouched by this -- the legs are
    build output (`mounted_riding_pose.json`: *"legs ... were NOT edited by Caleb
    ... they are build_cavalry2.py's THIGH/SHIN/FOOT aim output"*).

    Returns (thigh, tried) where `tried` is the whole sweep, so a build that had
    to move can show what it measured rather than asserting it was right."""
    want = target_mm * scale
    tried = []
    best = None
    ox = base[0]
    for k in range(0, 25):
        f = ox * (1.0 + 0.06 * k)
        th = (f, base[1], base[2])
        C.aim_legs(arm, th)
        kn = C.knee_vs_barrel(arm, mount, scale=scale)
        cl = [v["clear_mm"] for v in kn.values() if v["clear_mm"] is not None]
        worst = min(cl) if cl else None
        tried.append((round(f, 4), None if worst is None else round(worst, 1)))
        if worst is None:
            continue
        if best is None or abs(worst - want) < abs(best[1] - want):
            best = (th, worst)
        if worst >= want:
            break
    if best is None:
        C.aim_legs(arm, base)
        return base, tried
    C.aim_legs(arm, best[0])
    return best[0], tried


# ------------------------------------------------------------------- build ---

def build(race, spec):
    print("=" * 92)
    print("%s   (rider scale %.4f)" % (spec["title"], spec["scale"]))
    print("=" * 92)
    rep = dict(race=race, title=spec["title"], scale=spec["scale"],
               mount_blend=spec["mount_blend"], flags=list(spec["flags"]))
    scale = spec["scale"]

    # ---- the SEAT, before anything else ------------------------------------
    seat_world = None
    if spec["seat"] == "derive_from_saddle":
        d = derive_undead_seat(None)
        seat_world = d["seat_world_undead"]
        rep["seat_derivation"] = {
            "method": ("no SEAT marker exists for the undead horse -- no undead "
                       "cavalry has ever existed.  Derived by the rigid transform "
                       "between the two SADDLE objects (the same 47-vertex mesh on "
                       "two animals), which is the rule build_tack.py used for "
                       "REIN_GRIP_undead, cross-checked against it."),
            "living_saddle_bbctr": [round(v, 5) for v in d["saddle_living"]],
            "undead_saddle_bbctr": [round(v, 5) for v in d["saddle_undead"]],
            "delta": [round(v, 5) for v in d["delta"]],
            "rein_grip_delta_published": [round(v, 5) for v in d["rein_grip_delta"]],
            "delta_vs_rein_grip_mm": round(d["delta_vs_rein_grip_mm"], 2),
            "living_SEAT_world": [round(v, 5) for v in d["seat_world"]],
            "undead_SEAT_world": [round(v, 5) for v in seat_world],
            "living_seat_above_back_mm": round(d["living_seat_above_back_mm"], 2),
            "undead_seat_above_back_mm": round(d["undead_seat_above_back_mm"], 2),
        }
        print("--- SEAT DERIVED for the undead horse")
        for k, v in rep["seat_derivation"].items():
            print("    %-28s %s" % (k, v))

    # ---- the mount ---------------------------------------------------------
    bpy.ops.wm.read_homefile(use_empty=True)
    want = [spec["mount"], spec["mount_rig"]] + list(spec["extra_mount"])
    if spec["seat"] == "own_marker":
        want.append("SEAT")
    # A CLIP_SOURCE REPLACES the mount blend's clips, it does not add to them.
    # Appending both left tegnar_cavalry with Idle AND Idle.001, Walk AND
    # Walk.001 -- two copies of the same motion under names an engine addresses
    # by string.  The mount blend's four are the survivors of a fake-user bug;
    # rig4's six are canon and they bind by bone name.
    csrc = spec.get("clip_source")
    if csrc:
        # CANON FIRST, so it owns the un-suffixed names.  Appending the mount
        # AFTERWARDS still drags its own copies in -- the rig ships with an
        # action assigned, and `libraries.load` pulls a dependency whether it was
        # asked for or not -- but those arrive as `Idle.001` and are swept below.
        # Done the other way round, tegnar_cavalry shipped Idle AND Idle.001:
        # two copies of one motion, under names an engine addresses by string.
        C.append(csrc, [], tuple(spec["clips"].values()))
        before = set(bpy.data.actions.keys())
    C.append(spec["mount_blend"], want, () if csrc else tuple(spec["clips"].values()))
    if csrc:
        dragged = [n for n in bpy.data.actions.keys() if n not in before]
        for rig_ in (o for o in bpy.data.objects if o.type == 'ARMATURE'):
            if rig_.animation_data:
                rig_.animation_data.action = None
        for n in dragged:
            print("    dropped duplicate clip dragged in with the mount: %s" % n)
            bpy.data.actions.remove(bpy.data.actions[n])
    dupes = sorted(a.name for a in bpy.data.actions if a.name[-4:-3] == ".")
    assert not dupes, "duplicate clip datablocks appended: %s" % dupes
    mount = bpy.data.objects[spec["mount"]]
    mrig = bpy.data.objects[spec["mount_rig"]]
    C.rest_pose(mrig)

    missing = [k for k, v in spec["clips"].items() if not bpy.data.actions.get(v)]
    rep["clips_present"] = sorted(k for k in spec["clips"] if k not in missing)
    rep["clips_missing"] = missing
    if missing:
        rep["flags"].append("clips missing from the mount source: %s" % missing)
    print("    mount %s / rig %s  object scale %.6f   clips %s"
          % (mount.name, mrig.name, mrig.scale[0], rep["clips_present"]))

    if seat_world is not None:
        seat = make_seat_marker(mrig, seat_world)
    else:
        seat = bpy.data.objects["SEAT"]
    assert seat.parent == mrig and seat.parent_bone == C.SEAT_BONE, (
        "SEAT is not bone-parented to %s -- the seat contract cannot be read"
        % C.SEAT_BONE)
    sw = seat.matrix_world.translation
    rep["seat_world"] = [round(v, 5) for v in sw]
    rep["mount_rig_object_scale"] = round(mrig.scale[0], 6)

    # ---- the rider ---------------------------------------------------------
    cfg = L.load_config(os.path.join(CFG_DIR, spec["cfg"]), ROOT)
    rider_objs = ([cfg["body"]] + list(cfg.get("extra_meshes", []))
                  + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
                  + [g["name"] for g in cfg.get("gear_import", [])]
                  + [g["name"] for g in cfg.get("gear", [])]
                  + [w for w in cfg.get("weapons", {})]
                  + [n for n, _ in L.armour_pieces(cfg)])
    rider_objs = [n for i, n in enumerate(rider_objs) if n and n not in rider_objs[:i]]
    drop = set(spec.get("drop_objects", ()))
    rider_objs = [n for n in rider_objs if n not in drop]
    src = os.path.join(ROOT, cfg["blend"]) if not os.path.isabs(cfg["blend"]) else cfg["blend"]
    C.append(src, rider_objs + [cfg["armature"]])
    arm = bpy.data.objects[cfg["armature"]]
    rep["rider_blend"] = src
    rep["rider_objects"] = rider_objs

    # A DONOR'S WORLD X IS A ROSTER LAYOUT ARTEFACT.  Each race blend stands its
    # units in a row; strip the row offset from anything not parented to the rig.
    arm.location = (0, 0, 0)
    for n in rider_objs:
        o = bpy.data.objects.get(n)
        if o and o.parent is None:
            o.location.x -= cfg.get("x_offset", 0.0)
    bpy.context.view_layer.update()
    # THE ROSTER BLENDS SHIP THEIR UNITS HIDDEN, AND HIDDEN IS INHERITED.
    # `ud_skeleton_body`, its sword and `PSXRig_skeleton` all arrive with
    # `hide_render = True` because the race blend hides everything that is not the
    # unit being reviewed.  The first render of this wave was a horse in full tack
    # with NO RIDER ON IT -- every measured number in the report was correct, the
    # rider was seated to 0.0002 mm, and the picture was of an empty saddle.
    # Also: a `hide_viewport` object has no evaluated mesh, so `ray_cast` and
    # `closest_point_on_mesh` RAISE on it.  Use `hide_set` for view-only.
    for n in rider_objs + [cfg["armature"]]:
        o = bpy.data.objects.get(n)
        if o is not None:
            o.hide_viewport = False
            o.hide_render = False
            try:
                o.hide_set(False)
            except Exception:                                         # noqa: BLE001
                pass
    bpy.context.view_layer.update()
    rep["rider_world_scale"] = round(arm.matrix_world.to_scale()[0], 6)
    assert abs(arm.matrix_world.to_scale()[0] - scale) < 1e-3, (
        "%s ships at world scale %.5f, not the race's %.4f"
        % (arm.name, arm.matrix_world.to_scale()[0], scale))

    # ---- seat him, splay him ----------------------------------------------
    C.aim_legs(arm)
    C.write_riding_pose(arm)
    C.snap_to_seat(arm, seat, scale)
    kn0 = C.knee_vs_barrel(arm, mount, scale=scale)
    worst0 = min(v["clear_mm"] for v in kn0.values() if v["clear_mm"] is not None)
    thigh = C.THIGH
    sweep = None
    # HIS OWN SIGNED FIGURES RUN AS LOW AS -37.7 mm, so that is the floor, scaled.
    floor = -37.7 * scale
    if worst0 < floor:
        thigh, sweep = solve_splay(arm, mount, target_mm=40.0, scale=scale)
        C.write_riding_pose(arm)
        C.snap_to_seat(arm, seat, scale)
    kn = C.knee_vs_barrel(arm, mount, scale=scale)
    rep["thigh_aim"] = [round(v, 4) for v in thigh]
    rep["thigh_resolved"] = bool(sweep)
    if sweep:
        rep["thigh_sweep"] = sweep
    rep["knee_before_splay"] = {k: (round(v["clear_mm"], 1) if v["clear_mm"] is not None
                                    else None) for k, v in kn0.items()}
    rep["knee"] = {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                       for kk, vv in v.items()} for k, v in kn.items()}
    print("--- KNEE vs BARREL, both at the knee's own station")
    for s, v in kn.items():
        print("    %-5s knee |x| %.4f   barrel half %.4f   clearance %+7.1f mm  "
              "(n=%d in a %.2f m window at y %+.3f z %.3f)"
              % (s, v["knee"], v["half"] or -1, v["clear_mm"] or 0, v["n"],
                 v["window"], v["y"], v["z"]))
    if sweep:
        print("    thigh outward re-solved %.3f -> %.3f for this animal (%s)"
              % (C.THIGH[0], thigh[0], sweep[:6]))

    # IS THE KNEE ACTUALLY INSIDE THE ANIMAL?  A negative clearance means the
    # joint is inboard of the widest vertex in the window, which is NOT the same
    # question -- his own signed charge riders run -37.7 mm and are accepted.  The
    # honest test is ray-parity through the hide, validated on a known-inside and
    # a known-outside point before it is believed.
    sys.path.insert(0, os.path.join(ROOT, r"production\mounted_swing_tools"))
    import inside_lib as IL                                          # noqa: E402
    dgx = bpy.context.evaluated_depsgraph_get()
    tree = IL.bvh_of(mount, dgx)
    # `IL.validate` uses the BBOX CENTRE as its known-inside point, and on the
    # fen-drake that point is IN MID-AIR: the animal is 5.6 m long and most of
    # that is tail, so the box centre falls in the gap between the trunk and the
    # tail.  The validation correctly refused, which is the instrument working.
    # Give it a probe that IS inside: the midpoint of the animal's own vertical
    # extent in a thin slab under the seat, on the centreline.
    mco = C.eval_coords(mount)
    slab = [c for c in mco if abs(c.y - sw.y) < 0.10 * scale and abs(c.x) < 0.08 * scale]
    if not slab:
        slab = [c for c in mco if abs(c.y - sw.y) < 0.25 * scale]
    p_in = Vector((0.0, sw.y, 0.5 * (max(c.z for c in slab) + min(c.z for c in slab))))
    p_out = p_in + Vector((0, 0, 5.0))
    ok_in, ok_out = IL.inside(tree, p_in), IL.inside(tree, p_out)
    print("  [instrument %s] probe %s inside=%s (want True)  5 m above inside=%s "
          "(want False)" % (mount.name, [round(v, 3) for v in p_in], ok_in, ok_out))
    assert ok_in and not ok_out, "the inside-test is not trustworthy on %s" % mount.name
    rep["inside_probe"] = [round(v, 4) for v in p_in]
    rep["inside_mount"] = {}
    for s in ("Left", "Right"):
        for b in ("UpLeg", "Leg", "Foot", "ToeBase"):
            p = arm.matrix_world @ arm.pose.bones["mixamorig:%s%s" % (s, b)].head
            rep["inside_mount"]["%s%s" % (s, b)] = round(IL.depth(tree, p) * 1000, 2)
    print("--- INSIDE THE ANIMAL? (ray parity, mm of penetration; 0.0 = outside)")
    print("    " + "  ".join("%s %.1f" % (k, v)
                             for k, v in rep["inside_mount"].items()))

    C.bone_parent(arm, mrig)
    rep["seat_err_mm"] = round(C.seat_error_mm(arm, seat, scale), 5)
    rep["butt_in_seat_frame_m"] = None
    R, T = C.seat_frame(seat)
    h = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    rep["butt_in_seat_frame_m"] = [round(v, 6) for v in (R.inverted() @ (h - T))]
    rep["butt_target_m"] = [round(v, 6) for v in (C.SEAT_OFFSET_1X * scale)]
    # A SECOND, INDEPENDENT READ OF THE SAME THING, IN WORLD.  The seat error is
    # expressed IN THE MARKER'S FRAME, so it is 0.0002 mm by construction even if
    # the frame itself is wrong -- and a marker built with the wrong basis
    # ROTATION applies his offset turned, with every downstream number still
    # looking plausible.  `mounted_riding_pose.json` also publishes the offset in
    # WORLD (`hips_minus_seat_world_metres`), which only agrees if the frame is
    # right.  On a scaled race that world vector scales too.
    exp = (Vector(C.POSE["seat"]["hips_minus_seat_world_metres"]) * scale
           + seat.matrix_world.translation)
    rep["hips_world"] = [round(v, 5) for v in h]
    rep["hips_world_expected"] = [round(v, 5) for v in exp]
    rep["hips_world_err_mm"] = round((h - exp).length * 1000, 3)
    print("--- FRAME CHECK  hips world %s   from his published world offset %s   "
          "%.3f mm apart"
          % (rep["hips_world"], rep["hips_world_expected"], rep["hips_world_err_mm"]))
    rep["rein_elbow_deg"] = round(C.rein_elbow_deg(arm), 4)
    print("--- SEAT  butt-in-SEAT %s  target %s  error %.5f mm"
          % (rep["butt_in_seat_frame_m"], rep["butt_target_m"], rep["seat_err_mm"]))
    print("--- REIN  elbow %.4f deg   his %.4f   delta %+.4f"
          % (rep["rein_elbow_deg"], C.HIS_ELBOW,
             rep["rein_elbow_deg"] - C.HIS_ELBOW))
    lh = arm.matrix_world @ arm.pose.bones["mixamorig:LeftHand"].head
    rep["rein_hand_world"] = [round(v, 5) for v in lh]
    # HIS rein hand, expressed in the SEAT frame, off his own review scene:
    # (0.08383, 0.24032, -0.11689) on every sword rider.  A derived race at scale
    # s must land on that x s -- same pose, same seat, same frame.
    HIS_REIN = Vector((0.08383, 0.24032, -0.11689))
    rh = R.inverted() @ (lh - T)
    rep["rein_hand_in_seat_frame_m"] = [round(v, 5) for v in rh]
    rep["rein_hand_vs_his_mm"] = round((rh - HIS_REIN * scale).length * 1000, 2)
    print("    rein hand in SEAT frame %s   his x %.4f = %s   %.2f mm apart"
          % (rep["rein_hand_in_seat_frame_m"], scale,
             [round(v, 5) for v in HIS_REIN * scale], rep["rein_hand_vs_his_mm"]))
    grip_obj = next((bpy.data.objects[n] for n in spec["extra_mount"]
                     if n.startswith("REIN_GRIP") and bpy.data.objects.get(n)), None)
    if grip_obj is not None:
        g = grip_obj.matrix_world.translation
        rep["rein_grip_marker"] = [round(v, 5) for v in g]
        rep["rein_hand_to_grip_mm"] = round((lh - g).length * 1000, 1)
        print("    rein hand %s   %s at %s   %.1f mm apart"
              % (rep["rein_hand_world"], grip_obj.name, rep["rein_grip_marker"],
                 rep["rein_hand_to_grip_mm"]))

    # ---- carry ------------------------------------------------------------
    rep["carry"] = carry(arm, cfg, spec, mount, scale)

    # ---- gates ------------------------------------------------------------
    rep["shin"] = {}
    for name, _ in L.armour_pieces(cfg):
        o = bpy.data.objects.get(name)
        if o is None or o.parent_type != 'BONE':
            continue
        if not any(k in name for k in ("greave", "cuisse", "poleyn")):
            continue
        rep["shin"][name] = round(C.shin_forward_mm(arm, o), 1)
    rep["ride"] = C.ride_report(arm, seat, mount, mrig, spec["clips"], scale)
    print("--- RIDE")
    for k, v in rep["ride"].items():
        print("    %-9s seat error %.5f mm   saddle gap %.3f..%.3f m   back flex %s mm"
              % (k, v["seat_err_max_mm"], v["gap_min"] or 0, v["gap_max"] or 0,
                 v["flex_mm"]))

    # ---- his attack beat --------------------------------------------------
    C.append(BEATS_SCENE, [], (spec["beat"],))
    act = bpy.data.actions.get(spec["beat"])
    rep["beat"] = spec["beat"]
    if act is None:
        rep["flags"].append("his beat clip %s is not in %s" % (spec["beat"], BEATS_SCENE))
    else:
        act.use_fake_user = True
        newname = "CAV_BEAT_%s_rider" % spec["unit"]
        act.name = newname
        rep["beat_action"] = newname
        bad = C.anatomy_bad_frames(arm, mrig, act)
        f0, f1 = [int(v) for v in act.frame_range]
        rep["beat_frames"] = [f0, f1]
        rep["anatomy_bad_frames"] = bad
        # seat + rein across the whole beat, not just at rest
        errs, elbows = [], []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            errs.append(C.seat_error_mm(arm, seat, scale))
            elbows.append(C.rein_elbow_deg(arm))
        rep["beat_seat_err_max_mm"] = round(max(errs), 5)
        rep["beat_rein_elbow"] = [round(min(elbows), 4), round(max(elbows), 4)]
        print("--- BEAT  %s  frames %d-%d   anatomy bad %d   seat err max %.5f mm   "
              "rein elbow %.3f..%.3f"
              % (newname, f0, f1, len(bad), rep["beat_seat_err_max_mm"],
                 rep["beat_rein_elbow"][0], rep["beat_rein_elbow"][1]))
        arm.animation_data.action = None
        C.write_riding_pose(arm)
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()

    # ---- counts -----------------------------------------------------------
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
    rep["tris_total"] = sum(len(o.data.loop_triangles)
                            for o in bpy.data.objects if o.type == 'MESH')
    rep["objects"] = sorted(o.name for o in bpy.data.objects)
    rep["out"] = spec["out"]

    if APPLY:
        for o in bpy.data.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        bpy.context.scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=spec["out"], compress=True)
        rep["saved_bytes"] = os.path.getsize(spec["out"])
        print("=== saved %s (%.0f kB)" % (spec["out"], rep["saved_bytes"] / 1024.0))
    else:
        print("=== DRY RUN -- nothing written.")

    # ---- palm frame, measured at REST on the source figure -----------------
    # `palm_frame` reads the body's RAW vertices, so it is only valid on an
    # IDENTITY pose.  A mounted rider is posed by construction -- but a
    # bone-parented weapon's relationship to the hand is POSE-INVARIANT, so the
    # honest place to measure it is the source blend at rest.  Measuring it on
    # the seated figure reports 400+ mm and means nothing.
    #
    # THIS RUNS AFTER THE SAVE, AND THAT ORDERING IS LOAD-BEARING.  It calls
    # `read_homefile(use_empty=True)` and rebuilds a two-object scene, so with it
    # ABOVE the save the "mounted" blends shipped as a rider body, a rig and a
    # weapon -- no mount, no seat, no pose -- and every number in this report was
    # still correct, because they had all been taken before the wipe.  The render
    # pass caught it on the first file, looking for a SEAT that was not there.
    rep["palm"] = palm_at_rest(src, cfg, spec)
    return rep


def carry(arm, cfg, spec, mount, scale):
    """The mounted carry, derived from his foot placements exactly as
    `build_cavalry2.py` derives it -- with ONE correction that the race wave
    forces: the weapon CLASS comes from a table, not from a raw length threshold.

    build_cavalry2 calls anything >= 1.20 m a pole and stands it vertical in the
    stirrup.  That threshold does not scale, so on a x1.6256 race Caleb's 2.49 m
    WAR SABRE is classified as a lance and planted upright.  His grip master says
    `"weapon_class": "war_sabre"`; the table below is read from that."""
    out = {}
    kinds = spec["weapon_kinds"]
    wnames = set(list(cfg.get("grip", {})) + list(cfg.get("grip_shoulder", {})))
    both = [n for n in wnames if any(k in n for k in BOTH_HANDS)]

    # ---- the weapon arm.  Only for a one-hander, and never over his rein arm.
    onehanders = [bpy.data.objects[n] for n in wnames
                  if bpy.data.objects.get(n) is not None
                  and bpy.data.objects[n].parent_type == 'BONE'
                  and kinds.get(n, "hand") == "hand"]
    onehanders = [w for w in onehanders if "Left" not in w.parent_bone]
    if onehanders and not both:
        w0 = onehanders[0]
        side = "Right"
        shoulder = arm.matrix_world @ arm.pose.bones["mixamorig:%sArm" % side].head
        hand0 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
        if hand0.z < shoulder.z - 0.05 * scale:
            bpy.context.view_layer.update()
            INV = arm.matrix_world.to_3x3().inverted()

            def aim(bone, wdir):
                pb = arm.pose.bones[bone]
                d = (INV @ Vector(wdir)).normalized()
                rest = pb.bone.matrix_local.to_3x3()
                sw = rest.col[1].normalized().rotation_difference(d).to_matrix()
                m = (sw @ rest).to_4x4()
                m.translation = pb.matrix.translation
                pb.matrix = m
                bpy.context.view_layer.update()
            aim("mixamorig:%sArm" % side, (-0.60, 0.22, -0.32))
            aim("mixamorig:%sForeArm" % side, (-0.20, -0.18, 0.96))
            hand1 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
            out["weapon_arm"] = dict(raised=True, hand_z_before=round(hand0.z, 4),
                                     hand_z_after=round(hand1.z, 4),
                                     shoulder_z=round(shoulder.z, 4))
            print("--- ARM  right weapon arm raised: hand z %.3f -> %.3f "
                  "(shoulder %.3f)" % (hand0.z, hand1.z, shoulder.z))
            assert hand1.z > hand0.z + 0.05 * scale, "the arm did not come up"
        else:
            out["weapon_arm"] = dict(raised=False, reason="hand already at/above the shoulder")

    foot_z = min((arm.matrix_world @ arm.pose.bones["mixamorig:%sToeBase" % s].head).z
                 for s in ("Left", "Right"))
    out["toe_z"] = round(foot_z, 4)
    # the stirrup tread was cut at the HUMAN rider's measured foot height on the
    # LIVING horse (z 0.400-0.432, from ToeBase at 0.434).  Where a race rider's
    # boot lands on it is a number, not an assumption.
    for st in ("tack_stirrup_l_undead", "tack_stirrup_r_undead",
               "tack_stirrup_l", "tack_stirrup_r"):
        o = bpy.data.objects.get(st)
        if o is None:
            continue
        co = [o.matrix_world @ v.co for v in o.data.vertices]
        out.setdefault("stirrups", {})[st] = dict(
            tread_z=[round(min(c.z for c in co), 4), round(max(c.z for c in co), 4)],
            toe_above_tread_mm=round((foot_z - min(c.z for c in co)) * 1000, 1))
    for wname in sorted(wnames):
        w = bpy.data.objects.get(wname)
        if not w or w.parent_type != 'BONE':
            continue
        kind = kinds.get(wname, "hand")
        ax, alen = long_axis_local(w)
        rec = dict(kind=kind, len_m=round(alen, 4), bone=w.parent_bone)
        basis_before = [[w.matrix_basis[r][c] for c in range(4)] for r in range(4)]
        if kind == "shield":
            rec["action"] = "left exactly as Caleb placed it"
            out[wname] = rec
            continue
        if kind == "back":
            rec.update(sling_on_back(arm, w, bpy.data.objects[cfg["body"]], scale))
            out[wname] = rec
            print("--- CARRY %-24s %-6s %.2f m  %s"
                  % (wname, kind, alen, rec["action"]))
            continue
        pb = arm.pose.bones[w.parent_bone]
        pivot = arm.matrix_world @ pb.head
        root = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
        shaft = (w.matrix_world.to_3x3() @ ax).normalized()
        if shaft.z < 0:
            shaft = -shaft
        if kind == "pole":
            target = Vector((0, 0, 1))
        else:
            # A HAND-PLACED GRIP IS NEVER ROTATED BY A DERIVED CARRY.
            #
            # `build_cavalry2.py` rotates a one-hander to a raised guard whenever
            # its shaft sits below 0.35 in z after the arm comes up.  Measured on
            # the one weapon that crosses from foot to mounted under the SAME
            # NAME -- `he_provincial_swords_sword` on his signed mounted
            # provincial rider -- the shipped basis is **0.00 deg and 0.00 mm**
            # from his foot placement.  His accepted mounted one-hander carries
            # his grip verbatim; the ARM is what was derived.
            #
            # Left unguarded, this branch rotated Caleb's 2026-08-24 hand-placed
            # Tegnar sabre by **47.62 deg** and slid it 179 mm, on a placement he
            # had made by hand an hour earlier -- and reported "raised to a guard"
            # while doing it.  So the arm carries the derivation and the grip does
            # not move; the delivered blade angle is REPORTED instead of forced.
            side = Vector((shaft.x, shaft.y, 0.0))
            side = side.normalized() if side.length > 1e-4 else Vector((0, -1, 0))
            target = (Vector((0, 0, 1)) * 0.82 + side * 0.57).normalized()
            if spec.get("grip_locked", True):
                rec["action"] = ("hand-placed grip -- NOT rotated; the raised arm "
                                 "is the whole derivation")
                rec["shaft_z"] = round(shaft.z, 4)
                rec["deg_above_horizontal"] = round(
                    math.degrees(math.asin(max(-1, min(1, abs(shaft.z))))), 1)
                rec["would_have_rotated_deg"] = round(
                    math.degrees(shaft.angle(target)), 2)
                out[wname] = rec
                print("--- CARRY %-24s %-6s %.2f m  %s (blade %.1f deg above "
                      "horizontal; the unguarded carry would have turned it "
                      "%.1f deg)"
                      % (wname, kind, alen, rec["action"],
                         rec["deg_above_horizontal"], rec["would_have_rotated_deg"]))
                continue
            if shaft.z > 0.35:
                rec["action"] = "one-hander already raised, left as placed"
                rec["shaft_z"] = round(shaft.z, 4)
                out[wname] = rec
                continue
        rot = shaft.rotation_difference(target).to_matrix().to_4x4()
        world = Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot) @ w.matrix_world
        w.matrix_basis = root.inverted() @ world
        bpy.context.view_layer.update()
        if kind == "pole":
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            drop = (foot_z + 0.04 * scale) - min(c.z for c in wco)
            w.matrix_basis = (root.inverted() @ Matrix.Translation((0, 0, drop))
                              @ root @ w.matrix_basis)
            bpy.context.view_layer.update()
            wco = [w.matrix_world @ v.co for v in w.data.vertices]
            rec["butt_z"] = round(min(c.z for c in wco), 4)
            rec["tip_z"] = round(max(c.z for c in wco), 4)
            rec["action"] = "stood vertical, butt slid to the stirrup"
            assert rec["butt_z"] > -0.01, "%s runs into the ground" % wname
            hand = arm.matrix_world @ pb.head
            adir = (w.matrix_world.to_3x3() @ ax).normalized()
            a0 = min(wco, key=lambda c: (c - w.matrix_world.translation).dot(adir))
            rec["shaft_miss_mm"] = round(
                ((hand - a0) - adir * (hand - a0).dot(adir)).length * 1000, 1)
        else:
            d2 = (w.matrix_world.to_3x3() @ ax).normalized()
            rec["action"] = "one-hander raised to a guard"
            rec["deg_above_horizontal"] = round(
                math.degrees(math.asin(max(-1, min(1, abs(d2.z))))), 1)
        rec["basis_before"] = basis_before
        rec["basis_after"] = [[w.matrix_basis[r][c] for c in range(4)] for r in range(4)]
        rec["basis_moved"] = max(abs(rec["basis_after"][r][c] - basis_before[r][c])
                                 for r in range(4) for c in range(4)) > 1e-9
        out[wname] = rec
        print("--- CARRY %-24s %-6s %.2f m  %s" % (wname, kind, alen, rec["action"]))
    return out


def sling_on_back(arm, w, body, scale, standoff_mm=12.0):
    """THE PAVISE GOES ON THE BACK, and this is a DERIVED CARRY, not his hand.

    The rein-hand law (Caleb 2026-08-22) puts the free hand on the reins on every
    mounted unit except the archer -- and the Dreadfen pavise is a LEFT-HAND
    piece.  One of the two has to move, and the law is his while the pavise's
    hand station is `place_armour`-class build output.  So the pavise takes a
    third carry, exactly as `build_cavalry2.py` derives a third carry for a pole:
    *"None of this overwrites what he placed -- it is a third carry derived from
    it."*  What is preserved is the piece's own geometry, its plane and its
    stand-off; what changes is the station.

    Rebuilt in the target's OWN seated idle, never by copying a signed
    `matrix_basis` across a change of station -- that is the trap that laid the
    lizard's shield out flat like a table on 2026-08-24, every number agreeing.
    """
    # the pavise's own plane: normal = its THINNEST local axis, outline long axis
    # = its longest.  Measured, not assumed from a comment.
    bb = [Vector(v) for v in w.bound_box]
    span = Vector([max(v[i] for v in bb) - min(v[i] for v in bb) for i in range(3)])
    nrm_ax = min(range(3), key=lambda i: span[i])
    lng_ax = max(range(3), key=lambda i: span[i])
    n_loc = Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[nrm_ax])
    l_loc = Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[lng_ax])

    # rider and mount both face -Y, so the BACK is +Y.
    want_n, want_l = Vector((0, 1, 0)), Vector((0, 0, 1))
    bone = "mixamorig:Spine1"
    pb = arm.pose.bones[bone]
    root = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))

    # build the world orientation directly, then solve the basis for it
    b1 = want_n.normalized()
    b2 = (want_l - want_l.dot(b1) * b1).normalized()
    b3 = b1.cross(b2)
    R = Matrix.Identity(3)
    for i, a in ((nrm_ax, b1), (lng_ax, b2), (3 - nrm_ax - lng_ax, b3)):
        R[0][i], R[1][i], R[2][i] = a.x, a.y, a.z
    R = (R * scale).to_4x4()

    # station: behind the shoulder blades, on the body's own rear surface
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    bco = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    mid = arm.matrix_world @ ((pb.head + pb.tail) * 0.5)
    band = [c for c in bco if abs(c.z - mid.z) < 0.14 * scale and abs(c.x - mid.x) < 0.12 * scale]
    back_y = max(c.y for c in band) if band else mid.y
    half_t = 0.5 * span[nrm_ax] * scale
    centre = Vector((mid.x, back_y + half_t + standoff_mm * 0.001 * scale, mid.z))

    # the object's own centre in its local frame, so the PIECE lands on `centre`
    lc = Vector([0.5 * (max(v[i] for v in bb) + min(v[i] for v in bb)) for i in range(3)])
    world = Matrix.Translation(centre) @ R @ Matrix.Translation(-lc)
    w.parent = arm
    w.parent_type = 'BONE'
    w.parent_bone = bone
    w.matrix_parent_inverse = Matrix.Identity(4)
    w.matrix_basis = root.inverted() @ world
    bpy.context.view_layer.update()

    import palm_frame as PF
    n_in, deep = PF.body_overlap(w, body)
    wco = [w.matrix_world @ v.co for v in w.data.vertices]
    return dict(action="slung on the back (derived carry -- the rein hand is his)",
                bone=bone,
                plane_normal_local="xyz"[nrm_ax], long_axis_local="xyz"[lng_ax],
                centre=[round(v, 4) for v in centre],
                back_surface_y=round(back_y, 4),
                standoff_mm=standoff_mm,
                verts_in_body=n_in, deepest_in_body_mm=round(deep, 2),
                world_z=[round(min(c.z for c in wco), 4),
                         round(max(c.z for c in wco), 4)])


def palm_at_rest(src, cfg, spec):
    """Re-open the SOURCE race blend and measure the grip in the pose the palm
    instrument is valid in.  Clean-room, and it also proves the mounted build did
    not move anything Caleb placed: the basis it reads is the basis that shipped.

    A FRESHLY APPENDED CHILD'S `matrix_world` IS THE PARENT-RELATIVE MATRIX UNTIL
    THE DEPSGRAPH RUNS, AND THAT SILENTLY BROKE EVERY PALM BLOCK THIS FILE EVER
    WROTE (found 2026-08-25).  `palm_frame()` takes the palm centroid through
    `body.matrix_world` and the bone landmarks through `arm.matrix_world`.  The
    armature is a ROOT object, so its matrix_world is already right; the body is
    parented to it, so without the update below its verts are read in ARMATURE
    LOCAL space -- i.e. the race scale and the roster row offset are missing from
    one half of the measurement and present in the other.  On the Tegnar that is a
    factor of exactly 1.6256: the recorded palm centroid was his true one divided
    by the race scale, and the block reported `resid 1308.5 mm / palm-to-surface
    769.6 mm / bone_mid_to_centroid 1600.2 mm` for a grip that is BYTE-EXACT on
    his master and measures `126.5 / 103.9 / 38.9`.  Worse, the undead block came
    out with the IDENTICAL palm centroid to the Tegnar's, which is impossible for
    two different figures at two different scales and is the tell: identical
    values across regions mean a broken instrument, not agreement.
    The assert below makes the failure loud instead of plausible."""
    import palm_frame as PF
    keep = {}
    bpy.ops.wm.read_homefile(use_empty=True)
    names = [cfg["body"], cfg["armature"]] + [w for w in cfg.get("weapons", {})]
    C.append(src, [n for n in names if n])
    bpy.context.view_layer.update()
    arm = bpy.data.objects[cfg["armature"]]
    body = bpy.data.objects[cfg["body"]]
    # THE PALM CENTROID MUST LAND ON THE HAND BONE.  The human reference is
    # 23.93 mm from bone midpoint to hand centroid and the worst race (the orc) is
    # 2.11x that; anything past 8x the scaled human number is not a placement, it
    # is the two halves of the measurement sitting in different spaces.
    _, _, _d = PF.palm_frame(body, arm, "mixamorig:RightHand")
    ceil_mm = 23.93 * spec["scale"] * 8.0
    assert _d["bone_mid_to_centroid_mm"] <= ceil_mm, (
        "%s: palm centroid is %.1f mm from the hand bone (ceiling %.1f) -- the "
        "centroid and the bone landmarks are not in the same space"
        % (cfg["body"], _d["bone_mid_to_centroid_mm"], ceil_mm))
    man = json.load(open(C.PALM_MASTER))
    for wname in cfg.get("weapons", {}):
        w = bpy.data.objects.get(wname)
        if w is None or w.parent_type != 'BONE':
            continue
        haft = spec["weapon_kinds"].get(wname) == "hand" and "sabre" in wname
        # NOT `w.parent_bone` -- a forearm-mounted shield has no palm on its
        # parent bone.  See cavalry_lib.palm_bone_for.
        pbone = C.palm_bone_for(w)
        try:
            r = C.palm_report(body, arm, w, pbone, haft)
        except Exception as e:                                        # noqa: BLE001
            keep[wname] = {"ERROR": str(e)}
            continue
        n, deep = PF.body_overlap(w, body)
        r["parent_bone"] = w.parent_bone
        r["palm_bone"] = pbone
        r["verts_in_body"] = n
        r["deepest_in_body_mm"] = round(deep, 2)
        r["haft_axis"] = haft
        keep[wname] = r
    return keep


def main():
    todo = list(RACES) if WHICH == "all" else [WHICH]
    out = {}
    if os.path.exists(REPORT):
        try:
            out = json.load(open(REPORT))
        except Exception:                                             # noqa: BLE001
            out = {}
    for r in todo:
        base = RACES[r]
        vs = base.get("variants")
        if not vs:
            out[r] = build(r, base)
        else:
            out[r] = {}
            for vname, over in vs.items():
                spec = dict(base)
                spec.pop("variants", None)
                spec.update(over)
                spec["title"] = "%s [%s]" % (base["title"], vname)
                out[r][vname] = build("%s:%s" % (r, vname), spec)
        json.dump(out, open(REPORT, "w"), indent=1)
        print("[report]", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
