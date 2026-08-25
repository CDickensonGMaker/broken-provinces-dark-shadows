# EARLY ACCESS SCOPE AUDIT — Broken Provinces: Dark Shadows
**2026-08-19. Target: Steam Early Access in ~30 days. Goal: REDUCE remaining work.**

Binding until Caleb rules otherwise. This audit does not add features; where it names new
work it is because an existing system cannot reach the player without it.

## NOTE ON THE BRIEF
The examples in the request (firebase, villages, enemy camps, tunnels, POW loop, helicopter
gunships) are RECONgame content, not Dark Shadows. This audit covers
`D:\Projects\BP_RTS_Dark_Shadows` — the Total War-style fantasy regiment battler. If the
firebase/village work was meant for RECONgame, that is a separate audit.

---

## THE ONE FINDING THAT OUTRANKS EVERYTHING

**Not a single one of the PSX models built in the last week renders in the game.**

The game draws regiments through `SpriteFormation` + `SpriteUnitAtlas` — 39 distinct
80x80 sprite atlases in `assets/sprites/units/`, **all of them ripped from retail Shadow of
the Horned Rat**. The models (13 human units, skeleton lord, orc bruiser, lizardman, horse,
armory, 163 armour pieces) live in `.blend`/`.glb` and have **no path into the renderer**.
`tools/sprite_atlas_generator.py` reads pre-rendered frame PNGs from a rip folder; the
Blender turntable that would produce those frames from our own models **was never written**
(it is one unticked line in CHARACTER_PIPELINE_TODO, deferred behind the D1 fence).

Two consequences, both decisive:

1. **The rip art is an absolute legal blocker.** The game cannot go on Steam in any form
   while those 39 atlases ship. This is the #1 release blocker and it has no workaround.
2. **Every further hour of Blender work is worth zero shipped pixels until the turntable
   exists.** The art program and the game are on separate tracks with no bridge.

The bridge is cheap and it is already 90% specified. The atlas contract is tiny —
8 directions x 13 frames, and the frames are: **idle 1 / walk 9 / attack 2 / dead 1**
(measured from `brdhrs_atlas.tres`). Four clips per unit, sampled to 13 poses, rendered at
8 yaw angles. The Mixamo clip library (50 clips) already covers idle/march/attack/death for
every race. This is the highest-leverage task on the board by an enormous margin.

## THE SECOND FINDING — THE ROSTER MUST SHRINK

The decrees on the table price out at: 4 races x full rosters, 18 human entries, 6 animation
idioms, 44 armour configurations, cavalry + the mount ur-donor, war wagons, artillery sets.
That is a six-month program, not a thirty-day one — and every unit in it also needs a
turntable pass before it renders.

**Ruling for EA: two factions. HUMAN vs UNDEAD.** Human because 13 units are already built
and gate-passing. Undead because the skeleton lord is APPROVED, the body is proven, and its
variants are config files through `build_unit.py`, not agent explorations. Horde and
lizardman regiments park in `_unused/` under the fossil law — nothing is deleted, and they
are the obvious first EA content update.

---

# MUST SHIP

