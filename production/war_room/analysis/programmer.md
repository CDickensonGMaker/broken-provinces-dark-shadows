# Lead Programmer — engine-ification audit (2026-08-17)

## 1. GIT STATE

- `git status --short` → 0 lines. Working tree clean. No uncommitted work.
- HEAD = `c4d0e90 Record the terrain port plan`, 2026-08-01 13:35. Nothing committed since.
- The 8/1 refactor is fully present, followed by a 6-commit TerrainEngine/BiomeTerrain port the same day.
- `WIP/implementation_status.md` records the skipped item AND the key hazard: **the 8/1 work was never run against a Godot binary** ("no Godot 4.6 binary was available to verify").

Scale: 83,208 GDScript lines excl. addons. battle_system = 48,420 (58%), campaign_system 11,908, scenes 7,581, tools 7,619, archive 2,773.

## 2. HOW HARD-CODED IS THE FANTASY CONTENT

Verdict: the combat MATH is largely era-agnostic; the TAXONOMY and content registry are not.

Data-driven (reusable as-is):
- `battle_system/data/regiment_data.gd:47-137` — pure Resource, ~50 exported stats, generic.
- `battle_system/data/weapon_class_data.gd` — the jewel. WeaponDef (l.71-107) + RoundDef (l.40-67) fully parametric: fire_pattern VOLLEY/STAGGER/SINGLE, trajectory FLAT/ARCING/HIGH_ARC/CONE, reload_time, soldiers_per_shot, pierce, AOE, scatter. RoundTypes GRAPESHOT/SHRAPNEL/SOLID_SHOT/EXPLOSIVE/CHAIN_SHOT/INCENDIARY are already turn-of-century vocabulary.
- `combat/ranged_resolver.gd`, `artillery_targeting.gd`, `charge_system.gd`, `flanking_calculator.gd` — generic, zero fantasy references.
- Spells ARE .tres (SpellData, 16 files) with a generic DamageType enum — correct pattern.

Hard-coded (blocking):
- `unit_type.gd:6-13` — GDScript enum {INFANTRY, CAVALRY, RANGED, ARTILLERY, GENERAL, MONSTER}; 6×6 const matchup tables (`matchup_calculator.gd:13-83`); ~30 files reference it.
- `ability_type.gd:7-142` — enum + one giant const dict, NOT .tres; icons hard paths.
- `formation_type.gd:7-15` — enum + 10 parallel const dicts; medieval-specific (SCHILTRON, SHIELD_WALL); missing rifle-era postures (skirmish, entrenched, prone).
- `regiment_data.gd:21-28,130-150` — Warhammer psychology baked in (causes_fear/terror, frenzied, TRAIT_WEAKNESS_MAP with stale literal `5` sentinel).
- `weapon_class_data.gd:490-514,550-552` — is_artillery_weapon() hard list; non-artillery forced to STANDARD rounds (no Maxim belted AP without code change).
- Sprite anim vocabulary is exactly idle/walk/attack/death (`regiment.gd:213-219`, `sprite_formation.gd:1490`) — NO fire/reload/aim for sprite soldiers.

### "Gunpowder line infantry with volley fire + reload" — expressible today?

Mechanically ~80% yes: `regiment_firing.gd` already implements VOLLEY (all soldiers fire one tick, shared reload timer, l.121-146) with FiringState {IDLE, AIMING, SHOOTING, RELOADING}. HANDGUN def (`weapon_class_data.gd:257-274`): reload 7.0s, FLAT, requires_los, smoke trail.

What breaks:
1. No visual reload — `regiment.gd:593-619` maps FiringState→visuals ONLY for ARTILLERY (early return :596-597). A rifle line T-poses through its reload.
2. fire_pattern lives on code-side WeaponDef, not RegimentData — per-unit volley-vs-stagger NOT authorable from .tres. `RegimentData.fire_mode` (l.53) is a parallel, mostly-unused duplicate concept. **Single most-needed fix: promote fire_pattern/reload_time to RegimentData overrides.**
3. No sustained-fire/MG model anywhere. No CONTINUOUS pattern, no suppression morale channel, no overheat.
4. No entrenchment/cover-posture (cover is terrain-authored only).
5. Artillery is FINE — crew-based, per-piece destruction, AI ammo selection. Ports to 1900 unchanged.

Melee/charge generic; only leak is `melee_resolver.gd:553-563` _check_hatred() (Warhammer re-roll).

## 3. WARHAMMER COUPLING IN CODE (ranked)

