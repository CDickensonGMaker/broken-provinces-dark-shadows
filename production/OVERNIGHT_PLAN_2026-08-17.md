# OVERNIGHT PLAN — 50 steps to the engine vision (2026-08-17, ruled by Caleb)

**His rulings tonight:** Godot 4.7 · engine 65%→100% before campaign · first game = medieval fantasy, 4 races (Lizardmen / Skeleton Undead / Humans / Orc+Goblin Horde) · merc loop kept · imperial→WW1/WW2/modern later · model type still on the fence (no art investment, code stays visual-agnostic) · **"units not really interacting with each other properly on the larger battle scenes — the claim that combat works is loose"** — his playtest evidence, treated as ground truth over any audit claim.

**Standing laws in force:** total silence on his screen (headless only, no windows, no focus steal) · headless suite at phase ENDS only · safety commits per phase, **LOCAL ONLY — never push while rip art is in the repo** · Blender work through the blender agents, no .blend backups · his eye is the gate on every look/feel claim — numbered probes can prove mechanics, only he proves fun.

Status legend: [ ] todo · [~] in progress · [x] done · [!] blocked/needs-his-eye

## PHASE A — BOOT ON 4.7, BATTLES LAUNCHABLE (1–7)
1. [x] Flip stress_test_mode/auto_start_battle defaults to false; explicit true on battle_scene.tscn + 2 stress maps
2. [x] Battle rig runtime injection (camera/HUD/selection/light/env/over-screen) in battle_scene.gd — un-breaks all 31 bare maps
3. [ ] project.godot features → 4.7; headless `--import` cache build with the 4.7 binary
4. [ ] Archive the two corrupt pre-refactor scenes (prototype_battle.tscn, 2d_map_battle_scene.tscn → archive/scenes/)
5. [ ] Fix shipped debug value: cannon reload 2.0 → 15.0 (weapon_class_data.gd:298)
6. [ ] blender_map_terrain.gd fresh-NavigationMesh law violation (no-op setter trap)
7. [ ] Boot probe: battle_map_boot_probe across all 33 maps on 4.7; fix all fallout; SAFETY COMMIT A

## PHASE B — COMBAT TRUTH AT SCALE (8–15) ← his playtest report drives this
8. [ ] Build `tools/combat_integrity_probe.gd`: headless battles at 5v5 / 20v20 / 40v40; measure per regiment: time-to-first-engagement, adjacent-idle pairs (enemy inside melee reach but zero combat ticks N seconds), per-pair damage events, melee-resolve latency, [PERF_WARN] counts, routing sanity
9. [ ] Reproduce his defect: identify WHICH interaction fails at scale (melee pairing? ranged target starvation? charges whiffing? arrival deadlock?) — evidence before fixes
10. [ ] Fix defect class: melee engagement pairing (MeleeArea overlap vs spatial hash disagreement at scale)
11. [ ] Fix defect class: combat tick starvation (bucket budget vs regiment count; stagger fairness)
12. [ ] Fix defect class: navigation congestion/arrival (units never reaching contact; ALSO wire _add_to_navigation_group so buildings enter the bake — units currently path through buildings)
13. [ ] Charge/knockback correctness pass (the 8/1 newly-reachable scatter — first honest exercise)
14. [ ] Sleep-on-empty race guard (battle scope signal vs spawn timing under the terrain port)
15. [ ] Re-run probe at all three scales; before/after numbers recorded in production/COMBAT_LEDGER.md; SAFETY COMMIT B

## PHASE C — DE-WARHAMMER THE ENGINE CODE (16–24)
16. [ ] Delete hatred_calculator name-substring race table → data-driven hates_faction path only
17. [ ] Delete weapon-from-name fallback (combat_manager.gd:376) → hard error; audit all 83 .tres declare weapon_class
18. [ ] is_spear_unit name-sniff → @export anti_cavalry flag on RegimentData (+ set on pike/halberd/spear tres, both dup sites killed)
19. [ ] _is_large_target keyword list → @export is_large flag
20. [ ] Color-literal spell dispatch (regiment.gd:429) → @export granted_spells on RegimentData
21. [ ] Emblem/banner faction-string→path maps → faction registry lookup
22. [ ] UnitCatalog: 116 hard paths → directory scan of an injected content root (engine stops knowing the roster)
23. [ ] ThemePack resource for the ~45 hard-coded asset paths (icons, banners, audio roots)
24. [ ] BattleContext seam: battle_system loses its last campaign reference (BattleTransition null-guarded injection); SAFETY COMMIT C

## PHASE D — TAXONOMY TO DATA (25–29)
25. [ ] AbilityType enum+dict → AbilityData resources (mirror SpellData pattern)
26. [ ] FormationType const-dict farm → FormationProfile resources (adds rifle-era postures later for free)
27. [ ] UnitType matchup const tables → UnitArchetype resource + data matchup matrix; delete dead base_health/damage/armor dicts
28. [ ] fire_pattern / reload_time / scatter promoted to RegimentData overrides; delete vestigial fire_mode
29. [ ] FirePattern.CONTINUOUS + suppression morale channel (dormant for fantasy; the WW1/WW2/modern seam); SAFETY COMMIT D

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

## Standing hazards
- Flash drive: everything on D: — if the drive drops mid-run, STOP, don't half-write.
- .godot cache is pre-4.7: first `--import` is slow and may surface migration warnings — triage before blaming edits.
- Sprites/atlases stay AS-IS tonight (rip placeholders; replacement waits on his 2D/3D ruling) — the GW purge is names/strings/data, not textures.
- NEVER push to origin (public repo + rip art + his unanswered private-flip question).