| # | Task | Why it blocks or harms release | Sev | Effort | Depends on | Order |
|---|---|---|---|---|---|---|
| M1 | **Rule the renderer fence: 2D sprite is the EA path.** Close D1. | Every art task downstream is gated on it. Deferred 8/18 ("ill worry about that later") — it can no longer be deferred, it is the schedule. | Critical | None (a decision) | — | 1 |
| M2 | **Faction cut: Human + Undead only.** Move horde/lizardman `.tres` to `_unused/`, strip them from UnitCatalog/quick battle/contract generation. | Halves the turntable job and removes 22 rip atlases from the ship list. Lizardmen currently render as ORCS (borrowed `boarboyz_atlas`) — visibly broken as-is. | Critical | Small | M1 | 2 |
| M3 | **Blender turntable renderer** → writes `UNIT/Anim/UNIT_frame_DIR.png` into the layout `sprite_atlas_generator.py` already consumes. 8 yaw x 13 frames, magenta key, 80x80. | The only bridge between the built models and the renderer. Without it the rip art cannot be replaced and the game cannot ship at all. | Critical | Medium | M1 | 3 |
| M4 | **Four atlas clips per weapon idiom** — idle(1), walk(9), attack(2), dead(1). NOT the full six-idiom library. | This is what the atlas consumes. Anything beyond these 13 frames is invisible in EA. | Critical | Medium | Mixamo clip library (exists) | 4 |
| M5 | **Regenerate every shipping atlas from our own models; repoint `.tres`; DELETE the rip PNGs from the working tree.** | LEGAL. Retail SotHR art on Steam is not shippable under any framing. | Critical | Large | M3, M4, M2 | 5 |
| M6 | **Undead roster variants from the approved skeleton body** (~5-6: warrior, spear, bow, shieldman, lord, crew) via `build_unit.py` configs. | Undead is half the EA matchup and has 6 regiments pointing at 5 rip atlases. Config-driven, cheap — this is exactly what the pipeline was built for. | Critical | Medium | M2 | 6 |
| M7 | **Third-party provenance sweep + `LICENSES.md`** across audio (40 MB), textures, models, cursors, fonts. Anything without a licence line is cut or replaced. | Same legal class as the sprites. One unlicensed asset is a takedown. Cheaper to find now than after the store page is live. | Critical | Medium | — | parallel, start now |
| M8 | **Export presets + first real Windows build, and PLAY THE EXPORTED BUILD.** `export_presets.cfg` does not exist — this game has never been exported. | Export surfaces its own bug class (missing `.import` resources, shader compile, editor-only paths, 1.9 GB of assets that must not all ship). Finding it in week 4 is fatal; finding it in week 1 is a morning. | Critical | Medium | — | 7 (do early) |
| M9 | **Multi-battle session state / inert-battle corner.** Battle autoloads do not reset cleanly between battles in one process. | Campaign is battle -> map -> battle. A player who fights twice without quitting hits a dead battle. Game-breaking, and it is already documented as open. | Critical | Medium | — | 8 |
| M10 | **Campaign strength regression (36 -> 40 after a battle), ~1 run in 8.** | Free healing by fighting. Campaign-integrity risk that invalidates attrition, the core of the merc-contract loop. Already ruled out replenishment; needs its own investigation. | High | Small-Medium | — | 9 |
| M11 | **Dead campaign UI: settlement management button and siege-settlement button open nothing** (`campaign_hud.gd:279,284`). | Player-facing dead controls. The settlements layer is unbuilt and stays unbuilt — so REMOVE the buttons, do not build the screen. | High | Small (removal) | — | 10 |
| M12 | **Measure 40v40 on his GPU and set the EA unit cap from the measurement.** Currently unmeasured; only headless sub-realtime numbers exist. | If 40v40 does not hold, the fix is a cap in the quick-battle/contract generator, not an optimisation program — but only a measurement can tell us which. | High | Small to measure | M8 | 11 |
| M13 | **Full human click-through, exported build: menu -> new campaign -> contract -> battle -> victory -> payout -> save -> quit -> load -> fight again.** | Probes pass; nobody has clicked it. Fresh-player law. Every menu-path defect in this project has been found by a human, not a probe. | High | Small | M8, M9 | 12 |
| M14 | **Verify bridge crossing in a played battle on every river map.** | The river carve (`NavigationObstacle3D`) makes decks the only crossing. If a deck does not bake as walkable on any one map, that map is cut in half and the battle cannot be won. Verified for paths, not for a played army. | High | Small-Medium | — | 13 |
| M15 | **`equipment_tier` decision: ship the fails-on-unset gate, or strip the field from the shipping path.** | Half-shipped fields are the exact failure class that hid nine stat-clones. Since tier geometry is CUT (below), stripping is the cheaper answer. | Medium | Small | tier-geometry cut | 14 |
| M16 | **Controls/help overlay — one screen, not a tutorial system.** | A Total War-grammar RTS with drag-paint orders, 7 formations, 4 stances and hotkeys is unlearnable cold. Cheapest possible fix for the #1 EA review complaint class. | High | Small | — | 15 |
| M17 | **Balance: one round-robin re-run on the final two-faction roster** (`tools/run_stress_test.gd --mode=balance`), and confirm no shipping unit carries a default or half-set stat line. | Nine regiments carried the identical default line until a table was printed. The shipping 19 must all be deliberate. | Medium | Medium | M2, M6 | 16 |
| M18 | **Save version stamp + an in-menu "EA saves may break" line.** | Save format will change in EA. A stamped save that refuses to load with a message is a papercut; an unstamped one that loads and corrupts is a refund. | Medium | Small | — | 17 |
| M19 | **Steam plumbing: app id, depot, build upload, store assets, capsule art.** | Non-code, on the critical path, historically underestimated. Book the time now. | High | Medium | M8 | 18 |

# NICE TO HAVE
Real improvements. None block a coherent, functional, legally shippable EA build.

