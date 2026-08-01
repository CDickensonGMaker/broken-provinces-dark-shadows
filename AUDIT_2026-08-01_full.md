# Full Audit — BP_RTS_Dark_Shadows
*2026-08-01, Wyrm. Retrospective audit of earlier project.*

## 1. Project identity

- **Engine:** Godot 4.6 (`project.godot` features) — README/CLAUDE.md say "4.5+", slightly stale.
- **What it is:** 2.5D isometric **Total War / Shadow of the Horned Rat / Dark Omen-style regiment battle game** — not base-building. Regiments of billboarded sprite soldiers, morale, formations, deployment phase, mercenary-contract campaign layer, battlefield spells/artillery.
- **Design doc:** `WIP\dark_shadows_bible.md` — genuinely excellent: 19 numbered sections, each with purpose / player-facing behavior / technical contract / dependencies; explicit pillars ("positioning over APM", "battles tell stories", "90s readability"); scope guardrails table. Plus `WIP\implementation_status.md` (bible-vs-code tracker), QUICKSTART, README, CLAUDE.md with a world-compass convention doc.
- **Lifespan:** 2026-05-02 → 2026-05-11 (14 commits, 9 days), then dropped mid-stride for RECONgame; 98 files uncommitted.

## 2. Codebase health

**Numbers:** 217 .gd files (excl. addons), **81,475 lines**, 82 scenes, ~2,275 functions in battle_system alone.

**Largest files:** `scenes\unit_zoo_controller.gd` 3,495 (dev scene); `battle_system\nodes\regiment.gd` 2,536; `battle_system\systems\combat_manager.gd` 2,226; `scenes\artillery_test_controller.gd` 2,139; `battle_system\ui\battle_hud.gd` 1,777; `battle_system\units\sprite_formation.gd` 1,546; `battle_system\nodes\projectile.gd` 1,355.

**Architecture — strong for a solo project:**
- Signal-bus architecture: `BattleSignals` / `CampaignSignals` autoloads, "no direct node references" stated and largely followed.
- Clean two-tier RTS movement: `regiment_leader.gd` (nav-mesh anchor) + formation slot solvers (`soldier_formation.gd` 3D blocks / `sprite_formation.gd` MultiMesh sprites) — the pattern the `rts-unit-movement` skill later codified.
- Real AI stack: behavior tree (`bt_node/bt_selector/bt_sequence/bt_condition`), strategic GeneralAI with named plays (`play_all_out_assault.gd`, `play_pin_and_flank.gd`), tactical `commander_ai.gd` (820 lines), `target_selector.gd`, AI personalities, and a **spatial hash** (`battle_system\ai\spatial_hash.gd`, 324 lines).
- Perf discipline in the hot path: `combat_manager.gd:_process` (line 2018) uses staggered bucket updates, timer-refreshed cover-object cache instead of per-hit `get_nodes_in_group`, drift-free tick accumulation, self-instrumented `[PERF_WARN]` when a resolve pass exceeds 16 ms. Commits `9c3fbe2` / `22e44be` show deliberate perf passes.
- `battle_system\data\battle_constants.gd` centralizes balance values with docs — magic numbers actively retired (`ea205b0`).

**Smells:**
- **33 autoloads** (CombatManager, MoraleSystem, BattleTide, CorpseField, BoneDropManager, SpriteEffectPool, …) — everything global, order-dependent, untestable in isolation.
- **God script:** `regiment.gd` (2,536) holds state machine + movement + combat glue + `find_child("PlayerDeployment", true, false)` at line 2205 — string-based scene coupling violating its own signal law.
- **Duplicated soldier visual systems:** `soldier_formation.gd` (684, 3D blocks) and `sprite_formation.gd` (1,546, sprite MultiMesh) both live, both referenced from `regiment.gd` — transition never completed.
- **5 overlapping test harnesses** (`stress_test_runner.gd`, `battle_simulator.gd`, `melee_duel_runner.gd`, `tools\combat_stress_test.gd`, `combat_stress_test_runner.gd`) + 3 unit tests.
- Debug prints in the hot path (`[MELEE STATUS]` every 120 frames in combat_manager).
- **Typing good, not perfect:** ~4,444 typed vars vs ~628 untyped; ~1,710/2,254 functions with typed returns. Old files (`regiment.gd`) still `func _process(delta):`.
- TODO/FIXME density: **9 hits** total — kept clean.

## 3. Content

- **83 regiment resources** across **7 factions** (empire 34, greenskin 15, skaven 11, dwarf 10, undead 6, neutral 4, woodelf 3).
- **16 spells** (fireball, ice_storm, waaagh, corpse_mire, death_ray, …).
- **33 battle maps** (plains, forests, swamps, coastal, mountain passes, 5 villages, city siege, 3 large sieges, winter, stress-test maps).
- **Campaign layer:** 23 regions, per-region settlements, 18 tiered building resources, 5 contracts, general traits, calendar + weather scheduler, 3D campaign map (`campaign_map_3d.gd`, 705 lines).
- 205 unit sprite atlas files with per-unit `.tres` atlas definitions; 86 GLBs.
- **Automated balance simulation actually ran:** `tools\stress_test_results.txt` is a full round-robin matchup matrix (every unit vs every unit, 20 runs each).

