# FIX THE GAME — the AAA-feel master plan (commissioned by Caleb, 2026-08-18)

Sources, all in `production/research/`: reference-game feel study (SotHR/Dark Omen,
early Total War, TW:Warhammer, Wargame/Combat Mission) · RTS engineering practice
study (GDC/Game AI Pro/shipped-game techniques) · the Godot engine-nativeness
audit of this codebase. His live verdicts from the morning battles are the
acceptance criteria throughout.

## THE THESIS (all three studies agree)

**The architecture is right; the ingredients are miswired.** Two-tier movement
(leader agent + slot formation + MultiMesh men) is exactly what Total War and the
AoE lineage ship. Nobody ships pure ORCA for formations, nobody paths per-man,
nobody uses physics bodies per soldier — and neither do we. Every complaint maps
to a wiring fix, not a rewrite.

And the key perception finding: **"clunky" is feedback latency, not pathing
quality.** The references acknowledge an order the SAME FRAME (bark + ghost +
front-rank turn ≤0.25s) while pathing catches up quietly.

## PHASE 1 — FEEL CORE (the week that changes everything)

1.1 **TerrainHeight service + GPU grounding (kills floating forever).** One
    authoritative bilinear heightmap service (`get_height/get_normal`) — every
    sim consumer (leader Y, slots, corpses, projectile ground hits) queries it;
    zero grounding raycasts. Then the endgame: pass the heightmap texture into
    unit_sprite.gdshader and snap each instance's world Y in `vertex()` — render
    height always matches terrain, CPU stops shipping Y at all.
    STATUS: hover constant + world-space smoothing fixed (worst gap 4.4→3.4m,
    still over the 0.5m target — the GPU snap is the terminal fix). Probe:
    `[DIAG-GROUND]` in the integrity probe is the gate.
1.2 **Instant-ack order pipeline (kills "clunky").** On mouse-up, same frame:
    ack bark + destination marker + front-rank turn; leader gets a provisional
    navmesh-clamped straight velocity for ≤0.3s while the real path computes,
    then splices. (This legitimizes and CAGES the old direct-move fallback —
    a bridge, never a terminal state, never through water.)
1.3 **Drag-paint orders with ghost preview (the Total War grammar).**
    Right-click-HOLD-drag paints the formation line: drag direction = facing,
    drag length = frontage; live ghost ranks render at the cursor using the slot
    math we already have (pure UI, no pathfinding, mouse-rate instant).
    ALT-drag = group move preserving relative formation. SHIFT = queue with
    chained arrows. Double-right-click = run. Spacebar = show all destinations.
