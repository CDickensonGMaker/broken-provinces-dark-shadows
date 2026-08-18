# Dark Shadows — Implementation Status

**Last updated: 2026-08-18 (overnight engine push, commits eee09eb..d748807).**
Previous tracker archived as `implementation_status_2026-05_ARCHIVED.md` — it was
wrong in both directions and fed a bad completeness estimate.

**THE RULE OF THIS FILE (2026-08-17 audit law):** two columns. A feature that
exists in code but is not REACHABLE from the main menu counts as 0%. Probes are
the arbiter where one exists; his eye is the arbiter of feel, always.

Probes: `tools/battle_map_boot_probe.tscn` (33 maps) ·
`tools/combat_integrity_probe.tscn` (does combat actually happen) ·
`tools/campaign_loop_probe.tscn` (does the campaign loop close) ·
`--script tools/run_stress_test.gd -- --mode=balance` (matchup matrix).

## Core loops

| Loop | Code exists | Reachable & proven | Evidence |
|---|---|---|---|
| Quick battle → fight → victory screen | ✅ | ✅ | boot+integrity probes; menu path needs his click-through |
| Campaign: contract → battle → paid → next contract | ✅ | ✅ **CLOSED** | campaign_loop_probe 28/28, two consecutive real battles |
| Save/load keeps the army loadout | ✅ v2 | ✅ | probe round-trips; in-game load path needs his click-through |
| Multi-battle single session | ✅ | 🟡 | 20v20+20v20 proven; 5v5→20v20 ordering has an open inert-battle corner ([DIAG] in probe) |

## Battle engine

| System | Exists | Reachable/proven | Notes |
|---|---|---|---|
| Melee/ranged/artillery resolution | ✅ | ✅ | 19 defects fixed 08-17/18 (COMBAT_LEDGER.md); 38/40 regiments engage at 20v20 |
| Charges + knockback | ✅ | ✅ mechanics / 👁 feel | first-ever valid charges 08-18; scatter never seen by his eye |
| Morale, rout/rally | ✅ | ✅ | single authority (per-soldier); oscillation dead |
| AI (generals both sides, plays, commanders) | ✅ | ✅ | skirmish = ANNIHILATE; AI-vs-AI battles run unattended |
| Deployment phase | ✅ | ✅ | re-arms per battle; AI pre-deploys by archetype |
| Suppression / CONTINUOUS fire (era seam) | ✅ | dormant by design | no weapon sets it until an era pack does |
| Artillery AI | ✅ | ❌ | guns never fire in probe windows (stationary + 120m cap + rear spawn) — needs HIS doctrine ruling |
| Difficulty plumbing | ✅ | 🟡 | applies from context; no selector UI writes it |
| Battles at 40v40 realtime | ✅ | 🟡 | fights correctly; runs sub-realtime headless — perf unmeasured on his GPU |

## Content & world

| System | Exists | Reachable/proven | Notes |
|---|---|---|---|
| Four races (human/undead/horde/lizardman) | ✅ | ✅ | 59 renamed originals + 8 NEW lizardman (stats/names = draft, HIS review; sprites borrowed) |
| Rip-art purge | code/data ✅ | ❌ textures | atlases are placeholders pending his 2D/3D ruling; repo stays unpushed |
| Rivers + fords | ✅ | ✅ | river_crossing passes the cross-map path assertion through a ford |
| Bridges | ❌ | ❌ | decks-as-nav-islands designed (war room), not built |
| Towns/landmarks/wall rings | ✅ | ✅ boot / 👁 look | landmarks stamp at named points; walls with one gate; his eye owed |
| Building nav carving | ✅ | ✅ | open flake: random scatter can pinch a constrained map (cliff_edge, 1 seed seen) |
| Weather (campaign-driven) | ✅ | ✅ | preset-resource fix 08-18 |
| Data-driven taxonomies (abilities/formations/matchups) | ✅ | ✅ | .tres authored, byte-identical numbers |

## Campaign meta

| System | Exists | Reachable | Notes |
|---|---|---|---|
| Contracts (accept/march/pay/income) | ✅ | ✅ | turn-1 generation; territory contracts span battles by design |
| Veterancy persistence | ✅ | ✅ | both directions |
| Mercenary shop / refit / pre-battle | ✅ | ✅ | reached via March to Battle |
| General traits + battle modifiers | ✅ | ✅ | 4.7 keyword break fixed — generals were silently null before |
| Settlements / buildings / map-painting layer | data ✅ | ❌ | consumers still unbuilt — the audit's "illusion layer"; settlement panel unreachable on the live 2D map |
| Enemy armies on campaign map | 3D map only | ❌ | live 2D map has none; 3D map orphaned |
| Calendar/weather display | partial | 🟡 | season feeds weather; HUD shows turn only |

## Standing his-eye queue
Charge scatter · water look · wall rings/town reads · lizardman roster ·
artillery doctrine · 2D-vs-3D · public repo. See
`C:\Users\caleb\GRAND_REPORT_2026-08-18_DARK_SHADOWS.md`.
