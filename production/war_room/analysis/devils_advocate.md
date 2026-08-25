# DEVIL'S ADVOCATE — four non-human rosters (2026-08-24)

Independent hole-poke, pre-debate. Everything below is verified against the tree as of today,
file:line cited. Ranked by severity.

---

## SEV-A1. The sprite retirement, executed today, makes every battle path dead — unless the .tres are decoupled IN THE SAME COMMIT

Every one of the 65 shipping regiment `.tres` carries
`[ext_resource type="Resource" path="res://assets/sprites/units/<rip>_atlas.tres"]`
(e.g. `skelwar_regiment.tres:5` → `vanheims_atlas.tres`). In Godot 4, a resource whose
ext_resource is missing **fails to load entirely** — not "loads with a null field".

Chain of death when `assets/sprites/units/` is archived first:

1. `UnitCatalog._scan_regiments()` (unit_catalog.gd:64) is filename-only → **boot to main menu still works**. Deceptive: the game *looks* fine.
2. `get_regiment_data()` (unit_catalog.gd:116) → `load()` fails → null → `push_error` per unit.
3. `quick_battle_menu.gd:311-316` skips null data → **every faction roster renders empty**. Quick battle: dead.
4. Campaign contracts (`campaign_system/data/contracts/orc_raiders.tres:4-5`) reference regiment .tres as ext_resources → the contract resource itself fails to load → **campaign contract flow: dead**.
5. `scenes/battle_scene.tscn` / `battle_scene.gd:38-75` hardcode regiment .tres paths (misthunter, ironback, bruisers, orc_reavers ×3, skelwar ×2, tuskbow) → the default battle scene fails.
6. Old campaign saves store `sprite_atlas_path` strings (campaign_manager.gd:424-425); the load guard `ResourceLoader.exists()` (line 450) means saves **load fine but every army is invisible** — SpriteFormation with a null atlas builds its material and never sets the texture (sprite_formation.gd:369-378). Invisible armies, no error.

**Minimum safe decoupling** (name it in the decree, or the retirement bricks the game today):
strip the atlas ext_resource from all 65 .tres (leave `sprite_atlas` unset) *in the same
change* that archives the folder — or point every .tres at ONE self-made placeholder atlas.
Half-measures (archive PNGs, keep atlas .tres) still break: the atlas .tres references the PNG.
Note the audit sequenced this the other way: regenerate replacements (M3-M5), *then* delete.
Today's order inverts M5 — legal half executed, replacement half still nonexistent.

## SEV-A2. Fixing the banned purple silently breaks undead crumble — the crumble is keyed on the COLOR

`BoneDropManager.is_undead_unit(faction_color)` (bone_drop_manager.gd:40-43) matches
`UNDEAD_FACTION_COLOR = Color(0.3, 0.1, 0.4)` — the exact purple the addendum orders replaced.
Sprite deaths route through it at sprite_formation.gd:1019-1027.

- **Five** .tres carry that exact purple, not the addendum's two: skelwar, barrowward, graveknight, bandit, undead_general.
- Proof of fragility already in-tree: `gravearch` uses near-black `(0.05,0.05,0.05)` → **skeleton archers already leave fleshy corpses instead of bones** and nobody noticed.
- Re-color to bone/verdigris without touching the constant → ALL undead stop crumbling, silently.

The right fix is not "update the constant to the new color" (same trap, one recolor later) —
it's keying on `data.faction == "undead"` or `race`. That is a one-line engine change the
decree must order alongside the recolor, or the recolor ships the gravearch bug faction-wide.
Purple also survives in `quick_battle_menu.gd:59`, `settlement_renderer.gd:196`,
`region_renderer.gd:23`, `campaign_map_editor_data.gd:29` — the identity fence is violated in
four more places than the addendum names.

## SEV-A3. Rename/delete blast radius — the full list of places holding old ids

Ids are name-agnostic (renames of `regiment_name` are free). **File renames / deletions are
not.** Every consumer of ids or .tres paths:

