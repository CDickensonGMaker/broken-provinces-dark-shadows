"""THE HORDE EQUIPMENT LADDER + INTRA-REGIMENT VARIANTS -- one place, with sources.

    python horde_tier_ladder.py            # print the tables and the tri arithmetic

CALEB'S TWO RULINGS THIS FILE SERVES
------------------------------------
1. **The horde inversion** (decree `war_room/race_armor_decree_2026-08-24.md` item 2,
   approved 8/24): *goblins wear dwarf gear that FITS; orcs wear gear that DOESN'T.*
2. **Variants**: *every unit type gets 2-3 intra-regiment look variants "so its not
   visually too boring"* -- men of ONE regiment at ONE tier must not be clones.

So this table has two axes, not one.  A **rung** is an equipment tier (what the
player buys).  A **variant** is a look inside that rung (what a single soldier
happens to be wearing).  Both are BAKED object sets, per decree law 6
"equipment variants are BAKED, never runtime-swapped" -- so the model layer still
only reads `equipment_tier`, plus one index for which of the 2-3 looks to spawn.

THE TWO LADDER GRAMMARS, AS MECHANICAL RULES
--------------------------------------------
Research `analysis/race_armor_research.md` sec 2.3 gives the language; these are
the two rules a builder can check rather than judge, and `check_grammar()` below
does check them:

  ORC     -- **never a matched pair.**  Every rung from t2 up must differ left
             from right in TIER or in MATERIAL on every paired region it wears
             (pauldrons, greaves).  Asymmetry GROWS: the count of mismatched
             pairs and lone pieces rises with the rung, and the library helps --
             *the orc library has no `bracer_l` at any tier*, so the one-bracer
             read is enforced by the stores themselves.
  GOBLIN  -- **never an odd piece.**  Every paired region is worn as a matched
             pair at the SAME library tier, and completeness (how many regions
             are covered at all) rises with the rung.  Tidy, matched, small.

BANNED, and asserted: spiked pauldrons (research sec 2.4, "the spike is the
number one tell").  The library ships none -- every horde pauldron is a re-cut
dwarf plate -- so the fence is that no piece may come from outside the race's own
library folder, which `unit_lib.armour_pieces` already enforces by manifest key.

THE HEAD
--------
`t1` is BARE-HEADED on both bodies, deliberately: it is the largest 44-px head
change available and it costs nothing.  From t2 up the head is the APPROVED
helmet -- Caleb signed both on 8/24 -- and never an old library donor:

  orc t2      `or_helm_plain`  DERIVED from the approved box crown's own recipe
                               with the lapped left plate omitted: research sec
                               2.3's t2 word is *featureless bar-slit head*, and
                               the asymmetric lapped plate is what t3 adds.
  orc t3..t5  `or_bruiser_crude_cap` -- Caleb's signed box crown, mesh SHARED
                               (one datablock, several objects), never rebuilt.
  gob t2..t5  `gb_spearman_pot_helm` -- his signed kettle, mesh SHARED.  Research
                               sec 2.3 proposes NO enclosed helm for goblins at
                               ANY tier and keeps the same brim from t2 up, so a
                               per-tier goblin helm would contradict the language
                               it is supposed to express.  `t3_big_helm`,
                               `t4_bucket_helm` and `t5_chief_helm` are therefore
                               DELIBERATELY UNUSED -- his eye already rejected
                               that family once ("goblin t4/t5 helms swallow the
                               head").

THE TONE RUNG
-------------
Variant `a` wears the canonical tone; `b` is one rung DARK and `c` one rung
BRIGHT, applied as ONE multiplicative factor on the sRGB luminance TARGET, so
every measured ratio in the config survives by construction -- including the
0.735 crude:pitted ratio Caleb's L 95 ruling preserved.  Hue and saturation never
move (the garment-lift lesson); the solve is `arm_horde.solve_tone_scale`, one
scalar on the LINEAR colour.
"""

#: ---------------------------------------------------------------- the rungs --
#: (race, rung, variant) -> library piece keys.  Tri counts, bones, materials and
#: the `oversized` flag all come from the LIBRARY MANIFEST at build time; a list a
#: human types is a memory test.
#:
#: `SHIPPED` marks the set that is already on the signed figure and is NEVER
#: rebuilt by this pass -- orc t3a and goblin t4a are Caleb's own.
SHIPPED = {("orc", 3, "a"): "orc_bruiser", ("goblin", 4, "a"): "goblin_spearman"}

