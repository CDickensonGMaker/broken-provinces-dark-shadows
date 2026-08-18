# ENGINE 100% BACKLOG — ruled by Caleb 2026-08-17

## Standing rulings (do not re-litigate)

- **Godot 4.7.** Binary: `C:\Users\caleb\_tools\godot47\Godot_v4.7-stable_win64.exe`. Never open with any other version.
- **Engine before campaign.** Finish the battle/combat engine (65% → 100%) BEFORE the grand-campaign loop phase. This supersedes the audit's loop-first recommendation and the 8/1 "Empty Throne first" sequencing.
- **First game: medieval fantasy, 4 races** — Lizardmen, Skeleton Undead, Human armies, Orc & Goblin horde. Imperial (turn-of-century) later; engine must stay expandable to WW1 / WW2 / modern.
- **Merc-contract campaign model kept** (easy to change later).
- **Soldier visual type (2D sprite vs PSX 3D) still ON THE FENCE** — no new art investment; code stays visual-agnostic; SpriteFormation remains the live path; rip sprites stay as private placeholders only.
- Repo stays un-pushed while rip art is inside it (public-repo question still open with Caleb).

## What "100%" means (waves)

### WAVE 1 — Boot on 4.7 + battles playable (IN PROGRESS 8/17)
- [ ] project.godot features 4.6 → 4.7
- [ ] stress_test_mode / auto_start_battle default FALSE; explicit true only on the stress maps
- [ ] Battle rig runtime injection (camera + HUD + selection + light + environment) for all 33 maps
- [ ] Fix `use_sprite_soldiers = null` corrupt exports (2d_map_battle_scene, prototype_battle)
- [ ] cannon reload_time debug 2.0 → 15.0 (weapon_class_data.gd:298)
- [ ] blender_map_terrain.gd fresh-NavigationMesh law violation
- [ ] Buildings/props into the nav bake (wire _add_to_navigation_group) — units must not path through buildings
- [ ] Headless boot verification at wave end (battle_map_boot_probe across 33 maps + battle_scene) — suite at wave END only, per standing rule
- [ ] README/CLAUDE.md: 4.7, D:\ location

### WAVE 2 — Engine/content split + de-Warhammer the CODE
- engine/ vs content/ folder split; UnitCatalog out of the engine (manifest injected per game)
- Kill the 6 name-sniffing sites (hatred_calculator, weapon-from-name, spear-from-name, large-target keywords, color-literal spell dispatch, emblem/banner string maps)
- ThemePack resource for ~45 hard-coded asset paths; sever BattleTransition via BattleContext
- Enums → resources: abilities → unit archetypes (+ data matchup matrix) → formation profiles
- Fantasy psychology (fear/terror/frenzy/hatred) becomes an optional module flag path, not baked fields
- Gate the 330 unconditional prints behind DebugFlags

### WAVE 3 — Battle feature completion (bible M2–M6 battle-side)
- Deployment phase reachable end-to-end; AI pre-deployment; difficulty plumbing actually settable
- Infantry firing-state visuals (fire/reload/aim rows) — data model now, art whenever his sprite/3D ruling lands
- fire_pattern / reload_time / scatter as RegimentData overrides (kills the dead fire_mode duplicate)
- FirePattern.CONTINUOUS + suppression morale channel (future eras; costs little now)
- Siege completion: walls/gates in play, siege objectives real (ties to Wave 6 placement)

### WAVE 4 — 4-race content restructure (fantasy game #1)
- Factions → humans / undead / orcs_goblins / lizardmen (original names, no GW strings anywhere)
- Rosters re-stated from existing .tres (empire→humans, greenskin→orcs_goblins, undead→undead; lizardmen NEW — re-stat donors, needs Caleb's roster ideas)
- Purge GW regiment names + faction strings; rip atlases remain placeholder-only pending visual ruling
- Balance round-robin re-run per race (tools/run_stress_test.gd)

### WAVE 5 — Terrain: PSX battle maps with water + bridges
- Per the 8/17 terrain decree (war_room/analysis/terrain_director.md): fords first, water-as-navmesh-hole, bridge deck = baked island, NO NavigationLink3D
- Back-port RECON water geometry (carve accumulation fixed to max-not-sum; d520cfa3 winding fix carried)
- POISON files never ported: RECON terrain_config / heightmap_storage / terrain_engine
- battle_map_boot_probe guards every port

### WAVE 6 — Towns & buildings
- Blender join-meshes re-export of the CoG kit (+ decimate modular blocks / willow_dale)
- BUILDING_MODELS 9 → 51; objective-aware placement (landmark per named CapturePoint, wall rings)
- Merge placement: BP spatial half + CoG towns-JSON data half; roads + door-facing; kill y=0 hardcode

## Found during Phase B (8/17 night)
- **Stress spawn constants were sandbox-absolute:** ±320m start lines put both armies 230m off-map on any map smaller than 1200m — zero movement, zero combat. FIXED: spawn grid scales with terrain_size. On the 1200 sandbox itself, armies start 640m apart = ~6 min of walking before contact — likely a large share of his "units don't interact on large maps" experience. Consider a closer default engagement distance ruling (HIS call: is a long approach march wanted?).
- **Battle autoloads don't reset between battles in one process:** a second battle in the same session refuses to start (DeploymentManager/BattleManager state persists after a battle that didn't end in victory). Probe works around it (one process per battle). MUST be fixed for the campaign loop (campaign → battle → campaign → battle). Backlog item for the campaign phase; root-cause in BattleManager.is_battle_active / DeploymentManager phase state.

## Deferred (post-100%)
Grand campaign loop wiring (the 7 fixes, analysis/game_designer.md §MVL), imperial era pack, WW1/WW2/modern packs, sprite/3D art production, repo shrink/history rewrite.