- Faction-colour accent pass beyond the two shipping factions (the hose-desaturation law is already code).
- Human flat-texel forearms; the 14 throat polys sampling degenerate texels.
- The nasal+coif "fanged mask" donor remodel (swordsman, sword+shield).
- Undead horse skeletal side-profile read — only if cavalry ships, which it should not.
- Extra idle/march variants; per-faction voice barks beyond one selection + one confirm.
- Charge-scatter feel tuning; corpse placement polish.
- Difficulty selector UI (plumbing works; EA ships one difficulty).
- Weather HUD / calendar display beyond the turn counter.
- Wall rings and town landmark look passes.
- Extra props, environmental detail, additional map variants beyond the shipping set.
- Banner-as-clickable-handle (Phase 3.1) — cards already do selection.
- Ammo / experience pips on unit cards.
- Cursor hotspot polish via `tools/cursor_bench.tscn`.
- Repo shrink (1.9 GB tree / 964 MB `.git`). Matters for the depot only if it reaches the build.

# POST-LAUNCH

**Content expansion**
- Horde and lizardman factions (first content update — bodies approved, only rosters + atlases missing).
- Cavalry: Border Horse, Blackmere Knights, Ironhoof Lancers, and the horse/mount ur-donor program (wolf, boar, bone-horse, fen-drake, Tegnar mount).
- War wagon chassis + artillery set as crewed machines.
- Monsters: troll, giant, behemoth, dragon, wyvern. Generals as distinct models. Second cavalry tiers. Fanatics.

**Systems**
- The **equipment tier ladder** — 44 armour configurations, the MTW/Shogun armour refit, the refit purchase UI, building gates. Decreed and correct; not a thirty-day item.
- The **six-idiom animation library** in full (EA needs 4 clips per idiom, not the library).
- Settlements / buildings / map-painting layer and the settlement management screen.
- Enemy armies on the campaign map; the orphaned 3D campaign map.
- Siege completion: walls, gates, ladders, towers, real siege objectives.
- Spell system expansion (wizards already cut by the 8/19 NO WIZARDS ruling).
- The wargame lane: LOS tool, visible suppression, command-radius order delay (FIX_THE_GAME Phase 6).
- Grand campaign map plan; imperial / WW1 / WW2 / modern era packs.

**Engineering**
- `engine/` vs `content/` split and the de-Warhammer-the-code wave (ENGINE_100 Wave 2).
- HUD to scenes + Theme resource (Phase 3.5, ~1,200 LOC).
- 10 Hz sim on the tick bus; consolidating ~45 `_process` implementations.
- Demoting the 20 battle-scoped autoloads into `battle_systems.tscn` (Phase 5.1).
- Towns & buildings wave: BUILDING_MODELS 9 -> 51, objective-aware placement.
- Git history rewrite / public repo (only when the repo is actually pushed).

# PRODUCTION QUEUE

**Week 1 — unblock and de-risk**
1. M1 rule the renderer fence (2D sprite, EA).
2. M2 faction cut to Human + Undead.
3. M8 export presets + first Windows build, played.
4. M7 provenance sweep starts (runs all month in background).
5. M3 turntable renderer.

**Week 2 — the art bridge**
6. M4 four atlas clips per idiom.
7. M6 undead roster variants (config-driven).
8. M5 atlas regeneration begins, human first.
9. M9 multi-battle session state.

**Week 3 — integration and integrity**
10. M5 completes; rip PNGs deleted; `.tres` repointed.
11. M10 campaign strength regression.
12. M11 dead campaign buttons removed.
13. M14 bridge crossing verified on every river map.
14. M12 40v40 measured; cap set.

**Week 4 — ship**
15. M13 full click-through on the exported build.
16. M15 equipment_tier decision executed.
17. M17 balance round-robin on the final roster.
18. M16 controls overlay. 19. M18 save stamp. 20. M19 Steam plumbing and upload.

# TOP 10 NEXT TASKS
1. **Rule D1: 2D sprite is the EA renderer.** One sentence; unblocks the entire month.
2. **Cut the shipping factions to Human + Undead.** Biggest single scope reduction available.
3. **Write the Blender turntable renderer.** The only bridge from the models to the game.
4. **Create export presets and play an exported Windows build.**
5. **Author the four atlas clips per idiom** (idle/walk/attack/dead) from the existing Mixamo library.
6. **Regenerate the human atlases from our own models and delete the rips.**
7. **Build the undead roster variants** off the approved skeleton body.
8. **Fix the multi-battle session state bug.**
9. **Start the provenance sweep and write `LICENSES.md`.**
10. **Fix the campaign strength regression (36 -> 40).**

