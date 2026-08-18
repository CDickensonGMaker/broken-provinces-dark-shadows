# Godot Engine-Nativeness Audit (2026-08-18)

Caleb's questions: are we using Godot to capacity? What 4.7 features should we
adopt? Is this all scripts where nodes/servers would serve? Answers with
file:line evidence; full detail lived in the audit agent's report — this is
the actionable record. FIX_THE_GAME_PLAN carries the execution order.

## Q1 — Where we fight the engine

1. **RVO output perturbed after the fact (CRITICAL).** Flocking blends into
   the ORCA-solved safe velocity (regiment.gd:~1369 + flocking weights) —
   ORCA's no-collision guarantee only holds applied verbatim. Also: regiment
   writes leader.global_position every march tick (the agent's server state
   rewritten under it), and parent-before-child processing makes movement
   integrate a 1-2 frame stale RVO result. Unused agent API: avoidance
   layers/masks (all 80 avoid all 80), simplify_path, path_metadata NONE,
   navigation_layers. Scene-authored agent params are 100% overwritten in
   code except max_speed=5.0 which silently clamps charges — a live trap.
2. **Stuck-detect teleports** (leader:360-420, 32-probe grid then hard
   teleport) where path_max_distance + map_get_closest_point is the API.
   **NavigationObstacle3D: zero occurrences** — no dynamic obstacle path at
   all. (Static building carve via fresh-bake IS idiomatic — keep.)
3. **32 autoloads; 20 are battle-scoped.** battle_scope_changed + 7 hand-
   rolled reset handlers re-implement _ready/_exit_tree by hand; 13 systems
   have NO reset path — the root of the multi-battle-state bug class. Six
   are Node3D scene content living outside the scene. CombatState = per-
   entity flags in a global side table.
4. **Sprite MultiMesh: architecture CORRECT** (keep over particles/impostors)
   with defects: ALPHA write forced the transparent pipeline (FIXED
   2026-08-18); per-instance set_instance_transform loops over max_soldiers
   with per-call Transform3D allocs (bulk `buffer` assignment is the native
   path); visible_instance_count never used (dead slots always submitted);
   no custom_aabb despite vertex displacement.
5. **UI built in code**: battle_hud.gd 1,781 LOC / 95 .new() / 14 StyleBoxes;
   68 StyleBoxFlat.new() project-wide; ZERO Theme .tres; the runtime theme is
   applied at exactly one call site. unit_card.gd is the textbook scene+theme
   candidate. FoldableContainer (4.5) replaces the hand-rolled trait panel.
6. **Signal bus (BattleSignals): correct, keep.** Resources layer: healthiest
   part of the project. Audio pooling: correct (AudioStreamInteractive can
   delete the manual A/B crossfade).
7. **39 create_timer sites** — VFX cleanup fine; boot ordering as magic
   delays (battle_manager 1.0s AI setup, battle_scene 2.0s) is the misuse →
   Tween.tween_await/tween_interval or signal awaits.
8. **No [layer_names]**; two physics layers for everything; melee capsules
   answer selection raycasts.
9. **Melee polling** exists because bodies move by global_position assignment,
   not physics — the poll is a symptom of #1's movement model.
10. Dead code: _apply_separation_steering (44 lines, 0 callers),
    _enforce_arena_bounds (0 callers), commented sync-arrival block.

## Q2 — 4.7/4.5+ features → concrete places
- Tween.tween_await/tween_interval → the 39 timer chains.
- AudioStreamInteractive → music crossfade (~60 LOC deleted); BattleTide is
  the intensity driver.
- @abstract (4.5) → StrategicPlay + 10 plays, BT tasks, morale components.
- Variadic funcs (4.5) → DebugFlags.log_*() gates.
- FoldableContainer (4.5) → trait panel, campaign panels.
- Stencil (4.5) → selected-unit silhouettes through walls; replaces the
  615-line procedural range indicator approach.
- Import-as-Mesh/MeshLibrary (4.7) → building/veg scatter without re-exports.
- Physics interpolation (4.4+, incl. MultiMesh) → drop sim tick to 10-30 Hz
  once movement is authority-clean; the biggest remaining perf lever.
- IN_SHADOW_PASS (4.7) → ground/vegetation shaders.
- Shader Baker (4.5) → set up with the first export preset (68 runtime
  styleboxes + runtime shader materials = first-contact hitches otherwise).
- **4.7 GOTCHA (compile risk): typed-return overrides now inherit the return
  type; an override missing an explicit return is a COMPILE ERROR — sweep
  the 10 AI plays + BT tasks.**

## Q3 — Top 5 leverage (one week)
1. Spatial-hash large-radius guard + routing scan throttle (DONE 2026-08-18)
   — was ~12.8M dict probes/sec at 20 routers; prime sub-realtime suspect.
2. Demote 20 battle autoloads into battle_systems.tscn — deletes the scope
   machinery, kills the multi-battle bug class at the root.
3. Engine-native movement: flocking BEFORE RVO, leader owns position,
   avoidance layers per faction/state, delete stuck-teleport + melee polling
   (~180 LOC) — unblocks low-tick + interpolation.
4. MultiMesh bulk buffer + visible_instance_count + custom_aabb + opaque
   shader (ALPHA part DONE).
5. HUD to scenes+Theme (~1,200 LOC deleted) + consolidate ~45 _process
   bodies onto the existing AI tick bus; cache the per-frame terrain lookup.

NOT recommended: replacing the sprite MultiMesh, touching BattleSignals,
per-frame navigation rebakes, flow fields/lockstep/per-man pathfinding.
