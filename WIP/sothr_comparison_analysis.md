# Shadow of the Horned Rat vs BP RTS Dark Shadows
## AI & Morale System Comparison

---

## Executive Summary

BP RTS Dark Shadows already has a **sophisticated foundation** that rivals or exceeds SotHR in several areas. However, one key Warhammer mechanic is missing: **panic cascades**. This single addition would make battles feel dramatically more like SotHR.

---

## Side-by-Side Comparison

| Feature | SotHR (1995) | BP RTS Dark Shadows | Notes |
|---------|--------------|---------------------|-------|
| **Morale System** | Unit-level with Leadership stat | Per-soldier with aggregation | BP is more granular |
| **General Aura** | Yes (Leadership radius) | Yes (`GENERAL_AURA_RADIUS: 25m`) | Equivalent |
| **Officer Aura** | Likely | Yes (`OFFICER_AURA_RADIUS: 10m`) | BP has this |
| **Routing Threshold** | ~25-50% casualties | `UNIT_ROUT_BROKEN_RATIO: 0.5` | Equivalent |
| **Rally Mechanic** | Yes | Yes (safety time, thresholds) | BP more detailed |
| **Flanking Morale** | Yes | Yes (`CONTINUOUS_FLANKED: -1.5`) | Equivalent |
| **Surrounded** | Likely | Yes (3+ quadrants check) | BP has this |
| **Panic Cascade** | **YES (core mechanic)** | **MISSING** | Key gap |
| **Terror/Fear** | Yes (creature abilities) | Partial (spell effects) | Could expand |
| **Formation AI** | FSM-based | Behavior Trees | BP more modern |
| **Strategic AI** | Scripted per-mission | Strategic Plays system | BP more flexible |
| **Faction Personality** | Hardcoded per race | AIPersonality resource | BP more moddable |

---

## What BP RTS Does Better Than SotHR

### 1. Per-Soldier Morale Granularity
```
SotHR: Unit has one morale value
BP RTS: Each soldier has MoraleComponent, aggregated to unit level
```
This allows for realistic partial breaks, soldiers recovering at different rates, and AOE morale effects.

### 2. Continuous Modifiers System
```gdscript
// BP RTS tracks ongoing conditions
CONTINUOUS_FLANKED: -1.5/sec
CONTINUOUS_SURROUNDED: -2.5/sec
CONTINUOUS_WINNING: +0.3/sec
CONTINUOUS_NEARBY_ALLIES: +0.3/sec per ally
```
SotHR likely used simpler threshold checks.

### 3. Strategic Plays Architecture
```
SotHR: Per-mission scripted AI (BATTLESCRIPT files)
BP RTS: Composable strategic plays with personality modifiers
```
BP's `PlayPinAndFlank`, `PlayDefensiveLine`, etc. are more flexible.

### 4. Threat Heatmaps
BP RTS has Spring1944-style threat awareness:
```gdscript
AIAutoload.should_retreat(position, faction, firepower, hp_ratio)
AIAutoload.get_safest_retreat_position(position, faction)
```
SotHR's 1995 hardware couldn't support this.

### 5. Morale Cap System
```gdscript
// BP RTS: Recovery ceiling that only drops during battle
morale_cap: float = 100.0
CAP_DRIFT_RATIO: float = 0.10  // 10% of damage applies to cap
```
This prevents units from fully recovering mid-battle - historically accurate.

---

## The Missing Piece: Panic Cascades

### What SotHR Had
When a unit routs, nearby friendly units must take a **panic test**:
```
On Unit A Routs:
  For each friendly Unit B within panic_radius:
    If Unit B's Leadership < panic_threshold:
      Roll test for Unit B
      If failed: Unit B also routs (cascade continues!)
```

This creates dramatic **army breaks** where one unit fleeing causes a chain reaction.

### What BP RTS Has Currently
```gdscript
// morale_constants.gd
const EVENT_ENEMY_ROUTED: float = 5.0  // POSITIVE - when enemy routs

// Missing: negative event when FRIENDLY unit routs
```

The system tracks when enemies rout (morale boost) but not when friendlies rout (panic test).

### Suggested Implementation

Add to `MoraleConstants`:
```gdscript
# Panic cascade
const EVENT_FRIENDLY_ROUTED: float = -8.0    # Nearby friendly routs
const PANIC_CASCADE_RADIUS: float = 20.0      # Range to check
const PANIC_TEST_THRESHOLD: float = 50.0      # Morale below this must test
const PANIC_TEST_MODIFIER: float = -15.0      # Applied before test
```