ORC = {
    # t1 PIT-RISEN -- bare wide torso, no iron, no helm.
    (1, "a"): ["t1_hide_belt", "t1_loincloth"],
    (1, "b"): ["t2_hide_belt", "t2_hide_jerkin", "t2_bracer_r"],
    # t2 CRATE-KIT -- the crate gave him a HEAD and a SHOULDER.  THIS IS THE
    #    READABILITY RUNG: the box crown carries the bright-iron wear-through band
    #    (arm_bright_iron L 165) that research sec 2.3 rule 6 names as the fix for
    #    the horde's dark-blob value problem, and it arrives here.
    #    THE CHEST IS DELIBERATELY STILL HIDE ON VARIANT a, AND THAT IS MEASURED,
    #    NOT PREFERRED.  It carried `t3_lashed_plates` first -- which is what the
    #    signed t3 wears -- and the t2->t3 step then read 1.1 % silhouette / 2.80
    #    dL at 44 px, i.e. an upgrade the player cannot see, which decree law 3
    #    says is not an upgrade.  The signed t3 set cannot move, so the rung below
    #    it does: the iron chest plane is now the thing t3 BUYS.  Variant b still
    #    wears it, because one man in a regiment getting the good plate out of the
    #    crate is exactly the look Caleb asked variants for.
    (2, "a"): ["t2_hide_jerkin", "t2_hide_belt", "t2_pauldron_l", "t4_crude_helm"],
    (2, "b"): ["t3_lashed_plates", "t2_hide_belt", "t3_pauldron_r", "t2_bracer_r",
               "t4_crude_helm"],
    (2, "c"): ["t2_hide_jerkin", "t2_hide_belt", "t3_pauldron_l", "t2_bracer_r",
               "t4_crude_helm"],
    # t3 FORGE-HOLD -- (a) is the SIGNED figure.  b and c re-permute the same crate.
    (3, "a"): ["t3_lashed_plates", "t3_pauldron_l", "t2_bracer_r", "t3_hide_belt",
               "t3_crude_cap"],
    (3, "b"): ["t3_lashed_plates", "t3_pauldron_r", "t2_pauldron_l", "t3_hide_belt",
               "t3_crude_cap"],
    (3, "c"): ["t4_plate_hauberk", "t3_pauldron_l", "t3_bracer_r", "t3_hide_belt",
               "t3_crude_cap"],
    # t4 SLAB-LORD -- both shoulders now, and they never agree.
    (4, "a"): ["t4_plate_hauberk", "t3_pauldron_l", "t4_pauldron_r", "t2_bracer_r",
               "t4_hide_belt", "t4_greave_l", "t3_crude_cap"],
    (4, "b"): ["t4_plate_hauberk", "t4_pauldron_l", "t3_pauldron_r", "t4_hide_belt",
               "t4_tasset", "t3_bracer_r", "t3_crude_cap"],
    (4, "c"): ["t4_plate_hauberk", "t4_pauldron_l", "t3_pauldron_r", "t4_hide_belt",
               "t4_greave_r", "t2_bracer_r", "t3_crude_cap"],
    # t5 WARBOSS -- overloaded, still lopsided.
    (5, "a"): ["t5_warboss_plate", "t4_pauldron_l", "t5_pauldron_r", "t5_hide_belt",
               "t5_tasset", "t5_greave_l", "t5_hide_cape", "t3_bracer_r",
               "t3_crude_cap"],
    (5, "b"): ["t5_warboss_plate", "t3_pauldron_l", "t5_pauldron_r", "t5_hide_belt",
               "t5_tasset", "t4_greave_l", "t5_greave_r", "t3_crude_cap"],
    (5, "c"): ["t5_warboss_plate", "t4_pauldron_l", "t3_pauldron_r", "t5_hide_belt",
               "t5_hide_cape", "t5_greave_l", "t3_bracer_r", "t3_crude_cap"],
}

