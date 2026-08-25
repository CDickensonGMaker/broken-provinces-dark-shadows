# Technical Director — independent analysis

Every number below was measured in this repo today. Paths are repo-relative.

---

## 1. The diagnosis, in one sentence

The nine defects in the briefing are not nine defects. They are nine *symptoms of
one missing organ*: **nothing in this project can distinguish "built" from
"connected."** A AAA engine's defining property is not better code — it is that
the build refuses to be green when a system is authored and unreachable. This
repo has 92,247 lines of GDScript, 545 `.tres` content resources, 83 scenes, and
**zero automated checks that run without a human typing a command.**

I found defect **#10** of the identical shape in twenty minutes of grepping, and
it is bigger than any of the nine. See §3.

---

## 2. Measured state of the union

| Thing | Measured | Where |
|---|---|---|
| GDScript LOC (excl. `.godot`, `archive`) | 92,247 across 254 files | — |
| CI configuration | **none** — no `.github/`, no `Makefile`, no workflow file | repo root |
| Git hooks | **none** — `.git/hooks` contains only `.sample` files | — |
| Test framework (GUT / gdUnit4) | **none installed**; `addons/` holds 6 editor plugins only | `addons/` |
| Hand-rolled test scripts | 3, totalling 1,338 lines | `tests/*.gd` |
| Probes / harnesses | 6 runnable, 17 tool scripts | `tools/` |
| Probes that return a **failing exit code** | **2 of 6** | see §5 |
| `assert()` calls in the entire codebase | **0** | — |
| `print(` calls | 1,060 | — |
| `push_error(` calls | 66 | — |
| `push_warning(` calls | 97 | — |
| Autoloads | **32** (of which 20 battle-scoped) | `project.godot:22-56` |
| Autoloads with a `battle_scope_changed` handler | **7** | §4 |
| Signals declared (project, excl. addons) | 219 total; ~207 outside addons | — |
| Signals **declared, never emitted, never connected** | **23** (excl. 2 in addons) | §6 |
| Signals **emitted, nothing listening** | **80** (excl. 12 in addons) | §6 |
| Signals **connected, never emitted** | 2 (`general_died`, `region_captured`) | §6 |
| Functions defined with **zero references anywhere** | 303 | §7 |
| Save schema version written | `"save_version": 2` at `campaign_system/systems/campaign_manager.gd:228` | — |
| Save schema version **read** anywhere | **never** — one grep hit in the whole repo | §8 |
| `export_presets.cfg` | **absent** — the project has never been exported | repo root |
| `create_timer` sites (excl. addons) | 69 | — |
| `func _process(` implementations | 56 | — |

Two facts from this table are the whole story: **0 asserts** and **2 gating
probes**. Everything else follows.

---

## 3. Defect #10, found today: the entire campaign strategic layer is inert

This is the single most important finding in my analysis. It is the same shape as
all nine, but it spans four systems and hundreds of content files.

**`BattalionData.apply_replenishment()` (`campaign_system/data/battalion_data.gd:152`)
has zero call sites.** Verified by grepping every `.gd`, `.tscn` and `.tres` in
the repo for `replenish` (case-insensitive): the only hits are the definition,
comments, and data.

What is downstream of that dead function:

| Authored | Evidence | Reality |
|---|---|---|
| `base_replenishment` on **~50 settlement resources** (0.05–0.15) | `campaign_system/data/settlements/*.tres` | never read |
| `replenishment_bonus` on **14 building resources** | `campaign_system/data/buildings/*.tres` | never read |
| `SettlementData.get_total_replenishment()` | `settlement_data.gd:148` | **zero references** |
| `BuildingManager.global_replenishment_bonus` | `building_manager.gd:13,181,207` | written twice, **never read** |
| The trait `logistics_expert`, promising "+20% replenishment rate after battles" | `campaign_system/data/traits/logistics_expert.tres:17` | promises an effect that cannot occur |
| Today's dilution fix `_dilute_veterancy()` | `battalion_data.gd:180` | correct — and unreachable, because its only caller is `apply_replenishment` |
| Signal `replenishment_applied` | `campaign_system/signals/campaign_signals.gd:68` | declared, never emitted, never connected |

