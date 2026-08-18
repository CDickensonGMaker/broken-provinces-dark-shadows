# Lead Programmer — Individual Sight (2026-08-18)

Lens: code health, data/content pipeline, designer-facing tooling.
Pillar under test: **reusable across eras**.

Everything below was measured in the repo today. Counts are reproducible.

---

## Verdict up front

The **dependency direction is already engine-grade**. `battle_system` has
**zero** references to any campaign autoload or class — I grepped for all seven
(`CampaignManager|CampaignSignals|CampaignCalendar|WeatherScheduler|BattleTransition|BuildingManager|ContractManager`)
across `battle_system/**.gd` and got exactly **one hit, and it is a comment**
(`battle_system/ui/battle_over_screen.gd:418`). Zero `res://campaign_*` paths
in battle_system. That claim in the audit is TRUE and it is the single most
valuable structural asset the project has.

What is **not** engine-grade is everything downstream of that seam: content
authoring, the render coupling, and the absence of any mechanism that notices
when a system is not wired. The briefing's twelve-defect pattern is not a run of
bad luck — it is measurable. `battle_system` contains **1,643 functions; 196 of
them (11.9%) appear exactly once in the entire project** (definition site only,
counting all `.gd`, `.tscn` and `.tres` text). And there are **0 `assert()`
calls** in `battle_system` against **303 raw `print()`** and only 22
`push_error`. The engine has no way to be wrong out loud.

The era seam is real in *shape* and **empty in content**: `FirePattern.CONTINUOUS`
is handled at 5 sites in `regiment_firing.gd` and 1 in `combat_manager.gd:1750`;
`suppresses` is consumed at `combat_manager.gd:1258`. **No `WeaponDef` in
`_init_definitions()` sets either.** And **0 of 67** regiment `.tres` files set
`fire_pattern_override`, `reload_time_override` or `scatter_override`. The WW2
path has never executed once.

---

## What is already reusable (do not touch)

| Asset | Evidence |
|---|---|
| battle→campaign independence | 0 hard refs, verified above |
| Unit registry by directory scan | `unit_catalog.gd:64` `_scan_regiments()` — drop a `*_regiment.tres`, it exists. No manifest to edit. |
| Formations as data | `formation_type.gd:32` scans `data/formations/*.tres` into `FormationProfile` |
| Abilities as data | `ability_type.gd:44` scans `data/abilities/*.tres` |
| Spells as a generic targeted-effect system | `spell_data.gd` — TargetType/DamageType/EffectType are era-neutral; `data/spells/artillery_barrage.tres` already proves a non-magic use of the "magic" system |
| Name-sniffing purged from the hot path | `hatred_calculator.gd:9-27` — the 39-keyword table is gone; only `tools/migrate_taxonomy.gd:55` still matches names, and it is offline |
| AI plays are era-neutral | all 10 in `ai/general/plays/` are `pin_and_flank`, `hold_high_ground`, `chokepoint_defense`… nothing fantasy-shaped |
| Signal bus | `BattleSignals` — the audit is right, keep it |

That is a genuinely good foundation. The problems below are all *around* it.

---

## Adding a WW2 faction TODAY — the actual step list

This is the test the pillar demands. Traced file by file.

| # | Step | File(s) | Data or code? |
|---|---|---|---|
| 1 | Author 8-direction sprite atlas per unit | `assets/sprites/units/*.tres` (65 exist) via `tools/sprite_atlas_definer.gd` (1,359 LOC) | data + tool ✅ |
| 2 | Author `*_regiment.tres` per unit | `battle_system/data/regiments/` — auto-scanned | data ✅ |
| 3 | **Add `RIFLE`, `SMG`, `MG`, `TANK_GUN` to an enum** | `regiment_data.gd:26-38` `enum WeaponClass` | **CODE EDIT** |
| 4 | **Hand-write a `WeaponDef` block per weapon** | `weapon_class_data.gd:225-436` — a 200-line static `_init_definitions()` of `var x := WeaponDef.new()` | **CODE EDIT** |
| 5 | **Add a `UnitType.Type.VEHICLE`** (no such archetype exists) | `unit_type.gd:8-15` — INFANTRY/CAVALRY/RANGED/ARTILLERY/GENERAL/MONSTER only | **CODE EDIT**, plus `matchup_matrix.tres` re-authoring |
| 6 | Register faction in 4–6 separate hardcoded tables | see below | **CODE EDIT ×5** |
| 7 | Price the units | `ui/main_menu/quick_battle_menu.gd:16-45` `UNIT_COSTS` — a UI constant, 34 entries for 67 units | **CODE EDIT** |
| 8 | Suppression/CONTINUOUS actually fire | nothing sets `suppresses` or `CONTINUOUS`; step 4 is where you'd do it, untested | **CODE EDIT** |
| 9 | Armour penetration | does not exist. `armor` is an int in a save roll (`battle_constants.gd`, Warhammer WS/S/T table) — no penetration/angle/flank-armour model | **NEW SYSTEM** |