## 4. Assets

- assets/ ≈ 155 MB: models 87 MB (73 MB in `assets\models\buildings`), audio 23 MB, sprites 21 MB, textures 13 MB, maps 11 MB.
- **Repo bloat:** `.git` 424 MB (binary GLBs re-committed; one early commit says "Remove sprites and textures from repo" but they came back), `.godot` cache 319 MB → 1.3 GB total on a near-full disk.
- Root junk: `battle_system.zip` (stale snapshot), `soldier_regiment.glb`, `sothr sprite proper order.txt`, `coc_chars\` (2.2 MB CatacombsOfGore characters), `sothr_sprites_labeled\` (28 MB).
- **The big one — IP:** `sothr_sprites_labeled` are labeled sprites ripped from *Shadow of the Horned Rat*; the roster is literally the Dark Omen/Warhammer roster (blackorc, clanrats, skaven eshin, waaagh, mccapt, vanheims, leit9th, ragnar). `tools\darkomen\` documents extracting assets from the retail game. **Fan remake — commercially unshippable as-is.** Fine as a learning project; permanently caps the ceiling.
- Misfiled: `First Playtest since our new update.txt` at root is **RECONgame playtest notes** (firebase, VC, AK47/RPD/Mosin) saved into the wrong project.

## 5. Git state

- Single branch `main` → `origin/main`, 14 commits, sensible messages, last `c39de50` 2026-05-11.
- **98 dirty entries since May 11:** 58 modified (regiment balance passes, spell data, commander AI, spatial_hash, GLBs) + 40 untracked — an entire finished-looking **artillery/war-wagon + new-spells wave** (`artillery_targeting.gd`, `ammo_selector.gd`, `mana_system.gd`, `flocking_behavior.gd`, 5 new spells, artillery test range, pathfinding_test tool) never committed. ~3 hours of mtimes after the last commit, then silence.

## 6. Completeness

Per `WIP\implementation_status.md`: M1 done, M2–M4 partial, M5 planned, M6 (sieges) and M8 (content/balance) not started. Missing: pre-battle briefing, post-battle resolution/casualty carryover, AI pre-deployment, difficulty scaling, save system, full campaign→battle→campaign loop. **A playable battle sandbox with a campaign skeleton** — strong vertical slice of the battle layer at ~50–60% of the bible's scope. Quick-battle menu, unit zoo, HUD, deployment, weather, day/night (sky_3d), audio manager all exist.

## 7. RTS performance risks

- Design targets 200–1,500 soldiers; MultiMesh + bucketed combat + spatial hash are the right tools and were measured (siege_stress_test / blender_map_stress_test; `7f788f9 Fix combat rubber-banding and add stress test mode`).
- Remaining risks: 45 `_process/_physics_process` implementations (many autoloads tick every frame regardless of battle state); `regiment.gd:1823` does `get_nodes_in_group` in enemy-search; per-soldier morale (`unit_morale.gd`, 682 lines) is O(soldiers) per event; the abandoned visual system still costs if instanced. Nothing fatal at 1,500 men, but untested above the stress maps.

## 8. Strengths worth carrying forward (→ RECONgame / RealVietnamRTS)

1. **The bible format** — section-per-system with technical contract + dependencies, written to be consumable one section at a time. Better-structured than anything since; RealVietnamRTS's Game Bible should copy this template.
2. **implementation_status.md** — living bible-vs-code delta table. Cheap, brutally honest; neither current project has one.
3. **Two-tier movement + spatial hash** — directly reusable squad movement for any RTS.
4. **Automated balance round-robin** — self-simulating balance is exactly what RealVietnamRTS will need.
5. **Bucketed combat ticks with self-instrumenting perf warnings** — proven pattern for many-unit combat.
6. **battle_constants.gd** — one documented tuning file.
7. **World compass convention doc** — the kind of convention that prevents the orientation bugs RECONgame later fought.

## 9. Top improvements, prioritized

1. **Commit or shelve the May 11 work.** 98 dirty files incl. a whole artillery feature — one disk failure from gone. Only urgent item.
2. **Decide the project's fate explicitly.** Warhammer IP + ripped SotHR sprites = never ships. Either archive as a reference repo (10-line ARCHIVED.md stating what to mine), or re-skin into original IP — campaign region names (Blackmere, Dreadfen, Gloamwood) are already original and CoG-universe-compatible; sprites and roster names are the infringing part.
3. **Shrink the repo:** delete `battle_system.zip`; move `sothr_sprites_labeled` (28 MB) and `coc_chars` out; `git gc`/history rewrite only if ever published (424 MB .git).
4. **Move the misfiled RECONgame playtest notes** to RECONgame's production folder — they contain real design decisions (village chunks, tunnel destruction, squad AI complaints).
5. If revived: kill one of the two soldier-visual systems, split `regiment.gd`, consolidate the 5 stress harnesses into one, gate autoload `_process` on battle-active.

## Bottom line

A surprisingly disciplined 9-day sprint — 81k lines, real AI, real perf engineering, the best-structured design bible of any project here — that is fatally a Warhammer fan remake and was dropped mid-feature for RECONgame. Its value now is as a **pattern quarry** (bible format, status tracker, spatial hash, balance simulator, bucketed combat), not a shippable game.
