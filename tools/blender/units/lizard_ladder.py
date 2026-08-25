"""THE LIZARDMAN TIER LADDER AND ITS REGIMENT VARIANTS -- one place, with sources.

    python lizard_ladder.py            # print the ladder
    python lizard_ladder.py --write    # (re)write configs/60..67

CALEB'S DIRECTION, 2026-08-24, verbatim
---------------------------------------
    "lizard men have boney scaley armor they make from other dead animals"
    "make variants of each type of unit ... so its not visually too boring"

So every piece below has a NAMED DEAD ANIMAL it came off (`harvest=`), and every
rung carries 3 intra-regiment looks that stand shoulder to shoulder inside one
block.  The register is `war_room/analysis/race_armor_research.md` SEC.3 and the
8/24 decree: HARVEST / GROW / FORGE, **iron is a rank** (bog iron, Sunscale
only), no enclosed helm at any tier, the tail root and the belly stay bare, and
the SEC.3.6 fence -- no gold, no jade/turquoise, no feathers, ever.

WHY THE THREE RUNGS ARE THREE UNITS AND NOT THREE VARIANTS
----------------------------------------------------------
`grip_law.require_variant_inheritance`: *"a variant must name its base unit's
weapon OBJECT, never a copy of it"* -- so a variant's `gear_import` set has to
equal its base's, exactly.  Research SEC.3.4 gives t1 **no shield** and makes the
tall reed pavise the whole of t2's 44-px job:

    t1 Mistfen  fibre cord harness, tooth fillet, bare torso -- narrowest outline
    t2 Dreadfen quilted jacket + REED PAVISE + plaited cap, all bitumen-black
    t3 Sunscale bog-iron scale over the quilt, hide skirt, iron sun-disc brow-band

A rung that must NOT carry the pavise therefore cannot be a variant of the rung
that must.  So t1 and t3 are UNITS with their own body, rig and weapons, and each
rung then carries its own a/b/c variants which share that rung's datablocks.  The
undead ladder reached the opposite conclusion for the opposite reason: its rungs
all carry the same sword and shield, so they could stay variants.

Every weapon on the two new rungs is `lz_spearman_spear`'s / `lz_spearman_pavise`'s
`matrix_basis` copied BIT-IDENTICALLY onto a copy of the same mesh on a copy of
the same rig.  That is grip-law rung 1 in the strictest sense -- identical rest
bones (the rigs SHARE one armature datablock) and identical geometry -- and the
builder asserts the copied basis is bit-equal and the surface-to-fist distance
equal to the signed figure's.  No grip is solved, and the lizard's missing ATTACK
hold is left missing, on purpose: authoring one is placing a weapon, not copying
one, and it is Caleb's to place.

WHAT A VARIANT MAY AND MAY NOT DIFFER BY
----------------------------------------
May: armour PIECE PRESENCE (including asymmetry -- one pauldron, one bracer), the
piece's MATERIAL inside the fen register, and the re-cut proportions of a piece.
May not: its own body, rig, weapon, snout or tail -- one weapon datablock can be
bone-parented to one armature, so a variant that owned a mesh would need a rig,
and a rig needs a weapon copy, which the grip law refuses.

**MEASURED, so nobody re-tries it:** a snout/face CELL ROTATION is not available
to a variant for a second, independent reason -- `lz_units_sheet.png` has been
shrunk to a SINGLE live strip, x 10-507 / y 828-902, and every one of the 9 rows
of the lizard face atlas measures mean L 0.0.  There are no alternate cells left
on the sheet to rotate to.  Skin variety therefore lands on the UNIT axis, where
a body may legally be owned: each rung gets its own tone strip, composited from
the shipped strip by a hue rotation plus a luminance gamma (SEC.0's "scale the
pixel" law, so H and S survive), written into blank canvas so that every existing
texel keeps its pixel coordinate and the signed figure is bit-identical.

THE VALUE REGISTER (research SEC.3.4), and why black is safe here
------------------------------------------------------------
    bitumen-black  L 30-45   quilt, cord, reed, pavise field
    bone / tooth   L 175-200 fillets, bracers, hems, trims
    shell (horn)   L 150     the one mid step -- keratin, not bone; it must never
                             out-shout the tooth trim, so it sits at the BOTTOM
                             of the light band
    bog iron       L  78     Sunscale only.  Below the body's own 89 so the
                             cuirass reads as a hard dark mass ABOVE the pale
                             belly, which is the outline's bottom edge
    ochre-rust     L 107.6   RGB 168/96/44 exactly, research SEC.3.4.  ONLY the
                             sun-disc and the shield boss.  Counting the ochre
                             dots in a formation counts the Sunscale in it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_DIR = os.path.join(HERE, "configs")
BLEND = "assets/models/units/lizardmen/lizardmen_units.blend"
FIRST_CFG_NO = 60                       # 39-46 undead, 47-54+ horde: both taken today

# --------------------------------------------------------------- materials ---
#: new fen materials -> the sRGB hue they are cut at.  The VALUE is not here: it
#: lives in `tone_armour_materials.TARGET_L`, that module's stated canonical home,
#: and `build_lizard_ladder.py` refuses to run if a key here has no target there.
NEW_MATERIALS = {
    # marsh-turtle carapace: keratin horn, warm and dull, never bone-white
    "arm_shell":      (152, 138, 108),
    # bog iron, oiled: cool neutral with a rust cast.  SEC.3.2 -- the only forged
    # metal this race has, and there is not much of it
    "arm_bog_iron":   (92, 86, 78),
    # SEC.3.4's own number, typed in as it is written: "approx. RGB 168 96 44"
    "arm_ochre_rust": (168, 96, 44),
}

# ------------------------------------------------------------- skin strips ---
#: the shipped sheet's ONE live strip, measured (not assumed) off the packed
#: image: x 10..507, y 828..902 inclusive.  A rung's strip is this rect copied to
#: blank canvas and re-toned; the UV move is a pure translation of dy/H in v, so
#: texel density is unchanged and the wrap cannot break.
SRC_STRIP = (10, 828, 508, 903)          # x0, y0, x1, y1  (half-open, PIL box)
#: VALUE MOVES BY A GAIN, NOT BY A GAMMA, and the gate is why.  A luminance gamma
#: of 0.88 lifted the strip's p5 further than its p95 and dropped the wrap's
#: contrast 4.24 -> 3.57 -- the "contrast may never fall" law fired on the first
#: run.  A multiply scales p5 and p95 by the same factor, so the ratio survives
#: exactly; the price is clipping at the top, which is asserted instead of hoped.
STRIPS = {
    # rung          dy   hue_deg  gain   what it says
    "mistfen":  dict(dy=-80, hue=-9.0, gain=0.97,
                     note="mist-hunters: browner, marsh mud, value held"),
    # 1.10 is the CEILING the clip gate leaves, measured: newly-clipped live
    # channels run 0.12% at 1.04, 0.45% at 1.10 and 0.58% at 1.12 against a 0.5%
    # law.  The gain is set at the measurement, not at a round number.
    "sunscale": dict(dy=-160, hue=+5.0, gain=1.07,
                     note="sun-facing elite: greener AND a step lighter, bleached"),
}
#: AND THE VALUE MOVES ONLY UPWARD, WHICH IS A MEASUREMENT NOT A PREFERENCE.  The
#: obvious symmetric design -- one rung darker, one lighter -- was measured and
#: dropped: on the shipped strip the fraction of texels below L 40 runs 0.032 raw
#: (0.151 area-weighted over the body's own polys, against the roster's 0.197
#: ceiling), and a 0.92 gain takes the raw figure to 0.054, which scales the
#: body's number past the ceiling.  This race already sits at the dark end of the
#: roster by design (bitumen-black is half its palette), so the room to move is
#: up.  The mistfen rung's separation is therefore HUE, and its real tier read is
#: the kit: no shield, no torso plate, the narrowest outline on the board.

# ------------------------------------------------------------------ pieces ---
# op vocabulary (see build_lizard_ladder.apply_ops).  Every op is ABSOLUTE in the
# donor's own local coordinates, so a re-run converges instead of compounding, and
# NONE of them changes topology -- the library tri count still gates every piece.
#
#   ["scale", axis, f, pivot]     pivot in min|max|mid|zero
#   ["scale_neg", axis, f]        only the negative side, about 0
#   ["floor", axis, v]            remap so min becomes v, max held
#   ["ceil",  axis, v]            remap so max becomes v, min held
#   ["outboard", side, f]         verts on that side of x=0, scaled in x about 0
#   ["lift", axis, below, f]      verts under `below`: their depth below it x f
#   ["boss", radius, dist]        front-centre verts pushed further along -y
#   ["mat_band", axis, lo, hi, slot]   polys by normalised centroid -> slot
#   ["mat_front", frac, slot]     the frac of polys nearest the front -> slot
#   ["conform", offset_mm]        verts inside the body pushed out to surface+off
#
# `harvest` is the flavour Caleb asked for and it is not decoration: it is the
# reason the piece has the silhouette and the material it has.

RECUTS = {
    # ---- heads.  "No enclosed helm at any tier -- the snout forbids it" -------
    "tooth_fillet": dict(
        donor="lizard_t2_bone_circlet", materials=["arm_bone_tooth"],
        ops=[["scale", "z", 0.62, "mid"], ["scale_neg", "y", 0.75],
             ["conform", 8.0]],
        harvest="MARSH-HOUND canines, drilled and lashed to a hide browband",
        why="t1's head piece must read LIGHTER than t2's circlet at 44 px, so the "
            "crown is cut down and the brow pulled back off the snout."),
    "jaw_fillet": dict(
        donor="lizard_t2_bone_circlet", materials=["arm_bone_tooth"],
        ops=[["scale", "z", 0.50, "mid"], ["scale_neg", "y", 1.22],
             ["conform", 8.0]],
        harvest="the LOWER JAW of a young fen-drake, split and worn along the brow",
        why="same donor, opposite proportions: long and low where the fillet is "
            "short and low, so two men in one rank do not wear one head."),
    "sun_browband": dict(
        donor="lizard_t2_bone_circlet", materials=["arm_bog_iron", "arm_ochre_rust"],
        ops=[["scale", "z", 0.46, "mid"], ["scale_neg", "y", 0.86],
             ["boss", 0.050, 0.022], ["mat_front", 0.22, 1], ["conform", 8.0]],
        harvest="not harvested -- FORGED.  Bog iron, and the only forged head on "
                "the race",
        why="SEC.3.4 gives t3 'a bright warm dot at the head' as half its 44-px job. "
            "The disc is the donor's own front verts pushed 22 mm proud and the "
            "front 22 percent of its polys moved to the ochre slot."),
    # ---- torso ---------------------------------------------------------------
    "bog_scale": dict(
        donor="lizard_t4_jade_cuirass", materials=["arm_bog_iron", "arm_bone_tooth"],
        ops=[["lift", "z", -0.069, 0.10], ["mat_band", "z", 0.0, 0.10, 1],
             ["conform", 12.0]],
        harvest="bog iron -- rationed, and the rank itself",
        why="RE-CUT REPLACEMENT for banned stock: `jade_cuirass` is fen-illegal by "
            "name and material (SEC.3.6) but its 48-tri shell is the only cuirass cut "
            "to this body.  Its hem is raised to the t2 vest's own -0.069 so the "
            "PALE BELLY stays bare, and the bottom 17 percent of its polys go to "
            "the tooth slot -- a tooth-set hem, which is also the guaranteed light "
            "neighbour that makes the dark iron legal at 44 px."),
    "shell_backboard": dict(
        donor="lizard_t5_plume_cape", materials=["arm_shell"],
        ops=[["floor", "z", -0.100], ["ceil", "z", 0.470], ["conform", 14.0]],
        oversized=True,
        harvest="the CARAPACE of a marsh turtle, split and lashed to a reed batten",
        why="RE-CUT REPLACEMENT for `plume_cape` -- feathers are banned outright. "
            "Cut to the Kiribati backboard instead (a real, non-European silhouette "
            "the research names, and the loudest one available at 44 px): raised to "
            "stand above the shoulders and its foot lifted to z -0.100, which is 40 mm "
            "ABOVE the measured tail root, so the tail is not buried.  ONE material, "
            "and measured rather than chosen: the donor is 15 polys running the full "
            "height of the board, so no centroid lands in a top or bottom band and a "
            "`mat_band` trim matched nothing.  Shell (L 150) against a bitumen-black "
            "quilt and a mid-olive body is the light mass the read needs anyway."),
    "plastron_gorget": dict(
        donor="lizard_t5_obsidian_gorget", materials=["arm_shell", "arm_bone_tooth"],
        ops=[["scale", "z", 0.88, "min"], ["mat_band", "z", 0.0, 0.22, 1]],
        harvest="the PLASTRON -- the flat belly-plate of a marsh turtle",
        why="RE-CUT REPLACEMENT for `obsidian_gorget`: obsidian is the Mesoamerican "
            "register SEC.3.6 fences off.  Same shell, cut shallower and re-toned to "
            "horn, so the throat piece is an animal and not a mineral."),
    "tooth_tasset": dict(
        donor="lizard_t4_jade_tasset", materials=["arm_bone_tooth"],
        ops=[["scale", "z", 1.18, "max"]],
        harvest="PREY TEETH strung on a hide apron -- a whole kill's worth, hung",
        why="RE-CUT REPLACEMENT for `golden/jade_tasset`.  The donor is FRONT-ONLY "
            "(measured: local y -0.151..-0.016, nothing behind the hips), so it is "
            "split at the back BY CONSTRUCTION and the tail root is untouched.  It "
            "wears ONE material and that is a measurement, not a preference: the "
            "donor is 8 polys, each spanning its whole height, so there is no hem "
            "ROW for a tooth band to land on and the `mat_band` selector matched "
            "nothing.  A tooth apron -- pale, whole -- is the read the geometry can "
            "actually carry, and it gives the black belt above it its light "
            "neighbour."),
    # ---- limbs ---------------------------------------------------------------
    "skull_poleyn_l": dict(
        donor="undead_t3_skull_poleyn_l", materials=["arm_bone_tooth"],
        ops=[["conform", 11.0]],
        harvest="the SKULL of a prey animal -- a fen deer -- cupped over the knee",
        why="the only literal skull in the ladder, and the piece Caleb's brief asks "
            "for by name.  It is an UNDEAD library piece and the undead body is a "
            "shrunken one, so it arrives 10.8 mm INSIDE this body -- measured, then "
            "conformed out to the library's own 11 mm stand-off.  Legal below the "
            "ribs: SEC.3.4 bars armour over the BELLY, not over the knee."),
    "skull_poleyn_r": dict(
        donor="undead_t3_skull_poleyn_r", materials=["arm_bone_tooth"],
        ops=[["conform", 11.0]],
        harvest="the SKULL of a prey animal -- a fen deer -- cupped over the knee",
        why="see skull_poleyn_l.  The library ships the pair asymmetric (24 vs 20 "
            "tris) and that asymmetry is kept."),
}

#: ops applied to pieces that keep their LIBRARY name (they are fen-legal names
#: already, so they ride in the config's `armour` block and `unit_lib.run_gates`
#: checks them).  Keyed by the manifest's `piece` field.
ARMOUR_OPS = {
    # the crocodile-hide vest gains a tooth-set hem on the b/c looks
    "scale_vest_hem": [["mat_band", "z", 0.0, 0.15, 1]],
    # a bone pauldron domed outward into a single turtle carapace scute
    "shell_scute_l": [["outboard", +1, 1.15], ["lift", "z", -0.10, 0.55]],
    "shell_scute_r": [["outboard", -1, 1.15], ["lift", "z", -0.10, 0.55]],
    # THE HIP WRAP LENGTHENED AND FLARED into SEC.3.4's "hem-fringed skirt", and the
    # numbers are the reason: at 1.22 x length alone the t2 -> t3 step measured
    # 2.5% of silhouette change at 44 px, which is not an outline read at all.
    # 1.40 x down and 1.10 x wide is still the same 10-tri library flap, still
    # front-only (so the tail root is untouched), and it is what SEC.3.4's
    # "layered, overlapping downward, fringed at the hem, low-slung" describes.
    "hide_skirt": [["scale", "z", 1.40, "max"], ["scale", "x", 1.10, "zero"]],
}

# ------------------------------------------------------------------- rungs ---
# `pieces`  library pieces, (manifest key, [materials], ops-key or None)
# `recut`   re-cut pieces, (RECUTS key, bone)
RUNGS = [
    dict(
        rung="t1", unit="lizard_mistfen_hunter", title="Mistfen Hunters",
        prefix="lz_mistfen", x_offset=3.7, strip="mistfen",
        rig="PSXRig_mistfen", body="lz_mistfen_body",
        meshes=["lz_mistfen_snout", "lz_mistfen_tail", "lz_mistfen_spear"],
        weapons={"lz_mistfen_spear": 2.25}, pavise=False,
        note="SEC.3.4 t1: 'fibre cord harness, tooth fillet, bare torso -- narrowest "
             "lizard outline; the tail is the whole read'.  NO shield, which is why "
             "this rung is a unit and not a variant.",
        variants=[
            dict(letter="a", name="lizard_mistfen_hunter",
                 pieces=[("t1_fiber_belt", ["arm_fiber"], None),
                         ("t1_fiber_wrap", ["arm_scale"], None)],
                 recut=[("tooth_fillet", "mixamorig:Head")],
                 look="HARVEST ONLY.  Plaited reed cord at the waist, an eel-hide "
                      "loin wrap, and a hound-tooth browband.  Nothing on the "
                      "torso: this is the silhouette the whole ladder is measured "
                      "from."),
            dict(letter="b", name="lizard_mistfen_hunter_b",
                 pieces=[("t1_fiber_belt", ["arm_fiber"], None),
                         ("t1_fiber_wrap", ["arm_scale"], None),
                         ("t2_bone_bracer_r", ["arm_bone_tooth"], None)],
                 recut=[("jaw_fillet", "mixamorig:Head")],
                 look="ONE bracer, on the spear arm, with no partner -- the "
                      "library ships bracers as a pair and the asymmetry is the "
                      "variation.  The head is the drake-jaw fillet, long and low "
                      "where a's is short."),
            dict(letter="c", name="lizard_mistfen_hunter_c",
                 pieces=[("t1_fiber_wrap", ["arm_scale"], None),
                         ("t3_bone_pauldron_r", ["arm_shell"], "shell_scute_r")],
                 recut=[("tooth_fillet", "mixamorig:Head")],
                 look="BELT GONE, and one marsh-turtle scute domed over the right "
                      "shoulder.  It is the only t1 look whose OUTLINE changes, "
                      "and it changes on one side only."),
        ]),
    dict(
        rung="t2", unit="lizardman_spearman", title="Dreadfen Line",
        prefix="lz_spearman", x_offset=1.5, strip=None,       # the SIGNED figure
        rig="PSXRig_lizard", body="lz_spearman_body",
        meshes=["lz_spearman_snout", "lz_spearman_tail", "lz_spearman_spear"],
        weapons={"lz_spearman_spear": 2.25, "lz_spearman_pavise": 1.05}, pavise=True,
        note="SEC.3.4 t2, and it is the SHIPPED, SIGNED figure.  Variant a is not "
             "rebuilt by this pass: its body, rig, weapons and its five armour "
             "objects are left exactly as Caleb has them.",
        variants=[
            dict(letter="a", name="lizardman_spearman", shipped=True,
                 pieces=[], recut=[],
                 look="THE SHIPPED LOOK: crocodile-hide scale vest, plaited fibre "
                      "belt, two bone bracers, open bone circlet, tall bitumen "
                      "pavise with a bone-bound rim."),
            dict(letter="b", name="lizardman_spearman_b",
                 pieces=[("t2_scale_vest", ["arm_scale", "arm_bone_tooth"], "scale_vest_hem"),
                         ("t2_fiber_belt", ["arm_fiber"], None),
                         ("t2_bone_bracer_r", ["arm_bone_tooth"], None),
                         ("t3_bone_plates", ["arm_bone_tooth"], None)],
                 recut=[("jaw_fillet", "mixamorig:Head")],
                 look="RIBS OVER THE QUILT: the calf ribcage plate laced on top of "
                      "the vest, the vest itself given a tooth-set hem, one bracer "
                      "lost and the circlet swapped for the drake-jaw fillet."),
            dict(letter="c", name="lizardman_spearman_c",
                 pieces=[("t2_scale_vest", ["arm_scale", "arm_bone_tooth"], "scale_vest_hem"),
                         ("t2_fiber_belt", ["arm_fiber"], None),
                         ("t2_bone_bracer_l", ["arm_bone_tooth"], None),
                         ("t2_bone_bracer_r", ["arm_bone_tooth"], None),
                         ("t3_bone_pauldron_l", ["arm_shell"], "shell_scute_l")],
                 recut=[("tooth_fillet", "mixamorig:Head"),
                        ("tooth_tasset", "mixamorig:Hips")],
                 look="SHELL AND TEETH: a turtle scute on the left shoulder and a "
                      "tooth-hung hide tasset at the front of the hips.  Both "
                      "bracers kept, so b and c are asymmetric in opposite "
                      "directions."),
        ]),
    dict(
        rung="t3", unit="lizard_sunscale_vanguard", title="Sunscale Vanguard",
        prefix="lz_sunscale", x_offset=5.9, strip="sunscale",
        rig="PSXRig_sunscale", body="lz_sunscale_body",
        meshes=["lz_sunscale_snout", "lz_sunscale_tail", "lz_sunscale_spear"],
        weapons={"lz_sunscale_spear": 2.25, "lz_sunscale_pavise": 1.05}, pavise=True,
        pavise_boss=True,
        note="SEC.3.4 t3 and the 8/24 decree's 'iron is a rank': bog-iron scale over "
             "the quilt, a crocodile-hide skirt and an iron sun-disc brow-band. "
             "The ladder STOPS here -- lighter than the human's t5 by decree.",
        variants=[
            dict(letter="a", name="lizard_sunscale_vanguard",
                 pieces=[("t3_fiber_belt", ["arm_fiber"], None),
                         ("t3_hip_wrap", ["arm_scale"], "hide_skirt"),
                         ("t3_bone_bracer_l", ["arm_bone_tooth"], None),
                         ("t3_bone_bracer_r", ["arm_bone_tooth"], None),
                         ("t3_bone_pauldron_l", ["arm_shell"], "shell_scute_l"),
                         ("t3_bone_pauldron_r", ["arm_shell"], "shell_scute_r")],
                 recut=[("bog_scale", "mixamorig:Spine1"),
                        ("sun_browband", "mixamorig:Head")],
                 look="THE RANK, PLAIN: iron scale with a tooth hem, two turtle "
                      "scutes, the hide skirt, and the sun-disc.  Symmetric, "
                      "because the officer of the block should be the tidiest."),
            dict(letter="b", name="lizard_sunscale_vanguard_b",
                 pieces=[("t3_fiber_belt", ["arm_fiber"], None),
                         ("t3_hip_wrap", ["arm_scale"], "hide_skirt"),
                         ("t3_bone_bracer_r", ["arm_bone_tooth"], None),
                         ("t3_bone_pauldron_r", ["arm_shell"], "shell_scute_r")],
                 recut=[("bog_scale", "mixamorig:Spine1"),
                        ("sun_browband", "mixamorig:Head"),
                        ("plastron_gorget", "mixamorig:Neck"),
                        ("skull_poleyn_l", "mixamorig:LeftUpLeg"),
                        ("skull_poleyn_r", "mixamorig:RightUpLeg")],
                 look="THE HUNTER WHO ROSE: a turtle-plastron throat plate and a "
                      "pair of deer skulls over the knees, paid for by giving up "
                      "the left scute and the left bracer.  The knees are the only "
                      "place in the whole ladder anything sits below the ribs."),
            dict(letter="c", name="lizard_sunscale_vanguard_c",
                 pieces=[("t3_fiber_belt", ["arm_fiber"], None),
                         ("t3_hip_wrap", ["arm_scale"], "hide_skirt"),
                         ("t3_bone_bracer_l", ["arm_bone_tooth"], None),
                         ("t3_bone_bracer_r", ["arm_bone_tooth"], None),
                         ("t3_bone_pauldron_l", ["arm_shell"], "shell_scute_l")],
                 recut=[("bog_scale", "mixamorig:Spine1"),
                        ("sun_browband", "mixamorig:Head"),
                        ("shell_backboard", "mixamorig:Spine1"),
                        ("skull_poleyn_r", "mixamorig:RightUpLeg")],
                 look="THE BACKBOARD: a split turtle carapace standing above the "
                      "shoulders -- the single loudest silhouette in the race and "
                      "the re-cut that replaces the banned feather cape.  One "
                      "scute, one knee skull."),
        ]),
]

#: keys copied VERBATIM from the base config so a rung cannot drift from the
#: signed one it was derived from.
CARRY = ("material", "sheet", "bones", "armature_scale", "xspan_preserved",
         "skeletal_torso", "luminance_ref", "exports_glb", "anim", "anim_note")


def base_config():
    with open(os.path.join(CFG_DIR, "5_lizardman_spearman.json")) as f:
        return json.load(f)


def _armour_block(rung, v):
    blk = {"race": "lizard", "tier": int(rung["rung"][1]), "prefix": _prefix(rung, v),
           "pieces": [p for p, _m, _o in v["pieces"]]}
    if v["pieces"]:
        blk["materials"] = {p.split("_", 1)[1]: m for p, m, _o in v["pieces"]}
        ops = {p.split("_", 1)[1]: ARMOUR_OPS[o] for p, _m, o in v["pieces"] if o}
        if ops:
            blk["ops"] = ops
    return blk


def _prefix(rung, v):
    return rung["prefix"] if v["letter"] == "a" else "%s_%s" % (rung["prefix"], v["letter"])


def config_for(rung, v):
    """One configuration, as data.  No Blender."""
    src = base_config()
    cfg = {"name": v["name"], "title": "%s -- %s" % (rung["title"], v["letter"].upper())}
    if v["letter"] != "a":
        cfg["variant_of"] = rung["unit"]
    cfg["blend"] = BLEND
    cfg["body"] = rung["body"]
    cfg["armature"] = rung["rig"]
    for k in CARRY:
        if k in src:
            cfg[k] = src[k]
    cfg["x_offset"] = rung["x_offset"]
    cfg["extra_meshes"] = list(rung["meshes"])
    cfg["weapons"] = dict(rung["weapons"])
    if rung["pavise"]:
        pav = [n for n in rung["weapons"] if n.endswith("_pavise")][0]
        g = dict(src["gear_import"][0])
        g["name"] = pav
        cfg["gear_import"] = [g]
        if v["letter"] == "a" and rung["unit"] != "lizardman_spearman":
            cfg["grip"] = {pav: {
                "bone": "mixamorig:LeftForeArm",
                "source": "lz_spearman_pavise, COPIED BIT-IDENTICALLY (full 4x4, "
                          "including the negative determinant -- rebuilding it from "
                          "loc+quat turns the board inside out)",
                "law": "grip_law rung 1: the rigs SHARE one armature datablock so the "
                       "rest bones are bit-identical, and the mesh is a copy of the "
                       "same mesh.  No grip is solved by this pass."}}
    elif "gear_import" in cfg:
        del cfg["gear_import"]
    cfg["armour"] = _armour_block(rung, v)
    if v["recut"]:
        cfg["recut"] = [dict(name=n, object="%s_%s" % (_prefix(rung, v), n), bone=b,
                             donor=RECUTS[n]["donor"],
                             materials=RECUTS[n]["materials"],
                             oversized=bool(RECUTS[n].get("oversized")),
                             ops=RECUTS[n]["ops"],
                             harvested_from=RECUTS[n]["harvest"],
                             why=RECUTS[n]["why"])
                        for n, b in v["recut"]]
        cfg["recut_law"] = (
            "RE-CUT, not imported.  Each piece is a library GLB duplicated and then "
            "EDITED IN ITS OWN VERTEX COORDINATES (no primitive is created -- the "
            "2026-08-04 no-procedural-geometry ruling), and no op changes topology, so "
            "the library's tri count still convicts a drifted re-cut.  The banned "
            "lizard stock (jade_*, golden_*, plume_*) is used ONLY as donor geometry "
            "and never as a shipped name, material or register: research SEC.3.6 fences "
            "off gold, jade/turquoise and feathers outright.  Gated by "
            "tools/blender/units/verify_lizard_ladder.py.")
    if v.get("shipped"):
        cfg["shipped"] = True
    cfg["look"] = v["look"]
    cfg["notes"] = (
        "%s rung %s, look '%s'.  Caleb 2026-08-24: \"lizard men have boney scaley "
        "armor they make from other dead animals\" and \"make variants of each type of "
        "unit ... so its not visually too boring\".  %s  Built by "
        "tools/blender/units/build_lizard_ladder.py; NEVER by build_unit.py -- build."
        % (rung["title"], rung["rung"], v["letter"], rung["note"]))
    return cfg


def rows():
    out = []
    for rung in RUNGS:
        for v in rung["variants"]:
            out.append((rung, v, config_for(rung, v)))
    return out


def main():
    write = "--write" in sys.argv
    n = FIRST_CFG_NO
    print("%-34s %-4s %-16s %-7s %-6s %s"
          % ("config", "rung", "prefix", "lib", "recut", "file"))
    for rung, v, cfg in rows():
        if v.get("shipped"):
            print("%-34s %-4s %-16s %-7s %-6s %s"
                  % (v["name"], rung["rung"], rung["prefix"], "-", "-",
                     "5_lizardman_spearman.json  (SHIPPED, not rewritten)"))
            continue
        fn = "%d_%s.json" % (n, v["name"])
        n += 1
        if write:
            with open(os.path.join(CFG_DIR, fn), "w") as f:
                json.dump(cfg, f, indent=1)
        print("%-34s %-4s %-16s %-7d %-6d %s"
              % (v["name"], rung["rung"], _prefix(rung, v), len(v["pieces"]),
                 len(v["recut"]), fn))
    print("%d configurations (%d written)"
          % (len(rows()), sum(1 for _r, v, _c in rows() if not v.get("shipped"))))


if __name__ == "__main__":
    main()
