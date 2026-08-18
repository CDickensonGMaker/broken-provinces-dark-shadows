# THE DECREE — Dark Shadows as a multi-era engine (2026-08-17)

The Arbiter, having heard four architects. Full analyses in `analysis/`. Briefing in `briefing.md`.

## The one-line verdict

The battle SIMULATION is strong and closer to era-agnostic than anyone assumed — but the game around it closes **0% front-to-back** (his 40-50% is a component inventory, not a loop), the 8/1 IP purge **never actually landed** (SotHR atlases still live), and the repo **has never been booted since the 8/1 refactor**. The deficit is wiring and cleanup, not architecture. The engine dream is real and cheap; the discipline cost is closing the loop FIRST.

## What we're doing good

1. The combat core (ranged/artillery/charge/morale/flanking/AI/spatial hash/bucketed ticks) is stat-driven and era-neutral. The weapon system already speaks 1900: VOLLEY fire, reload states, shrapnel/grapeshot/solid shot. **Turn-of-century is a CLOSER fit to this code than fantasy.**
2. The bible + implementation tracker format is still the best-documented project in the stable.
3. BP's terrain fork is legitimately AHEAD of RECON at battle scale (frequency rescale, exact-cell sizing, talus, deployment flattening, fresh-navmesh law documented in code).
4. The building kit is 100 MB of clean original art, already byte-identical in both repos; BP's placement is the better spatial half (slope+height+nav aware).
5. Save/load, a 614-line pre-battle screen, contracts, general traits — finished systems waiting on wires.
6. The signal-bus boundary means engine extraction is mechanical, not structural.

## What we're doing bad

1. **The loop.** stress_test_mode=true default eats every battle; contract→battle has zero callers; 31/33 maps have no camera/HUD/light; contract victory pays twice; veterancy evaporates. Systems were built beside a loop that never once ran.
2. **The IP.** Rip atlases (39 MB), effects (34 MB), 83 GW-trademarked regiment names, all 7 faction names — still live. Ruled unshippable 8/1; unchanged.
3. **Unverified HEAD.** Two large refactors committed without a Godot binary; `use_sprite_soldiers = null` scene corruption is the fingerprint. Plus a shipped debug value (cannon reload 2.0s vs 15.0).
4. **Warhammer lock-in via name-sniffing** (6 call sites), content inside the engine folder, 33 autoloads with a content manifest among them.
5. **Kit fragmentation:** 564 meshes for 1,122 tris — draw-call bombs at RTS counts. Siege maps name landmarks and build none of them.
6. **Inert Total War layer** (regions/settlements/buildings data with no consumers) inflating the completeness illusion.

## THE PLAN (phased; each phase independently valuable)

- **Phase 0 — BOOT + CLOSE THE LOOP (~2 days).** Open in a Godot binary, run battle_scene + stress test. Then the 7 wiring fixes (kill stress default, runtime battle rig injection, deployment start, March-to-Contract button via the pre-battle screen, turn-1 contracts, New Game init, single payout). Add the one integration test that fails today. Loop closes: contract → briefing → battle → casualties persist → paid → next contract.
- **Phase 1 — ENGINE SPLIT (~2-3 wks).** battle_system → engine/ + content/; kill the 6 name-sniffers (~200 lines deleted, zero Warhammer strings in engine); ThemePack for the ~45 asset paths; enums→resources (abilities → archetypes → formations); sever BattleTransition via BattleContext. THIS is "viable for many games."
- **Phase 2 — ERA PACK: IMPERIAL (~1-2 wks new code).** fire_pattern/reload_time promoted to RegimentData; sprite firing-state anims (fire/reload/aim); FirePattern.CONTINUOUS + suppression morale channel; rifle-era formation profiles (skirmish/entrenched/prone). Fantasy pack = the spells/monsters modules we already have, simply registered per-game.
- **Phase 3 — TERRAIN: WATER + BRIDGES.** RECON terrain/ is upstream of record; TerrainEngine (D:) is a frozen archive (salvage 3 files); three RECON files are POISON (terrain_config/heightmap_storage/terrain_engine — BP's are ahead). Fords before bridges, both before water rendering. Water = navmesh hole; ford = carve profile; bridge deck = baked navmesh island — NO NavigationLink3D, NO cost grid. Fix carve accumulation (max not sum) + carry the winding fix before porting. Guard every port with battle_map_boot_probe across all 33 maps.
- **Phase 4 — TOWNS.** Blender join-meshes re-export pass on the 50-building kit (+decimate the 4 modular blocks); wire all 51 models; objective-aware placement (landmark per named CapturePoint, wall rings on sieges); merge BP spatial half + CoG JSON data half; add roads + door-facing.
- **Phase 5 — ART REPLACEMENT.** Purge the rips; new originals from his Blender workflow to the documented sprite spec (1040×640, 13×8, 80×80, N-first rows, direction_offset=0) — or 3D, per his pending visual ruling.

## Tradeoffs named (Devil's Advocate)

- **Engine-first vs game-first:** engine-ifying before one loop ships repeats this project's original sin (systems beside a dead loop). Decree: Phase 0 is non-negotiable and precedes everything.
- **2D sprites vs PSX 3D soldiers:** sprites are the PROVEN 1,500-man path (MultiMesh) and the spec is documented; PSX 3D matches the BrokenProvinces pivot and his rig stack but is unproven at regiment scale here. Sacrifice either art investment or perf certainty. HIS ruling.
- **Fords-first sacrifices bridge drama** for a shippable river map this week.
- **Committing to the contract campaign** sacrifices the map-painting dream — but it's the model actually built, and the bible's model.
- **The two-games/Empty-Throne-first sequencing ruling (8/1)** is implicitly redirected by this query — surfaced to the Summoner, not silently overridden.

## Decisions reserved to the Summoner

1. Phase 0 GO (and on which Godot binary — 4.6 was never installed; 4.7 is the studio standard).
2. Soldier visuals: 2D sprite path or PSX 3D path.
3. First era target after re-skin: medieval/fantasy or imperial.
4. Campaign model: commit to mercenary-contract, archive the Total War layer?
5. Does Dark Shadows-as-engine supersede the "Empty Throne first" sequencing ruling?
6. Repos are PUBLIC on GitHub while carrying rip art — flip private / purge before any push?
