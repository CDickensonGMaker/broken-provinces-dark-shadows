# OVERNIGHT PLAN — 50 steps to the engine vision (2026-08-17, ruled by Caleb)

**His rulings tonight:** Godot 4.7 · engine 65%→100% before campaign · first game = medieval fantasy, 4 races (Lizardmen / Skeleton Undead / Humans / Orc+Goblin Horde) · merc loop kept · imperial→WW1/WW2/modern later · model type still on the fence (no art investment, code stays visual-agnostic) · **"units not really interacting with each other properly on the larger battle scenes — the claim that combat works is loose"** — his playtest evidence, treated as ground truth over any audit claim.

**Standing laws in force:** total silence on his screen (headless only, no windows, no focus steal) · headless suite at phase ENDS only · safety commits per phase, **LOCAL ONLY — never push while rip art is in the repo** · Blender work through the blender agents, no .blend backups · his eye is the gate on every look/feel claim — numbered probes can prove mechanics, only he proves fun.

Status legend: [ ] todo · [~] in progress · [x] done · [!] blocked/needs-his-eye

## PHASE A — BOOT ON 4.7, BATTLES LAUNCHABLE (1–7)
1. [x] Flip stress_test_mode/auto_start_battle defaults to false; explicit true on battle_scene.tscn + 2 stress maps
2. [x] Battle rig runtime injection (camera/HUD/selection/light/env/over-screen) in battle_scene.gd — un-breaks all 31 bare maps
3. [x] project.godot features → 4.7; headless `--import` cache build with the 4.7 binary (one parse error found+fixed: settlement_panel type inference)
4. [x] Archive the two corrupt pre-refactor scenes (prototype_battle.tscn, 2d_map_battle_scene.tscn → archive/scenes/)
5. [x] Fix shipped debug value: cannon reload 2.0 → 15.0 (weapon_class_data.gd:298)
6. [x] blender_map_terrain.gd fresh-NavigationMesh law violation (no-op setter trap)
7. [x] Boot probe: 33 maps, 0 failures on 4.7; SAFETY COMMIT A = eee09eb

