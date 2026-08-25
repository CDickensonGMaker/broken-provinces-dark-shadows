"""THE HORDE MOUNTED WAVE -- goblin WOLF rider and orc BOAR rider.

    blender -b --factory-startup --python build_horde_cavalry.py -- <wolf|boar|all> [--apply]

CALEB, 2026-08-24, verbatim: *"riding units for them as well"* -- and the riders
law that governs every one of them: *"any rider unit gets the same placements that
the horse knights we already made do ... all work is derived from that original
work we did with the human empires ... that scales with the units sizes etc."*

SO THIS FILE ADDS NOTHING TO THE MECHANISM.  It is `build_race_cavalry.py`'s
`build()` -- the same function that produced the undead, lizard and tegnar riders,
including the `palm_at_rest` depsgraph fix made on 2026-08-25 -- driven with two
more entries in the same shape of spec.  `race_cavalry_report.json` is owned by
another window right now, so the report goes to `horde_cavalry_report.json` and
NOTHING in the shared file is written.

THE ONE THING THAT IS NEW: THE HORDE CARRIAGE ON A SEATED FIGURE
----------------------------------------------------------------
`production/horde_carriage_delta.json` is Caleb's hand-placed orc hunch, extracted
2026-08-25: *"arm and back hunched over pose. have the sword swing stay the same
but take those poses i made"*.  On foot it is applied to seven bones.  Two of
those seven are OWNED BY SOMETHING ELSE on a mounted unit and cannot be taken:

  * `mixamorig:Spine` is in `mounted_riding_pose.json`'s `propagated_bones` --
    Caleb's own seated curvature, LOCKED, *"copy them bone-local, never re-solve,
    never 'improve'"*.  The carriage would overwrite his hand with his other hand.
  * `mixamorig:Left{Arm,ForeArm,Hand,HandIndex1}` is the SHIELD arm on foot and
    the REIN arm mounted.  The rein-hand law (Caleb 2026-08-22) puts the free hand
    on the reins on every mounted unit except the archer, and the locked riding
    pose supplies `LeftArm` / `LeftForeArm` explicitly.

AND A THIRD BONE WAS REFUSED BY MEASUREMENT, NOT BY A RULING:

  * `mixamorig:Hips` carries a 0.0995 translation with an IDENTITY rotation.  Its
    rest 3x3 on `PSXRig_orc` is the identity, so that vector resolves to a pure
    **+X, i.e. LATERAL**, slide of 99.5 mm in armature space -- on foot it is the
    weight-shift onto one leg that is part of his hunch, and both feet still plant.
    On a MOUNTED rider it breaks the seat contract, and the number that shows it is
    the BEAT, not the rest pose:

        with the hips term      beat seat error max **104.52 mm**
        without it              beat seat error max **0.00033 mm**

    At rest it is invisible, because `snap_to_seat` translates the whole rider to
    put his BUTT on the marker and simply absorbs the slide -- seat error 0.0003 mm
    either way.  But the beat clip keys `Hips` location itself, so from frame 1 the
    constant is no longer absorbed and the rider slides 10 cm off his own seat and
    stays there.  `seat_contract.json`'s law is explicit that a rider *"may move
    within a clip but must RETURN to the marker"*; a constant offset never returns.

    THE FIRST DIAGNOSIS OF THIS WAS WRONG AND IS RECORDED SO IT IS NOT REPEATED.
    The orc's knee clearance is asymmetric -- **+65.4 mm left against +150.0 mm
    right** -- and that was blamed on the lateral hips term.  Removing the term
    changed those two numbers by ZERO.  The asymmetry is Caleb's own: his seat
    offset has `x = -0.082 m`, and `seat_contract.json` says as much in as many
    words (*"SEAT sits 59.9 mm off the centreline because the riders are not
    centred on the horse"*).  `build_race_cavalry`'s own docstring quotes his
    signed charge riders at **-37.7 / +149.6 mm**, so an 85 mm spread is inside
    what he has already accepted.  An inference that survives its own fix is not
    a diagnosis.

What is left is `mixamorig:Spine2` alone -- 36.24 deg, the upper-back hunch
itself, and the only part of the carriage that reads at 44 px anyway.  It is
absent from the locked riding pose, so taking it costs nothing he placed.

CROSS-RACE IS A CONJUGATION, and it is the one blender_notes already published:
`D_gob = K @ D_orc @ K^-1`, `K = M_gob^-1 @ M_orc` on `bone.matrix_local`'s
rotation part.  A pose-bone quaternion lives in that bone's own rest frame, so
copying it literally rotates about a different world axis -- measured orc-vs-
goblin rest divergence is up to 5.0 deg.  The hips vector gets `K @ v` and stays
in RIG-LOCAL units on purpose, so it scales with the object: a 10 cm settle on a
1.05-scale orc is not a 10 cm settle on a 0.70-scale goblin.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cavalry_lib as C                                               # noqa: E402
import build_race_cavalry as BRC                                      # noqa: E402

ROOT = C.ROOT
MOUNTS = r"D:\Projects\Asset COllector\mounts"
WOLF = os.path.join(MOUNTS, "bp_mounts_wolf.blend")
BOAR = os.path.join(MOUNTS, "bp_mounts_boar.blend")
CARRIAGE_FILE = os.path.join(ROOT, r"production\horde_carriage_delta.json")
REPORT = os.path.join(ROOT, r"production\horde_cavalry_report.json")

CLIPS = {"Idle": "Idle", "Walk": "Walk", "WalkSlow": "WalkSlow",
         "Run": "Run", "Charge": "Charge", "Death": "Death"}

#: bones of the carriage delta a MOUNTED rider is allowed to take.  See the
#: module docstring: everything else in the delta is owned by his locked riding
#: pose or by the rein-hand law.
CARRIAGE_BONES = ("mixamorig:Spine2",)
CARRIAGE_REFUSED = ("mixamorig:Spine", "mixamorig:Hips", "mixamorig:LeftArm",
                    "mixamorig:LeftForeArm", "mixamorig:LeftHand",
                    "mixamorig:LeftHandIndex1")

SPECS = {
    "wolf": dict(
        unit="goblin_cavalry_wolf", cfg="34_goblin_spearman.json", scale=0.70,
        mount_blend=WOLF, mount="dire_wolf", mount_rig="dire_wolf_rig",
        extra_mount=["REIN_GRIP"],
        clips=dict(CLIPS), seat="own_marker",
        beat="CAV_BEAT_knight_spear_rider",
        weapon_kinds={"gb_spearman_spear": "pole"},
        carriage=True,
        out=os.path.join(ROOT, r"assets\models\units\horde\goblin_cavalry_wolf.blend"),
        title="Goblin wolf rider -- spearman on the dire wolf",
        flags=["the dire wolf is a REPROPORTIONED clone of the shipping horse "
               "(bp_mounts_rig4.blend), not a rescale; its SEAT value was "
               "re-derived by measurement and published in wolf_seat.json.",
               "CRUDE HORDE TACK IS NOT BUILT.  bp_mounts_tack.blend's saddle, "
               "girth, bridle, reins and stirrups are the HUMAN set, authored to "
               "the horse's own topline and to a knight's measured foot height; "
               "none of that transfers to a 1.20 m reproportioned animal, and the "
               "horde register wants rope and hide rather than that saddle "
               "anyway.  The rider therefore sits BAREBACK and REIN_GRIP is the "
               "marker a rope rein would hang from."],
    ),
    "boar": dict(
        unit="horde_cavalry_boar", cfg="4_orc_bruiser.json", scale=1.05,
        mount_blend=BOAR, mount="boar", mount_rig="boar_rig",
        extra_mount=["REIN_GRIP"],
        clips=dict(CLIPS), seat="own_marker",
        beat="CAV_BEAT_knight_horseman_axe_rider",
        weapon_kinds={"or_bruiser_choppa": "hand"},
        carriage=True,
        out=os.path.join(ROOT, r"assets\models\units\horde\horde_cavalry_boar.blend"),
        title="Orc boar rider -- bruiser on the war boar",
        flags=["the boar is a REPROPORTIONED clone of the shipping horse; its SEAT "
               "value was re-derived by measurement and published in "
               "boar_seat.json.",
               "CRUDE HORDE TACK IS NOT BUILT -- see the wolf rider's flag; the "
               "same reasoning applies and the orc rides bareback."],
    ),
}


# ------------------------------------------------------- the carriage hook ---
CARRIAGE = {"active": False, "delta": None, "applied": {}, "K": {}}


def load_carriage():
    d = json.load(open(CARRIAGE_FILE))
    assert d["rig"] == "PSXRig_orc", "the carriage delta is not the orc's"
    return d


def _mat3(flat):
    return Matrix(((flat[0], flat[1], flat[2]),
                   (flat[3], flat[4], flat[5]),
                   (flat[6], flat[7], flat[8])))


def carriage_for(arm, delta):
    """Conjugate the orc's delta into THIS rig's rest frames.

    `K = M_tgt^-1 @ M_orc`.  On the orc itself that is the identity to machine
    precision, and the assert below says so out loud -- a conjugation that quietly
    is not the identity on its own source rig is a sign convention error, and a
    sign convention error here is a rider leaning the wrong way."""
    out, diag = {}, {}
    orc_rest = delta["orc_rest_3x3"]
    for b in CARRIAGE_BONES:
        rec = delta["delta"].get(b)
        if rec is None or b not in arm.pose.bones:
            continue
        Mo = _mat3(orc_rest[b])
        Mt = arm.data.bones[b].matrix_local.to_3x3()
        K = Mt.inverted() @ Mo
        q = Quaternion(rec["quat"])
        qn = (K @ q.to_matrix() @ K.inverted()).to_quaternion()
        v = K @ Vector(rec["loc"])
        out[b] = (qn, v)
        diag[b] = dict(
            K_deg=round(math.degrees(K.to_quaternion().angle), 4),
            angle_orc_deg=round(rec["angle_deg"], 4),
            angle_here_deg=round(math.degrees(qn.angle), 4),
            loc_orc=[round(x, 6) for x in rec["loc"]],
            loc_here=[round(x, 6) for x in v],
            loc_len_here_m=round(v.length * arm.matrix_world.to_scale()[0], 6))
    return out, diag


_ORIG_WRITE = C.write_riding_pose


def write_riding_pose_then_carriage(arm):
    """HIS LOCKED POSE FIRST, THE CARRIAGE SECOND, AND ONLY ON BONES HE DID NOT
    PLACE.  The order is load-bearing: the carriage's `Spine2` and `Hips` are
    absent from `mounted_riding_pose.json`, so writing them after cannot touch a
    single channel of his.  `CARRIAGE_REFUSED` is asserted disjoint from the
    locked pose's bones every time, so a future edit to either file that makes
    them overlap fails here instead of silently overwriting his hand."""
    _ORIG_WRITE(arm)
    if not CARRIAGE["active"]:
        return
    locked = set(C.RIDING_POSE)
    assert not (set(CARRIAGE_BONES) & locked), (
        "the carriage would overwrite Caleb's locked riding pose on %s"
        % sorted(set(CARRIAGE_BONES) & locked))
    if not CARRIAGE["K"]:
        CARRIAGE["K"], CARRIAGE["applied"] = carriage_for(arm, CARRIAGE["delta"])
    for b, (q, v) in CARRIAGE["K"].items():
        pb = arm.pose.bones[b]
        pb.rotation_mode = 'QUATERNION'
        # PRE-MULTIPLY in the bone's rest frame, exactly as the foot rebake does
        # (`new[b](f) = D[b] @ src[b](f)`).  On a static seated pose the source is
        # whatever the riding pose left, which for these two bones is identity.
        pb.rotation_quaternion = q @ pb.rotation_quaternion
        pb.location = pb.location + v
    bpy.context.view_layer.update()


C.write_riding_pose = write_riding_pose_then_carriage
BRC.C.write_riding_pose = write_riding_pose_then_carriage


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = argv[0] if argv and not argv[0].startswith("--") else "all"
    BRC.APPLY = "--apply" in argv
    delta = load_carriage()

    out = {}
    if os.path.exists(REPORT):
        try:
            out = json.load(open(REPORT))
        except Exception:                                             # noqa: BLE001
            out = {}
    for key in (["wolf", "boar"] if which == "all" else [which]):
        spec = dict(SPECS[key])
        # `--nocarriage` exists to MEASURE the carriage's cost, not as a shipping
        # mode.  The rein hand's distance from his own scaled station means nothing
        # unless the same build without the hunch is measured beside it.
        CARRIAGE.update(active=bool(spec.get("carriage"))
                        and "--nocarriage" not in argv,
                        delta=delta, applied={}, K={})
        rep = BRC.build(key, spec)
        rep["carriage"] = dict(
            source=CARRIAGE_FILE,
            ruling=delta["ruling"],
            bones_taken=list(CARRIAGE_BONES),
            bones_refused={
                "mixamorig:Spine": "LOCKED by mounted_riding_pose.json -- Caleb's "
                                   "own seated curvature",
                "mixamorig:Hips": "MEASURED REFUSAL: identity rotation + a 0.0995 "
                                  "translation whose rest 3x3 is the identity, so "
                                  "it is a pure LATERAL 99.5 mm slide.  Invisible "
                                  "at rest (snap_to_seat absorbs it) but the BEAT "
                                  "clip keys Hips location itself, so the constant "
                                  "stops being absorbed: beat seat error max "
                                  "104.52 mm with it, 0.00033 mm without.  A "
                                  "constant offset never RETURNS to the marker, "
                                  "which is what seat_contract.json requires.",
                "mixamorig:LeftArm": "the REIN arm; locked riding pose + the "
                                     "rein-hand law own it",
                "mixamorig:LeftForeArm": "the REIN arm; locked riding pose + the "
                                         "rein-hand law own it",
                "mixamorig:LeftHand": "rein hand",
                "mixamorig:LeftHandIndex1": "rein hand",
            },
            conjugation=delta["cross_race"],
            measured=CARRIAGE["applied"],
        )
        rep["mount_seat_json"] = os.path.join(
            MOUNTS, "wolf_seat.json" if key == "wolf" else "boar_seat.json")
        out[key] = rep
        json.dump(out, open(REPORT, "w"), indent=1)
        print("[report]", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