1. `battle_system/data/unit_catalog.gd` — AUTOLOAD hard-coding 116 .tres paths by faction; faction dropdown hard-coded :422. A game-content manifest inside the engine.
2. `combat/hatred_calculator.gd:9-48` — 39-entry name-substring→race table ("gob"→orc, "reik"→human), scanned in the combat hot path. Worst single file.
3. `combat_manager.gd:376-388` — weapon class inferred from unit NAME ("thunder"→HANDGUN, "dragon"→BREATH_FIRE).
4. `regiment.gd:429-472` — _assign_general_spells() dispatches by comparing faction_color to hard-coded RGB literals; loads waaagh.tres etc.
5. `matchup_calculator.gd:110-119` — is_spear_unit() name-substring ("halb"/"pike"/"spear"/"lance"); duplicated at unit_catalog.gd:404-406.
6. `ai/commander/ammo_selector.gd:111-127` — _is_large_target() keyword list (giant/dragon/treeman/...).
7. `ui/hero_emblem.gd:13-17`, `units/regiment_banner.gd:29-32,140` — faction-string→asset path maps.
8. Content inside the engine folder: data/regiments (83 tres), data/spells (16), data/battle_maps, 6 loose prototype tres.
9. `battle_scene.tscn` hard-wires 12 regiments instead of spawning from an army list.

Note: RegimentData.faction is already a String — no faction enum exists; coupling is via keywords and color literals (invisible to the type system).

## 4. ENGINE-EXTRACTION FEASIBILITY

README's "drop into any project" is not true today but close.

Outbound deps from battle_system/: campaign → ONLY BattleTransition (12 refs, all null-guarded — clean seam); ui/ → 2 (scene-change strings); assets/ → ~45 hard-coded paths (icons, emblems, banners, audio roots) — theme, not engine; 36 string-path autoload accesses.

The 33 autoloads: 24 battle-generic engine; 7 campaign/game-specific (6 with ZERO refs from battle_system + BattleTransition); UnitCatalog = content registry misfiled as engine. Spells/mana cleanly optional module.

Verdict: boundary genuinely good; blockers are (a) content in the engine folder, (b) ~45 asset paths, (c) 6 name-sniffers, (d) one campaign autoload. Mechanical, not structural.

## 5. SOLDIER VISUALS

sprite_formation.gd IS the only live soldier renderer (archive/ has .gdignore, zero live refs). Artillery is a deliberate hybrid (3D guns + sprite crew). Caveats:
- `use_sprite_soldiers` survives as a vestigial/confusing flag.
- **Rot flag:** `scenes/2d_map_battle_scene.tscn:57,76,95,114` and `scenes/prototype_battle.tscn:55,74` contain `use_sprite_soldiers = null` — saved against a different property signature; likely error on load.

## 6. ROT / BREAKAGE RISK

1. **Nothing verified against a Godot binary since 8/1** — two large refactors in HEAD unverified. Highest risk in the repo.
2. README says 4.5, project.godot says 4.6 — doc drift.
3. 330 unconditional print() calls in battle_system hot paths (combat_manager 36, battle_manager 29, regiment 26); `regiment_firing.gd:347-356` prints per-regiment state and is called 3×/UI refresh.
4. **Shipped debug value:** `weapon_class_data.gd:298` cannon.reload_time = 2.0 "# DEBUG: Was 15.0" — cannons reload 7.5× too fast.
5. Orphan .uid files (tools/combat_simulator.gd.uid, addon weather_type.gd.uid).
6. Duplicate concepts: fire_mode vs fire_pattern; three ways to ask "is this artillery"; unit_type.gd:16-43 base_health/damage/armor dicts are dead.
7. Regiment.State public across 49 files; combat math reads the node's enum (ranged_resolver.gd:96-99).
8. Sleep-on-empty autoloads + terrain-port-changed spawn timing = untested race.

## VERDICT

Medium: ~3-5 focused weeks, almost none of it redesign. The sim core reads as Total War, not Warhammer — turn-of-century is a CLOSER fit than fantasy. New engineering needed is small: sprite firing-state anims, suppression/MG model, fire_pattern promotion to RegimentData.

## TOP 5

1. **Boot it before touching anything** (battle_scene.tscn + run_stress_test.gd in 4.6); fix cannon reload debug value.
2. **Split battle_system/ into engine/ and content/** — move regiments/spells/battle_maps/unit_catalog out; inject a ThemePack for the ~45 asset paths.
3. **Kill the six name-sniffing call sites** (~200 lines deleted, zero Warhammer strings left in engine).
4. **Enums→resources: abilities → unit archetypes → formations** (AbilityData mirroring SpellData is cheapest/highest-value).
5. **Add the rifle-era mechanics:** fire_pattern/reload_time on RegimentData (delete fire_mode); sprite firing-state animations; FirePattern.CONTINUOUS + suppression morale channel; sever BattleTransition via injected BattleContext.
