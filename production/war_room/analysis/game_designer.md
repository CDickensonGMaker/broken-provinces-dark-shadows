# Game Designer — front-to-back loop audit (2026-08-17)

## VERDICT

Owner's claim: "40-50% working front to back." **Reality: the loop closes 0% today.** No path — campaign or quick battle — loads the player's army into a playable battle. Component completeness ~55-60%; wiring ~15%. `WIP/implementation_status.md` is stale in BOTH directions (says save/load missing when it exists; says deployment done when no map has markers).

## LOOP TRACE + BREAKS

Main menu → faction select → campaign map → move/end turn/contracts: ALL WORK.

- **BREAK #1 (FATAL, one line):** `scenes/battle_scene.gd:15` `stress_test_mode = true` default + `:18 auto_start_battle = true`. All 33 maps inherit it → every battle silently discards campaign/quick-battle armies and runs a hardcoded 20v20 orc/dwarf stress test.
- **BREAK #2:** `contract_manager.gd:143 start_contract_battle()` has ZERO callers. Only campaign battle launch is debug key `KEY_B` (`campaign_map.gd:310-347`, hardcoded bandits). Contract data is fully authored — missing piece is literally a "March to Contract" button. `start_battle_with_pre_battle()` also uncalled → the 614-line `pre_battle_screen.gd` is finished, orphaned code.
- **BREAK #3 (FATAL):** 31/33 battle maps have NO Camera3D, NO BattleHUD, NO light/environment (map .tscn = 3 nodes). No HUD → the "CLICK TO START" button never exists → `DeploymentManager.start_battle()` never called → battle can't leave deployment. Zero maps have `player_deployment` markers (contradicts the 8/1 note).
- **BREAK #4:** contract victory PAYS TWICE — both `campaign_manager.gd:183-193` and `contract_manager.gd:218-224` listen to battle_returning and both add gold + append completed_contracts.
- **BREAK #5:** veterancy never persists — written only onto a duplicate() of the data (`battle_scene.gd:255`); nothing writes veterancy after battle.

WORKS end-to-end: casualty carryover (battle_manager.gd:504-527 → apply_battle_casualties → battalion_data.gd:64-74; keyed by regiment_name — name collision risk), battle end detection, post-battle screen, upkeep, terrain→map pool randomization.

Orphaned: `campaign_map_3d.tscn/gd` (705 lines) loaded by nothing — holds ALL enemy-army-on-map logic and the only settlement_clicked emitter.

## SAVE/LOAD — EXISTS (tracker wrong)

Full JSON save to user://saves + save UI + load UI (`campaign_manager.gd:319-365, 238-301`, `campaign_pause_menu.gd:114-130`, `load_game_menu.gd`). Gaps: contracts/active_contract/occupied_settlements not saved (income vanishes on load), buildings, veterancy, ammo, upkeep meta (defaults to 10 on load — silent change), no save_version, no autosave.

## WIRED vs DATA-ONLY

- 23 regions: render+click only; movement_cost/attrition/terrain_type never used in gameplay.
- 71 settlements: data-only on the live map (panel unreachable).
- 18 buildings: data-only; BuildingManager has ONE caller.
- 5 contracts: generate/accept/reward work; NO way to fight one; `turn > 1` guard means empty contract list on turn 1.
- 25 general traits: BEST-WIRED (battle modifiers + procedural enemy general) — but `faction_select.gd:99-114` never creates a general profile on New Game (duplicates start_new_campaign, omits seed + profile + turn_started emit).
- Weather: wired but per-region determinism never fires — ContractData exports region_name/target_region_id, battle_transition.gd:211 checks "region_id" → always false → always random.
- Supply/attrition/replenishment: zero callers, dead code.
- Difficulty: plumbed (profile + multipliers), nothing ever sets difficulty_level. AI pre-deployment: absent. Pre-battle briefing: built, orphaned. Deployment: code exists, unreachable.

## COMPLETENESS

Bible campaign scope functional: ~30%. Written: ~60%. In a closed loop: **0% — the loop does not close.** Battle tactics layer ~65%, campaign ~30%, integrated loop 0%. Deficit is overwhelmingly WIRING.

## MINIMUM VIABLE LOOP (ordered)

1. Kill stress-test default (battle_scene.gd:15,18; set true only on the 2 stress maps). ~10 min.
2. `scenes/battle_rig.tscn` (camera+HUD+selection+light+env) injected at runtime when absent — one code path, never hand-edit 33 scenes. ~1-2h.
3. Deployment markers or verified terrain-bounds fallback + HUD start button. ~1h.
4. "March to Contract" button → ContractManager.start_contract_battle(); route via start_battle_with_pre_battle() to light the briefing screen for free. ~1h.
5. Generate contracts on turn 1 (drop the turn>1 guard). ~5 min.
6. Fix New Game init (call start_new_campaign() then override faction fields). ~15 min.
7. De-duplicate payout (ContractManager sole owner). ~15 min.
8. Persist veterancy. ~1h.  9. Extend save (contracts, veterancy, ammo, upkeep, save_version). ~2h.

**Items 1-7 ≈ one focused day and the loop closes.**

## WHICH GAME IS THIS SHAPED FOR?

**Mercenary-contract (Shadow of the Horned Rat), decisively.** BattalionData is a mobile company, economy is gold+upkeep, contracts rent settlements, mercenary shop/refit/roster. The Total War map-painting layer (owner_faction, buildings, walls) is INERT DATA with no consumers — and is the single largest source of the "campaign is nearly done" illusion. Recommend: commit to the contract model; freeze/archive the Total War layer.

## TOP 5

1. One day on tasks 1-7; close the loop before writing another system (velocity is currently negative).
2. Delete/freeze the Total War layer into archive/.
3. Fix the map-authoring template + runtime rig injection, never hand-patch 33 scenes.
4. One integration test that fails loudly today (extend tests/test_full_game_loop.gd: contract→battle→casualties+gold asserted; catches breaks #1/#2/#4).
5. Rewrite implementation_status.md from code with two columns: "code exists" / "reachable from main menu". Unreachable = 0%.