| Consumer | What it holds | Breaks how |
|---|---|---|
| `unit_catalog.gd:17-40` ALIASES | 19 GW→new id mappings | Deleting a target id (e.g. park `cavehop`) makes the alias resolve to a nonexistent unit → push_error null |
| `unit_catalog.gd:43-48` GENERALS | 4 faction→general ids; **no tegnar** | New faction needs an entry or `get_faction_units`/general spawn has no hero |
| `scenes/battle_scene.tscn` + `.gd:38-75` | Hardcoded .tres paths | Scene fails to load on file rename |
| `campaign_system/data/contracts/*.tres` | ext_resource regiment paths + GW prose ("Big 'Uns", "Greenskin Warband" in orc_raiders.tres:11,21) | Contract resource fails; prose is a scrub violation shipping in player-facing text |
| `quick_battle_menu.gd:14-46` UNIT_COSTS | ~30 id→gold entries | Renamed id falls through to the stat formula (line 466-478) → cost discontinuity; **restatted units keep pre-restat pinned costs** → invisible balance skew |
| `unit_zoo_controller.gd:163-267` | Multiple hardcoded id lists + `DEFAULT_ENEMY_UNIT="orc_reavers"` | Zoo scenarios silently thin out |
| `debug/combat_debug_packet.gd:243-257` FACTIONS | Full static id roster, all 4 factions | Diverges the moment one id changes; it is the melee-ledger's population source |
| `melee_duel_runner.gd:117-136` | Hardcoded .tres paths (comments still say "Vanheims", "Big 'Uns") | Balance ledger runs on ghosts after renames |
| `tools/agent/combat_watchdog.py`, `battledebug_agent.md`, `blender_map_stress_test.tscn` | id references | Agent tooling drifts |
| `tools/regiment_data_generator.py` | **LANDMINE**: regenerates .tres FROM rip atlas filenames with GW faction/type pattern tables (lines 20-60) | One accidental run after the council's restat overwrites the new rosters with Warhammer data pointing at retired atlases. Fossil-law it to `_unused/` or neuter it in the decree |
| Campaign saves | Serialize stats **by value** (campaign_manager.gd:399-455), not by unit id | Renames/restats do NOT break saves — the one clean surface. But loaded armies keep OLD stats forever; a restat only reaches new recruits |
| `campaign_system/data/regions/*.tres` owner_faction | A **third** taxonomy: "orcs", "empire", "dwarves", "enemy", "player" (dreadfen.tres, dunvar.tres, east_wold.tres…) | The council's faction strings ("horde") never touch these; "dwarves" own two regions and dwarves are not a faction |
| `theme_pack.gd:22-46` | horde→`emblem_greenskin.png`, lizardman→`emblem_woodelf.png` + `dwarf_units_banner.png` | UI art is re-labeled rip assets — same legal class as the atlases, NOT covered by today's retirement order |

**hates_faction**: currently `""` on all 65 .tres — no live consumer to break (melee_resolver.gd:574
reads it; nothing sets it). If the council starts setting it, note `hatred_calculator.gd:18-27`
maps faction "horde"→race "orc" — goblin-race units resolve differently than orc-race ones.

## SEV-B1. The ruled undead identity does not exist in the engine — the roster can't stat its way to it

- **"Crumble" is VFX only** (bone piles). There is no crumble *mechanic* — no combat-loss→extra-casualties rule anywhere in morale/combat.
- The current proxy is `personality = 3` (FANATIC) on skelwar/barrowward/graveknight/gravearch/undead_general → `can_rout() = false` (regiment_data.gd:206-208). Side effects nobody chose for undead: **+10% attack, −20% defense** (lines 184-203) — Warhammer's *goblin fanatic* statline riding on every skeleton.
- Consequence: an unbreakable enemy with no crumble means **every battle vs undead ends only by annihilation**. Grinding out 40 skeletons that cannot break is the EA review complaint waiting to happen. Either the council decrees a crumble mechanic (engine work — name the cost) or undead get routable morale (identity sacrifice — name it).
- `immune_to_psychology = false` on ALL undead .tres — undead can be feared/terrorized. `causes_fear = false` on all of them too. Fear/terror ARE consumed live (combat_manager.gd:2234-2245); only fen_behemoth uses the system. The psychology block is a decree that was never data-entered.
- Inconsistency inside the faction: `bandit` ("Gravebound Marauders") is personality 0 — the only undead that can rout. Deliberate or drift? Nobody knows; that's the point.
- Vespera "no rank / capped t2": `equipment_tier` is set on ZERO non-human .tres (all -1) and — worse — **the gate that "FAILS on unset" has no consumer**: `equipment_tier` appears in regiment_data.gd:62 and nowhere else in .gd. The fail-on-unset law is currently a comment. Encoding "iron is a rank" and the Vespera cap in a field nothing reads encodes nothing.

## SEV-B2. Tegnar does not exist anywhere game-side, and the engine has no slot for a 1.63× race

Zero grep hits for "tegnar" in any .gd/.tres/.tscn. To field them at all:

- Hardcoded 4-faction dicts to extend: `quick_battle_menu.gd` FACTION_NAMES/FACTION_COLORS (49-62), `unit_catalog.gd` GENERALS (43), `combat_debug_packet.gd` FACTIONS (243), `hatred_calculator.gd` FACTION_TO_RACE (18), `theme_pack.gd` emblems+banners (22-46, needs a NEW non-rip emblem/banner asset), `unit_zoo_controller.gd` faction lists. Miss one → silent absence.
- **RegimentData has no scale field.** No armature factor, no model scale, no per-regiment sprite scale — sprite scale is hardcoded BY UNIT TYPE in regiment.gd:466-479. The briefing's "PARAMETERIZE, don't hardcode" ×1.6256 has nowhere to live; without a schema addition it lands baked into walk/run/charge numbers, which is precisely the hardcoding he vetoed.
- **Charge impact couples speed to damage**: `impact = mass × charge_speed × 2.0` (regiment.gd:2247). Scaling Tegnar speed ×1.6256 silently buffs their charge damage ×1.6256 *before* the systems-designer stats them. If their mass is also raised (bigger men, bigger horses) the buff compounds. The speed law and the damage ledger are one field.
- Formation spacing is a hardcoded `1.2` (regiment.gd:463); engagement gap 0.5 (regiment.gd:92). A 2.93 m rider on a 2.24 m-withers horse in a 1.2 m lattice is shoulder-inside-shoulder. Spatial hash (20 m cells, ai_autoload.gd:24) and charge_speed_distance (15 m, distance-based not time-based) are fine at ×1.63 — those scare-stories don't hold; spacing and impact do.
- Sprite pipeline: SotHR cells are 80×80. At human px/m a 2.93 m Tegnar clips the cell or ships shrunk to human height — the one visual promise of the race. The atlas generator + shader take rows/columns, so a bigger cell is *possible*, but it is new turntable-contract work nobody has scoped.

## SEV-B3. The rosters will promise units no model can field — and the current .tres already do