GOBLIN = {
    # t1 DELVER -- the miner's habit, bare-headed.
    (1, "a"): ["t1_rag_belt", "t1_rag_wrap"],
    (1, "b"): ["t2_rag_belt", "t1_rag_wrap", "t2_scrap_vest"],
    # t2 CRATE-KIT -- matched munition stock and the broad pot.  Note every pair
    #    is a PAIR: this is the read that inverts the orc.
    (2, "a"): ["t2_scrap_vest", "t2_rag_belt", "t3_bracer_l", "t3_bracer_r",
               "t2_pot_helm"],
    (2, "b"): ["t3_scrap_plates", "t2_rag_belt", "t3_bracer_l", "t3_bracer_r",
               "t2_pot_helm"],
    (2, "c"): ["t2_scrap_vest", "t3_rag_belt", "t4_greave_l", "t4_greave_r",
               "t2_pot_helm"],
    # t3 FORGE-HOLD -- more REGIONS covered, still nothing odd.
    (3, "a"): ["t3_scrap_plates", "t3_rag_belt", "t3_bracer_l", "t3_bracer_r",
               "t4_greave_l", "t4_greave_r", "t2_pot_helm"],
    (3, "b"): ["t3_scrap_plates", "t3_rag_belt", "t3_bracer_l", "t3_bracer_r",
               "t4_tasset", "t2_pot_helm"],
    (3, "c"): ["t3_scrap_plates", "t3_rag_belt", "t4_greave_l", "t4_greave_r",
               "t4_tasset", "t2_pot_helm"],
    # t4 HOLD-GUARD -- (a) is the SIGNED figure: the complete corslet.
    (4, "a"): ["t4_scrap_hauberk", "t4_rag_belt", "t2_pot_helm", "t4_pauldron_l",
               "t4_pauldron_r", "t3_bracer_l", "t3_bracer_r", "t4_tasset",
               "t4_greave_l", "t4_greave_r"],
    (4, "b"): ["t3_scrap_plates", "t4_rag_belt", "t4_pauldron_l", "t4_pauldron_r",
               "t3_bracer_l", "t3_bracer_r", "t4_tasset", "t4_greave_l",
               "t4_greave_r", "t2_pot_helm"],
    # c drops the greaves and takes the bigger t5 shoulders: MEASURED, the
    # all-t5-substitution version read 0.8 % silhouette against a -- the library's
    # t4 and t5 goblin pieces differ by a few millimetres, so swapping tiers is a
    # VALUE variant and not an outline one.  Bare shins are an outline.
    (4, "c"): ["t4_scrap_hauberk", "t5_rag_belt", "t5_pauldron_l", "t5_pauldron_r",
               "t3_bracer_l", "t3_bracer_r", "t5_tasset", "t2_pot_helm"],
    # t5 CHIEF'S GUARD -- complete, matched, and now caped.
    (5, "a"): ["t5_chief_plate", "t5_rag_belt", "t5_pauldron_l", "t5_pauldron_r",
               "t3_bracer_l", "t3_bracer_r", "t5_tasset", "t5_greave_l",
               "t5_greave_r", "t5_scrap_cape", "t2_pot_helm"],
    (5, "b"): ["t5_chief_plate", "t5_rag_belt", "t5_pauldron_l", "t5_pauldron_r",
               "t3_bracer_l", "t3_bracer_r", "t5_tasset", "t5_greave_l",
               "t5_greave_r", "t5_scrap_cape", "t2_pot_helm"],
    # c has NO CAPE, and that is the only outline difference t5 has to give.
    # MEASURED: with the cape on all three, variant c read 0.0 % silhouette
    # against a at 44 px -- three men who differ by nothing an eye can see is
    # not the variety Caleb asked for.  Two states exist (caped / not), three
    # variants want them, so a and b keep the cape and c goes without.
    (5, "c"): ["t5_chief_plate", "t4_rag_belt", "t4_pauldron_l", "t4_pauldron_r",
               "t3_bracer_l", "t3_bracer_r", "t4_tasset", "t5_greave_l",
               "t5_greave_r", "t2_pot_helm"],
}

LADDER = {"orc": ORC, "goblin": GOBLIN}

#: rung names, for the render captions and the report.
RUNG_NAME = {
    "orc": {1: "Pit-Risen", 2: "Crate-Kit", 3: "Forge-Hold", 4: "Slab-Lord",
            5: "Warboss"},
    "goblin": {1: "Delver", 2: "Crate-Kit", 3: "Forge-Hold", 4: "Hold-Guard",
               5: "Chief's Guard"},
}

#: per-race unit facts.  `base_cfg` is the SIGNED config this ladder hangs off.
UNIT = {
    "orc": dict(base_cfg="4_orc_bruiser.json", unit="orc_bruiser", prefix="or_bruiser",
                blend=r"assets/models/units/horde/horde_units.blend",
                helm_share={"crude_cap": "or_bruiser_crude_cap"},
                helm_derived={"crude_helm": "or_helm_plain"},
                fixed_tris=524,     # 434 body + 6 tusks + 84 choppa, measured
                ),
    "goblin": dict(base_cfg="34_goblin_spearman.json", unit="goblin_spearman",
                   prefix="gb_spearman",
                   blend=r"assets/models/units/horde/goblin_units.blend",
                   helm_share={"pot_helm": "gb_spearman_pot_helm"},
                   helm_derived={},
                   fixed_tris=544,  # 434 body + 26 face + 84 spear, measured
                   ),
}

