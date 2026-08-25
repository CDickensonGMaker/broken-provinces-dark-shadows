"""THE TWO RECON ZOMBIES, RE-DRESSED FOR THE UNDEAD ARMY -- the table.

Caleb, 2026-08-24: *"add the already made zombie models to the undead army
rooster, but give them some more medieval looking textures... take two of them
that we already made before."*

Plain CPython so the configs can be regenerated without Blender:

    python zombie_dressing.py --write        rewrites configs/68 and configs/69

WHICH TWO, AND WHY -- MEASURED, NOT PREFERRED
---------------------------------------------
`C:\\Users\\caleb\\RECONgame\\assets\\zombies\\characters\\zombies.blend` holds six
zombies (cult / patient / staff / security / farmer / rotted).  Their BODIES are
bit-identical to each other and to BP's own `he_spearman_body` -- 263 verts,
worst nearest-neighbour distance **0.000000 m**, re-measured this pass after
assembling the eight split pieces.  So "which two" is not a geometry choice at
all: the six differ ONLY in

  * which cell of `zombie_face_atlas_v1.png` (960x896, 10x7 = 70 painted faces)
    their head island samples, and
  * two flat-fill tiles (cloth 512x512, 40 unique colours; skin 128x128) that
    carry no painted information and do not survive the re-dress.

The two taken are therefore the two whose FACES read as medieval dead:

  * **farmer** (atlas cell 199,263-281,377) -- gaunt, hollow-eyed, white-eyed,
    open jaw.  A peasant's face; the highest-contrast pale head of the six
    (mean L 31.5, p95 103.0 raw).  Becomes `undead_gibbet_risen`.
  * **rotted** (atlas cell 103,775-185,889) -- desaturated green-grey, advanced
    decay, row 6 of the atlas.  The ONLY one of the six whose exposed-flesh tile
    is genuinely necrotic (mean RGB 112,118,84; the other five carry LIVING skin
    tones, a defect the 8/18 survey already reported to RECON).  Becomes
    `undead_gibbet_risen_b`.

REJECTED, and on the record: `patient` (hospital gown + clinical bald head),
`staff` (white coat), `security` (guard uniform) -- three modern-era reads whose
tells are in the FACE CELL as well as the cloth, so a re-texture cannot remove
them; `cult` (dark oxblood robe, long matted hair) is medieval-plausible and is
the first reserve if he dislikes one of the two.

WHAT "MEDIEVAL RE-DRESS" ACTUALLY MEANS HERE
--------------------------------------------
The modern clothing was never MODELLED -- it is texture on the same fitted body.
So stripping it is not a mesh edit: the body's UVs are rebuilt by polygon-facing
classification onto BP's own `ud_units_sheet`, and every Vietnam-era / hospital
texel goes with them.  The garment then comes back as GEOMETRY, cut from donors
already in this blend (no procedural geometry, 2026-08-04 ruling), on the
undead's own flat `arm_*` materials.

TONE.  No new `arm_*` value was invented and `tone_armour_materials.TARGET_L` is
UNCHANGED by this pass -- deliberately.  Research SEC.1.3 permits exactly ONE
dark step (L 55-75) and one chroma (verdigris); the race already ships
`arm_rag` 100 for grave-cloth and the rust band beneath it, and a "peasant
homespun" at L~88 would have been a fourth cloth value indistinguishable from
`arm_rag` at 44 px.  Both figures dress in `arm_rag`, which keeps BONE the
brightest read (`arm_bone_grey` 104 ceiling for non-bone) untouched.

THE SHEET.  Two new cells only, both painted into FREE CANVAS; not one shipped
rect moves and every pre-existing pixel is asserted bit-identical.  The bodies
sample the sheet's OWN shipped rotting-flesh cells (`ROT_BROWN` for the warm
fresher corpse, `ROT_PALE` for the green-grey older one) -- those cells were
composed for exactly this and using them as authored is not a new value
decision.  `ROT_PURPLE` is on the sheet and is NOT used: purple is banned from
this race's palette outright (research SEC.1.4).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CONFIG_DIR = os.path.join(HERE, "configs")

RECON_BLEND = r"C:\Users\caleb\RECONgame\assets\zombies\characters\zombies.blend"
RECON_FACE_ATLAS = r"C:\Users\caleb\RECONgame\assets\zombies\characters\zombie_face_atlas_v1.png"
BLEND = "assets/models/units/undead_army/undead_army_units.blend"
SHEET = "assets/textures/units/ud_units_sheet.png"
ATLAS = "assets/textures/units/ud_units_atlas.json"

#: the eight split pieces RECON draws a zombie with.  Torso FIRST: it is the join
#: target, and it is the only one carrying the (1, 1.13, 1) object scale every BP
#: body has -- joining into any other piece would silently drop it.
PIECES = ["torso", "head", "uparm_l", "uparm_r", "forearm_l", "forearm_r", "leg_l", "leg_r"]

#: NEW sheet cells, in free canvas.  Verified free by scanning the atlas's own
#: declared rects: SKIN_TORSO_B ends at y 151 and GARMENT at x 147, so the block
#: x 148..255 / y 152..255 is unclaimed (26,370 free px on the sheet in total).
#: 36 x 63 (0.571) matches the RECON cell's PAINTED CONTENT box, 53 x 93 (0.570)
#: -- NOT its UV bbox of 82 x 114, which is 55 % larger than the art inside it.
#: The right 29 columns and the bottom 21 rows of that bbox are the atlas's grid
#: line and dark background, and they are exactly why a RECON zombie's head goes
#: black off the front: measured on the first build, the head's seven `x+` polys
#: sampled that band at RGB [16,32,0] / [13,40,0] / [0,24,0].
NEW_CELLS = {
    "ZED_FACE_RISEN": [150, 154, 185, 216],
    "ZED_FACE_ROTTED": [189, 154, 224, 216],
}

#: the RECON atlas cell each head island samples, measured off the blend's own UVs
#: (not read from any manifest -- `make_zombies.py`'s tables have been renamed
#: twice and the 8/18 survey found a third scheme).
RECON_FACE_CELLS = {
    "farmer": [199, 263, 281, 377],
    "rotted": [103, 775, 185, 889],
}

#: the shipped FACE (skull) cell's own value statistics, measured on
#: `ud_units_sheet.png`.  The two new heads are toned to the SAME mean so a head
#: on this sheet has one register whatever is left of its face.  The curve moves
#: LUMINANCE ONLY and rescales RGB proportionally, so each face keeps its own hue
#: -- the warm farmer stays warm, the green-grey rotted stays green-grey.
FACE_TARGET_MEAN_L = 100.3
FACE_TARGET_P95_L = 193.4
#: CONTENT DETECTION IS BY VARIANCE, NOT BRIGHTNESS.  A brightness rule finds the
#: atlas's bright grid line but cannot separate painted face from dark painted
#: background, and it CANNOT work vertically at all: the face's own eye-and-nose
#: band is darker than the background rows above it, so a mean-threshold cuts the
#: head off at the brow.  Structure is the signal -- a background column has almost
#: no variance and a face column has a lot.  A line whose stddev is at least this
#: fraction of the cell's strongest line is content; the widest contiguous run of
#: those is the box.  The two RECON cells return the SAME box independently
#: (cols 0-52, rows 0-92 of 82 x 114), which is what says it is the atlas's real
#: cell geometry and not a fit to one picture.
CONTENT_STD_FRAC = 0.40

#: LIBRARY PIECE -> THE COPY OF IT ALREADY IN THIS BLEND.  Named explicitly, not
#: matched by suffix: five shipped objects end in `_grave_belt` and they are not
#: interchangeable (different materials, different conform histories).  Duplicating
#: the in-blend copy rather than importing the library GLB is what keeps
#: `arm_leather` / `arm_cloth` and their images out of an undead file.
IN_BLEND_DONOR = {
    "undead_t1_grave_wrap": "ud_skel_t1_grave_wrap",
    "undead_t1_grave_belt": "ud_skel_t1_grave_belt",
    "undead_t2_strap_harness": "ud_skel_t1c_strap_harness",
    "undead_t4_grave_gorget": "ud_barrowward_grave_gorget",
    "undead_t5_tattered_cloak": "ud_bward_c_tattered_cloak",
}

FIGURES = [
    dict(
        key="a", num=68, donor="farmer",
        name="undead_gibbet_risen",
        title="Gibbet-Risen (Gravebound Marauders) -- the fresher dead",
        prefix="ud_gibbet", body="ud_gibbet_body", armature="PSXRig_gibbet",
        x_offset=7.5,
        face_cell="ZED_FACE_RISEN",
        flesh_cell="ROT_BROWN",
        armour_pieces=["t1_grave_wrap", "t1_grave_belt"],
        recuts=[
            dict(piece="noose", donor="ud_barrowward_grave_gorget",
                 library="undead_t4_grave_gorget", bone="mixamorig:Neck",
                 material="arm_rag", tris=19, oversized=False,
                 why="THE SLOT'S OWN SILHOUETTE TELL.  A gibbet-risen is a hanged "
                     "man cut down; the gorget ring is the only donor in this blend "
                     "that closes round the throat, and on arm_rag it reads as a "
                     "rope collar -- a dark band at the neck, legible at 44 px, "
                     "which nothing else on the undead line has."),
            dict(piece="rag_shroud", donor="ud_bward_c_tattered_cloak",
                 library="undead_t5_tattered_cloak", bone="mixamorig:Spine1",
                 material="arm_rag", tris=15, oversized=True,
                 why="The villager's cloak, gone to rag.  Donor geometry renamed; "
                     "no op changes topology, so the library's 15 tris still "
                     "convict a drifted re-cut."),
        ],
        weapon=None,
        anim_set="unarmed",
        look="A HANGED VILLAGER, RECENTLY.  Warm rotting flesh, a rope still at "
             "the throat, a rag cloak and grave-wrap at the hip -- and empty "
             "hands, because chaff claws.",
    ),
    dict(
        key="b", num=69, donor="rotted",
        name="undead_gibbet_risen_b",
        title="Gibbet-Risen -- the long dead (regiment variant b)",
        prefix="ud_gibbet_b", body="ud_gibbet_b_body", armature="PSXRig_gibbet_b",
        x_offset=9.0,
        face_cell="ZED_FACE_ROTTED",
        flesh_cell="ROT_PALE",
        armour_pieces=["t1_grave_wrap", "t1_grave_belt", "t2_strap_harness"],
        recuts=[
            dict(piece="noose", donor="ud_barrowward_grave_gorget",
                 library="undead_t4_grave_gorget", bone="mixamorig:Neck",
                 material="arm_rag", tris=19, oversized=False,
                 why="Same slot tell as the base figure -- the regiment is counted "
                     "by the collar."),
        ],
        weapon=dict(name="ud_gibbet_b_sword", donor="ud_skeleton_sword",
                    length=0.958, bone="mixamorig:RightHand"),
        anim_set="sword",
        look="LONGER IN THE GROUND.  Green-grey necrotic flesh, a scavenged strap "
             "harness over the shoulders and a rusted blade taken off whatever "
             "was buried nearest.",
    ),
]

#: the clip sets, both already in this blend (23 `UD_*` actions, built 2026-08-25
#: by `build_undead_personality.py`).  Nothing is retargeted: RECON's rig and
#: BP's are 41/41 bone names with every `matrix_local` delta EXACTLY 0.
ANIM = {
    "unarmed": {
        "idle": "UD_unarmed_idle", "walk": "UD_unarmed_walk", "run": "UD_unarmed_run",
        "attack": "UD_attack_sword", "hit": "UD_hit_react",
        "death_front": "UD_death_front", "death_back": "UD_death_back",
        "death_left": "UD_death_left", "death_right": "UD_death_right",
        "turn_left": "UD_turn_left", "turn_right": "UD_turn_right",
    },
    "sword": {
        "idle": "UD_sword_idle", "prime": "UD_sword_prime", "walk": "UD_sword_walk",
        "run": "UD_sword_run", "attack": "UD_sword_attack", "block": "UD_sword_block",
        "hit": "UD_hit_react", "death_front": "UD_sword_death",
        "death_back": "UD_death_back", "death_left": "UD_death_left",
        "death_right": "UD_death_right", "turn_left": "UD_turn_left",
        "turn_right": "UD_turn_right",
        "attack_variants": ["UD_sword_attack", "UD_sword_attack_b",
                            "UD_sword_attack_c", "UD_sword_attack_d",
                            "UD_sword_attack_e"],
    },
}


def islands(fig):
    """The body's UV spec: every region except the head, projected by POLYGON
    facing into one of the sheet's shipped rotting-flesh cells.

    The head is NOT here.  Its island is the RECON face projection, which is
    purpose-made art and is moved onto the new cell by scale+translate only
    (UNIT_BUILD_RECIPE trap 3 -- never re-unwrap a face).  Only the scalp and the
    back of the skull are re-projected, because those polys sample the RECON
    cell's dark surround and render solid black (the known donor defect, recorded
    in the 8/18 survey section 2)."""
    c = fig["flesh_cell"]
    return [
        dict(name="torso_front", groups=["Spine", "Spine1", "Spine2"],
             facing=["y-"], cell=c, symmetric_u=True),
        dict(name="torso_back", groups=["Spine", "Spine1", "Spine2"],
             facing=["y+"], cell=c, symmetric_u=True),
        dict(name="torso_side", groups=["Spine", "Spine1", "Spine2"],
             facing=["x+", "x-"], cell=c),
        dict(name="torso_cap", groups=["Spine", "Spine1", "Spine2"],
             facing=["z+", "z-"], cell=c),
        dict(name="pelvis_fb", groups=["Hips"], facing=["y-", "y+"], cell=c,
             symmetric_u=True),
        dict(name="pelvis_side", groups=["Hips"], facing=["x+", "x-", "z+", "z-"],
             cell=c),
        dict(name="neck", groups=["Neck"], cell=c),
        dict(name="uparm_r", groups=["RightArm"], cell=c, axes=["z", "x"], flip_v=True),
        dict(name="uparm_l", groups=["LeftArm"], cell=c, axes=["z", "x"]),
        dict(name="forearm_r", groups=["RightForeArm"], cell=c, axes=["z", "x"],
             flip_v=True),
        dict(name="forearm_l", groups=["LeftForeArm"], cell=c, axes=["z", "x"]),
        dict(name="hands", groups=["LeftHand*", "RightHand*"], cell=c),
        dict(name="thigh_r", groups=["RightUpLeg"], cell=c),
        dict(name="thigh_l", groups=["LeftUpLeg"], cell=c),
        dict(name="shin_r", groups=["RightLeg"], cell=c),
        dict(name="shin_l", groups=["LeftLeg"], cell=c),
        dict(name="feet", groups=["LeftFoot", "RightFoot", "LeftToeBase",
                                  "RightToeBase"], cell=c),
    ]


def config(fig):
    cfg = {
        "name": fig["name"],
        "title": fig["title"],
        "faction": "viktor_east",
        "blend": BLEND,
        "body": fig["body"],
        "armature": fig["armature"],
        "material": "ud_bone_mat",
        "sheet": SHEET,
        "atlas": ATLAS,
        "bones": 41,
        "armature_scale": 1.0,
        "xspan_preserved": True,
        "skeletal_torso": False,
        "bone_texture": False,
        "luminance_ref": 89.1,
        "exports_glb": False,
        "x_offset": fig["x_offset"],
        "derive_from": {
            "blend": RECON_BLEND,
            "body": "zed_%s_body_* (8 split pieces, joined)" % fig["donor"],
            "armature": "ZedRig_%s" % fig["donor"],
            "read_only": True,
        },
        "zombie": {
            "donor_variant": fig["donor"],
            "recon_face_cell": RECON_FACE_CELLS[fig["donor"]],
            "recon_face_atlas": RECON_FACE_ATLAS,
            "face_cell": fig["face_cell"],
            "flesh_cell": fig["flesh_cell"],
            "pieces_joined": PIECES,
            "gore_caps_dropped": True,
            "why_caps_dropped":
                "RECON draws a zombie as 8 split pieces plus 8 gore caps so it can "
                "gib.  BP's undead do not gib and the caps are 42 tris of bright "
                "red wedge that render at the neck and both shoulders on an intact "
                "figure (measured, 8/18 survey section 2).  Dropping them is also "
                "what keeps the FINGERPRINT LAW satisfiable: the 8 body pieces are "
                "disjoint shells sharing no vertices, so they join to exactly "
                "263/262/958/34.",
        },
        "retexture": {
            "atlas_size": [256, 256],
            "islands": islands(fig),
            "head": {
                "name": "head_face",
                "groups": ["Head"],
                "facing": ["y-"],
                "cell": fig["face_cell"],
                "from_size": [960, 896],
                "src_px": RECON_FACE_CELLS[fig["donor"]],
                "fit": "scale+translate of the FRONT polys' own island bbox onto "
                       "the new cell -- the island is never re-unwrapped, only "
                       "registered.  Front-only because the RECON projection is "
                       "misregistered against its own art: the face is painted in "
                       "the left 65 % of the cell while the head's front plane "
                       "samples the middle 40 %, so mapping the whole head put "
                       "the painted face across one cheek and the dark background "
                       "across the other.",
            },
            "head_rest": {
                "name": "head_sides_back_top",
                "groups": ["Head"],
                "facing": ["y+", "z+", "z-", "x+", "x-"],
                "cell": fig["flesh_cell"],
                "why": "Everything that is not the face plane is rot flesh.  This "
                       "is the fix for the donor defect the 8/18 survey recorded "
                       "as 'the sides and back of the skull are solid black' -- "
                       "measured here as RGB [0,24,0] on the head's x+ polys.",
            },
        },
        "armour": {
            "race": "undead",
            "tier": 1,
            "prefix": fig["prefix"],
            "pieces": fig["armour_pieces"],
            "materials": {p.split("_", 1)[1]: "arm_rag" for p in fig["armour_pieces"]},
            "source": "DUPLICATED FROM THE IN-BLEND DONORS, not imported from the "
                      "library GLBs.  The library's undead pieces were conformed "
                      "to the SKELETON body, which is up to 95 mm thinner than "
                      "this one, so every piece is re-conformed to THIS body "
                      "(build_lizard_ladder.conform_op's instrument, same as the "
                      "armour-fit gate convicts with) -- positions move, topology "
                      "does not, so the library tri count still gates it.",
        },
        "recut": fig["recuts"],
        "recut_law":
            "RE-CUT, not built.  Donor geometry duplicated and renamed; no op "
            "changes topology, so the library's tri count still convicts a drifted "
            "re-cut (the pattern the lizard ladder established, 2026-08-24).  No "
            "primitive is created -- the 2026-08-04 no-procedural-geometry ruling.",
        "anim": ANIM[fig["anim_set"]],
        "look": fig["look"],
    }
    if fig["weapon"]:
        w = fig["weapon"]
        cfg["extra_meshes"] = [w["name"]]
        cfg["weapons"] = {w["name"]: w["length"]}
        cfg["grip"] = {
            w["name"]: {
                "bone": w["bone"],
                "source": "%s, COPIED BIT-IDENTICALLY (the full 4x4 matrix_basis, "
                          "not rebuilt from loc+quat)" % w["donor"],
                "law": "grip_law rung 1 -- GRIPS ARE MASTER DATA AND VARIANTS "
                       "INHERIT (Caleb, 2026-08-24).  This rig's 41 rest bones are "
                       "bit-identical to PSXRig_skeleton's and the mesh is a copy "
                       "of the same mesh, so the shipped basis addresses the same "
                       "point on the same shaft.  No grip is solved by this pass; "
                       "the verify asserts max delta 0.000000 against the donor, "
                       "which is stricter than the manifest check.",
            }
        }
    return cfg


def write_configs():
    for fig in FIGURES:
        p = os.path.join(CONFIG_DIR, "%d_%s.json" % (fig["num"], fig["name"]))
        with open(p, "w") as f:
            json.dump(config(fig), f, indent=1)
        print("[wrote]", p)


if __name__ == "__main__":
    import sys
    if "--write" in sys.argv:
        write_configs()
    else:
        for fig in FIGURES:
            print(json.dumps(config(fig), indent=1)[:400], "...\n")
        print("pass --write to regenerate configs")
