"""THE UNDEAD TIER LADDER AND ITS REGIMENT VARIANTS -- one place, with sources.

    python undead_ladder.py            # print the ladder
    python undead_ladder.py --write    # (re)write configs/39..46

CALEB'S DIRECTION, 2026-08-24, verbatim
---------------------------------------
    undead tiers are "more rag tag rusty armor and maybe some arrows sticking
    out of them"
    "make variants of each type of unit ... so its not visually too boring"

So this file carries two things that the human `tier_ladder.py` does not need:
a RUST REGISTER that deepens down the ladder, and a per-rung table of 2-3
INTRA-REGIMENT variants -- the looks that stand shoulder to shoulder inside one
24-man block, not tiers the player buys.

WHAT A VARIANT IS, MECHANICALLY, AND WHAT IT MAY NOT BE
------------------------------------------------------
`grip_law.require_variant_inheritance` refuses a variant that owns its own weapon
OBJECT or its own `grip` block:

    "A variant must name its base unit's weapon OBJECT, never a copy of it.  One
     datablock means one `matrix_basis`, so t2/t3/t4 cannot disagree about where
     the sword sits."

One weapon datablock can only be bone-parented to ONE armature, so that law also
settles a question this pass had to answer before it could start: **a variant may
not have its own body or its own rig.**  Every variant below therefore shares its
base unit's body, rig, weapons and (where it wears one) its rebuilt helm, and
differs ONLY in:

  1. PIECE PRESENCE      helm on/off, one pauldron missing, no tasset, one
                         rerebrace instead of two -- asymmetry is the rag-tag
                         read and the library is already asymmetric (it ships a
                         t2 `pauldron_l` and `bracer_r` with no partners);
  2. RUST TONE           its own `arm_rust_*` material, inside research SEC.1.3's
                         single permitted dark step (sRGB L 55-75);
  3. ARROWS              1-3 planted decorations, bone-parented so they ride the
                         clips.

CONSEQUENCE WORTH WRITING DOWN, because the brief asked for it: **a skull/face
cell rotation is not available to a variant.**  A different face cell is a UV
change; a UV change needs its own mesh datablock; a body duplicate needs its own
rig; a rig of its own means a weapon copy, which the grip law refuses.  Measured
on top of that, `ud_units_sheet` carries exactly ONE face cell (`FACE`, 25x37 px
at 68,156) and the whole skull -- all 30 polys, world z 1.597..1.783 -- samples
it.  There are no "rows 0-2" on this atlas to rotate through; that is the human
face-grid convention and it does not exist here.  Skull variety would be a new
sheet + new bodies + new rigs, i.e. new UNITS, not variants.  Named, measured,
and deliberately not smuggled in.

THE RUST REGISTER -- "rust tones deepening down-ladder"
-------------------------------------------------------
Research SEC.1.3: *"ONE dark step only: the iron/stone plate at L 55-75.  Do not add
a second dark ... Bone stays the brightest thing on the field."*  So the ladder
is expressed as a walk DOWN that one band and never out of it, and no variant's
rust ever comes near `arm_bone_grey` (104), let alone `arm_bone` (134):

    rung          variant a        variant b        variant c      rung mean
    t1 Risen      -- (no metal)    73  rust_pale    70 rust_worn      71.5
    t2 Barrow-Sworn  65 rust_shell 70  rust_worn    60 rust_dark      65.0
    t3 Barrow Warden 65 rust_shell 60  rust_dark    56 rust_deep      60.3

Variant `a` of every rung is the SHIPPED figure and is not re-toned by this pass,
so Caleb's existing review of it still stands.  The hue is `arm_rust_shell`'s
ochre (sRGB 128,78,46) throughout -- only V moves, which is
`tone_armour_materials`' own law and what makes a re-run converge instead of
bleaching.

VESPERA STAYS CAPPED.  Decree SEC.3: t1 plus a single alternate t2, no t3.  This pass
adds LOOK variants inside those two rungs and no third rung.  She gets no arrows
and no rust: her register is "the undead race with the metal taken off", and an
arrowhead is metal.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_DIR = os.path.join(HERE, "configs")

#: NEW MATERIAL -> the material it is CLONED from.  A clone carries the donor's
#: HUE and nothing else; the VALUE comes from `tone_armour_materials.TARGET_L`,
#: which is that module's stated canonical home for these numbers and is the only
#: place they are written down, so a re-tone converges instead of drifting.
#: `build_undead_variants.py` refuses to run if any key here has no target there.
CLONE_OF = {
    "arm_rust_pale": "arm_rust_shell",     # L 73  t1
    "arm_rust_worn": "arm_rust_shell",     # L 70  t1c / t2b
    "arm_rust_dark": "arm_rust_shell",     # L 60  t2c / t3b / the arrows
    "arm_rust_deep": "arm_rust_shell",     # L 56  t3c -- the deepest on the ladder
    "arm_linen_dim": "arm_linen_pale",     # L 132 Vespera's older shroud
    "arm_fletch":    "arm_rag",            # L 100 arrow flights, DOUBLE-SIDED
}

#: the arrow, built once by duplicate-edit and instanced onto the figures.
ARROW_SOURCE = "ud_arrow"
ARROW_LEN_M = 0.45          # object length; 0.09 m of it goes in
ARROW_BURY_MM = 90.0

# ---------------------------------------------------------------- variants ---
# `anchor`  (bone, [dx, dy, dz] metres from that bone's HEAD).  BODY FRONT IS -Y
#           (`unit_lib.BODY_FRONT_AXIS`), UP IS +Z, and +X is the figure's OWN
#           LEFT (his right hand sits at x -0.638 in every config).  The offset
#           only SEEDS a `closest_point_on_mesh` query -- the entry point and the
#           entry NORMAL are read off the real surface, never typed.
# `tilt`    (yaw_deg, pitch_deg) off that measured normal.  +pitch raises the
#           TAIL, i.e. the shaft came down from above -- plunging fire, which is
#           what puts arrows in a shield face and a shoulder.
# `bone`    the bone the arrow is parented to.  ASSERTED to be the nearest bone
#           to the measured entry point; if the assert fires the anatomy in this
#           table is wrong, not the measurement.

VARIANTS = [
    # ------------------------------------------------------------ t1 RISEN ---
    dict(
        name="undead_skeleton_t1_b", of="undead_skeleton", base="34_undead_skeleton_t1.json",
        title="Risen -- Stripped", rung="t1", letter="b", prefix="ud_skel_t1b",
        pieces=[("t1_grave_wrap", "arm_rag"), ("t2_bracer_r", "arm_rust_pale"),
                ("t2_pauldron_l", "arm_rust_pale")],
        #: and the rag itself hangs looser -- the one OUTLINE lever a nearly naked
        #: rung owns.  Legal on `Hips` (central axis), Z pinned so the hem does not
        #: descend into the thigh; see 35_undead_skeleton_t2.json's oversize note.
        oversize={"grave_wrap": [1.14, 1.14, 1.0]},
        shared=[], arrows=[],
        note="The belt is GONE and the only metal on him is scavenged and unpaired: "
             "a bracer on the right forearm and a single pauldron on the LEFT "
             "shoulder.  The library ships `t2_bracer_r` and `t2_pauldron_l` with no "
             "partners, so the asymmetry is the library's own and not an invention.  "
             "The pauldron was added AFTER measuring: with the bracer alone this "
             "variant moved 2.4 % of silhouette and 2.8 of value against variant a, "
             "which is not a variant anybody would see.  Rust at the TOP of SEC.1.3's "
             "band (L 73): the least-corroded thing on the ladder is what the "
             "least-ranked man scrounged.",
    ),
    dict(
        name="undead_skeleton_t1_c", of="undead_skeleton", base="34_undead_skeleton_t1.json",
        title="Risen -- Corded", rung="t1", letter="c", prefix="ud_skel_t1c",
        pieces=[("t1_grave_wrap", "arm_rag"), ("t1_grave_belt", "arm_rag"),
                ("t2_strap_harness", "arm_rust_worn")],
        #: the biggest rag on the ladder.  Same lever as t1b's, one step further,
        #: because the harness and the arrow are both INTERIOR at 44 px -- measured,
        #: this variant moved 0.9 % of silhouette without it.
        oversize={"grave_wrap": [1.20, 1.20, 1.0]},
        shared=[],
        arrows=[dict(suffix="arrow_1", target="BODY", bone="mixamorig:Spine2",
                     anchor=("mixamorig:Spine1", [0.055, -0.06, 0.10]),
                     tilt=(14.0, 22.0))],
        note="The rung's VETERAN look: shipped kit plus a corroded strap harness across "
             "the ribs, which is a dark diagonal band on a pale figure and therefore a "
             "value break at 44 px rather than a silhouette one -- t1's outline is "
             "spoken for by SEC.1.3 ('a thin pale stick') and must not widen.  One arrow "
             "in the left ribs: he was shot, and he got up anyway.",
    ),
    # ------------------------------------------------------ t2 BARROW-SWORN ---
    dict(
        name="undead_skeleton_t2_b", of="undead_skeleton", base="35_undead_skeleton_t2.json",
        title="Barrow-Sworn -- Unhelmed", rung="t2", letter="b", prefix="ud_skel_t2b",
        pieces=[("t4_grave_cuirass", "arm_rust_worn"), ("t4_grave_gorget", "arm_verdigris"),
                ("t4_grave_tasset", "arm_rust_worn"), ("t4_grave_belt", "arm_rag"),
                ("t4_rerebrace_l", "arm_rust_worn"), ("t2_pauldron_l", "arm_rust_worn")],
        oversize={"grave_cuirass": [1.12, 1.12, 1.0], "grave_tasset": [1.08, 1.08, 1.0]},
        shared=[],
        arrows=[dict(suffix="arrow_1", target="ud_skel_t2b_grave_cuirass",
                     bone="mixamorig:Spine1",
                     anchor=("mixamorig:Spine1", [-0.05, -0.10, 0.06]),
                     tilt=(-10.0, 26.0))],
        note="HELM OFF -- the bare skull is this race's frozen identity and taking the "
             "helm off a man in the same rank is the cheapest legible variation the "
             "ladder owns.  One rerebrace, on the left, and a mismatched leather "
             "pauldron over it: the outline still widens at the chest (SEC.1.3's t2 job) "
             "but it is no longer symmetric.  One arrow in the cuirass.",
    ),
    dict(
        name="undead_skeleton_t2_c", of="undead_skeleton", base="35_undead_skeleton_t2.json",
        title="Barrow-Sworn -- Gutted", rung="t2", letter="c", prefix="ud_skel_t2c",
        pieces=[("t4_grave_cuirass", "arm_rust_dark"), ("t4_grave_belt", "arm_rag"),
                ("t4_rerebrace_r", "arm_rust_dark"), ("t2_strap_harness", "arm_rust_dark")],
        oversize={"grave_cuirass": [1.12, 1.12, 1.0]},
        shared=["ud_skel_t2_open_helm"],
        # THE SHOULDER IS NOT A VIABLE SITE FOR A RIGID DECORATION on this rig,
        # and it took three measured attempts to accept that.  An arrow there was
        # tried parented to the nearest bone (4.1 mm out at the top of
        # `HE_sword_attack`), to the entry's dominant bone (44.4 mm out), and with
        # the buried run clamped to that bone's weight region (35.7 mm out): the
        # arm raises overhead in the attack and the shoulder skin is a 44/56 blend
        # of two bones, so NOTHING rigid stays in it.  Moved to the LEFT THIGH,
        # 87.3 mm of depth found by an anchor sweep, 69 % single-bone weight.
        # The pair now reads as a man shot from behind while falling back.
        arrows=[dict(suffix="arrow_1", target="BODY", bone="mixamorig:LeftUpLeg",
                     anchor=("mixamorig:LeftUpLeg", [-0.06, -0.03, -0.08]),
                     tilt=(12.0, 14.0)),
                dict(suffix="arrow_2", target="BODY", bone="mixamorig:Spine1",
                     anchor=("mixamorig:Spine1", [0.0, 0.06, 0.08]),
                     tilt=(-8.0, 18.0))],
        note="THE OPPOSITE LOSSES to variant b: helm ON (the SAME rebuilt spangenhelm "
             "datablock as variant a -- one helm object, so no variant can disagree "
             "about the design Caleb asked for), tasset and gorget GONE, one rerebrace "
             "on the RIGHT.  Rust a step darker than the shipped tier.  Two arrows, "
             "front-left thigh and upper back.",
    ),
    # ----------------------------------------------------- t3 BARROW WARDEN ---
    dict(
        name="undead_barrowward_b", of="undead_barrowward", base="36_undead_barrowward.json",
        title="Barrow Warden -- Bare-Skulled", rung="t3", letter="b", prefix="ud_bward_b",
        pieces=[("t3_rib_plate", "arm_bone"), ("t3_spine_plate", "arm_bone_grey"),
                ("t3_femur_pauldron_l", "arm_bone"), ("t3_femur_pauldron_r", "arm_bone"),
                ("t3_skull_poleyn_l", "arm_bone"), ("t3_bone_tasset", "arm_bone_grey"),
                ("t3_grave_belt", "arm_rag"), ("t4_grave_gorget", "arm_verdigris"),
                ("t4_rerebrace_r", "arm_rust_dark")],
        oversize={"bone_tasset": [1.07, 1.07, 1.0]},
        push_mm={"rib_plate": 0.5, "skull_poleyn_l": 6.5},
        drop_mm={"bone_tasset": 7.5},
        shared=[],
        arrows=[dict(suffix="arrow_1", target="ud_barrowward_shield",
                     bone="mixamorig:LeftForeArm",
                     anchor=("mixamorig:LeftForeArm", [0.10, -0.10, -0.05]),
                     tilt=(0.0, 16.0)),
                dict(suffix="arrow_2", target="ud_bward_b_femur_pauldron_l",
                     bone="mixamorig:LeftArm",
                     anchor=("mixamorig:LeftArm", [0.04, -0.02, 0.03]),
                     tilt=(12.0, 24.0))],
        note="CREST HELM OFF and the RIGHT knee-cop gone -- the warden's own rank read "
             "(SEC.1.3: the crest is one of 'the two most legible additions available at "
             "this size') is spent on variant a and c, so b keeps the shoulder shelf "
             "and loses the vertical.  One rusted iron rerebrace among the bone is the "
             "rung's rust step (L 60): the warden's kit is grave-goods BONE, so its "
             "rust arrives as a single borrowed piece rather than a harness.  Two "
             "arrows -- one standing in the shield face, one in the left pauldron.",
    ),
    dict(
        name="undead_barrowward_c", of="undead_barrowward", base="36_undead_barrowward.json",
        title="Barrow Warden -- One-Shouldered", rung="t3", letter="c", prefix="ud_bward_c",
        pieces=[("t3_rib_plate", "arm_bone"), ("t3_spine_plate", "arm_bone_grey"),
                ("t3_femur_pauldron_l", "arm_bone"),
                ("t3_skull_poleyn_l", "arm_bone"), ("t3_skull_poleyn_r", "arm_bone"),
                ("t3_bone_tasset", "arm_bone_grey"), ("t3_grave_belt", "arm_rag"),
                ("t4_grave_gorget", "arm_verdigris"), ("t5_rib_overlay", "arm_bone_grey"),
                ("t4_rerebrace_l", "arm_rust_deep"),
                # THE CLOAK IS HERE BECAUSE OF A MEASUREMENT, and the measurement
                # is worth keeping: dropping the right femur pauldron -- a proud
                # 36-tri plate, and Caleb's own named example -- moved only 1.9 %
                # of the 44 px silhouette, because at that size a pauldron is
                # almost entirely INTERIOR to the arm's outline and changes value,
                # not profile.  Everything that scored well on this ladder broke
                # the PROFILE (the crest is 25 % on its own).  `t5_tattered_cloak`
                # is grave-cloth, not rank -- Vespera wears the same piece -- so it
                # buys a back-and-side profile without borrowing the wight-king
                # register SEC.1.4 fences off.
                ("t5_tattered_cloak", "arm_rag")],
        oversize={"bone_tasset": [1.07, 1.07, 1.0]},
        # `tattered_cloak` 10.0 mm: the library cut every undead plate against the
        # SKELETON body and the warden wears them on the REVENANT's, 32 verts
        # thicker in places; 2 of the cloak's 39 verts sat inside the shoulder
        # blades.  Solved by `build_undead_variants.py -- --solve` and pasted, so
        # a library rebuild fails the gate rather than being absorbed.
        push_mm={"rib_plate": 0.5, "skull_poleyn_l": 6.5, "skull_poleyn_r": 1.5,
                 "tattered_cloak": 10.0},
        drop_mm={"bone_tasset": 7.5},
        shared=["ud_barrowward_crest_helm"],
        arrows=[dict(suffix="arrow_1", target="ud_barrowward_shield",
                     bone="mixamorig:LeftForeArm",
                     anchor=("mixamorig:LeftForeArm", [0.02, -0.11, 0.08]),
                     tilt=(-18.0, 10.0)),
                dict(suffix="arrow_2", target="ud_bward_c_rib_plate",
                     bone="mixamorig:Spine1",
                     anchor=("mixamorig:Spine1", [0.045, -0.10, 0.02]),
                     tilt=(8.0, 28.0)),
                # OUTER-REAR of the right thigh, and the offset was MEASURED, not
                # chosen.  The first attempt (front of the thigh) had 7.8 mm of
                # depth available and `verify_undead_variants.py` caught it
                # standing 18.5 mm OUT of the leg by mid-stride.  A 4 x 5 x 6
                # sweep of anchors over the thigh found this one at 52.9 mm --
                # the thickest line through the limb that is not the crotch.
                dict(suffix="arrow_3", target="BODY", bone="mixamorig:RightUpLeg",
                     anchor=("mixamorig:RightUpLeg", [-0.03, 0.06, -0.12]),
                     tilt=(-10.0, 10.0))],
        note="CALEB'S OWN EXAMPLE, built: 'one pauldron missing'.  The right femur "
             "pauldron is gone, so the horizontal shoulder shelf runs off ONE side "
             "only -- the most legible asymmetry the t3 outline can carry -- and the "
             "crest helm stays on to hold the vertical.  A t5 rib overlay adds a "
             "second plaque layer, and the deepest rust on the ladder (L 56) arrives "
             "as one left rerebrace.  Three arrows: shield, chest plaque, right thigh.",
    ),
    # ----------------------------------------------------- VESPERA (capped) ---
    dict(
        name="undead_vespera_risen_b", of="undead_vespera_risen",
        base="37_undead_vespera_risen.json",
        title="Vespera's Risen -- Unbound", rung="v1", letter="b", prefix="ud_vespera_t1b",
        pieces=[("t1_grave_wrap", "arm_linen_dim")],
        # A LOOSER SHROUD IS A SILHOUETTE, and it is the only one she is allowed.
        # `t1_grave_wrap` is flagged `oversized` by the library, hangs off `Hips`
        # -- a bone head on the body's central axis, where an XY scale is a true
        # radial widening and the only place the lever is legal -- and SEC.1.3's word
        # for her register is literally "WRAPPED, soft-edged, unbroken".  Measured:
        # with tone alone this variant moved 0.5 % of silhouette.
        oversize={"grave_wrap": [1.12, 1.12, 1.0]},
        shared=[], arrows=[],
        note="Her only two levers, both used: the cord is gone and the linen is one "
             "step older (L 132, inside SEC.1.3's stated 130-150).  No metal, no arrow, no "
             "rank -- that absence IS her faction's argument and a variant is not "
             "allowed to soften it.",
    ),
    dict(
        name="undead_vespera_shrouded_b", of="undead_vespera_risen",
        base="38_undead_vespera_shrouded.json",
        title="Vespera's Shrouded -- Bound", rung="v2", letter="b", prefix="ud_vespera_t2b",
        pieces=[("t1_grave_wrap", "arm_linen_pale"), ("t5_tattered_cloak", "arm_linen_dim"),
                ("t2_strap_harness", "arm_linen_pale")],
        #: THE CLOAK, not the wrap, is her t2 outline.  Measured: widening the
        #: wrap moved 0.2 % on this rung against 1.9 % on t1, because her own
        #: cloak already covers the hips and hides it.  The lever has to be
        #: applied to the piece that IS on the outline.
        oversize={"grave_wrap": [1.08, 1.08, 1.0],
                  "tattered_cloak": [1.12, 1.12, 1.0]},
        shared=[], arrows=[],
        note="AND IT FIXES A MEASURED OPEN ITEM.  README open item 7: her t1 -> t2 step "
             "is nearly invisible from the FRONT, because `t5_tattered_cloak` hangs "
             "down the BACK and five of the eight sprite facings see it while the "
             "head-on facing does not.  The strap harness, read as SEC.1.3's own 'linen "
             "winding-sheet, WOUND AND PINNED' rather than as a soldier's leather, is "
             "the only front-facing cloth piece in the library and it costs her "
             "nothing ideologically: it is binding, not rank.",
    ),
]

#: keys copied VERBATIM from the base config so a variant cannot drift from it.
CARRY = ("blend", "body", "armature", "material", "sheet", "atlas", "cell_table",
         "bones", "armature_scale", "xspan_preserved", "skeletal_torso",
         "bone_texture", "luminance_ref", "exports_glb", "x_offset", "gear_import",
         "gear", "weapons", "anim")

FIRST_CFG_NO = 39


def base_config(fn):
    with open(os.path.join(CFG_DIR, fn)) as f:
        return json.load(f)


def config_for(v):
    """Build one variant config dict from its base.  Pure data, no Blender."""
    src = base_config(v["base"])
    cfg = {"name": v["name"], "variant_of": v["of"], "title": v["title"]}
    for k in CARRY:
        if k in src:
            cfg[k] = src[k]

    # extra_meshes = the base's shared meshes (its weapon) + the objects THIS
    # variant borrows by name (a rebuilt helm) + its own arrows.  Naming them
    # here is what puts them in the renders, the exports and the tri register;
    # nothing rebuilds them, because they are somebody else's datablock.
    extra = list(src.get("extra_meshes", []))
    extra += [n for n in v.get("shared", []) if n not in extra]
    extra += ["%s_%s" % (v["prefix"], a["suffix"]) for a in v.get("arrows", [])]
    if extra:
        cfg["extra_meshes"] = extra

    cfg["armour"] = {
        "race": "undead",
        "tier": {"t1": 1, "t2": 2, "t3": 3, "v1": 1, "v2": 2}[v["rung"]],
        "prefix": v["prefix"],
        "pieces": [p for p, _m in v["pieces"]],
        "materials": {p.split("_", 1)[1]: m for p, m in v["pieces"]},
    }
    for k in ("oversize", "push_mm", "drop_mm"):
        if v.get(k):
            cfg["armour"][k] = v[k]
    if v.get("shared"):
        cfg["shared_objects"] = {
            "objects": v["shared"],
            "law": "SHARED DATABLOCKS, NOT COPIES.  A rebuilt helm is duplicate-and-"
                   "edited geometry (redesign_race_helms.py) and a shield/sword is a "
                   "hand-placed grip; a variant that owned a COPY of either would be a "
                   "second placement able to drift.  Same reasoning grip_law."
                   "require_variant_inheritance applies to weapons, applied to helms.",
        }
    if v.get("arrows"):
        cfg["arrows"] = [dict(name="%s_%s" % (v["prefix"], a["suffix"]), **a)
                         for a in v["arrows"]]
        cfg["arrow_law"] = (
            "DECORATION, not gear.  Built ONCE by duplicate-edit off he_spearman_spear "
            "(build_undead_variants.py: keep the 4-sided head + two shaft quads, delete "
            "the rest, move vertices -- no primitive is created, per the 2026-08-04 "
            "no-procedural-geometry ruling) and instanced onto the figures.  The entry "
            "point and its normal are READ off the target surface with "
            "closest_point_on_mesh; the anchor offset only seeds the query.  Bone-"
            "parented to the nearest bone so they ride the clips, asserted tip-inside "
            "across HE_sword_walk.  Never through the skull: every arrow vertex and "
            "every sampled point along the shaft is asserted clear of the skull cells.")
    cfg["notes"] = (
        "REGIMENT VARIANT '%s' of the %s rung -- Caleb 2026-08-24: \"make variants of "
        "each type of unit ... so its not visually too boring\" and \"more rag tag "
        "rusty armor and maybe some arrows sticking out of them\".  %s  Shares the "
        "base unit's BODY, RIG, WEAPON and (where named) HELM datablocks -- a variant "
        "may not own any of them (grip_law.require_variant_inheritance).  Built by "
        "build_undead_variants.py; NEVER by build_unit.py -- build."
        % (v["letter"], v["rung"], v["note"]))
    return cfg


def rows():
    return [(v, config_for(v)) for v in VARIANTS]


def main():
    write = "--write" in sys.argv
    n = FIRST_CFG_NO
    print("%-28s %-4s %-16s %-7s %-6s %s"
          % ("config", "rung", "prefix", "pieces", "arrows", "file"))
    for v, cfg in rows():
        fn = "%d_%s.json" % (n, v["name"])
        n += 1
        if write:
            with open(os.path.join(CFG_DIR, fn), "w") as f:
                json.dump(cfg, f, indent=1)
        print("%-28s %-4s %-16s %-7d %-6d %s"
              % (v["name"], v["rung"], v["prefix"], len(v["pieces"]),
                 len(v.get("arrows", [])), fn))
    print("%d variant configs %s" % (len(VARIANTS), "WRITTEN" if write else "checked"))
    print("arrows total: %d" % sum(len(v.get("arrows", [])) for v in VARIANTS))


if __name__ == "__main__":
    main()
