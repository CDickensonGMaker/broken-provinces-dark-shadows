"""THE EXPORT TARGET TABLE -- one row per shipped GLB, with its provenance.

`export_glb.py` used to carry the five human rows inline.  The full-race wave is
67 more, and every row involves a JUDGEMENT (which regiment id wears this config,
at which tier), so the table lives here with the source of each decision written
next to it and nothing derived by name-sniffing at runtime.

WHERE EVERY unit_id AND TIER COMES FROM
---------------------------------------
`production/war_room/synthesis.md` section II is the roster of record and the
`GLB_EXPORT_HANDOFF` points at it by name for display names.  Its per-race tables
tag each regiment REAL/IOU and, where the art is a ladder rung, say WHICH rung:

    skelwar     "REAL (t1 Risen / t2 Barrow-Sworn skins)"
    barrowward  "REAL"                       -> t3, its born tier
    bandit      "REAL (skeleton t1 body)"    -> configs 68/69  [SEE THE RULING BELOW]
    gloamgob    "REAL (goblin t1-t3)"        orc_reavers "REAL (orc t1-t2)"
    bruisers    "REAL"  -> orc t3            ironback    "REAL (orc t4-t5)"
    gobguard    "REAL (goblin t4-t5)"
    misthunter/dreadfen_spears/sunscale      "REAL" -> lizard t1 / t2 / t3
    tegnar_footband "REAL (t1-t3 foot bodies shipped tonight)"

The a/b/c letters come from `undead_ladder.py`, `horde_tier_ladder.py`,
`lizard_ladder.py` and `production/tegnar_tier_manifest.json`, which also record
that **`4_orc_bruiser.json` IS orc t3a and `34_goblin_spearman.json` IS goblin
t4a** (`horde_tier_ladder.py:77`: "orc t3a and goblin t4a are Caleb's own") --
that is why those two rungs have no `_t3a`/`_t4a` config file of their own.

TIER CEILINGS ARE HARD, AND THE ENGINE DERIVES THEM FROM THIS TABLE.
`unit_model_resolver.resolve_leader` takes a unit's art cap to be the HIGHEST
TIER PRESENT in the manifest, so a row above a regiment's
`equipment_tier_cap` silently promotes its leaders into an illegal tier.  Every
row below was checked against the `.tres` cap; `check_caps()` re-checks it from
the resource files at run time so the table cannot drift away from the roster.

DELIBERATE OMISSIONS -- each is a blueprint or a comparison figure, not a unit:
  * `1_human_spearman`   the human blueprint (no armour).
  * `2_undead_skeleton`  the SIGNED base skeleton, no armour block at all; the
                         t1/t2 rungs are `variant_of` it and are the shipping art.
                         Same status as the human blueprint.
  * `3_undead_revenant`  CUT by Caleb 2026-08-18, fossiled.
  * `12_human_spearman_armoured` the with/without comparison figure -- except it
                         is also the only human wearing t2, which is why
                         `export_glb.py` already ships it AS `spearman_t2`.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
REG_DIR = os.path.join(ROOT, "battle_system", "data", "regiments")
TEGNAR_TIERS = os.path.join(ROOT, "production", "tegnar_tier_manifest.json")

#: manifest `race` == the `.tres` `faction` string, because
#: `UnitModelResolver.race_delivered(race)` is called with a faction id.  Orc and
#: goblin are both faction "horde" (the synthesis calls their per-row race
#: "orc"/"goblin", which is a roster field, not a manifest one).
RACE_DIR = {"human": "human", "undead": "undead", "horde": "horde",
            "lizardman": "lizardman", "tegnar": "tegnar"}

UNDEAD_BLEND = "assets/models/units/undead_army/undead_army_units.blend"
LIZARD_BLEND = "assets/models/units/lizardmen/lizardmen_units.blend"
ORC_BLEND = "assets/models/units/horde/horde_units.blend"
GOBLIN_BLEND = "assets/models/units/horde/goblin_units.blend"
TEGNAR_BLEND = "assets/models/units/tegnar/tegnar_units.blend"


def tres_caps():
    """`unit_id -> (equipment_tier, equipment_tier_cap, faction)` read straight
    off the regiment resources.  Text-parsed on purpose: this runs inside Blender,
    with no Godot available, and the fields are plain scalars.

    DEFINED BEFORE THE TABLE because the table READS IT: whether a Tegnar t3 row
    is withheld is `tier > cap`, resolved at import time, not a typed constant."""
    out = {}
    for f in sorted(os.listdir(REG_DIR)):
        if not f.endswith("_regiment.tres"):
            continue
        uid = f[: -len("_regiment.tres")]
        txt = open(os.path.join(REG_DIR, f), encoding="utf-8", errors="replace").read()

        def g(k, default=None):
            m = re.search(r"^%s\s*=\s*(.+)$" % re.escape(k), txt, re.M)
            return m.group(1).strip().strip('"') if m else default

        out[uid] = dict(tier=int(g("equipment_tier", "0")),
                        cap=int(g("equipment_tier_cap", "0")),
                        faction=g("faction", ""))
    return out


def _foot(unit_id, tier, variant, race, config, vat, display, note=""):
    key = "%s_t%d%s" % (unit_id, tier, ("_" + variant) if variant else "")
    return dict(key=key, race=race, unit_id=unit_id, tier=tier, variant=variant,
                display=display, config=config, mount=False, vat=vat, note=note)


def _cav(unit_id, tier, variant, race, blend, rider_arm, mount_arm, vat, display,
         config=None, note=""):
    """A merged rider+mount row.  `config` is only used for the atlas/report name
    if given; the object set is read from the BLEND (the race cavalry blends hold
    exactly the rider and the mount and nothing else, measured 2026-08-25), which
    is why these rows do not name a unit config: the foot config's object list is
    a different figure (the undead rider wears no armour, the drake rider drops
    the pavise on one of the two blends)."""
    key = "%s_t%d%s" % (unit_id, tier, ("_" + variant) if variant else "")
    return dict(key=key, race=race, unit_id=unit_id, tier=tier, variant=variant,
                display=display, config=config, mount=True, vat=vat, blend=blend,
                rider_armature=rider_arm, mount_armature=mount_arm,
                auto_parts=True, note=note)


# --------------------------------------------------------------- the table ---

HUMAN = [
    dict(key="spearman_t2", race="human", unit_id="spearman", tier=2, variant="",
         display="Spearmen", config="12_human_spearman_armoured.json",
         mount=False, vat="human"),
    dict(key="swordsman_t3", race="human", unit_id="swordsman", tier=3, variant="",
         display="Freebooters", config="6_human_swordsman.json",
         mount=False, vat="human"),
    dict(key="sword_shield_t3", race="human", unit_id="sword_shield", tier=3,
         variant="", display="Shield Line", config="31_human_sword_shield_t3.json",
         mount=False, vat="human"),
    dict(key="archer_t2", race="human", unit_id="archer", tier=2, variant="",
         display="Archers", config="8_human_archer.json", mount=False, vat="human"),
    dict(key="knight_t4", race="human", unit_id="knight", tier=4, variant="",
         display="Crown Lances", config="13_human_knight.json",
         mount=True, vat="human_cavalry",
         blend="assets/models/units/human_empire/human_cavalry_knight_lance.blend",
         mount_armature="horse_rig", mount_meshes=["horse"]),
]

#: ADDED 2026-08-25 on the engine window's GO, model ids pinned by them.  Neither
#: id is a regiment id, so each names the regiment(s) whose `equipment_tier_cap`
#: BINDS it -- `check_caps` gates against the MINIMUM of those, because the
#: manifest's art cap is per MODEL and `resolve_leader` cannot tell two consumers
#: apart.
HUMAN_EXTRA = [
    # `xbow` "Provincial Crossbows", RANGED, born t1, caps t2 -- and
    # `tier_ladder.py:87` gives `human_crossbowman` exactly that ladder, so both
    # rungs that exist are legal and both ship.  Every clip its config names is
    # already in the baked `human` VAT (13/13 checked), so no re-bake.
    dict(key="crossbowman_t1", race="human", unit_id="crossbowman", tier=1,
         variant="", display="Provincial Crossbows",
         config="28_human_crossbowman_t1.json", mount=False, vat="human",
         cap_from=["xbow"]),
    dict(key="crossbowman_t2", race="human", unit_id="crossbowman", tier=2,
         variant="", display="Provincial Crossbows",
         config="9_human_crossbowman.json", mount=False, vat="human",
         cap_from=["xbow"]),
    # THE LIGHT HORSE, and the tier is a ruling worth reading twice.  The engine
    # window keys this model to `brdhrs` ("Road-Wardens", cap 2) AND shares it to
    # `keelers` ("Provincial Riders", cap 3) until a dedicated build exists.  The
    # manifest's art cap is a property of the MODEL, so emitting t3 would be legal
    # for keelers and an ILLEGAL PROMOTION for every Road-Warden leader on the
    # field.  Emitted at t2, the lower of the two, and keelers' one-tier shortfall
    # is published in `tier_coverage` with the other twelve.
    #
    # THE KIT IS RICHER THAN THE KEY.  `human_cavalry_provincial_swords.blend`
    # carries the t3 provincial mail (mail shirt, both pauldrons, both bracers,
    # belt, helm, sword) because it was built from `16_human_provincial_swords`.
    # Measured, not assumed; a dedicated t2 kit would reconcile the two.
    _cav("road_wardens", 2, "", "human",
         "assets/models/units/human_empire/human_cavalry_provincial_swords.blend",
         "PSXRig_provincial_swords", "horse_rig", "human_light_cavalry",
         "Road-Wardens",
         note="light horse; shared to `keelers` by the engine window"),
]
HUMAN_EXTRA[-1]["cap_from"] = ["brdhrs", "keelers"]
#: this blend predates the riding-pose wiring -- see `export_lib.cavalry_state_auto`
HUMAN_EXTRA[-1]["pose_mode"] = "apply"

UNDEAD = [
    _foot("skelwar", 1, "",  "undead", "34_undead_skeleton_t1.json", "undead", "Barrow-Sworn"),
    _foot("skelwar", 1, "b", "undead", "39_undead_skeleton_t1_b.json", "undead", "Barrow-Sworn"),
    _foot("skelwar", 1, "c", "undead", "40_undead_skeleton_t1_c.json", "undead", "Barrow-Sworn"),
    _foot("skelwar", 2, "",  "undead", "35_undead_skeleton_t2.json", "undead", "Barrow-Sworn"),
    _foot("skelwar", 2, "b", "undead", "41_undead_skeleton_t2_b.json", "undead", "Barrow-Sworn"),
    _foot("skelwar", 2, "c", "undead", "42_undead_skeleton_t2_c.json", "undead", "Barrow-Sworn"),
    _foot("barrowward", 3, "",  "undead", "36_undead_barrowward.json", "undead", "Pallbearers"),
    _foot("barrowward", 3, "b", "undead", "43_undead_barrowward_b.json", "undead", "Pallbearers"),
    _foot("barrowward", 3, "c", "undead", "44_undead_barrowward_c.json", "undead", "Pallbearers"),
    _foot("vespera_risen", 1, "",  "undead", "37_undead_vespera_risen.json", "undead",
          "Vespera's Freed"),
    _foot("vespera_risen", 1, "b", "undead", "45_undead_vespera_risen_b.json", "undead",
          "Vespera's Freed"),
    # VESPERA'S CEILING, ruled in synthesis II-a: "t2/2 -- her ceiling, ruled".
    # The Shrouded IS the t2 rung and is its own regiment id, so it is keyed at
    # t2 and there is no t3 anywhere in her wing.
    _foot("vespera_shrouded", 2, "",  "undead", "38_undead_vespera_shrouded.json",
          "undead", "The Shrouded"),
    _foot("vespera_shrouded", 2, "b", "undead", "46_undead_vespera_shrouded_b.json",
          "undead", "The Shrouded"),
    # THE 68/69 RULING (roster window, 2026-08-25, verbatim): "configs 68/69 emit
    # as undead_gibbet_risen_t1 and undead_gibbet_risen_t1_b (one manifest entry,
    # b folded as variant)".  NOTE FOR THE ENGINE WINDOW, flagged not silently
    # reconciled: synthesis II-a carries this unit under the regiment id `bandit`
    # ("Gibbet-Risen ... REAL (skeleton t1 body)") and there is no
    # `undead_gibbet_risen_regiment.tres`.  The ruling was followed to the letter;
    # `manifest_notes.json` publishes the conflict so one line settles it.
    _foot("undead_gibbet_risen", 1, "",  "undead", "68_undead_gibbet_risen.json",
          "undead", "Gibbet-Risen",
          note="roster id in synthesis II-a is `bandit`; emitted under the "
               "2026-08-25 ruling's id instead -- see manifest_notes.id_conflicts"),
    _foot("undead_gibbet_risen", 1, "b", "undead", "69_undead_gibbet_risen_b.json",
          "undead", "Gibbet-Risen",
          note="roster id in synthesis II-a is `bandit`"),
    _cav("graveknight", 2, "", "undead",
         "assets/models/units/undead_army/undead_cavalry_skeleton.blend",
         "PSXRig_skeleton", "undead_horse_rig", "undead_cavalry", "The Cortege"),
]

LIZARD = [
    _foot("misthunter", 1, "",  "lizardman", "60_lizard_mistfen_hunter.json",
          "lizardmen", "Mistfen Hunters"),
    _foot("misthunter", 1, "b", "lizardman", "61_lizard_mistfen_hunter_b.json",
          "lizardmen", "Mistfen Hunters"),
    _foot("misthunter", 1, "c", "lizardman", "62_lizard_mistfen_hunter_c.json",
          "lizardmen", "Mistfen Hunters"),
    # `5_lizardman_spearman.json` IS the t2 rung: lizard_ladder.py builds t1 and
    # t3 as new units around the SIGNED spearman, whose own armour block reads
    # `"tier": 2`.
    _foot("dreadfen_spears", 2, "",  "lizardman", "5_lizardman_spearman.json",
          "lizardmen", "Dreadfen Spears"),
    _foot("dreadfen_spears", 2, "b", "lizardman", "63_lizardman_spearman_b.json",
          "lizardmen", "Dreadfen Spears"),
    _foot("dreadfen_spears", 2, "c", "lizardman", "64_lizardman_spearman_c.json",
          "lizardmen", "Dreadfen Spears"),
    _foot("sunscale", 3, "",  "lizardman", "65_lizard_sunscale_vanguard.json",
          "lizardmen", "Sunscale Vanguard"),
    _foot("sunscale", 3, "b", "lizardman", "66_lizard_sunscale_vanguard_b.json",
          "lizardmen", "Sunscale Vanguard"),
    _foot("sunscale", 3, "c", "lizardman", "67_lizard_sunscale_vanguard_c.json",
          "lizardmen", "Sunscale Vanguard"),
    # TWO DRAKE BLENDS, ONE REGIMENT.  They differ by exactly one object (the
    # reed pavise on the rider's back) and share the merged rig bone-for-bone, so
    # they are the SAME unit's a/b looks and share one VAT.
    _cav("raptor_rider", 2, "", "lizardman",
         "assets/models/units/lizardmen/lizard_cavalry_drake.blend",
         "PSXRig_lizard", "drake_rig", "lizard_cavalry", "Fen-Drake Riders"),
    _cav("raptor_rider", 2, "b", "lizardman",
         "assets/models/units/lizardmen/lizard_cavalry_drake_spearonly.blend",
         "PSXRig_lizard", "drake_rig", "lizard_cavalry", "Fen-Drake Riders",
         note="the spear-only look: identical rig and mount, pavise removed"),
]

ORC = [
    _foot("orc_reavers", 1, "",  "horde", "40_orc_bruiser_t1a.json", "horde", "Gate-Breakers"),
    _foot("orc_reavers", 1, "b", "horde", "41_orc_bruiser_t1b.json", "horde", "Gate-Breakers"),
    _foot("orc_reavers", 2, "",  "horde", "42_orc_bruiser_t2a.json", "horde", "Gate-Breakers"),
    _foot("orc_reavers", 2, "b", "horde", "43_orc_bruiser_t2b.json", "horde", "Gate-Breakers"),
    _foot("orc_reavers", 2, "c", "horde", "44_orc_bruiser_t2c.json", "horde", "Gate-Breakers"),
    _foot("bruisers", 3, "",  "horde", "4_orc_bruiser.json", "horde", "Span-Holders",
          note="orc t3a is Caleb's own signed figure (horde_tier_ladder.py:77)"),
    _foot("bruisers", 3, "b", "horde", "45_orc_bruiser_t3b.json", "horde", "Span-Holders"),
    _foot("bruisers", 3, "c", "horde", "46_orc_bruiser_t3c.json", "horde", "Span-Holders"),
    _foot("ironback", 4, "",  "horde", "47_orc_bruiser_t4a.json", "horde", "Forge-Hold Orcs"),
    _foot("ironback", 4, "b", "horde", "48_orc_bruiser_t4b.json", "horde", "Forge-Hold Orcs"),
    _foot("ironback", 4, "c", "horde", "49_orc_bruiser_t4c.json", "horde", "Forge-Hold Orcs"),
    _foot("ironback", 5, "",  "horde", "50_orc_bruiser_t5a.json", "horde", "Forge-Hold Orcs"),
    _foot("ironback", 5, "b", "horde", "51_orc_bruiser_t5b.json", "horde", "Forge-Hold Orcs"),
    _foot("ironback", 5, "c", "horde", "52_orc_bruiser_t5c.json", "horde", "Forge-Hold Orcs"),
    _cav("tusker", 3, "", "horde",
         "assets/models/units/horde/horde_cavalry_boar.blend",
         "PSXRig_orc", "boar_rig", "horde_cavalry", "Tusker Riders"),
]

GOBLIN = [
    _foot("gloamgob", 1, "",  "horde", "53_goblin_spearman_t1a.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 1, "b", "horde", "54_goblin_spearman_t1b.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 2, "",  "horde", "55_goblin_spearman_t2a.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 2, "b", "horde", "56_goblin_spearman_t2b.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 2, "c", "horde", "57_goblin_spearman_t2c.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 3, "",  "horde", "58_goblin_spearman_t3a.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 3, "b", "horde", "59_goblin_spearman_t3b.json", "goblin", "Gloamwood Goblins"),
    _foot("gloamgob", 3, "c", "horde", "60_goblin_spearman_t3c.json", "goblin", "Gloamwood Goblins"),
    _foot("gobguard", 4, "",  "horde", "34_goblin_spearman.json", "goblin", "Devourer's Guard",
          note="goblin t4a is Caleb's own signed figure (horde_tier_ladder.py:77)"),
    _foot("gobguard", 4, "b", "horde", "61_goblin_spearman_t4b.json", "goblin", "Devourer's Guard"),
    _foot("gobguard", 4, "c", "horde", "62_goblin_spearman_t4c.json", "goblin", "Devourer's Guard"),
    _foot("gobguard", 5, "",  "horde", "63_goblin_spearman_t5a.json", "goblin", "Devourer's Guard"),
    _foot("gobguard", 5, "b", "horde", "64_goblin_spearman_t5b.json", "goblin", "Devourer's Guard"),
    _foot("gobguard", 5, "c", "horde", "65_goblin_spearman_t5c.json", "goblin", "Devourer's Guard"),
    _cav("wolfride", 2, "", "horde",
         "assets/models/units/horde/goblin_cavalry_wolf.blend",
         "PSXRig_goblin", "dire_wolf_rig", "goblin_cavalry", "Gloamwood Riders"),
]


def _tegnar_rows():
    """Tegnar's ladder lives in `production/tegnar_tier_manifest.json`, not in
    nine config files: one config (`34_tegnar_umen_rider.json`) plus a per-rung
    OBJECT SET.  Each row therefore carries `objects`, and the exporter builds a
    synthetic config from the base one with that object list substituted.  No
    config file is written.

    WHETHER t3 REACHES THE MANIFEST IS READ OFF THE REGIMENT RESOURCE, never
    typed here.  On 2026-08-25 `tegnar_footband_regiment.tres` capped at 2 while
    synthesis II-d's footband row said "t1-t3 foot bodies shipped tonight" and its
    own header said "cap 3 everywhere" -- the decree disagreed with itself.  The
    three t3 GLBs therefore shipped to disk and were held OUT of `manifest.json`,
    because `resolve_leader` derives a unit's art cap from manifest presence and
    admitting t3 would have promoted his leaders into a tier the balance data
    forbade.  The engine window then raised the cap to 3, and admitting them cost
    a manifest re-emit and no export at all.

    THE FLAG IS DERIVED, AND THAT IS THE POINT: `withhold = tier > cap`, read from
    the `.tres` at run time.  A hardcoded `tier > 2` would have had to be
    remembered and hand-edited, and the next cap change in either direction would
    have quietly done the wrong thing."""
    man = json.load(open(TEGNAR_TIERS))
    names = {"t1": "Tegnar Outriders (foot)", "t2": "The Foot-Band",
             "t3": "Standard-Sworn (foot kit)"}
    cap = tres_caps().get("tegnar_footband", {}).get("cap", 0)
    rows = []
    for set_key in sorted(man["sets"]):
        tier = int(set_key[1])
        letter = set_key[2:]
        variant = "" if letter == "a" else letter
        withheld = tier > cap
        rows.append(dict(
            key="tegnar_footband_t%d%s" % (tier, ("_" + variant) if variant else ""),
            race="tegnar", unit_id="tegnar_footband", tier=tier, variant=variant,
            display=names["t%d" % tier], config="34_tegnar_umen_rider.json",
            mount=False, vat="tegnar", objects=list(man["sets"][set_key]["objects"]),
            tegnar_set=set_key,
            withhold_from_manifest=withheld,
            note=("tier set %s of production/tegnar_tier_manifest.json" % set_key
                  + ("; WITHHELD from manifest: tegnar_footband_regiment.tres "
                     "caps at t%d" % cap if withheld else ""))))
    rows.append(_cav("tegnar_tugan", 2, "", "tegnar",
                     "assets/models/units/tegnar/tegnar_cavalry_umen_rider.blend",
                     "PSXRig_tegnar", "tg_heavy_horse_rig", "tegnar_cavalry",
                     "Tugan Riders"))
    return rows


TARGETS = HUMAN + HUMAN_EXTRA + UNDEAD + LIZARD + ORC + GOBLIN + _tegnar_rows()

#: rows that ship a GLB but are deliberately kept out of `manifest.json`.
WITHHELD = [t["key"] for t in TARGETS if t.get("withhold_from_manifest")]


# ------------------------------------------------------------ the cap gate ---

#: unit_ids this table emits that have NO `<id>_regiment.tres`, each with the
#: reason it is nonetheless correct to emit.  KNOWN, not discovered at run time --
#: an id that goes unmatched WITHOUT a line here is a defect and `check_caps`
#: reports it as one.
#:
#: The human five are a PRE-EXISTING state of the shipped delivery, found by this
#: gate on 2026-08-25 and not created by it: `manifest.json` has carried
#: `spearman/swordsman/sword_shield/archer/knight` since the first wave and the
#: roster's own ids for those regiments are `vale9th`/`grtsword`/`empsword`/
#: `xbow`/`knights`.  `UnitModelResolver.resolve("knights", 4)` therefore returns
#: "" today.  Reported, not silently re-keyed -- re-keying them would break a
#: delivery the engine has already byte-proven.
UNMATCHED_IDS = {
    "spearman": "human wave 1 model id; roster id is `vale9th`/`halberdiers` (see manifest_notes.id_conflicts)",
    "swordsman": "human wave 1 model id; roster id is `grtsword`/`empsword`",
    "sword_shield": "human wave 1 model id; roster id is `keelers`/`hammers`",
    "archer": "human wave 1 model id; roster id is `xbow`/`mercxbow`",
    "knight": "human wave 1 model id; roster id is `knights`",
    "undead_gibbet_risen": ("roster window ruling 2026-08-25, verbatim: configs 68/69 "
                            "emit as undead_gibbet_risen_t1[_b].  synthesis II-a carries "
                            "the same unit as `bandit` (t1/1)."),
    "crossbowman": ("engine window 2026-08-25, id pinned by them; the regiment is "
                    "`xbow` (Provincial Crossbows, t1/2) and its cap BINDS -- see "
                    "cap_binds_via."),
    "road_wardens": ("engine window 2026-08-25, id pinned by them; keyed to `brdhrs` "
                     "(Road-Wardens, t2/2) and SHARED to `keelers` (Provincial "
                     "Riders, t2/3) until a dedicated build exists.  Both caps bind "
                     "and the LOWER wins -- see cap_binds_via."),
}


def check_caps(targets=None):
    """Every emitted tier must be <= the regiment's `equipment_tier_cap`, and the
    manifest race must equal the regiment's faction.

    Returns (rows, violations, unmatched).  `violations` is the hard gate.
    `unmatched` is a unit_id with no regiment resource: expected only for the ids
    listed in `UNMATCHED_IDS`, a hard gate for anything else."""
    targets = targets if targets is not None else TARGETS
    caps = tres_caps()
    rows, violations, unmatched = [], [], []
    seen = {}
    for t in targets:
        if t.get("withhold_from_manifest"):
            continue
        seen.setdefault(t["unit_id"], []).append(t["tier"])
    binds = {}
    for t in targets:
        if t.get("cap_from"):
            binds.setdefault(t["unit_id"], set()).update(t["cap_from"])
    for uid, tiers in sorted(seen.items()):
        rec = caps.get(uid)
        hi = max(tiers)
        if rec is None:
            known = uid in UNMATCHED_IDS
            unmatched.append(uid)
            if not known:
                rows.append((uid, hi, None, None,
                             "NO REGIMENT RESOURCE -- UNEXPECTED"))
                violations.append(uid)
                continue
            # A MODEL ID CAN STILL HAVE A CEILING: it is the lowest cap among the
            # regiments that consume it, because the manifest's art cap is a
            # property of the model and `resolve_leader` cannot tell two
            # consumers apart.
            via = sorted(binds.get(uid, ()))
            have = [caps[r]["cap"] for r in via if r in caps]
            if not have:
                rows.append((uid, hi, None, None, "no regiment resource (KNOWN)"))
                continue
            cap = min(have)
            ok = hi <= cap
            rows.append((uid, hi, cap, "via " + "/".join(via),
                         "ok (borrowed ceiling)" if ok else "CAP VIOLATION"))
            if not ok:
                violations.append(uid)
            continue
        race = [t["race"] for t in targets if t["unit_id"] == uid][0]
        ok = hi <= rec["cap"] and race == rec["faction"]
        rows.append((uid, hi, rec["cap"], rec["faction"],
                     "ok" if ok else "CAP/FACTION VIOLATION"))
        if not ok:
            violations.append(uid)
    return rows, violations, unmatched


def coverage(targets=None):
    """Delivered art top tier vs the regiment's balance cap, per unit.  Published
    informationally: where `delivered < cap`, a refitted regiment resolves to ""
    and the resolver falls back to a sprite path that no longer exists."""
    targets = targets if targets is not None else TARGETS
    caps = tres_caps()
    out = {}
    for t in targets:
        if t.get("withhold_from_manifest"):
            continue
        d = out.setdefault(t["unit_id"], dict(delivered_tiers=set()))
        d["delivered_tiers"].add(t["tier"])
    binds = {}
    for t in targets:
        if t.get("cap_from"):
            binds.setdefault(t["unit_id"], set()).update(t["cap_from"])
    for uid, d in out.items():
        rec = caps.get(uid, {})
        d["delivered_tiers"] = sorted(d["delivered_tiers"])
        d["delivered_max"] = max(d["delivered_tiers"])
        d["balance_tier"] = rec.get("tier")
        d["balance_cap"] = rec.get("cap")
        if not rec and binds.get(uid):
            via = sorted(binds[uid])
            d["cap_binds_via"] = {r: caps[r]["cap"] for r in via if r in caps}
            d["balance_cap"] = (min(d["cap_binds_via"].values())
                                if d["cap_binds_via"] else None)
            d["consumers_above_delivered"] = sorted(
                r for r, c in d["cap_binds_via"].items() if c > d["delivered_max"])
        d["gap"] = (d["balance_cap"] or 0) - d["delivered_max"]
    return out


if __name__ == "__main__":
    print("%d targets, %d withheld" % (len(TARGETS), len(WITHHELD)))
    by_race = {}
    for t in TARGETS:
        by_race.setdefault(t["race"], []).append(t)
    for r, ts in sorted(by_race.items()):
        print("  %-10s %3d (%d mounted)" % (r, len(ts), sum(1 for t in ts if t["mount"])))
    rows, violations, unmatched = check_caps()
    print("\n%-22s %-4s %-4s %-10s %s" % ("unit_id", "hi", "cap", "faction", ""))
    for r in rows:
        print("%-22s %-4s %-4s %-10s %s" % r)
    print("\nCAP GATE: %s" % ("PASS" if not violations else "FAIL %s" % violations))
    print("unmatched ids (all must be in UNMATCHED_IDS): %s" % unmatched)
    print("\ncoverage gaps (delivered art below the balance cap):")
    for uid, d in sorted(coverage().items()):
        if d["gap"] and d["gap"] > 0:
            print("  %-22s delivered t%d, cap t%s" % (uid, d["delivered_max"], d["balance_cap"]))
