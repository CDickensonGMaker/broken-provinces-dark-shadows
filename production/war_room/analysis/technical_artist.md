# Technical Artist — IP, sprite spec, building kits, placement (2026-08-17)

## 1. IP AUDIT: NOT REMEDIATED

The 8/1 ruling was executed as a COPY to `C:\Users\caleb\_reference\BP_RTS\` only — **every infringing derivative is still live and rendering.** Verified visually: `assets/sprites/units/blackorc_atlas.png` is unmistakably SotHR Black Orc art, referenced by a live .tres.

Purge/replace list:
- `assets/sprites/units/` — 65 atlases + 65 .tres, 39 MB — REPLACE (direct rips)
- `assets/sprites/effects/` — 34 MB — AUDIT (same extractor lineage)
- `battle_system/data/regiments/*.tres` — 105 files — RENAME (literal GW trademarks: Reiksguard, Carroburg Greatswords, Clan Eshin, Stormvermin, Black Orcs, Ironbreakers, Grave Guard, Warpfire Thrower...)
- `tools/darkomen/`, `sothr sprite proper order.txt`, 4 convert_*_sprites.py — DELETE
- WIP/sothr_*.md — rename (mechanics analysis is legal, filenames aren't)
- `assets/banners/` (ork/empire/dwarf banners) — AUDIT/REPLACE
- All 7 faction strings are GW: empire 34, greenskin 15, skaven 11, dwarf 10, undead 6, neutral 4, woodelf 3.

Total: ~75 MB infringing art + 105 data resources + 6 tool files.

**The 3D side is CLEAN:** assets/models/buildings (100 MB, grown from 73) is original Blender work (doors.blend + hand-authored atlases); 3D units (catapult, great_cannon, war_wagon, medieval_mortar) original; props are Kenney CC0.

## 2. SPRITE SPEC (contract for the Blender→sprite workflow)

Source of truth: `battle_system/data/sprite_unit_atlas.gd`, consumed by sprite_formation.gd MultiMesh UVs.

```
IMAGE:   1040 × 640 PNG, transparent alpha (rips are white-matted — don't copy that)
GRID:    13 cols × 8 rows, 80×80 cells, no padding
ROWS:    directions clockwise from North: N, NE, E, SE, S, SW, W, NW (row 0 = N; angle 0 faces −Z)
COLS:    0 = idle · 1-9 = walk (9 frames) · 10-11 = attack (2) · 12 = dead (1)
ANCHOR:  feet at bottom-centre of every cell
```

Companion .tres: frame_size (80,80), animations dict as above, **direction_offset = 0 for new originals** (legacy rips use 4 — a rip artifact; regiment .tres also carry sprite_front_direction = 4 — drop it as you replace, or new units face 180° wrong). frame_size/columns/rows are @export — NOT locked to 80×80/13×8; a new set may declare its own. Frame index wraps % columns — never exceed 13 cols.

## 3. CoG BUILDING KIT

`D:\Projects\CatacombsOfGore\assets\world\buildings\` — 100 MB, 50 GLBs, medieval European timber/stone/thatch, PSX-tier polys. WHOLE BUILDINGS, not modular (exceptions: modular_house_blocks ×4, 6-piece wall system, clusters). Inventory: houses (hovel→manor), clusters, shops/civic (blacksmith, bank, town_hall, market stalls), 5 guild re-skins, 4 temples, military (castle_keep, gate_house, guard/watch/outpost towers), walls (small/medium/large + 3 tower variants), rural (farm, windmill, gallows), set-pieces (willow_dale, combat arena). Total 178,316 tris across 50 files.

**CRITICAL DEFECT — mesh fragmentation:** warehouse_cluster = 564 meshes for 1,122 tris (2 tris/mesh); castle_keep = 202 meshes/583 tris; market_stall_threeinarow = 273/582. One MeshInstance3D per GLB mesh → a single warehouse cluster costs 564 draw calls. Fine in a dungeon crawler; fatal at RTS building counts (city_siege wants 40 buildings → ~4,000+ MeshInstances on top of 1,500 soldiers). Inverse problem: modular_house_blocks* correctly joined but 41-45k tris EACH; willow_dale 21.6k tris, 0 materials. Both extremes need a re-export pass.

## 4. CoG PLACEMENT LOGIC

Two systems, 2,123 lines (scripts/generation/towns/):
A) Authored: town_editor writes data/towns/*.json — clean portable element format (position/rotation/scale/properties incl. building_id, style, tier, is_shop). 8 towns exist.
B) Procedural: procedural_town_generator.gd — 21-building const table, tiers, rejection sampling via placement_utils.gd:75-97 (random point → snap 4.0 grid → reject center/overlap → 30 attempts → Vector3.ZERO on failure).

Weaknesses: NO roads/streets/plaza (confetti in a box); random 90° rotation (doors face nowhere); Vector3.ZERO overloaded sentinel; sub-linear density (capital reads empty); const table not JSON; id↔asset mismatch hack (_find_model_path: inn/general_store/magic_shop/tavern ALL → shop.glb; unmatched ids → CSG box placeholders — a third of the vocabulary has no art); **flat only — snap_to_grid hard-codes y=0.0**; wall system + gate_house appear in NO town.

## 5. BP BATTLE-MAP PLACEMENT

Not hand-placed — all delegated to `battle_terrain.gd:181-273 _spawn_buildings()`: cluster scatter (3-6/cluster, centres ≥120m, buildings ≥20m), zone-gated (LOWLAND/OPEN), slope rejection (>0.25/0.3), **terrain height conform** (pos.y = get_height_at — CoG can't do this), deployment-strip avoidance, 0.8-1.2 scale, nav rebake after.

**Kit already shared:** 51/52 building GLBs are byte-identical between BP and CoG (md5-verified). The May port happened; it's just stale and partial.

BP weaknesses: only 9 of 51 buildings wired (BUILDING_MODELS, battle_terrain.gd:42-52) — walls, gate_house, castle_keep, clusters, temples, guilds ALL unused. **city_siege_01 names six landmark CapturePoints (Royal Palace, Grand Cathedral, Guild Hall, Barracks, Treasury, City Gate) and _spawn_buildings is unaware of them — scatters 40 random cottages; the "palace" objective is a capture radius over empty grass.** Villages: "Village Square" point at origin while clusters scatter 120m apart. No rotation logic at all.

## 6. REUSE ASSESSMENT

Fits: style/scale match, imports resolved, BP has the better spatial half, CoG has the better data half (JSON schema + editor), walls/keep/gate exist and are exactly what sieges need.
Missing: destructibility (ZERO in both — artillery with nothing to knock down), LOD (zero visibility_range), draw-call fragmentation, synthetic box colliders only (no per-wall cover/shoot-through), no interiors/garrison, one human-medieval skin for all factions (orc_camp.glb exists, unwired).

## TOP 5

1. **Finish the purge — the 8/1 ruling did not land.** Delete rip atlases/effects/tools, rename 83 regiments + 7 factions. Models/props stay.
2. **Target the sprite spec exactly; set direction_offset=0 on the way through.**
3. **Re-export the CoG kit joining meshes** (~3,000 meshes → ~50 at identical tris) + decimate the 4 modular blocks and willow_dale. Highest RTS-perf-per-effort action in either project.
4. **Wire sieges to the kit they already have; make placement objective-aware** (landmark model per named CapturePoint, wall ring, full 51-model table).
5. **Merge the two placement systems:** BP's spatial half (slope/height/nav) + CoG's data half (JSON schema, tiers, editor); add roads + door-facing; kill the y=0.0 hardcode and the Vector3.ZERO sentinel.
