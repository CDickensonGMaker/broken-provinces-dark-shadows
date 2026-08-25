"""THE PER-RACE ARMY LIBRARY ROSTER -- one row per figure that must be in a
library blend, with the source it comes from.

Caleb, 2026-08-24, verbatim: *"once we get all the races and unit teirs made up
we should save them as their own indidual army libraries in blender"*.

This module is PLAIN CPYTHON -- no `bpy` -- so the roster can be listed, diffed
and gated from a shell without launching Blender, exactly like
`gen_horde_tier_configs.py` and `export_targets.py`.

WHY THE ROSTER IS THE CONFIG DIRECTORY AND NOT `export_targets.TARGETS`
----------------------------------------------------------------------
`export_targets.py` is the SHIPPING table: 72 rows, and it deliberately omits
blueprints, comparison figures and the fossiled revenant, because a manifest row
promotes a regiment's art tier.  A LIBRARY is the opposite instrument -- it is
Caleb's browsing medium for a race, so it must hold everything that was BUILT,
including the blueprint every other race was derived from and the figures the
shipping manifest withholds.  So the roster is:

  * every `tools/blender/units/configs/*.json` whose `blend` belongs to the race
    (84 configs across the five races, cross-checked against `export_targets`);
  * Tegnar's nine tier sets from `production/tegnar_tier_manifest.json`, which is
    where its ladder lives instead of in nine config files (export_targets.py:228);
  * every cavalry blend for the race -- rider + mount assemblies, object set read
    off the blend (export_lib.cavalry_state_auto's rule, and the reason is
    recorded there: a race rider's object set is NOT his foot config's).

CROSS-CHECK, not duplication: `check_against_export_targets()` proves every
shipping row has a library figure.  A shipping row with no library figure is a
hard gate failure; a library figure with no shipping row is expected and is
listed with its reason.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CONFIG_DIR = os.path.join(HERE, "configs")
TEGNAR_TIERS = os.path.join(ROOT, "production", "tegnar_tier_manifest.json")

#: library race  <-  the config `blend` field.  `group` is the sub-army inside a
#: library: the horde is ONE library holding orc AND goblin (Caleb's brief), and
#: those two are separate ladders that must not be mixed in the outliner.
BLEND_RACE = {
    "assets/models/units/human_empire/human_empire_units.blend": ("human_empire", "human"),
    "assets/models/units/undead_army/undead_army_units.blend": ("undead", "undead"),
    "assets/models/units/horde/horde_units.blend": ("horde", "orc"),
    "assets/models/units/horde/goblin_units.blend": ("horde", "goblin"),
    "assets/models/units/lizardmen/lizardmen_units.blend": ("lizardmen", "lizard"),
    "assets/models/units/tegnar/tegnar_units.blend": ("tegnar", "tegnar"),
}

RACES = ("human_empire", "undead", "horde", "lizardmen", "tegnar")

LIBRARY_DIR = "assets/models/units/libraries"


def library_path(race):
    return os.path.join(ROOT, LIBRARY_DIR.replace("/", os.sep),
                        "%s_army_library.blend" % race)


#: (race, group, blend, rider armature, mount armature).  The mount rig's stem is
#: derived from its object name and is what disambiguates the generic `Idle` /
#: `Walk` / `Run` / `Charge` / `Death` / `WalkSlow` clips every mount blend
#: carries under the SAME name -- see `mount_clip_prefix`.
CAVALRY = [
    # --- human: nine assemblies, one per weapon look.  export_targets ships only
    #     the lance (knight_t4); the other eight are built art and belong in the
    #     library.
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_lance.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_lance_charge.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_spear.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_spear_charge.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_arming_sword.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_knight_horseman_axe.blend",
     "PSXRig_knight", "horse_rig", "human_cavalry_knight"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_archer.blend",
     "PSXRig_archer", "horse_rig", "human_cavalry_archer"),
    ("human_empire", "human", "assets/models/units/human_empire/human_cavalry_provincial_swords.blend",
     "PSXRig_provincial_swords", "horse_rig", "human_cavalry_provincial_swords"),
    # --- one per race for the other four
    ("undead", "undead", "assets/models/units/undead_army/undead_cavalry_skeleton.blend",
     "PSXRig_skeleton", "undead_horse_rig", "undead_cavalry_skeleton"),
    ("horde", "orc", "assets/models/units/horde/horde_cavalry_boar.blend",
     "PSXRig_orc", "boar_rig", "horde_cavalry_boar"),
    ("horde", "goblin", "assets/models/units/horde/goblin_cavalry_wolf.blend",
     "PSXRig_goblin", "dire_wolf_rig", "goblin_cavalry_wolf"),
    ("lizardmen", "lizard", "assets/models/units/lizardmen/lizard_cavalry_drake.blend",
     "PSXRig_lizard", "drake_rig", "lizard_cavalry_drake"),
    ("lizardmen", "lizard", "assets/models/units/lizardmen/lizard_cavalry_drake_spearonly.blend",
     "PSXRig_lizard", "drake_rig", "lizard_cavalry_drake"),
    ("tegnar", "tegnar", "assets/models/units/tegnar/tegnar_cavalry_umen_rider.blend",
     "PSXRig_tegnar", "tg_heavy_horse_rig", "tegnar_cavalry_umen_rider"),
]

#: The human cavalry riders' seated pose was WIPED in the sources on 2026-08-22
#: and `export_lib.apply_riding_pose` puts it back on the export copy (its
#: docstring carries the evidence).  The library does the same thing for the same
#: reason -- a library that disagrees with the shipped GLB is worse than useless --
#: and the repair is measured and published, never silent.  The five RACE cavalry
#: blends hold the pose and are CHECKED ONLY.
RIDING_POSE_REPAIR_BLENDS = tuple(
    b for _r, _g, b, _ra, _ma, _u in CAVALRY if "human_cavalry" in b)

#: Mount blends whose clips are named `Idle` / `Walk` / ... with no prefix.  Two
#: mounts in one library (orc boar + goblin wolf) would collide, so every mount
#: clip is prefixed with its rig stem on the way in.  The undead source already
#: does exactly this (`undead_Idle`), which is why this is the project's own
#: convention and not an invention.
GENERIC_MOUNT_CLIPS = ("Idle", "Walk", "WalkSlow", "Run", "Charge", "Death")


def mount_clip_prefix(mount_armature):
    """`boar_rig` -> `boar`, `tg_heavy_horse_rig` -> `tg_heavy_horse`."""
    return mount_armature[:-4] if mount_armature.endswith("_rig") else mount_armature


#: A figure that is in the library but deliberately NOT in `export_targets`, with
#: the reason.  Anything not listed here and not shipping is reported as a
#: surprise rather than waved through.
NON_SHIPPING_REASON = {
    "human_spearman": "the human blueprint -- every other race's body is synced to its UVs",
    "undead_skeleton": "the SIGNED base skeleton; the t1/t2 rungs are variant_of it",
    "undead_revenant_CUT": "FOSSIL -- cut by Caleb 2026-08-18; kept in _fossils/, never in units/",
    "human_siege_crew": "crew figure for the siege engines, not a regiment",
    "human_lord_warden": "named character / leader figure",
    "human_hired_captain": "named character / leader figure",
}

#: `undead_revenant_CUT` is the only figure that goes in `_fossils/`.
FOSSILS = ("undead_revenant_CUT",)

#: FOUND BY THIS GATE, 2026-08-25, and it is the reason the gate prints an
#: "unexplained" list instead of a boolean: **eighteen human foot configs are
#: BUILT ART THAT NOTHING SHIPS.**  `export_targets.HUMAN` still holds the five
#: wave-1 rows it was written with (spearman_t2, swordsman_t3, sword_shield_t3,
#: archer_t2, knight_t4) while `configs/` has grown to 29 human units -- the
#: full-race export wave of 2026-08-25 added 67 GLBs for the other four races and
#: left the human table byte-identical on purpose.  Every one of these is in the
#: library; NONE of them is in `manifest.json`, so the engine cannot resolve a
#: model for them today.  Reported to the roster window, not fixed here.
HUMAN_BUILT_NOT_SHIPPED = (
    "human_musketeer", "human_musketeer_t2", "human_village_levy",
    "human_village_levy_t2", "human_provincial_spears", "human_provincial_spears_t1",
    "human_provincial_spears_t3", "human_provincial_swords", "human_provincial_swords_t2",
    "human_town_shieldmen", "human_town_shieldmen_t3", "human_town_shieldmen_t4",
    "human_hooked_polearms", "human_hooked_polearms_t3", "human_longblades",
    "human_longblades_t4", "human_archer_t3", "human_sword_shield",
)


#: filled in by `tegnar_signed_matches` -- which tier set (if any) the signed
#: Tegnar config turns out to BE.  MEASURED on every call, never assumed: if
#: somebody re-cuts the ladder the answer changes and the library gains a figure
#: instead of quietly shipping two copies of one.
TEGNAR_SIGNED_IS = {}


def tegnar_signed_matches(cfg, sets):
    """Is `34_tegnar_umen_rider.json`'s own object set identical to a tier set?

    It is -- `t2a`, measured 2026-08-25 -- so emitting the config AND the nine
    rungs would have put the same figure in the library twice under two names.
    The comparison is redone every run rather than recorded as a constant.

    A bpy-free resolver is used because this module must import without Blender;
    it therefore ASSERTS that the config carries no `armour` block, which is the
    only part of `export_lib.resolve_names` that needs the armour library."""
    assert not cfg.get("armour"), (
        "the Tegnar config grew an armour block; this comparison no longer "
        "resolves the same object set export_lib would")
    names = ([cfg["body"]] + list(cfg.get("extra_meshes") or [])
             + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
             + [g["name"] for g in cfg.get("gear_import") or []]
             + [g["name"] for g in cfg.get("gear") or []]
             + [w if isinstance(w, str) else w.get("name")
                for w in (cfg.get("weapons") or [])])
    have = sorted({n for n in names if n})
    for key in sorted(sets):
        if sorted(sets[key]["objects"]) == have:
            TEGNAR_SIGNED_IS[cfg["name"]] = key
            return key
    TEGNAR_SIGNED_IS.pop(cfg["name"], None)
    return None


def _cfg_rows():
    rows = []
    for f in sorted(os.listdir(CONFIG_DIR)):
        if not f.endswith(".json"):
            continue
        with open(os.path.join(CONFIG_DIR, f)) as fh:
            c = json.load(fh)
        blend = c.get("blend")
        if blend not in BLEND_RACE:
            raise KeyError("config %s names a blend no race owns: %s" % (f, blend))
        race, group = BLEND_RACE[blend]
        rows.append((f, c, race, group, blend))
    return rows


def figures(race=None):
    """Every figure the library for `race` must hold, in outliner order."""
    out = []
    tegnar_sets = json.load(open(TEGNAR_TIERS))["sets"]

    for fname, c, r, group, blend in _cfg_rows():
        if race and r != race:
            continue
        name = c["name"]
        if r == "tegnar":
            # Tegnar's ladder is an OBJECT SET per rung, not a config file.  The
            # base config is emitted too, and the builder proves whether it is a
            # duplicate of a rung by comparing the resolved object sets.
            for key in sorted(tegnar_sets):
                out.append(dict(
                    race=r, group=group, kind="foot", unit_id=name,
                    key="%s_%s" % (name, key), config=fname, blend=blend,
                    armature=c["armature"], objects=list(tegnar_sets[key]["objects"]),
                    tier=int(key[1]), variant=key[2:],
                    note="tier set %s of production/tegnar_tier_manifest.json" % key))
            same = tegnar_signed_matches(c, tegnar_sets)
            if same is None:
                out.append(dict(
                    race=r, group=group, kind="foot", unit_id=name,
                    key="%s_signed" % name, config=fname, blend=blend,
                    armature=c["armature"], objects=None,
                    tier=None, variant="signed",
                    note="the config's own object set (Caleb's signed figure); "
                         "matches no tier set"))
            continue
        out.append(dict(
            race=r, group=group, kind="foot",
            unit_id=c.get("variant_of") or name, key=name, config=fname,
            blend=blend, armature=c["armature"], objects=None,
            tier=(c.get("armour") or {}).get("tier"),
            variant=("" if not c.get("variant_of") else name),
            note=""))

    for r, group, blend, rider, mount, unit_id in CAVALRY:
        if race and r != race:
            continue
        out.append(dict(
            race=r, group=group, kind="cavalry", unit_id=unit_id,
            key=os.path.splitext(os.path.basename(blend))[0], config=None,
            blend=blend, armature=rider, rider_armature=rider,
            mount_armature=mount, objects=None, tier=None, variant="",
            note="rider+mount assembly; object set read off the blend"))
    return out


def by_race():
    d = {r: [] for r in RACES}
    for f in figures():
        d[f["race"]].append(f)
    return d


def shipping_sources():
    """The config files and cavalry blends `export_targets.py` ships, READ AS TEXT.

    NOT imported.  On 2026-08-25 at 05:14, while this library build was running,
    another window left `export_targets.py` raising `NameError: tres_caps` on
    import (`_tegnar_rows` calls it from module scope, 70 lines above its own
    `def`).  A cross-check that dies because a file it only wanted to READ is
    mid-edit is a cross-check that will be deleted the first time it costs
    somebody an hour, so this one reads the literals instead and cannot be broken
    by anything short of the table itself changing shape."""
    import re
    txt = open(os.path.join(HERE, "export_targets.py"), encoding="utf-8").read()
    cfgs = set(re.findall(r'"(\d+_[a-z0-9_]+\.json)"', txt))
    blends = set(re.findall(r'"(assets/models/units/[a-z_/]+\.blend)"', txt))
    return cfgs, blends


def check_against_export_targets():
    """Every shipping GLB row must have a library figure.  Returns
    (missing, extra_with_reason, unexplained_extra)."""
    shipping_cfgs, shipping_blends = shipping_sources()
    lib_cfgs = {f["config"] for f in figures() if f["config"]}
    lib_blends = {f["blend"] for f in figures()}
    missing = [("config " + c, c) for c in sorted(shipping_cfgs - lib_cfgs)]
    missing += [("cavalry blend " + b, b)
                for b in sorted(shipping_blends - lib_blends)
                if "cavalry" in b]
    extra, unexplained = [], []
    for f in figures():
        if f["kind"] != "foot" or f["config"] in shipping_cfgs:
            continue
        reason = NON_SHIPPING_REASON.get(f["unit_id"]) or NON_SHIPPING_REASON.get(f["key"])
        if not reason and f["key"] in HUMAN_BUILT_NOT_SHIPPED:
            reason = ("BUILT ART, NOT SHIPPED -- export_targets.HUMAN still holds "
                      "only its five wave-1 rows (see HUMAN_BUILT_NOT_SHIPPED)")
        if reason:
            extra.append((f["key"], reason))
        else:
            unexplained.append(f["key"])
    return missing, extra, unexplained


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    d = by_race()
    print("%-14s %-6s %-6s %-6s %s" % ("race", "foot", "cav", "total", "units"))
    for r in RACES:
        fs = d[r]
        foot = [f for f in fs if f["kind"] == "foot"]
        cav = [f for f in fs if f["kind"] == "cavalry"]
        units = sorted({f["unit_id"] for f in fs})
        print("%-14s %-6d %-6d %-6d %d" % (r, len(foot), len(cav), len(fs), len(units)))
    print("\ntotal figures: %d" % sum(len(v) for v in d.values()))
    missing, extra, unexplained = check_against_export_targets()
    print("\nshipping rows with no library figure: %s" % (missing or "NONE"))
    print("library figures that do not ship (each with a reason): %d" % len(extra))
    for k, why in extra:
        print("   %-28s %s" % (k, why))
    print("UNEXPLAINED non-shipping figures: %s" % (unexplained or "none"))