Add to `MoraleSystem` or `UnitMorale`:
```gdscript
func _on_regiment_routing(regiment: Regiment) -> void:
    # Apply panic cascade to nearby friendlies
    var nearby_allies: Array = AIAutoload.spatial_hash.query_radius(
        regiment.global_position,
        MoraleConstants.PANIC_CASCADE_RADIUS,
        regiment.faction,
        SpatialHash.EntityType.REGIMENT
    )

    for ally in nearby_allies:
        if ally == regiment or not is_instance_valid(ally):
            continue
        if ally.state == Regiment.State.ROUTING:
            continue  # Already routing

        # Units below threshold must test
        if ally.current_morale < MoraleConstants.PANIC_TEST_THRESHOLD:
            _apply_panic_test(ally, regiment)


func _apply_panic_test(unit: Regiment, source: Regiment) -> void:
    # Apply panic modifier first
    var event := MoraleEvent.new()
    event.source = MoraleEvent.Source.FRIENDLY_ROUTED
    event.magnitude = MoraleConstants.EVENT_FRIENDLY_ROUTED
    event.source_position = source.global_position
    unit.unit_morale.apply_event_to_all(event)

    # This might push them over the routing threshold
    # The existing _check_unit_state() will handle actual routing
```

---

## Other Tightening Opportunities

### 1. Faction-Specific AI Personalities

Currently AIPersonality is generic. Consider presets per faction:
```gdscript
static func orc_waaagh() -> AIPersonality:
    var p := AIPersonality.new()
    p.aggression = 0.9
    p.tactical_flexibility = 0.2  # Just charges
    p.pursuit_aggression = 0.9     # Runs down enemies
    p.unit_preservation = 0.1      # Doesn't care about losses
    return p

static func empire_disciplined() -> AIPersonality:
    var p := AIPersonality.new()
    p.aggression = 0.4
    p.tactical_flexibility = 0.7
    p.pursuit_aggression = 0.3     # Disciplined, doesn't pursue
    p.unit_preservation = 0.8
    return p

static func skaven_cowardly() -> AIPersonality:
    var p := AIPersonality.new()
    p.aggression = 0.3
    p.risk_tolerance = 0.2
    p.unit_preservation = 0.9
    return p
```

### 2. Terror/Fear System

SotHR had creatures that caused Fear (morale penalty) or Terror (auto-break test):
```gdscript
# Add to RegimentData
@export var causes_fear: bool = false
@export var causes_terror: bool = false
@export var immune_to_psychology: bool = false  # Undead

# On charge/engagement, apply:
if attacker.data.causes_terror:
    var event := MoraleEvent.terror(attacker.global_position)
    defender.unit_morale.apply_event_to_all(event)
```

### 3. Impetuous Units (Already Started!)

BP RTS has `_check_impetuous_charge()` which is great. Consider adding:
- Frenzy (bonus attacks when winning, can't disengage)
- Hatred (re-roll misses vs specific factions)
- Stubborn (re-roll failed morale tests)

### 4. Rally Distance to General

Currently rally checks `RALLY_DISTANCE_FROM_ENEMY`. Add general proximity:
```gdscript
# Rally is easier near general
if _check_general_nearby(regiment.global_position):
    rally_threshold -= 10.0  # Easier to rally
```

---

## AI Plays Comparison

### SotHR Likely Had (from BATTLESCRIPT structure)
```
[PHASE_1]
name = "Initial Advance"
trigger = battle_start
unit_1_order = advance, aggressive

[PHASE_2]
name = "Flanking Attack"
trigger = player_engaged OR time > 60
cavalry_order = charge, nearest_enemy
```

### BP RTS Has (More Sophisticated)
```gdscript
class PlayPinAndFlank extends StrategicPlay:
    func evaluate(analysis: BattlefieldAnalysis) -> float:
        # Score based on current situation
        var score := 0.0
        if analysis.has_cavalry:
            score += 20.0
        if analysis.enemy_engaged:
            score += 15.0
        return score
```

BP's approach is more dynamic and reactive.

---

## Recommendations Summary

| Priority | Change | Impact |
|----------|--------|--------|
| **HIGH** | Add panic cascade | Makes battles feel like Warhammer |
| **MEDIUM** | Faction AI presets | Orcs feel different from Empire |
| **MEDIUM** | Terror/Fear system | Monsters matter more |
| **LOW** | Rally near general bonus | More tactical depth |
| **LOW** | BATTLESCRIPT-style mission scripting | For hand-crafted scenarios |

---

## Code Quality Notes

BP RTS already follows excellent patterns:
- Signal-based architecture (`BattleSignals`)
- RefCounted classes for AI (no scene tree pollution)
- Spatial hashing for efficient queries
- Behavior trees for unit AI
- Strategic plays for general AI

The codebase is well-structured for adding these features.

---

*Analysis generated from SotHR file structure study and BP RTS code review*