1.4 **RVO rewiring (kills mush + deadlock).** Flocking folds into the DESIRED
    velocity BEFORE RVO (never perturb ORCA's output); avoidance layers so men
    of the same regiment ignore each other (slot-seek + one-sided steer-around
    is the intra-formation law); engaged/moving regiments get higher
    avoidance_priority so idle ones yield; leader owns position (regiment
    follows leader, not the reverse); scene-vs-code agent param duplication
    collapsed to one source.
1.5 DONE THIS SESSION: spatial-hash large-radius guard (10,201 dict probes →
    entity-map sweep) + routing threat-scan throttled to 0.5s + sprite shader
    off the transparent pipeline (ALPHA writes deleted). These were the audit's
    named sub-realtime suspects.

## PHASE 2 — SOLID WORLD (his "break formation around objects" ruling)

2.1 Clearance-aware leader paths: bake/query with the formation's half-width so
    a 20m line never paths through a 3m gap.
2.2 Formation width state machine: sample corridor clearance ahead → LINE
    compresses to COLUMN through chokes (bridges!) and restores after, lerped
    ~1s. This is ALSO the bridge-crossing behavior (Total War columns through).
2.3 Per-slot projection: slot world positions project onto the navmesh + small
    obstacle repulsion — men visibly flow around a house and reform. Never
    per-man pathfinding.
2.4 NavigationObstacle3D (affect_navigation_mesh=false) for dynamic blockers
    (artillery emplacements, wrecks) — zero rebakes.

## PHASE 3 — COMMAND UX & HUD LEGIBILITY (reference anatomy)

3.1 Banner over every regiment = selection handle + morale telltale (Dark Omen
    proved it at PSX resolution; we HAVE regiment_banner.gd — make it the
    clickable handle and wire waver/rout states).
3.2 Unit cards: flash red under attack, grey on rout, ammo + experience pips —
    the army-legibility organ (mostly exists; wire the states).
3.3 Voice barks: selection bark ≠ confirm bark, per faction (audio pipeline
    exists; needs 2 lines × 4 factions minimum).
3.4 Stance toggles one-click (halt/group/fire-at-will/skirmish/guard) — exists,
    verify the stance-map fix made them truthful.
3.5 HUD to scenes + Theme resource (audit #5): battle_hud.gd's 95 .new() calls
    become editable scenes; ~1,200 LOC deleted; editor preview.

## PHASE 4 — PACING DOCTRINE (his one-man-one-wound law, tuned to references)

4.1 Target numbers from the study: even 40v40 melee breaks in 2–4 MINUTES with
    the loser at 20–40% casualties and the winner at 5–15% — morale ends
    fights, not annihilation; total battle ~10 min. Current probe: deaths 11-16
    per 20v20/90s — still hot; tune MELEE_DAMAGE_SCALE + morale thresholds
    against these targets. Add probe metrics: median regiment time-in-melee
    before break, loser-casualty-% at rout.
4.2 Chain routs are the drama engine: big morale hits for flank/rear contact
    and visible friendly routs (systems exist — tune magnitudes up).
4.3 Specials doctrine shipped: kills_per_wound (trolls/giants/dragons), blasts
    for artillery/wizards.

## PHASE 5 — ENGINE HYGIENE (audit top-5, remaining)

5.1 Demote the 20 battle-scoped autoloads into battle_systems.tscn (kills the
    scope-reset hand-rolling AND the multi-battle state bug class at the root).
5.2 MultiMesh bulk buffer + visible_instance_count + custom_aabb.
5.3 10Hz sim on the existing tick bus + 4.4+ physics/render interpolation;
    consolidate the ~45 _process implementations onto the bus.
5.4 4.7 sweep: typed-return override gotcha in the 10 AI plays (compile risk),
    @abstract on StrategicPlay/BTNode/tasks, Tween.tween_await over the 39
    create_timer chains, AudioStreamInteractive for the music crossfade,
    FoldableContainer for the trait panel, [layer_names] for physics layers.
5.5 Godot-native wins already banked this session: NavigationObstacle-free
    static bake (was already idiomatic), fresh-navmesh law, resources for
    abilities/formations/matchups.

## PHASE 6 — THE WARGAME LANE (Combat Mission market, real-time)

6.1 LOS tool: unit→cursor colored line with block point (one heightmap
    raymarch — disproportionate wargamer credibility).
6.2 Suppression as a VISIBLE state (pinned ≠ hurt) on card + banner — the
    CONTINUOUS-fire/suppression seam is already in the engine.
6.3 Realism toggle: order delay scaling with distance from the general
    (command-radius flavor of BattleModifiers) — off by default for the TW
    audience.
6.4 Positioning: "Combat Mission's depth, real-time, on a modern engine, at an
    indie price" — the market's engine is 20 years old and its fans say so.

## ACCEPTANCE (his eye + the probes)
- [DIAG-GROUND] < 0.5m worst gap marching on forest_hills.
- Order→visible response ≤ 0.25s; drag paints a ghost line.
- River battle: armies COLUMN over bridges, nobody in deep water, formations
  break around buildings and reform.
- Even melee: 2–4 min to rout at 20–40% loser losses.
- 40v40 realtime on his machine.
- The bridges/cursors/water pass his eye.