## PHASE B — COMBAT TRUTH AT SCALE (8–15) ← his playtest report drives this
8. [x] Build `tools/combat_integrity_probe.gd` (+ .tscn); one process per size (autoload state doesn't reset between battles — recorded)
9. [x] Reproduced + root-caused: NINE defects, see production/COMBAT_LEDGER.md (headliner: melee bucket starvation, framerate-dependent zero-damage melees; plus HOLD_GROUND skirmish default, no player GeneralAI, stance enum mismatch, dead AI charges, deployment fake-ENGAGING freeze, General-poisoned nearest-enemy, print storm, one-shot AI linking)
10. [x] Fixed: begin_melee returns bool + 3 gated call sites; General type filter on enemy queries
11. [x] Fixed: bucket advance moved inside the resolve interval (THE zero-damage-melee bug)
12. [~] Nav congestion: stress spawn now scales to terrain_size (armies were spawning off-map); buildings-into-bake (_add_to_navigation_group) still TODO
13. [x] AI charges live again (CHARGE_RANGE 15→35, was inside contact radius); knockback now reachable — HIS EYE still owes the scatter verdict
14. [~] Sleep-race: enemy AI link now creates missing controllers; reinforcement-time linking still open (step 31)
15. [~] Round-3 probe running; numbers land in COMBAT_LEDGER.md; then SAFETY COMMIT B

## PHASE C — DE-WARHAMMER THE ENGINE CODE (16–24)
16. [x] hatred_calculator keyword table DELETED → data.race (faction shim retires in F)
17. [x] weapon-from-name fallback DELETED → hard error; tres audited (Flame Cannon→WAR_MACHINE, Wardens→BOW fixed by hand)
18. [x] anti_cavalry flag live (both sniff sites killed); migration set it from names ONCE offline
19. [x] is_large flag live
20. [x] granted_spells live (color-literal dispatch deleted; migration filled general kits)
21. [x] Emblem/banner maps → ThemePack (agent)
22. [→F] UnitCatalog scan-rewrite deliberately folded into the Phase F roster rebuild (one rebuild, not two)
23. [x] ThemePack: emblems/banners/7 audio roots (agent; ability/stance/weather icons listed for the ability-resource conversion later)
24. [x] BattleContext seam: battle_system has ZERO campaign references; battle_over exit is a signal the campaign layer handles; scenes/battle_scene.gd keeps its BattleTransition reads BY DESIGN (game-side glue). SAFETY COMMIT C pending gauntlet

## PHASE D — TAXONOMY TO DATA (25–29)
25. [DEFER] AbilityType → AbilityData resources — deliberate defer (engine-quality, not a blocker for game #1; pair with ability-icon theming)
26. [DEFER] FormationType → FormationProfile resources — deliberate defer, same reasoning
27. [DEFER] UnitType matchup tables → UnitArchetype resource — deliberate defer
28. [x] fire_pattern/reload_time/scatter RegimentData overrides live; fire_mode enum+export+helper+tres lines DELETED; accuracy mod now pattern-based
29. [x] FirePattern.CONTINUOUS (+burst_size, suppresses on WeaponDef) + SUPPRESSION morale source + fire-time hook — dormant until an era pack sets it
Also done early from Phase E: step 30 (atlas-optional aim/fire/reload infantry visuals), step 31 (campaign armies deploy by archetype, both sides)

## PHASE E — BATTLE FEATURE COMPLETION (30–34)
30. [ ] Infantry firing-state visual hooks (AIMING/SHOOTING/RELOADING beyond artillery) — visual-agnostic, atlas rows optional
31. [ ] AI pre-deployment (enemy deploys in archetype lines: front melee / mid ranged / rear artillery+cav flanks)
32. [ ] Difficulty selectable and applied end-to-end (menu → battle_data → multipliers)
33. [ ] Gate the 330 unconditional prints behind DebugFlags (hot paths first: regiment_firing, combat_manager, battle_manager, regiment)
34. [ ] Quick-battle→deployment→fight→victory-screen path verified headless on 3 map archetypes; SAFETY COMMIT E

## PHASE F — THE FOUR RACES (35–40)
35. [ ] Faction registry: humans / skeleton_undead / orc_goblin_horde / lizardmen (original naming, Broken Provinces flavor)
36. [ ] Human army roster: empire tres renamed/re-flavored, original regiment names
37. [ ] Orc & Goblin horde roster: greenskin tres renamed (orcs+goblins+trolls+giant stay)
38. [ ] Skeleton undead roster: undead tres renamed/expanded to a full roster shape
39. [ ] Lizardmen roster: NEW — stats drafted from donors (heavy scaled infantry / skirmisher hunters / beast cavalry / monster), placeholder visuals, flagged for HIS roster review
40. [ ] GW purge sweep: zero GW strings in code/data/filenames; dwarf/skaven/woodelf tres → archive; stress+quick-battle lists rebuilt on the 4 races; balance round-robin re-run + results recorded; SAFETY COMMIT F

## PHASE G — WATER + BRIDGES (41–45) (per war_room/analysis/terrain_director.md)
41. [ ] River generation: polyline trace + heightmap carve pass in _build_heightmap (max-not-sum depth, clamped to height budget, talus masked off river cells)
42. [ ] Ford placement: 2–3 crossings/map, banks graded under walkable slope (fords = walkable automatically), outside deployment bands
43. [ ] Water surface: combined one-draw-call mesh + shader port (d520cfa3 winding fix carried) + get_water_depth query
44. [ ] Combat wiring: wade slow + ranged-defense penalty from real depth; deep water = navmesh hole (never in navigation_geometry)
45. [ ] Bridge decks as baked nav islands + crossings as capture points; river_crossing.tscn real + 2 new river maps; boot probe green; SAFETY COMMIT G

## PHASE H — TOWNS & BUILDINGS (46–48)
46. [ ] Blender batch join-meshes re-export of the CoG 50-building kit (blender agent, headless, ~3000 meshes→~50; decimate the 4 modular blocks + willow_dale or exclude); imports verified in BP
47. [ ] BUILDING_MODELS 9 → full kit incl. walls/gate_house/castle_keep; landmark model placed AT each named CapturePoint; wall ring pass for siege maps
48. [ ] Village maps: real village at the Village Square point (cluster anchored to objective, door-facing toward a dirt-path spine); town-JSON set-piece support; SAFETY COMMIT H

## PHASE I — CLOSE-OUT (49–50)
49. [ ] Full gauntlet: boot probe 33 maps + combat integrity probe + balance sim, all on 4.7; fix reds; final local commit
50. [ ] GRAND_REPORT_2026-08-18.md for his morning: what changed, measured before/afters, his decision queue (lizardman roster, visual-type fence, public-repo/purge-of-atlases, anything that needs his eye), docs trued (implementation_status rewritten two-column: exists / reachable; README+CLAUDE.md → 4.7 + D:\ path)

## NIGHT 2 EXTENSION (his "keep going through the night", 08-18 early hours)
- [x] **THE CAMPAIGN LOOP CLOSES** — tools/campaign_loop_probe: 0 failures across two
  consecutive REAL contract battles (accept → March to Battle → pre-battle screen →
  real battle scene fields the real campaign army → victory → paid exactly once →
  contract cleared → battle 2 re-arms). Commit e583e85.
- [x] Two fresh Godot 4.7 breaks found by the probe (the campaign path had never
  run): `trait` is now a RESERVED KEYWORD (general_profile failed to PARSE = every
  general silently null) + typed-array assignment strictness in trait_manager.
- [x] Save v2 (46-field generic regiment serialization — v1 dropped 14/15 fields;
  veterancy/upkeep metas, atlas/spell restore by path, contract state, version).
- [x] Veterancy persists both directions (report → battalion meta → seeds
  VeterancySystem next battle).
- [x] Multi-battle session resets (deployment re-arm + combat/AI/manager flush);
  verified 20v20+20v20 both fight in one process. OPEN: the 5v5-then-20v20 ordering
  still yields a dead second battle — [DIAG]/[DIAG-NAV]/[DIAG-MAP] instrumentation
  is now permanent in the integrity probe for next session.
- [x] Print sweep (~40 gated/deleted) + unit zoo/debug packet on the four races.
- [x] Four-race balance round-robin regenerated (67 units, 4,489 matchups —
  tools/stress_test_results.txt; lizardman rows for HIS roster review).
- [~] Enum→resource conversions (abilities/formations/matchup matrix) — agent in
  flight at time of writing; see the final commit for the outcome.
- Steps 32 (difficulty selector UI) and 34 (menu-path headless walk) remain open.

## Standing hazards
- Flash drive: everything on D: — if the drive drops mid-run, STOP, don't half-write.
- .godot cache is pre-4.7: first `--import` is slow and may surface migration warnings — triage before blaming edits.
- Sprites/atlases stay AS-IS tonight (rip placeholders; replacement waits on his 2D/3D ruling) — the GW purge is names/strings/data, not textures.
- NEVER push to origin (public repo + rip art + his unanswered private-flip question).
