# COMBAT INTEGRITY LEDGER — measurements, not vibes

Instrument: `tools/combat_integrity_probe.tscn` (one process per size — battle autoloads
don't reset between battles in-process, see ENGINE_100_BACKLOG "Found during Phase B").
Invocation: `godot --headless --path . tools/combat_integrity_probe.tscn -- sizes=N map=plains_01 time_scale=2`
Metrics per run (90 game-seconds): ever-engaged regiments, damage events, projectiles,
charges, median time-to-first-engagement, adjacent-idle regiments (enemy inside 25m for
10s+ with zero damage — Caleb's reported defect made countable), never-moved-never-fought.

## BASELINE — 2026-08-17 night, pre-fix (commit eee09eb)

plains_01 (180×180). Stress spawn scaled onto the map (pre-scaling runs spawned both
armies 230m OFF the map; those runs measured nothing and were discarded).

| size | ever-engaged | dmg events | projectiles | deaths | routs | median 1st engage | never-moved |
|---|---|---|---|---|---|---|---|
| 5v5 | 0 | 0 | 0 | 0 | 0 | never | 10/10 |
| 20v20 | 6 | 43 | 46 | 1 | 3 | 66.7s | 22/40 |
| 40v40 | 0 | 0 | 0 | 0 | 0 | never | 50/80 (rest barely moved) |

Player side: 100% inert at all sizes (no AI existed for faction 0).
Enemy side: HOLD_GROUND skirmish default → defensive plays +45 / assault −40 → stands.

## ROOT CAUSES FOUND (all fixed this night — full mechanism in war_room task report)

1. **Melee bucket starvation** — `combat_manager.gd:_process` advanced `_update_bucket`
   per FRAME but consumed per 0.875s interval: resolve-time bucket = frames_per_interval
   mod 4. At 48fps that cycles 0,2,0,2 → odd-indexed melee pairs NEVER resolve: units
   stand in contact, animate, deal zero damage, framerate-dependent (= "only at scale",
   = Caleb's report). Fix: bucket advances inside the interval branch.
2. **Skirmish enemy defaulted to HOLD_GROUND** (`battle_manager.gd`) — every
   non-campaign enemy army was ordered, by objective scoring, to stand still. Now
   ANNIHILATE per battle_objective.gd's own doc; campaign sieges still pass HOLD_GROUND.
3. **No player-side GeneralAI existed anywhere in battle_scene** — faction 0 was a
   statue in any unattended battle. Stress/auto battles now build one (unit_zoo pattern).
4. **Stance enum mismatch** — `regiment._map_stance_to_ai_stance` returned values from a
   nonexistent enum: HUD "Aggressive" set CommanderAI to WITHDRAWING (refuses combat),
   SKIRMISH sent out-of-range 4. Every HUD stance click silently broke that regiment.
   Also commander default (DEFENSIVE) desynced from regiment default (AGGRESSIVE) —
   now synced at controller creation.
5. **AI charges were dead code** — charge triggered at 15m, inside the 12–16m MeleeArea
   contact distance, so MIN_CHARGE_DISTANCE (10m) never accumulated → has_valid_charge
   always false → no impact damage/knockback ever. CHARGE_RANGE now 35m.
6. **Deployment fake-ENGAGING freeze** — ENGAGING state was set even when begin_melee
   refused the pair (deployment phase): both regiments froze forever in a fight that
   didn't exist. begin_melee now returns bool; all 3 call sites gate on it.
7. **General-typed entities poisoned nearest-enemy** — spatial hash enemy queries had no
   type filter; when a General was nearest, `_find_nearest_enemy` returned null ("no
   enemy nearby") with an enemy 5m away. Enemy queries now filter EntityType.REGIMENT.
8. **Print storm in the physics/combat hot path** — unconditional print in the melee
   contact handler (fires for EVERY overlap incl. friendlies), per-pair melee tick logs,
   per-shot ranged logs, per-UI-refresh firing-state logs. Worst offenders gated/deleted
   (full DebugFlags sweep = plan step 33).
9. **One-shot AI linking** — enemy GeneralAI linked regiments once at battle+1.0s;
   any regiment whose controller arrived later stood still all battle. Link now creates
   missing controllers on the spot. (Reinforcement-time linking: still open, step 31.)

## AFTER FIX SET — round 3 (2026-08-17 night)

| size | ever-engaged | dmg events | projectiles | deaths | routs | median 1st engage | adjacent-idle |
|---|---|---|---|---|---|---|---|
| 5v5 | 8 | 6 | 0 | 5 | 41 | 35.7s | 4 |
| 20v20 | 33 | 51 | 51 | 14 | 1461 | 288.3s* | 22 |
| 40v40 | 45 | 89 | 82 | 14 | 2854 | 220.6s* | 31 |

Battles are ALIVE at every size (baseline was 0 everywhere). *Medians beyond the 90
game-second window = the sim runs far below real-time at scale (physics dilation) —
perf is now a measurable axis, matches his "large scenes crawl" experience.

Round 3 surfaced the NEXT defect layer, fixed same night:
10. **fire_artillery_at_position called ProjectilePool.get_projectile() which never
    existed** — every position-fired artillery shell crashed. Method implemented.
11. **Miss-logging crash** — debug print accessed debug_info.attacker.hit_chance;
    resolver writes {step, to_hit, ...}. Fixed to real keys.
12. **Rout/march oscillation** — give_order had no ROUTING guard: AI re-ordered fleeing
    units every tick, morale re-routed them instantly (1,461–2,854 regiment_routing
    emissions per battle). Routing units now refuse movement orders until they rally.
13. **Charge re-issue loop** — engage task re-initiated the charge every 2s BT tick
    inside 35m, resetting charge_start_position each time → accumulated distance never
    reached the 10m validity minimum → charges STILL dead after fix #5. Guard: only
    initiate when current_order != CHARGE.

Trace re-run (20v20, fixes 10-11 in, 12-13 not): 0 script errors, median 58.1s,
adjacent-idle 8, damage events 88, routs 812 (pre-guard), charges 0 (pre-#13).

Open threads: 4 cannons never move or fire (stationary by design + 120m target cap +
back-row placement = out of range all battle; artillery AI needs a reposition-or-range
answer, queued Phase E) · sim-time dilation at 40v40 (perf axis, queued) · Array→
Array[Node] teardown error seen once in r3, not reproduced in trace run — watch.

## ROUND 4 (fixes 1-12 in, 13 pending) — routs 66/474/1836, adjacent-idle 6/17/48,
## engagement medians 37/85.5/46s. Trace run located the {} mid-sweep crash (fix 14).

More defects found + fixed after r4:
14. **{}-entry crashes** — the resolve sweep marks finished pairs {} in place; death
    signals fired mid-sweep re-enter helpers that did bracket access (end_melee filter,
    _find_current_combat_target, _is_target_in_melee, friendly-fire lookup, charge
    timers). All hardened to .get()/is_empty().
15. **Rout/rally dual authority** — MoraleSystem's regiment-average threshold re-routed
    units the instant per-soldier UnitMorale rallied them (current_morale IS the
    per-soldier average — same metric, no hysteresis). UnitMorale now owns rout/rally
    when present; threshold-rout only for regiments without per-soldier morale.
    (Trait rout-threshold modifiers currently bypassed on the per-soldier path — re-plumb
    into UnitMorale ratios later.)
16. **Charge order lifetime** — auto-engage re-issued ATTACK_MOVE every commander tick,
    overwriting CHARGE mid-approach; and the contact tiebreak (lower instance ID starts
    the melee) could make the charger the DEFENDER, where charge logic never looks.
    Both fixed (charge order protected; charger preferred as attacker).

## ROUND 5 — 2026-08-18 00:xx, all 16 fixes in

| size | ever-engaged | dmg events | deaths | routs | median 1st engage | adjacent-idle | script errors |
|---|---|---|---|---|---|---|---|
| 5v5 | 9 | 8 | 6 | **3** | 35.9s | **3** | 0 |
| 20v20 | 31 | 38 | 22 | **64** | 77.9s | **3** | 0 |
| 40v40 | 46 | 119 | 18 | **180** | 110.2s | **1** | 0 |

Baseline→r5: ever-engaged 0→46 at 40v40, adjacent-idle 48→1, routs 2854→180 (real
routing now, not oscillation), zero crashes. **The reported defect class — units in
contact not fighting — is measurably closed in AI-vs-AI battles.** HIS EYE still rules
the feel.

## CHARGES SOLVED — 2026-08-18 dawn (defects 17-19)

17. **The charge branch was structurally unreachable**: the BT melee branch is a
    SEQUENCE [MoveToPosition → EngageMelee]; the engage task (which owned charging)
    only ticks after the move task returns SUCCESS, but the move task runs the whole
    approach and MeleeArea contact fires at 12-16m MID-MOVE. Probe trace: every
    arrival carried ATTACK_MOVE; _initiate_charge never ran once. Fix: the MOVE task
    initiates the charge inside 35m (melee-capable, not mid-ammo, once).
18. **Play-layer downgrade**: GeneralAI plays re-issue attack-moves, overwriting the
    charge and resetting charge_start_position (arrivals showed ~2.5m traveled).
    Fix: AI regiments refuse MOVE/ATTACK_MOVE downgrades while a charge is in
    progress (players can still cancel theirs).
19. Verified: first valid charge in project history (traveled=15.0m), then at scale.

## FINAL — 2026-08-18, four-race content live

| size | ever-engaged | dmg events | deaths | routs | **charges** | adjacent-idle | errors |
|---|---|---|---|---|---|---|---|
| 20v20 | 38 | 126 | 26 | 52 | **17** | 3 | 0 |
| 40v40 | 48 | 242 | 27 | 81 | **11** | 3 | 0 |

Baseline (8/17 evening) was ZERO combat at these sizes. Mid-scrum re-charges
correctly fail the 10m validity gate (no room = no impact bonus).

## OPEN
- Cannons never fire in the probe window (stationary doctrine + 120m target cap +
  back-row spawn — enemy reaches them only late). Artillery AI reposition-or-range
  ruling needed (HIS call: do guns limber up and move?).
- Sim-time dilation at 40v40 (median 125s in a 90-game-second window = sub-realtime
  headless; perf axis, not correctness).
- ~35/80 regiments silent at 40v40 in-window — reserves/back ranks; pacing question
  for HIS eye (or probes just need a longer window).
- cliff_edge boot-probe FLAKE (1 seed observed): building scatter is random per boot
  and now carves the navmesh — a bad roll can pinch a constrained map. Fix direction:
  deterministic dressing seed from map seed, or path-check retry in placement.
- Charge knockback/scatter now actually reachable — HIS EYE has never seen it.
- [MELEE SETUP] per-spawn prints still ungated (40 lines per battle boot; minor).

Still-open scale hazards (measured/mechanism known, not yet fixed): 200m→1000m spatial
fallback costs 10,201 dict lookups per ranged BT tick per unit at long range; DEFENSIVE
18–30m acquire/clear ping-pong band; commander stagger group drift on register/death;
ENGAGING facing hard-lock blocks flank response; RVO mutual-yield at the contact line.
