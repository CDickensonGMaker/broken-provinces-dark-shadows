# BRIEFING — Four Non-Human Faction Rosters (2026-08-24)

## The Summoner's query
Caleb (8/24): the 3D models for the RTS are nearly all landed. *"changing all the unit rooster
names and stats etc to fit the new models. I have the Human Empires, The Undead Armies, Orc and
Goblin Hordes, The lizard men kingdoms and the Tegner Hordes."*

Same day, he superseded the EA two-faction cut, verbatim: *"i super sceeded that halt from day
one, i was trying to make all the races."* **Five factions are in scope.** Also ruled 8/24:
*"retire all the old warhammer unit sprites and archive them"* — executed alongside this council.

## Scope of THIS council
Game-side roster for the FOUR non-human factions: **Undead Armies · Orc & Goblin Hordes ·
Lizardmen Kingdoms · Tegnar Hordes**. The human roster is settled (`ROSTER_PLAN_2026-08-19.md`,
executed into `.tres` 8/19) and is the template — identity first, names adopted-by-default,
ids name-agnostic so renames are text-only.

Deliverable per faction: which regiments exist (mapped to what the models can actually field),
their display names (fresh, no GW derivation), full stat lines against the existing melee ledger,
unit_type/typing bug fixes, faction/race/bloc-equivalent fields, and what gets demoted to skins
or parked in `_unused/` under the fossil law.

## Ground truth
* **Stat schema**: `battle_system/data/regiment_data.gd` (attack/defense/weapon_skill/
  ballistic_skill/strength/armor, morale, speeds, mass, weapon_class, equipment_tier with
  -1 = FAIL-on-unset, bloc, race, fear/terror/psychology flags, auras).
* **Live stats**: `battle_system/data/regiments/*.tres` — the non-human entries are still
  Warhammer one-for-one (the `UnitCatalog.ALIASES` confession: biguns→bruisers,
  blackorc→ironback, squigs→cavehop, rocklob→stonehurler, graveguard→barrowward,
  vanheims→skelwar…). The undead are Vampire Counts; the horde is Orcs & Goblins; lizardmen
  names (Dreadfen/Sunscale/Mistfen) came out cleanest. Tegnar has ZERO game-side regiments.
* **What the models can field** (builder rung names are PLACEHOLDERS, not blessed):
  - Undead: skeleton warrior (armed, approved) · rungs Risen t1 / Barrow-Sworn t2 /
    Barrow Warden t3 · Vespera t1+t2 (CAPPED at t2 — "no rank" ideology, ruled 8/24) ·
    skeleton horse · rotted tack.
  - Horde: orc t1–t5 ladder (placeholder rungs Pit-Risen…Warboss) · goblin 0.70-scale t1–t5
    (Delver…Chief's Guard) · ~28 configs.
  - Lizardmen: Mistfen Hunters t1 / Dreadfen Line t2 / Sunscale Vanguard t3 · fen-drake mount
    (quadruped monitor — the bipedal raptor was REJECTED 8/24, so `raptor_rider` is wrong twice).
  - Tegnar: Outrider t1 / Umen Rider t2 / Standard-Sworn t3 · heavy horse. Rider ~2.44 m,
    mid-flight resize toward ~2.93 m (×1.6256) pending his veto — PARAMETERIZE, don't hardcode.
  - Mounted wave for every race is queued on the human cavalry contracts.
* **Design law already ruled (binding, do not relitigate)**:
  `war_room/race_armor_decree_2026-08-24.md` + `analysis/race_armor_research.md` (52KB
  per-race languages + anti-Warhammer fences) + `analysis/tegnar_frazetta_brief.md`:
  - Lizardmen: **"iron is a rank"** — their ladder tops out LIGHTER than the human's.
    A balance statement as much as art. Zero-iron at the bottom, bog iron Sunscale-only.
  - Horde inversion: **goblins wear dwarf gear that FITS; orcs wear gear that DOESN'T** —
    goblins read (and should stat) better-equipped than orcs. Approved knowingly.
  - Vespera never fields t3.
  - Tegnar: no firearms, no plate cuirass ever; move speed must scale by the rider's armature
    factor engine-side or they skate; lamellar language; southern-desert horse hordes
    (Lost Regiment villains + Genghis hordes, Frazetta black-skinned beast-men).
  - D2 musket substitutes: undead Necromancer's Aides · horde goblin-crewed Stone Hurler ·
    lizardmen none (the behemoth is their power pick). Musket stays human-exclusive.
  - Equipment raises armor+defense ONLY; veterancy owns everything else; no compounding.
    equipment_tier ships -1 = gate FAILS on unset. Faction colour is an accent.
  - Warhammer scrub law: no GW-derived names. Renaming a rename is not a scrub.
* **World bible**: `D:\Projects\CatacombsOfGore\docs\world_story_bible.md` — the empty throne,
  Blackmere/Dreadfen/Gloamwood regions. Faction identity must come FROM the bible or extend it,
  the way the human blocs did ("the army of a kingdom with no king").
* **Monsters** (troll/giant/fen_behemoth/wyvern/tusker) are deferred on the model side by
  decree — the council must rule keep-with-stats-awaiting-model vs park.
* Spelling: Caleb types "Tegner"; the decrees and bible say **Tegnar** — use Tegnar, flag it.

## Constraints
1. No decree may violate a pillar or a standing ruling above.
2. Tradeoffs must be named.
3. Ids stay name-agnostic; display names adopted-by-default, his to overrule.
4. Nothing in this council touches blends or his live Blender window (background jobs running).
5. The renderer question (D1, sprite bridge) is OUT of scope except where a roster decision
   depends on it — the ripped sprite atlases are being retired this same day.

## Addendum (from the model window, 8/24)
* **Known defect in game data**: `skelwar_regiment.tres` + `barrowward_regiment.tres` ship
  `faction_color Color(0.3, 0.1, 0.4)` — PURPLE, banned by the undead identity fence
  (research §1.4: purple is the Vampire Counts tell). Models run pale bone + verdigris accent;
  pick a replacement in that register.
* Tegnar FINAL shipped numbers (landed mid-council): rider armature ×1.6256, stature 2.9261 m;
  heavy horse ×1.56, withers 2.2377 m. **Move speed scales ×1.6256 vs human** (stride measured
  1404.9 mm = human 864.2 mm × scale, exact). Tier rungs shipped t1/t2/t3 only — t3 is the
  Tegnar ceiling; no t4/t5 exists for them. All five faction ladders complete on the model side.
* "Iron is a rank" and the horde inversion are to be encoded IN THE STATS, not just the art.

## Sister study (same day, Caleb's ask)
A parallel agent is surveying the Napoleon: Total War mods he downloaded, for structure we can
learn from (AI behavior, unit-table axes, battle/campaign process) for this Total War-style game.
Its findings land beside this council's decree; the systems-designer should not block on it.

## Architects summoned
game-designer · systems-designer (stats & balance) · writer (names & lore) · devil's advocate.