**Faction is registered in at least six places, with two different key spaces:**

| Registry | File:line | Keys |
|---|---|---|
| Generals | `unit_catalog.gd:43` | `human/undead/horde/lizardman` |
| UI faction list | `unit_catalog.gd:201` | `"All","Human","Undead",…` (title case) |
| Hatred taxonomy | `hatred_calculator.gd:18` | lowercase |
| Names + colours | `quick_battle_menu.gd:49,57` | lowercase |
| Zoo generals | `unit_zoo_controller.gd:161` | **`"Humans"/"Lizardmen"`** — pluralised, drifted |
| Campaign army colours | `campaign_system/map/map_enemy_army_3d.gd:37` | lowercase |
| Emblems + banners | `theme_pack.gd:17,42` | lowercase (this one at least is a Resource ✅) |

`unit_zoo_controller.gd` already uses different keys than everything else. That
is the drift bug class arriving on schedule, and nothing catches it.

**Verdict: adding a WW2 faction is roughly 60% code edit, 40% content.** For a
reusable engine that ratio should be inverted, and the code edits should be
confined to one place. Today they are spread across seven files in three
directories.

---

## Ranked blockers to a second game

### 1. Weapons are an enum, not content — the era seam ends here

`RegimentData.WeaponClass` (`regiment_data.gd:26`) is a 11-value enum whose
behaviour lives in a 200-line hardcoded static dict (`weapon_class_data.gd:225-436`).
The per-regiment override trio (`fire_pattern_override` / `reload_time_override` /
`scatter_override`, `regiment_data.gd:102-104`) is the right *idea* — but it can
only re-pattern an existing class. It cannot create one. And **it is used by zero
content** (0/67 `.tres`).

The fix is small and obvious: make `WeaponClassData` a `Resource` scanned out of
`battle_system/data/weapons/*.tres` exactly the way `FormationProfile` and
`AbilityData` already are. That pattern is already in the codebase twice; this is
copying it a third time. `RegimentData.weapon_class` becomes a `StringName` id.

- **Buys:** an entire era of weapons becomes authoring, not engineering. It is
  the single change that makes the WW2 claim true.
- **Sacrifices:** enum autocomplete and compile-time typo catching in the ~20
  `WeaponClass.X` code sites; the migration of 67 `.tres`; static-typed
  `match` on weapon class becomes string dispatch (slower, needs a cached lookup).

### 2. Nothing fails loudly — 196 orphan functions, 0 asserts

Verified individually, all zero-caller:

| Orphan | File:line | What it means |
|---|---|---|
| `_apply_separation_steering` | `regiment.gd:1326` | audit's find, still dead |
| `_enforce_arena_bounds` | `regiment_leader.gd:368` | audit's find, still dead |
| `_get_slope_defense_bonus` | `combat_manager.gd:396` | **high-ground defence bonus never applies** |
| `_get_height_modifier` | `combat_manager.gd:391` | same |
| `_get_flank_damage_modifier` | `combat_manager.gd:408` | flank damage computed elsewhere or not at all |
| `add_cover_zone` / `clear_cover_zones` | `los_system.gd:143,148` | **the whole cover system has no producer** |
| `get_cover_direction` | `terrain/cover_object.gd:34` | cover objects answer nobody |
| `process_melee_casualties` | `combat/casualty_processor.gd:33` | a whole extracted resolver, uncalled |
| `select_targets_ranked` | `ai/commander/target_selector.gd:119` | ranked targeting unused |
| `is_in_mud_zone` / `create_mud_zone_areas` | `terrain/blender_map_terrain.gd:207` | terrain effect never queried |
| `set_round_type` | `regiment.gd:2456` | see below |

