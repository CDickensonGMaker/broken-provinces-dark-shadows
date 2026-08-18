# Terrain / Technical Director — three-stack diff, water + bridges (2026-08-17)

## CORRECTIVE FRAMING

Only ~20% of the TerrainEngine was ported to BP on 8/1 — exactly 5 scripts (terrain_engine, terrain_config, heightmap_storage, terrain_zoning, BP-original biome_profiles) + one consumer (`battle_system/terrain/biome_terrain.gd`). NO water/, vegetation/, systems/, chunking, or shaders — deliberate per TERRAIN_PORT_PLAN_2026-08-01.md:27. And BP is NOT uniformly behind: it's a fork-and-diverge, ahead in places.

## WHAT RECON HAS THAT BP DOESN'T

- **Water/hydrology whole subsystem.** One authority (HydrologyMap) decides where water goes; carve-then-fill ordering (terrain_manager.gd:129-132, 361-364); water as GEOMETRY — one combined mesh, one draw call (water_system.gd:241-243); rivers = triangle ribbons following terrain (`_append_river_strip:319`); shore-fade/depth in vertex colors; bed-depth three-way contract CARVE 1.2 / WATER 0.55 / RECESS 0.1.
- Chunked terrain + ADR-013 resident policy (BP: one ArrayMesh — fine at 200m, won't scale past ~600m).
- Runtime deformation + `region_rebuilt(world_rect)` change channel + `reseat_region` ("A crater does not fill").
- Patch-kit vegetation (12m pre-composed MultiMesh tiles), impostor LOD tree_cover_layer, destructible canopy (zero-scale instances).
- Ground-truth nav baking (`scripts/world/nav_baker.gd`: winding-aware flips, roof culling 1.9m, async, debounce).
- AI cost grid separate from navmesh (gameplay_grid.gd: WATER cost 99, WADE_DEPTH_M 1.2).

## WHERE BP IS AHEAD (do NOT overwrite)

1. **`terrain_engine.gd:26-30` REFERENCE_CELLS=1537 frequency rescale** — a 129-cell battle map gets the same hill density as the open world. RECON lacks this.
2. Shared Preset enum in TerrainConfig (RECON carries a duplicate that can disagree).
3. RefCounted API shape (testable) vs RECON's autoload Node.
4. Battle-scale exact-cell heightmap sizing (RECON's chunk-aligned rounding wrong for 200m fields).
5. Talus limiter for nav walkability (biome_terrain.gd:31-38,152-190) — exists nowhere else.
6. Deployment-band flattening — BP-original.

## WATER TODAY

BP: NONE (invisible campaign height-reference plane; combat modifier infers WATER from negative height at terrain_combat_modifiers.gd:176; river_crossing.tscn has no river — the name is the only river on the map). TE: yes, incl. standalone river_generator.gd. RECON: mature, hydrology-unified.

**Trap from the 8/12 decree:** the shader flip to cull_back vs strip winding authored for cull_disabled discarded EVERY river triangle (commit d520cfa3) — any back-port must carry the corrected winding. Open RECON defects: carve accumulates to mean 7.97m vs the 1.2m constant (probe_carve_depth); 2668/3365 wet points >2.5m off bed (systemic, fix queued).

## BRIDGES: ZERO EVERYWHERE

`NavigationLink3D` = 0 occurrences across all three repos (corroborated by RECON's own audit). TE's war room specced fords/crossings then deferred ("MVP: mark natural fords as a water type"). RECON's asset list has 4 unbuilt bridge models. Greenfield.

## MAP AUTHORING

All 33 BP maps are ~800-byte parameter stubs; everything is runtime-generated. Hot seam = `biome_terrain.gd:103 _build_heightmap()` (engine.generate → flatten_deployment_bands → talus → bounds → zoning). Campaign selection via TERRAIN_MAP_POOLS ("river": pool of exactly one). `tools/battle_map_boot_probe.gd` already boots all 33 headless and asserts deployment-to-deployment pathing. Deployment splits at x=0 → **a river along Z at x≈0 is the Total War river battle for free.**

## NAVMESH LAW

`biome_terrain.gd:320-335` follows and DOCUMENTS the fresh-NavigationMesh law, on rebake too. **One violator:** `blender_map_terrain.gd:116-125` uses bake_navigation_mesh() against a once-created mesh — the exact no-op-setter trap. Also `battle_terrain.gd:281 _add_to_navigation_group()` is defined and NEVER CALLED — dressing props are silently absent from the nav bake.

## UPSTREAM RULING

**RECONgame terrain/ = upstream of record** (~60 commits since TE froze 5/27). **TerrainEngine (D:) = frozen archive**; salvage only: core/terrain_chunk.gd (only chunk-level nav bake), water/river_generator.gd+river_mesh.gd (simpler non-hydrology rivers, maybe better for 200m maps than a D8 solve), quality_settings/poisson_sampler/engineering_system.

## BACK-PORT SHOPPING LIST (value/risk order)

1. hydrology_map.gd river extraction (or TE's river_generator at battle scale) — M/M
2. water_system.gd combined mesh + river strip (with winding fix) — M/L
3. water_static.gdshader + include — S/L
4. terrain_manager carve passes → inline into _build_heightmap between deploy-flatten and talus — M/M (**fix carve accumulation FIRST: max not sum, clamp vs height budget — a 34m gouge is 4× BP's entire 8m vertical budget**)
5. water_body_data.gd type vocabulary — S/L
6. gameplay_grid WATER/WADE_DEPTH concepts → terrain_combat_modifiers (the ford mechanic, already written) — S/L
7. region_rebuilt change channel + modify_region — S/L (unlocks artillery craters)
8. damage_system.gd craters — M/M (needs 7)
9. tree_cover_layer near/far impostor pattern → replace _spawn_trees GLB-scene-per-tree — L/M
10. jungle_patch_layer patch-kit pattern → biome_patch_layer for 8 European biomes — L/M (needs an art pipeline BP lacks)
11. nav_baker _flip_faces/roof-cull — only when decks/roofs enter the bake — M/M
12. chunking — defer unless >600m sieges.

**POISON — never port:** RECON's terrain_config (350m cap wrecks the 40m battle contract), heightmap_storage (chunk-aligned sizing), terrain_engine (BP's is ahead), terrain_zoning (Vietnam ordinals).

## WATER+BRIDGES RECOMMENDED ARCHITECTURE

**RECON's water-doesn't-block-navmesh model is WRONG for BP** — BP has no cost grid; regiments path on the navmesh alone. Port it and regiments march through rivers like grass.

**Make water a navmesh hole and the bridge deck a navmesh island — no NavigationLink3D needed:**
- Carve channels with walls > MAX_WALKABLE_SLOPE (40°) → Recast drops the channel floor by itself. Deep river = hole.
- Ford = locally widened, shallowed channel with banks graded under the slope limit → stays walkable AUTOMATICALLY. **The ford is a carve-profile parameter, not a feature.**
- Bridge deck = StaticBody3D on layer 1 in "navigation_geometry", spawned before rebake; agent_max_climb 1.5 connects deck to banks as one polygon region.
- battle_map_boot_probe's existing path assertion becomes the bridge regression test for free.
- Water surface mesh: NOT in navigation_geometry, NOT layer 1 (or the hole fills back in).
- Combat: rewrite terrain_combat_modifiers:176 to query real water depth; gate on WADE_DEPTH_M → ford = 0.4 speed + 0.90 ranged-defense = defended killing ground, no new combat code. Optional: capture_point.gd on bridge anchors.

Seams: A) `_carve_rivers()` in _build_heightmap BETWEEN deploy-flatten and talus (talus must be masked off river cells or it shovels the banks flat); B) "river" key in biome_profiles.PROFILES; C) `_place_crossings()` (2-3 per map, outside deployment edges); D) `_spawn_bridges()` in _spawn_objects before the rebake, and WIRE _add_to_navigation_group; E) water surface + depth-driven combat modifiers.

## TOP 5

1. **Fords before bridges, both before water rendering** (rivers+fords = heightmap math only, makes river_crossing real this week).
2. **Water-as-navmesh-hole; do NOT copy RECON's cost-grid model.**
3. **Fix carve-depth accumulation (max, not sum) and carry the d520cfa3 winding fix before porting.**
4. **Back-port systems, never files — three files are poison; guard every port with battle_map_boot_probe across all 33 maps.**
5. **Close the blender_map_terrain.gd navmesh violation and wire _add_to_navigation_group()** — both are the two ways bridges will silently not exist.