Configs on disk (`tools/blender/units/configs/`): melee ladders only — orc t1-t5, goblin t1-t5,
undead skeleton t1/t2 + barrowward + vespera ×2, lizard mistfen/sunscale (+ lizardman_spearman),
ONE tegnar config (`34_tegnar_umen_rider.json` — no Outrider, no Standard-Sworn config file;
`assets/models/units/tegnar/` has blends but no `exports/`). There is **no model** for: any bow
unit (gravearch, gobarch, tuskbow, misthunter-as-archer), any shaman/caster, stonehurler (the
decreed horde D2 substitute!), any cavalry (wolfride, tusker, graveknight, raptor_rider — and
raptor_rider's mount was REJECTED 8/24), fanatic, any monster. The undead D2 substitute
(Necromancer's Aides) has no model either.

So the honest deliverable is **melee-infantry-only rosters for all four factions**, with
everything else keep-with-stats-awaiting-model or parked. If the council instead re-stats all
31 existing non-human .tres, it re-blesses the Warhammer army *structure* one-for-one under new
names — the alias table 1:1 mapping is the confession, and renaming a rename is not a scrub.
Say which units are REAL (model exists), which are IOUs, and park the rest. The EA audit's
lizardmen-render-as-orcs finding (borrowed boarboyz atlas) generalizes: after retirement they
render as nothing.

## SEV-B4. What five factions NOW actually sacrifices (the audit's findings that survive the supersession)

Caleb's ruling changes the scope, not the physics:

1. **The turntable/renderer bridge still does not exist** (audit finding #1). Nothing built since 8/19 renders in-game. Five rosters = five factions of stats for armies that cannot be SEEN. The bridge is still the single point of failure, and today's retirement made it *more* urgent, not less.
2. **Balance QA is O(factions²)**: 8/19 scoped a round-robin on ~19 units / 1 real matchup. Five factions ≈ 60+ units, 15 faction matchups, ~1,800 unit pairs — a ~10× QA surface, using a duel runner whose id lists point at old files (SEV-A3).
3. **Every faction multiplies the atlas job**: 8 directions × 13 frames × per-idiom clips, per unit. The four-clips-per-idiom trick (M4) still caps the cost, but ×5 factions.
4. Still true and unpaid regardless of roster: provenance sweep M7 (banners/emblems above prove it), multi-battle session state M9, campaign strength regression M10, played-build click-through M13. `export_presets.cfg` now exists — M8 at least started.
5. Tegnar is a **fifth animation family** (mounted-only race → cavalry clips) on a clip library with zero mounted content, queued behind human cavalry contracts that haven't shipped.

Naming the trade: five rosters now buys design coherence and momentum on the model wave he's
riding — it costs the EA month. The council should decree rosters as DATA (cheap, done once,
name-agnostic) while explicitly NOT re-promising five shippable factions, or the 8/19 schedule
finding silently re-attaches.

## SEV-C1. Names: GW residue still live, one non-GW IP lift, and the placeholder-sticking trap

- **`waaagh.tres` ships today** — "Waaagh" is a GW *trademark*, in `id`, description ("Warboss… greenskins"), granted to horde_general, gobsham, and — typing bug — **lizard_general** (lizard_general_regiment.tres:6). Highest-priority single scrub item in the tree, and a lizard general with an orc warcry besides.
- Rename-of-a-rename survivors (alias table = confession): "Wolf Riders" (literal GW unit name, wolfride display), "Fanatics" (GW goblin fanatics, concept AND name), "Cave Hoppers" (=squigs), "Stone Hurler" (=rock lobber), "Tusker Riders" (=boar boyz), "Warchief Ashgar" (Azhag→azgu→ashgar — three renames, same orc; also unit_type 0 INFANTRY and a pre-schema .tres missing the whole psychology block). "Warboss" and "Chief's Guard" placeholder rungs are GW vocabulary — if adopted-by-default they ship.
- **"Umen" is Forstchen's coinage** (The Lost Regiment — the horde-division term; the briefing itself names Lost Regiment as the Tegnar source). Single common-noun-shaped word, low legal risk, but it's a traceable lift from the *named inspiration*, which is exactly the echo-class the scrub law exists for. The real Mongol word is **tümen/"tumen"** — historically grounded, free, one letter away. Recommend it and flag to Caleb.
- Adopted-by-default risk: every rung name in the briefing is a placeholder ("Risen", "Barrow-Sworn", "Pit-Risen", "Delver", "Outrider", "Standard-Sworn"). Under law #3 the council's picks become canon by silence. The writer must mark, per name, "blessed vs placeholder-pending-his-eye" or the builder rungs fossilize — the human roster set this precedent and it held only because the names were good.
- Collision: "Dreadfen" is a lizardman regiment name AND a campaign region **owned by "orcs"** (regions/dreadfen.tres). Either the region flips owner in the decree or the Dreadfen Line are named for a place their enemies hold — fine as lore, but decide it, don't drift into it.
- Spelling: he types "Tegner"; canon is "Tegnar". Any file, id, or display name that ships "Tegner" will fork the taxonomy. One line in the decree.

## SEV-C2. Smaller loaded guns

- `combat_debug_packet.gd` FACTIONS + `UNIT_COSTS` in quick_battle: two hand-maintained id tables that the restat makes stale on day one (the save-fields drift comment in campaign_manager.gd:389-398 is the project's own warning about exactly this pattern).
- Undead base_morale=100 + morale_save=10 + FANATIC: three redundant unbreakability mechanisms stacked; restat one without the others and behavior won't change, which will read as "the stat does nothing".
- `graveknight` (unit_type 1 CAVALRY) and `tusker`/`wolfride`/`raptor_rider`: cavalry entries whose mounts don't exist — parking vs keeping decides whether quick-battle "Cavalry" filters and GROUNDED hero-trait weakness have any non-human targets at all.
- Monsters (troll/giant/wyvern/fen_behemoth, unit_type 5): only fen_behemoth has causes_fear. If kept-awaiting-model, their psychology should be statted NOW while the council is in the ledger, or they'll need a second pass.

## The questions only Caleb can answer

1. **Undead endgame**: skeletons that never rout mean every undead battle ends in annihilation. Crumble-when-losing (new engine mechanic, real work) or routable undead (identity cost)? The council can design either; only he can pick which sacrifice.
2. **Umen or Tumen** — keep the Lost Regiment word for the t2 rider, or take the historical spelling? (And confirm "Tegnar" over his typed "Tegner" as the shipping spelling.)
3. **Are the five factions an EA promise or a design horizon?** The 8/19 audit's schedule math didn't change when the cut was superseded. If EA still means ~30 days, which factions must be *playable* at EA vs present-as-data? (This decides whether horde/lizard/tegnar rosters ship as `.tres` + parked flags or as content.)

*Not a question for him (council decides, but must not skip): the atlas decoupling commit
order in SEV-A1, and the crumble color-key fix in SEV-A2 — both must land WITH the retirement,
not after it.*