And the same hole, twice more in the same layer:

- **Attrition is dead.** `BattalionData.apply_attrition()` (`battalion_data.gd:198`)
  and `RegionData.should_apply_attrition()` (`region_data.gd:163`) both have zero
  references. `attrition_applied` and `supply_changed` are declared-and-dead
  signals.
- **Buildings can never be built.** `BuildingManager.start_construction()`
  (`building_manager.gd:76`) has zero callers, and `register_settlement()`
  (`building_manager.gd:22`) — the only thing that populates `settlements_cache`
  — also has zero callers. The cache is permanently empty, so
  `get_all_settlements()`, `get_total_income_from_buildings()`,
  `get_unlocked_units()` and `get_equipment_bonuses()` all return empty over an
  empty dictionary. `BuildingManager` *is* correctly hooked to
  `CampaignSignals.turn_ended` (`building_manager.gd:19`) — the tick fires every
  turn into a system with no data. Loud plumbing, no water.

`CampaignManager.end_turn()` (`campaign_manager.gd:119-138`) is the proof: it
pays upkeep, refreshes movement, increments the turn. Replenishment, attrition,
construction, supply — none of them are in the turn loop. Four systems, ~800
lines, ~70 content resources, zero execution.

**Note the pattern precisely: it is not that the code is wrong. Every one of
these functions is correct. The call site was never written, and no artifact in
the project — not a test, not a probe, not a warning — was capable of noticing.**

---

## 4. Lifecycle: two competing reset mechanisms, neither complete

There are **two** battle-lifecycle signals, and systems pick one arbitrarily:

- `battle_scope_changed(active)` — emitted at `battle_manager.gd:151,169`;
  **7 subscribers**: `ai_autoload`, `ambient_battlefield`, `battle_tide`,
  `los_system`, `morale_system`, `deployment_manager`, `combat_manager`.
- `battle_started` / `battle_ended` — emitted from **three** different places
  (`battle_manager.gd:327,572`, `combat_manager.gd:359`, `siege_manager.gd:155`);
  ~14 subscribers, including `corpse_field`, `bone_drop_manager`,
  `reinforcement_manager`, `audio_manager`.

That is 21 systems using two mechanisms with different emit points and no
ordering guarantee. Of the 32 autoloads, these carry mutable battle state with
**no reset path on either signal**:

| Autoload | State | Reset function | Callers of it |
|---|---|---|---|
| `CombatState` | per-entity flag side-table | `reset_combat_state()`, `reset_engagement_flags()` (`combat_state.gd:140,150`) | **0 each** |
| `BattleTransition` | 10 vars / 3 collections | `clear_battle_data()` (`battle_transition.gd:454`) | **0** |
| `LOSSystem` | 3 collections | `clear_cover_zones()` (`los_system.gd:148`) | **0** |
| `CombatEffects` | 1 collection | `clear_all_effects()` | **0** |
| `AbilityEffects` | 5 collections | `clear_all_effects()` | **0** |
| `SpellEffects` | 2 collections | `clear_all_effects()` | **0** |
| `FormationDragHandler` | 20 vars / 3 collections | none exists | — |
| `ReinforcementManager` | 11 vars / 4 collections | none exists | — |
| `AudioManager` | 34 vars / 11 collections | none exists | — |
| `SelectionManager` | 11 vars / 2 collections | `clear_selection()` — called internally only | — |
| `BattleManager` | 11 vars | none exists | — |

The only cross-system `clear_all_effects()` call in the repo is
`spell_effects.gd:388` calling it on the *sprite pool*. So five "clear this
battle's state" functions exist and none of them is ever invoked by a battle
ending. Battle 2 of a session inherits battle 1's effect pools, cover zones,
combat flags and transition state.

`LOSSystem` deserves a separate note: its one public query,
`is_visible_to_team()` (`los_system.gd:112`), has **zero references**. An
autoload runs every battle and no gameplay code asks it anything.