# DO NOT WORK ON YET
- The **44 armour tier configurations** and the armour refit. Decree law #4 already holds the line; extend it past EA.
- **The horse, cavalry, and the mount ur-donor program.** Highest leverage for the *game*, zero for *this release*.
- **The full six-idiom animation library.** EA consumes 13 frames per unit.
- **Horde and lizardman rosters.**
- **Siege maps, walls, gates, ladders, towers.**
- **Settlements, buildings, campaign map painting, the 3D campaign map.**
- **HUD-to-scenes refactor, 10 Hz sim, autoload demotion, engine/content split.** Rule 5: no refactor without a concrete shipping bug.
- **The wargame lane (LOS tool, suppression display, command radius).**
- **Repo history rewrite** — the repo is unpushed; deleting rip files from the tree is what EA requires.
- **Reopening the sprite-vs-3D fence after M1.** Reopening it costs the month.

# CUT CANDIDATES

| Cut | Rationale | Saves |
|---|---|---|
| **Horde + lizardman factions** | 22 rip atlases, two unbuilt rosters; lizardmen currently render as orcs | The largest remaining block of art work |
| **Equipment tier purchase loop** | Veterancy already delivers a working progression axis; the visible axis needs 44 configs on armour he has called ill-fitting | The entire armour program |
| **Cavalry, war wagons, artillery-as-machines** | Each needs model + rig + clips + its own turntable pass | Weeks |
| **Siege maps** (`city_siege_01`, `siege_large_01/02/03`, `siege_stress_test`) | Walls/gates incomplete, siege objectives not real; an unwinnable map is worse than no map | 5 maps of QA + the siege wave |
| **34 maps -> ~12** | Every shipping map needs a played verification (bridges, spawns, navmesh pinch — `cliff_edge` already flakes) | 22 verification passes |
| **The 3D campaign map** (`campaign_map_3d.tscn`, `map_battalion_3d.tscn`) | Orphaned; the live 2D map is the shipping path | Maintenance + confusion |
| **Spell system beyond artillery barrage** | Wizards cut by his 8/19 ruling; 7 spell resources now have almost no live consumer | QA surface |
| **Settlement / building / map-painting consumers** | The audit's own "illusion layer": data exists, consumers do not. Remove the buttons (M11), keep the data | The settlement screen |
| **`tools/combat_stress_test.gd`** | Diverged to-hit table; its balance conclusions describe a game that does not exist. Disable, keep the file (fossil law) | Wrong answers |
| **Test/zoo scenes out of the export** (`unit_zoo`, `spell_test_zone`, `weather_test`, `artillery_test_range`, `simple_test`) | Dev-only; must not reach the depot | Build size + a bug-report surface |
| **Difficulty selector** | Plumbing works from context; ship one difficulty | Small, but it is UI work |

# SCOPE CREEP WARNINGS

1. **The character pipeline has decoupled from the game.** 13 human units, 5 race bodies, a horse, 21 armory weapons, 163 armour pieces, a 50-clip library — and **zero of it renders in the shipping build**. An art program measured by its own gates instead of by shipped pixels. Until the turntable exists, every new model deepens the gap.
2. **The 18/6/44 decree is a six-month program adopted three weeks before an EA date.** Good design, wrong release. Its own law #4 is the seam to cut on.
3. **Four races were ruled for game #1; only one has a roster.** The four-race decree quadruples animation, atlas, balance and QA surface.
4. **The mount ur-donor chain is a five-animal commitment disguised as one asset.** Correct sequencing, wrong month.
5. **ENGINE_100 waves 2, 5 and 6 are engineering programs, not release work** — all rule-5 violations right now: no concrete shipping bug names them.
6. **FIX_THE_GAME Phase 6 (the wargame lane) is a second product.** "Combat Mission's depth at an indie price" positions a different game than the one shipping in thirty days.
7. **The project has never been exported.** No `export_presets.cfg`; 1.9 GB tree, 309 MB models, 74 MB sprites never through the export filter. Largest unmeasured risk after the rip art.
8. **34 battle maps is content the release cannot verify.**
9. **Probes are trusted where only a human can rule.** The camera misframed every battle on all 34 maps and no probe noticed, "because they do not look." M13 is the arbiter, not polish.

## THE HONEST SCHEDULE READ
Thirty days is achievable **only** on the two-faction cut with the equipment ladder, cavalry and
sieges removed. The single point of failure is the turntable bridge (M3+M4+M5): if it is not
producing shippable atlases by the end of week 2, the date moves — because no amount of polish
makes ripped retail art shippable.