`set_round_type()` is the sharpest example. It validates against
`get_available_rounds()` (`regiment.gd:2469`) and emits
`BattleSignals.round_type_changed` (`regiment.gd:2480`). Nothing calls it. The
live path is `task_fire_ranged.gd:257` writing `regiment.current_round_type = optimal_round`
**raw** — bypassing validation and the signal. So the 7-round-type artillery
ammo system (~100 lines of `RoundDef` in `weapon_class_data.gd:124-222`) is
AI-only, the player cannot select ammo, and the validated accessor is a fossil.
Two paths to one piece of state; the correct one is dead.

- **Fix:** a boot-time integrity pass — for every exported field and every
  `@export`-declared modifier, assert a consumer exists; for every signal in
  `BattleSignals`, assert ≥1 connection at battle start. Fail with `push_error`
  in debug builds. Plus `assert()` on preconditions in the resolvers (currently 0).
- **Buys:** exactly the class of defect that ate today's session. Nine of twelve.
- **Sacrifices:** startup time; noisy errors on deliberately-dormant seams (the
  CONTINUOUS/suppression path would trip it — which is arguably correct, it
  needs an explicit "dormant by design" annotation); and dev friction while the
  196 orphans get triaged into delete / wire / annotate.

### 3. The sim holds a concrete renderer — pillar 3 is already broken

`regiment.gd:183` declares `var sprite_overlay: SpriteFormation` — a concrete
type. It is touched **59 times in `regiment.gd`, 6 in `combat_manager.gd`**
(65 sim-side call sites into a render class), plus `sprite_test_controller.gd`
and `combat_integrity_probe.gd`. There is no renderer interface anywhere in
`battle_system/` — the directory listing has no `view/` or `render/` layer.

Worse, presentation constants are hardcoded in the sim by archetype
(`regiment.gd:466-479`): GENERAL → `sprite_scale = Vector2(3.5,4.2)`,
MONSTER → `(5.0,6.0)`, ARTILLERY → `(6.0,7.5)`, `height_offset = -1.5`. Those
are content values living in engine code, keyed on a fantasy archetype enum.

- **Fix:** the 65 call sites are almost all `set_*`/`play_*` — extract a
  `UnitView` interface (abstract, 4.5 `@abstract` is available per the audit),
  make `SpriteFormation` the first implementation, move the scale/offset/spacing
  magic numbers onto `RegimentData`.
- **Buys:** his 2D/3D decision stops being a rewrite. A Combat-Mission game can
  ship 3D squads against the same sim.