The audit's Phase 5.1 (demote the 20 battle autoloads into `battle_systems.tscn`)
fixes this at the root, and I endorse it — but note it fixes the *reset* bug
class, not the *unwired* bug class. They are different diseases.

---

## 5. Probe infrastructure: what it covers and what it cannot

| Probe | Gates? | What it proves |
|---|---|---|
| `tools/battle_map_boot_probe.gd:29` | **YES** — `quit(1 if _failures)` | all 33 battle maps generate terrain, bake nav, and produce a crossable path |
| `tools/campaign_loop_runner.gd:155` | **YES** — `quit(1 if _failures)` | campaign→battle→campaign loop survives |
| `tools/terrain_probe.gd:34` | YES | terrain generation |
| `tools/combat_integrity_probe.gd:82` | **NO** — `quit(0)` unconditionally; its own header says *"Informational exit: always 0 … don't gate on a threshold nobody has set"* | measures time-to-first-damage and adjacent-idle; a human must read the numbers |
| `tools/trait_audit.gd:61` | **NO** — bare `quit()` | prints trait counts and dead-modifier usage; the `DEAD` list at line 25 is **hand-maintained** and must be edited by a human when a modifier gets wired |
| `tests/test_*.gd` | NO — bare `quit()` in all three | statistical melee/AI sanity via mock objects, printed for a human |

So: the project can prove **a map boots** and **the loop closes**. It cannot
prove any *gameplay system is reachable*. That is exactly the gap all ten defects
fell through. `trait_audit.gd` is the closest thing to the right idea in the
repo — it explicitly hunts "content promising an effect the game never applies" —
but it is manual, hand-listed, and non-gating.

Also worth naming: `combat_integrity_probe` measures 90 seconds at three army
sizes with `time_scale=2`. That is a several-minute run. It cannot be a
pre-commit hook; it is a nightly. The wiring check I propose in §9 runs in
seconds and *can* be.

---

## 6. The signal graph is 40% noise

Of ~207 project signals (addons excluded):

- **23 are declared and completely inert** — never emitted, never connected.
  Concentrated in the bus files: `battle_signals.gd` (`ai_play_completed`,
  `ai_order_issued`, `reinforcements_requested`, `unit_resupplied`,
  `entered_supply_range`, `left_supply_range`) and `campaign_signals.gd`
  (15, including `campaign_saved`, `campaign_loaded`, `army_created`,
  `region_entered`, `settlement_selected`, `enemy_army_spawned`).
- **80 are emitted with nothing listening.** Some are legitimate public API on
  reusable nodes. Many are not: `general_ai.play_started`/`play_completed`,
  `unit_morale.unit_shattered`, `siege_manager.siege_won`,
  `siege_manager.victory_points_changed`, `capture_point.capture_progress_changed`,
  `veterancy_system.xp_gained`, `stamina_system.wear_state_changed`,
  `battle_signals.unit_morale_changed`, `unit_exhausted`, `unit_recovered`,
  `reinforcements_arrived`, `formation_reform_started/completed`,
  `campaign_signals.general_trait_unlocked`, `general_rank_advanced`.
- Only **21 signal connections exist in scene files** (17 `pressed`, 2 `toggled`,
  1 `value_changed`, 1 `item_selected`). Essentially all wiring is imperative
  code, so nothing is visible in the editor and nothing is diffable as data.

`general_trait_unlocked` and `general_rank_advanced` being emitted-into-the-void
is the briefing's trait defect still half-present: the unlock now happens, but no
UI or feedback path consumes it. The player earns things silently.

`general_died` and `region_captured` are the inverse trap — something *listens*
for them and they are never emitted. A listener that never fires is invisible
forever; this is how "the general died and nothing happened" ships.

---

## 7. Dead code at scale

303 functions in the project source are defined and referenced nowhere in any
`.gd`, `.tscn` or `.tres`. Many are harmless accessors on reusable data
resources. The dangerous subset are the ones that look like live systems:

- `combat_manager.gd:391,396,408,414,1057` — `_get_height_modifier`,
  `_get_slope_defense_bonus`, `_get_flank_damage_modifier`,
  `_get_flank_morale_modifier`, `_calculate_casualties`. Height and flank
  modifiers are *core tactical promises of the genre* sitting uncalled.