#: ------------------------------------------------------------- the tone rung --
#: ONE factor on the luminance TARGET, so every measured ratio in the configs is
#: held by construction (crude:pitted = 0.735 stays 0.735 on all three rungs).
TONE_RUNG = {"a": 1.000, "b": 0.905, "c": 1.095}
TONE_SUFFIX = {"a": "", "b": "_d", "c": "_b"}

#: the canonical targets, Caleb's 8/24 iron ruling (L 95) and the two configs.
TONE_BASE = {
    "orc": {"arm_crude_iron": 95.0, "arm_pitted_iron": 69.9, "arm_hide": 56.0,
            "arm_bright_iron": 165.0},
    "goblin": {"arm_crude_iron": 95.0, "arm_pitted_iron": 69.9, "arm_hide": 100.0,
               "arm_rag": 100.0, "arm_bright_iron": 165.0, "arm_linen_white": 176.0},
}
#: materials the tone rung is allowed to jitter.  `arm_bright_iron` and
#: `arm_linen_white` are NOT jittered: they are the RIM values that carry the
#: race's light end, and moving them is moving the read the rung exists to fix.
JITTERABLE = ("arm_crude_iron", "arm_pitted_iron", "arm_hide", "arm_rag")

#: ---------------------------------------------------------- the tri register --
#: WHY THIS REPLACES `434 <= tot <= 903`.
#: 903 is the human town shieldmen t4 (893, measured) plus 10.  It is a register of
#: the LINE TROOPERS that existed when it was written, and it cannot bound a five
#: rung ladder: it would let a t1 pit-risen orc balloon by 300 tris unnoticed while
#: refusing a t5 warboss for existing.  So it is replaced by two STRICTER rows:
#:   * an EXACT accounting row -- whole man == body + extras + weapon + the sum of
#:     the actual armour objects, which convicts a doubled import or a stray that
#:     no range can see;
#:   * this per-rung ceiling, so each rung is bounded by its own rung.
#: t5 sits at the project's own existing hero-prop ceiling of 1000
#: (`verify_undead_warrior.py` line 75), which is a precedent in this repo, not a
#: number invented to make this pass.  Every ceiling is quoted with the measured
#: worst variant beside it in the build report.
RUNG_CEILING = {1: 620, 2: 780, 3: 850, 4: 930, 5: 1000}


def variants(race):
    """[(rung, variant, pieces)] in ladder order."""
    return [(t, v, p) for (t, v), p in sorted(LADDER[race].items())]


def is_shipped(race, rung, var):
    return (race, rung, var) in SHIPPED


def obj_prefix(race, rung, var):
    """Object-name prefix for a variant's armour set.

    A SHIPPED variant keeps the signed unit's own unsuffixed prefix -- those
    objects are Caleb's and are never renamed or rebuilt."""
    if is_shipped(race, rung, var):
        return UNIT[race]["prefix"]
    return "%s_t%d%s" % (UNIT[race]["prefix"], rung, var)


def cfg_name(race, rung, var):
    if is_shipped(race, rung, var):
        return UNIT[race]["unit"]
    return "%s_t%d%s" % (UNIT[race]["unit"], rung, var)


def tone_targets(race, var):
    """The absolute sRGB-L targets this variant's materials must land on."""
    k = TONE_RUNG[var]
    out = {}
    for m, t in TONE_BASE[race].items():
        out[m] = t
        if m in JITTERABLE and TONE_SUFFIX[var]:
            out[m + TONE_SUFFIX[var]] = round(t * k, 1)
    return out


def material_for(race, var, canonical):
    """Which material datablock this variant's pieces use for a canonical slot."""
    if var == "a" or canonical not in JITTERABLE:
        return canonical
    return canonical + TONE_SUFFIX[var]


def all_tone_targets(race):
    """Every `arm_*` target that will exist in this race's blend once the ladder
    is built.  The tone gates in `arm_horde.py` and `verify_horde_units.py` are
    BLEND-WIDE (they iterate `bpy.data.materials`), so the base unit's config has
    to carry the whole table or arming the base unit fails on a material the
    ladder introduced.  One table per blend is also the honest shape: the tone
    contract belongs to the quartermaster's stores, not to one man."""
    out = {}
    for v in ("a", "b", "c"):
        out.update(tone_targets(race, v))
    return out