- **Sacrifices:** ~65 mechanical edits and a real risk of introducing exactly
  the "built but not connected" defect this analysis is complaining about — do
  it with the integrity pass (#2) already in place, not before.

### 4. Zero tests, zero CI, and the combat documentation has drifted

`tests/` holds 3 files (1,338 LOC), last modified **May 5–6** — over three
months stale. No GUT, no gdUnit (`addons/` has 6 plugins, all editors). No
`.github/`. Nothing runs them; the only reference to `tests/` outside the
directory is a *suggestion* in a prior war-room analysis
(`archive/2026-08-17_engine_audit/analysis/game_designer.md:62`).

And the formula documentation is already wrong. `debug/combat_debug_packet.gd:24`
declares the melee hit chance as `clamp(0.35 + (attack - defense) * 0.01, 0.08, 0.90)`.
The live resolver (`combat/melee_resolver.gd:218`) calls
`calculate_to_hit(att_ws, def_ws)` — **weapon skill**, off the Warhammer WS table
in `battle_constants.gd:76-79` (`TO_HIT_EQUAL = 0.50`). The debug packet also
re-derives `get_faction_units()` (`combat_debug_packet.gd:266`) from its own
`FACTIONS` const, duplicating `unit_catalog.gd:122`.

- **Fix:** three headless assertions run on every save — battle boots, a
  regiment kills a regiment, casualties land in the ledger. Delete
  `combat_debug_packet`'s duplicated formulas and have it *call* the resolver.
- **Buys:** the loud failure at the system level rather than the field level.
- **Sacrifices:** headless tests are explicitly against his working style
  (`no-headless-tests-while-coding`) — so this must be a commit-time or
  on-demand gate, never a background loop while he is in the editor.

### 5. UI is 100% code, and that is the biggest deletable pile

Measured: `battle_system/ui/` contains **12 `.gd` files and 0 `.tscn`**.
`battle_hud.gd` is **1,846 lines with 95 `.new()` calls**; `unit_card.gd` is
1,313 lines with 44. Project-wide: **68 `StyleBoxFlat.new()`**, **552
`add_theme_*_override()` calls**, and **0 Theme `.tres`** (I grepped every
`.tres` for `type="Theme"` — none).

For a second game this is the reskin cost. A studio changing art direction
today edits 552 call sites.

- **Buys:** ~1,200 LOC deleted (audit's estimate, consistent with what I see),
  and a reskin becomes one `.tres` swap. `ThemePack` already proves he
  understands the pattern — it just was never applied to the actual UI.
- **Sacrifices:** two to three days of dull work with no gameplay gain; scene
  files are harder to diff than code; and the runtime-generated layout is
  genuinely more flexible for the dynamic parts (unit card bar) than a fixed scene.

### 6. Content is authored blind — nothing validates a `.tres`

There is no validator. `RegimentData` has ~50 exports; a unit that ships with
`sprite_atlas = null` gets `push_warning` at `sprite_formation.gd:372` and
`:1360` and then renders nothing. `weapon_class = HANDGUN, max_ammo = 0` is a
silently mute unit. `ballistic_skill > 0` with `weapon_class = NONE` is a
contradiction nobody checks. `race` is set on 64 of 67 files — the 3 without it
fall through `FACTION_TO_RACE` and silently get no hatred.

- **Fix:** one `tools/validate_content.gd` that walks every `.tres`, asserts the
  cross-field invariants, and reports. It is maybe 150 lines and it is the
  cheapest item on this list.
- **Sacrifices:** it will fail on existing content and cost a cleanup pass;
  and every invariant encoded is a design freedom removed.

### 7. Duplication clusters that will double on a second game

- `unit_zoo_controller.gd` is **3,476 lines** — the largest file in the project,
  larger than `regiment.gd` (2,548) and `combat_manager.gd` (2,315). A dev tool
  outweighing the engine's core node is a signal that the tool re-implements
  engine behaviour rather than driving it.
- `scenes/artillery_test_controller.gd` (2,137) and `scenes/spell_test_controller.gd`
  (1,259) are the same shape. Three bespoke harnesses, ~6,900 LOC, all doing
  "spawn units, run combat, show numbers."
- 5 faction registries (table above) with 2 key spaces.
- Unit costs in a UI file rather than on the data resource.

---

## Priority order

Ranked strictly by *what blocks a second game*, not by pain.

| # | Item | Cost | Buys | Sacrificed |
|---|---|---|---|---|
| 1 | Weapons `.tres` registry (copy the FormationProfile pattern) | 2–3 d | The era pillar becomes true instead of aspirational | enum type safety; 67-file migration; string dispatch |
| 2 | Boot-time integrity pass + `assert()` in resolvers | 1–2 d | Kills the "built, never connected" class at the root | startup cost; must annotate deliberate seams; triage of 196 orphans |
| 3 | Content validator (`tools/validate_content.gd`) | 0.5 d | Authoring stops being blind; cheapest item here | existing content will fail; freedoms encoded away |
| 4 | Single faction registry (one `FactionDef` resource, 5 tables deleted) | 1 d | Adding a faction = one file | a migration touching UI, zoo, campaign, hatred |
| 5 | `UnitView` interface; scale/offset onto `RegimentData` | 2–3 d | 2D/3D decision stops being a rewrite; pillar 3 honoured | 65 mechanical edits, highest regression risk — do AFTER #2 |
| 6 | HUD → scenes + Theme `.tres` | 2–3 d | ~1,200 LOC gone; reskin = 1 file | pure cost, zero gameplay; worse diffs |
| 7 | 3 headless smoke assertions + delete duplicated formulas | 1 d | System-level loud failure | must not run while he is in the editor |
| 8 | Fold the 3 test controllers (~6,900 LOC) onto one harness | 3 d+ | Stops the third copy being written | large, no user-visible gain — genuinely deferrable |

**If only one thing ships: #2.** #1 is the pillar, but an engine that cannot
tell you a system is unwired will lose the WW2 content to the same defect class
that ate today, and nobody will know for weeks.

---

## What I would tell him not to do

- Do not add a `VEHICLE` unit type or an armour-penetration model yet. That is
  designing WW2, not making the engine capable of it. #1 and #4 make it a
  weekend later; doing it now hardcodes a guess into `matchup_matrix.tres`.
- Do not delete the 196 orphans wholesale. At least a dozen (cover zones, slope
  defence, ranked targeting, melee casualty processor) are *finished features
  with a missing last link* — deleting them destroys work. Triage, don't sweep.
- Do not touch `BattleSignals`, the `UnitCatalog` directory scan, or the sprite
  MultiMesh architecture. Those three are the parts a studio would keep.