- `veterancy_system.gd:127` — `demote_one_level()`. Today's dilution fix
  correctly went through `_dilute_veterancy`; this function is the *old wrong
  path* left in place. It still writes `current_level` without touching
  `current_xp` — precisely the drift the fix's own comment warns about
  (`veterancy_system.gd:104-107`). It is a loaded gun for the next author.
- `regiment.gd:1326` `_apply_separation_steering`, `regiment_leader.gd:368`
  `_enforce_arena_bounds` — already named in the engine audit, still present.
- `unit_card.gd:609,694,800,890` — four vestigial alias wrappers whose only body
  is a call to the `_throttled` version that actually runs. Harmless, but they
  make a grep for "is the card updating?" return the wrong answer, which is how a
  reviewer concludes a system is wired when it isn't.

The count matters more than any individual entry: **303 zero-reference functions
is the ambient noise floor that made ten unwired systems invisible.** You cannot
notice one dead function in a codebase where three hundred are normal.

---

## 8. Save/load: no versioning discipline, and silent field drift

`campaign_manager.gd:228` writes `"save_version": 2`. **Nothing in the repo ever
reads it.** `load_save_data()` (`campaign_manager.gd:239`) branches on
`data.has("name")` and `data.get(key, default)` — schema-sniffing, not
versioning. There is no migration function, no rejection of a future version, and
no way to say "this save is too old." The first time a save shape changes
incompatibly, the loader will silently produce a half-populated campaign, exactly
as v1 did (its own comment at `campaign_manager.gd:311-314` records that v1
"dropped 14 of 15 probed fields — loaded armies came back as bare-stat generic
infantry").

And v2 has the same disease already. `REGIMENT_SAVE_FIELDS`
(`campaign_manager.gd:315-329`) is a **hand-maintained list of 46 field names**
against `RegimentData`'s **59 `@export` properties**
(`battle_system/data/regiment_data.gd`). Diffing them, these are not saved:

| Dropped field | Consumed by | Consequence |
|---|---|---|
| `kills_per_wound` | `melee_resolver.gd:399,499` | trolls/giants/dragons — **shipped this session** — revert to 1 kill per wound after a campaign load |
| `aura_casualty_resistance` | `morale_system.gd:418` | hero aura stops reducing cascade pressure |
| `aura_threshold_bonus` | `commander_ai.gd:452` | AI stops seeing allied aura resilience |
| `artillery_model`, `_scale`, `_pieces_count`, `_direction`, `_spacing` | `artillery_formation.gd` | artillery regiments load without their gun configuration |
| `sprite_texture`, `unit_card_portrait`, `faction_color` | rendering / HUD | visual identity lost (`sprite_atlas` and `granted_spells` *are* handled by path at `:342-350`) |

That is a live, unnoticed regression on a feature merged today. The mechanism is
the defect pattern again: add an `@export`, forget the list, no error.

---

## 9. Recommendations, ranked by "what would a studio refuse to ship without"

Ranked strictly. Each names its cost and what it sacrifices.

### R1 — The wiring manifest and its gate (`tools/wiring_probe.gd`)
**The thing this project is missing.** A single headless, gating tool that fails
the build on all four dead-link shapes at once:

1. every `signal` in `battle_signals.gd` / `campaign_signals.gd` is emitted at
   ≥1 site **and** connected at ≥1 site, or is listed in an explicit
   `KNOWN_UNWIRED` allowlist with a reason;
2. every `@export` on `RegimentData` / `GeneralProfile` / `BattalionData` is
   either in the save field list or in an explicit `NOT_PERSISTED` allowlist
   (this alone catches §8 automatically, forever);
3. every gameplay modifier a `.tres` sets to a non-default value has ≥1 read site
   (generalise `trait_audit.gd`'s hand-written `DEAD` list into a computed one);
4. every public function on the 32 autoloads has ≥1 external caller or is
   allowlisted.

The allowlists are the design: an unwired thing becomes a *deliberate, reviewed,
dated line in a file* instead of an accident. `trait_audit.gd:22-27` already
proves he understands this pattern — it just needs to be computed and gating.

- **Cost:** 1.5–2 days. Pure GDScript over source text plus `ClassDB`/
  `get_property_list()` reflection. No new dependencies.
- **Buys:** every one of the ten defects, and every future one, becomes a red
  build within seconds of being introduced.
- **Sacrifices:** the allowlists will be long at first (23 dead signals, 80
  unheard emits, 13 unsaved fields, ~300 uncalled functions) and populating them
  honestly is a day of tedious triage. Some legitimate public API will get
  allowlisted and the file will rot if nobody prunes it. It also adds friction to
  the "build the whole system, wire it tomorrow" workflow — which is the point,
  but it *is* a cost against his velocity.

### R2 — Make failure loud: 0 asserts is unacceptable
1,060 `print()` against 66 `push_error()` and zero `assert()`. Adopt three rules:
every early-return guard that means *"this cannot happen"* becomes
`assert()` + `push_error()`; `DebugFlags` gates `print`, never `push_error`;
and the boot path asserts its invariants (all 32 autoloads resolved, nav map
answering, terrain service present).

- **Cost:** 1 day for the ~50 highest-value guard sites; ongoing thereafter.
- **Buys:** the `Array -> Array[Node]` class of error would have surfaced on the
  first run instead of the tenth day. Asserts are stripped in release builds, so
  there is no shipping cost.
- **Sacrifices:** noisy editor sessions for a while, and some asserts will be
  wrong and will fire on legitimate states, costing debugging time to calm down.

### R3 — Run it automatically, or it does not exist
A `run_checks.ps1` (or `.sh`) invoking, in order: parse check
(`godot --headless --check-only`), `wiring_probe`, `trait_audit`,
`battle_map_boot_probe`, `campaign_loop_runner` — plus a **pre-commit hook** that
runs the first three (seconds) and leaves the two slow scene probes to a manual
or nightly call.

- **Cost:** half a day, including making `trait_audit` and the three `tests/*.gd`
  return real exit codes.
- **Buys:** the difference between "we have probes" and "the probes protect us."
  A studio's actual definition of CI for a solo dev is a hook that cannot be
  forgotten.
- **Sacrifices:** commit latency, and the hook *will* be bypassed with
  `--no-verify` on a bad day. Pillar 5 (never push to the public remote) means
  GitHub Actions is off the table — this must be local, which means it is only as
  strong as his discipline. Accept that; local is still infinitely better than
  nothing.

### R4 — One lifecycle, one owner
Collapse `battle_started`/`battle_ended`/`battle_scope_changed` into a single
ordered contract, and make it *enforced*: a `BattleScoped` interface (or a plain
`reset_battle_state()` method convention) that the wiring probe requires of every
battle-scoped autoload. Then execute the audit's Phase 5.1 demotion into
`battle_systems.tscn` so `_ready`/`_exit_tree` does the work natively.

- **Cost:** 3–4 days (the demotion is the bulk; ~20 autoload references across
  the codebase, plus the boot-order magic delays at `battle_manager` 1.0s /
  `battle_scene` 2.0s must become signal awaits or the demotion will race).
- **Buys:** kills the multi-battle state bug class at the root; gives 11
  currently-unresettable systems a reset path; deletes the hand-rolled scope
  machinery.
- **Sacrifices:** it is the single riskiest refactor on this list. Twenty
  autoloads becoming scene children changes initialisation order in ways the
  current 2.0s sleeps are papering over. Budget a full day of the boot probe
  screaming. **Do R1 first** — you want the wiring gate in place *before* you
  move 20 systems, or the refactor becomes defect #11 through #20.

### R5 — Save/load as a versioned contract
Read `save_version`. Add a `_migrate(data, from_version)` chain with one function
per version step, and **reject** versions newer than the build with a real error
dialog. Replace `REGIMENT_SAVE_FIELDS` with reflection over
`get_property_list()` filtered by an explicit `@export_group`-derived skip list
(R1 check #2 then becomes trivially enforceable).

- **Cost:** 1–1.5 days.
- **Buys:** save compatibility stops being an accident. This is genuinely on the
  "AAA will not ship without it" list — a strategy game whose campaign saves
  silently degrade is unshippable, and it *is currently silently degrading*.
- **Sacrifices:** reflection-based saves are larger and slower than a hand list,
  and they persist fields you may later wish you hadn't (every persisted field
  becomes a migration obligation). Also, migration chains are code you must keep
  forever.

### R6 — Export a build
There is no `export_presets.cfg`. The project has never been packaged. Until a
`.exe` is produced and launched from outside the editor, an entire category of
defects (missing-resource-on-export, shader compile hitches, `user://` path
assumptions, editor-only `tool` behaviour) is completely unmeasured.

- **Cost:** half a day for the first preset + Shader Baker wiring (the audit
  already flags 68 runtime `StyleBoxFlat.new()` calls and runtime shader
  materials as first-contact hitch sources).
- **Buys:** the first honest performance number and the first honest asset-
  integrity check. A studio's very first CI job is "does it build."
- **Sacrifices:** it will surface a pile of packaging bugs he does not want to
  fix this week, and it competes directly with feel work. Pillar 5 also means the
  artefact can never leave his machine, so this buys correctness, not
  distribution.

### R7 — Enforce the visual-agnostic pillar mechanically
Pillar 3 says sim code must not assume 2D or 3D. Right now the boundary is
*mostly* clean — `battle_system/` has **zero** references to `CampaignManager`,
`CampaignSignals` or `campaign_system/`, which is genuinely good architecture and
worth saying out loud. But visual types leak into the sim in 11 files
(`regiment.gd`, `combat_manager.gd`, `projectile.gd`, `corpse_field.gd`,
`bone_drop_manager.gd`, `combat_audio.gd`, and 5 data resources). Add a wiring-
probe rule: no file under `battle_system/{systems,nodes,ai,morale}` may name
`MultiMesh`, `Sprite3D`, `Texture2D` or `SpriteUnitAtlas`.

- **Cost:** 2–3 days to extract a presentation layer behind the existing
  `BattleSignals` bus (which the audit correctly calls the healthiest part of the
  project — build on it, don't touch it).
- **Buys:** the 2D/3D decision stays genuinely open, and "reusable across eras"
  becomes structurally true rather than aspirational.
- **Sacrifices:** indirection cost at the hottest call sites (casualty spawn,
  corpse placement) in a project already fighting for 40v40 realtime. And it is
  the recommendation most likely to be premature — see the caveat below.

---

## 10. What I would explicitly NOT do

- **Do not build a unit-test suite.** Installing GUT and writing tests for
  `melee_resolver` would have caught **zero** of the ten defects — every one of
  them is a *wiring* defect, not a *logic* defect. The logic is correct in all
  ten cases. Unit tests would consume weeks and protect the one part of the
  codebase that is not failing. The wiring probe is the cheap, targeted
  instrument; a unit-test suite is the expensive, mistargeted one.
- **Do not chase the 303 dead functions to zero.** Triage the ones that look like
  live systems (§7), allowlist the accessors, move on. Deleting reusable data-
  resource accessors makes the engine less reusable, which is the stated goal.
- **Do not do R7 before R1–R4.** The visual-agnostic extraction is the most
  architecturally satisfying item here and the least urgent. His 2D/3D decision
  being open costs nothing today; ten unwired systems cost something every day.

---

## 11. Ordering, and the one thing I would fight for

**R1 → R3 → R2 → R5 → R4 → R6 → R7.** R1 and R3 together are three days and
change the failure mode of the entire project permanently. R4 is the biggest
architectural win but must come *after* the gate exists.

The one thing I would refuse to move on: **R1 before any further feature work.**
The evidence is not the nine defects in the briefing — it is defect #10, which I
found today, which spans four systems and seventy content files, which nobody
noticed, and which nothing in this project *could* have noticed. Every day
without the gate, the odds of #11 are unchanged. A prototype is a thing that
works when you watch it. An engine is a thing that tells you when it stopped.