# ------------------------------------------------------------- the grammars ---
PAIRED = (("pauldron_l", "pauldron_r"), ("greave_l", "greave_r"),
          ("bracer_l", "bracer_r"), ("cuisse_l", "cuisse_r"))


def _split(key):
    """`t4_pauldron_r` -> (4, 'pauldron_r')"""
    tier, piece = key.split("_", 1)
    return int(tier[1:]), piece


def check_grammar(manifest=None):
    """The two ladder grammars, as assertions.  Returns (ok, rows).

    `manifest` maps `<race>_<key>` -> record and is only needed for the MATERIAL
    half of the orc rule; without it the tier half is still checked."""
    rows, ok = [], True

    def row(label, good, note):
        nonlocal ok
        ok &= bool(good)
        rows.append((bool(good), label, note))

    for race in ("orc", "goblin"):
        prev_asym = -1
        prev_regions = -1
        for rung, var, pieces in variants(race):
            got = {}
            for k in pieces:
                t, p = _split(k)
                got[p] = t
            asym, notes = 0, []
            for a, b in PAIRED:
                ha, hb = a in got, b in got
                if not ha and not hb:
                    continue
                if ha != hb:
                    asym += 1
                    notes.append("%s alone" % (a if ha else b))
                    continue
                ma = manifest and manifest["%s_t%d_%s" % (race, got[a], a)]["material"]
                mb = manifest and manifest["%s_t%d_%s" % (race, got[b], b)]["material"]
                same = (got[a] == got[b]) and (ma == mb)
                if not same:
                    asym += 1
                    notes.append("%s t%d/%s vs t%d/%s" % (a.split("_")[0], got[a], ma,
                                                          got[b], mb))
            tag = "%s t%d%s" % (race, rung, var)
            if race == "orc":
                if rung >= 2:
                    row("%-12s never a matched pair" % tag, asym > 0,
                        "; ".join(notes) or "EVERY PAIR MATCHES -- symmetric orc")
                else:
                    row("%-12s t1 is bare, nothing to mismatch" % tag, True, "bare")
                row("%-12s no helm below t2 / helm at t2+" % tag,
                    (rung == 1) != any("helm" in p or "cap" in p for p in got),
                    "head pieces %s" % [p for p in got if "helm" in p or "cap" in p])
            else:
                row("%-12s never an odd piece" % tag, asym == 0,
                    "; ".join(notes) or "all pairs matched")
                row("%-12s no enclosed helm at any tier" % tag,
                    not any(p in ("big_helm", "bucket_helm", "chief_helm") for p in got),
                    "head %s" % [p for p in got if "helm" in p or "cap" in p])
            if var == "a" and rung > 1:
                if race == "orc":
                    row("orc asymmetry grows t%d >= t%d" % (rung, rung - 1),
                        asym >= prev_asym, "%d mismatched vs %d" % (asym, prev_asym))
                else:
                    row("goblin coverage grows t%d >= t%d" % (rung, rung - 1),
                        len(got) >= prev_regions,
                        "%d regions vs %d" % (len(got), prev_regions))
                prev_asym, prev_regions = asym, len(got)
            elif var == "a":
                prev_asym, prev_regions = asym, len(got)
    return ok, rows


if __name__ == "__main__":
    import json
    import os
    man = {r["object"]: r for r in json.load(
        open(os.path.join(r"D:\Projects\Asset COllector\armor", "manifest.json")))["pieces"]}
    for race in ("orc", "goblin"):
        u = UNIT[race]
        print("\n=== %s  (fixed %d tris: body + extras + weapon)" % (race.upper(), u["fixed_tris"]))
        for rung, var, pieces in variants(race):
            tris = 0
            for k in pieces:
                _, p = _split(k)
                if p in u["helm_share"]:
                    tris += 178 if race == "orc" else 73
                elif p in u["helm_derived"]:
                    tris += 0          # measured at build; printed as ??
                else:
                    tris += man["%s_%s" % (race, k)]["tris"]
            whole = u["fixed_tris"] + tris
            flag = "  SHIPPED" if is_shipped(race, rung, var) else ""
            cap = RUNG_CEILING[rung]
            print("  t%d%s  %3d armour + %d = %4d  (ceiling %d, %+d)%s  %s"
                  % (rung, var, tris, u["fixed_tris"], whole, cap, cap - whole, flag,
                     ", ".join(pieces)))
    ok, rows = check_grammar(man)
    print()
    for good, label, note in rows:
        print("  [%s] %-46s %s" % ("ok " if good else "FAIL", label, note))
    print("\nGRAMMAR:", "PASS" if ok else "FAIL", "(%d rows)" % len(rows))
