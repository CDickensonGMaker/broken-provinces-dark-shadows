"""THE EQUIPMENT TIER LADDER -- one place, with its sources.

Released 2026-08-22 by Caleb's armour sign-off (*"all the other pieces of armor
looks fine"*), which lifted the decree's law 4 -- *no tier variant is BUILT until
the armour refit passes his eye*.

WHAT A "CONFIGURATION" IS, MECHANICALLY
---------------------------------------
`war_room/analysis/systems_designer.md`: *"The model layer reads `equipment_tier`
and swaps the armour object set.  That is the only thing the model layer needs to
know."*  And decree law 6: *"Equipment variants are BAKED, never runtime-swapped."*

So a tier configuration is **one config file, one baked object set, one GLB** --
the SAME body, the SAME rig, the SAME weapon and the SAME helm as the unit it
belongs to, wearing a different set of library armour objects.  No new bodies, no
new rigs, no new animations; that is exactly why the ladder is affordable and why
it does not multiply the animation library.

Variant configs carry `variant_of` and **no `skin` / `garment_cell` /
`uv_retarget` block**, because they are not new figures:
  * `compose_human_sheet.py` refuses two units on one garment cell (the value lift
    is applied IN PLACE and a shared cell would be lifted twice);
  * `unit_lib.tone_report` returns nothing without a `skin` block, which is right
    -- the tone-match law is a property of the BODY, and the body is the base
    unit's, already gated by the base unit's own config.
`build_unit.py -- build` REFUSES a config carrying `variant_of`: its first act is
to delete the objects a config names, and a variant names a body that belongs to a
figure Caleb has signed off.

WHERE THE PER-UNIT NUMBERS COME FROM
------------------------------------
`ROSTER_PLAN_2026-08-19.md` PART 4 wins over `war_room/synthesis.md` where they
conflict (the plan says so in its own header).  PART 4 gives BLOC rules only:

    Crown        | barely moves; born at t3-t4
    Provincial   | the whole point -- t1 -> t3 via Blacksmith/Armoury
    Paid swords  | NONE -- fixed at hire tier
    "Tiers, gates and the t5 rule are unchanged from the decree."

The only PER-UNIT numbers that exist anywhere are the decree's section II
born-at/caps-at table, and PART 4 explicitly leaves them standing.  So this table
is the decree's, with PART 4's bloc rule applied where it BINDS -- which is only
on the paid swords, whose ladder PART 4 deletes outright.  Both readings are named
on every row so a future reader can see which document each number came from.

DELIBERATE OMISSIONS, each with its reason:
  * `human_spearman`      -- the blueprint, no armour.  Not a roster entry.
  * `human_spearman_armoured` -- the with/without COMPARISON figure (its config
    says so).  It carries no garment cell of its own; it is not the Westervale
    Ninth and turning it into one would be inventing a unit.
  * `human_swordsman` (Freebooters) -- PAID SWORD.  PART 4: no ladder.
  * `human_siege_crew`    -- decree section II: t1 born, t1 caps.
  * `human_knight` (Crown Lances) -- crown, and the mounted builds carry his
    hand-placed grips, seat and livery.  Not touched by this pass.
"""

#: piece sets, straight off decree section III's tier table, resolved to the
#: library's own keys.  Tri counts are the library's and are asserted at build.
#:
#: t4 carries the t3 bracers because the KNIGHT's t4 does and because t3 without
#: them would mean a man loses his vambraces by paying for a cuirass.  The library
#: has no t4 bracer; t3_bracer is the only one that exists.
#: **`human_sword_shield` (signed, t4) does NOT have them** -- flagged, not
#: silently changed, because it is a figure he signed off.
PIECES = {
    1: ["t1_belt"],
    2: ["t2_jerkin", "t2_belt", "t2_bracer_l", "t2_bracer_r"],
    3: ["t3_mail_shirt", "t2_belt", "t3_pauldron_l", "t3_pauldron_r",
        "t3_bracer_l", "t3_bracer_r"],
    4: ["t4_cuirass", "t4_gorget", "t4_pauldron_l", "t4_pauldron_r", "t4_tasset",
        "t4_greave_l", "t4_greave_r", "t3_bracer_l", "t3_bracer_r"],
    5: ["t5_cuirass", "t5_gorget", "t5_pauldron_l", "t5_pauldron_r", "t4_tasset",
        "t5_cuisse_l", "t5_cuisse_r", "t5_greave_l", "t5_greave_r",
        "t3_bracer_l", "t3_bracer_r", "t5_tabard", "t5_cloak"],
}

#: base unit -> (bloc, born, caps, tiers ALREADY built, tiers this pass adds)
#: `built` is what the shipped config wears today and is never rebuilt.
LADDER = [
    # unit config name          bloc          born caps  built  add
    ("human_village_levy",      "provincial",  1,   2,     1,   [2]),
    ("human_provincial_spears", "provincial",  1,   3,     2,   [1, 3]),
    ("human_hooked_polearms",   "provincial",  2,   3,     2,   [3]),
    ("human_provincial_swords", "provincial",  2,   3,     3,   [2]),
    ("human_town_shieldmen",    "provincial",  2,   4,     2,   [3, 4]),
    ("human_longblades",        "provincial",  3,   4,     3,   [4]),
    ("human_crossbowman",       "provincial",  1,   2,     2,   [1]),
    ("human_musketeer",         "provincial",  2,   3,     3,   [2]),
    ("human_archer",            "crown",       2,   3,     2,   [3]),
    ("human_sword_shield",      "crown",       3,   4,     4,   [3]),
    # no ladder, by rule, and each row says which rule:
    ("human_swordsman",         "paid",        3,   3,     3,   []),
    ("human_siege_crew",        "provincial",  1,   1,     1,   []),
    ("human_knight",            "crown",       4,   4,     4,   []),
]

#: the two NEW units PART 4 names.  Fresh builds -- the normal `build` path.
#: The Hired Captain is **t4, not t5**: decree section III says t5 is
#: "NOT PURCHASABLE -- Lord General only", and PART 4 makes the paid swords arrive
#: pre-equipped at a fixed tier.  A hired man in the Lord Warden's harness would
#: break the one tier rule the decree marks as absolute.
NEW_UNITS = {
    "human_lord_warden":   dict(roster_no=4,  bloc="crown", tier=5),
    "human_hired_captain": dict(roster_no=15, bloc="paid",  tier=4),
}


def variants():
    """(base_unit, tier, prefix) for every tier set this pass has to BUILD."""
    out = []
    for unit, _bloc, _b, _c, _built, add in LADDER:
        for t in add:
            out.append((unit, t, "he_%s_t%d" % (unit[len("human_"):], t)))
    return out


def configurations():
    """Every armour configuration in the released ladder, built or to build."""
    out = []
    for unit, bloc, born, caps, built, add in LADDER:
        for t in sorted({built} | set(add)):
            out.append((unit, t, bloc, t == built))
    for name, d in NEW_UNITS.items():
        out.append((name, d["tier"], d["bloc"], False))
    return out


if __name__ == "__main__":
    cfgs = configurations()
    for u, t, b, is_built in cfgs:
        print("%-26s t%d  %-11s %s" % (u, t, b, "SHIPPED" if is_built else "new"))
    print("%d armour configurations, %d of them new this pass"
          % (len(cfgs), sum(1 for c in cfgs if not c[3])))
