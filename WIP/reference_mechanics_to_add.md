# SotHR Mechanics to Add to BP RTS Dark Shadows

Based on Shadow of the Horned Rat's implementation of Warhammer tabletop rules, here are mechanics that could be added to BP RTS Dark Shadows.

---

## What BP RTS Already Has (Good Foundation)

| Mechanic | Status | Location |
|----------|--------|----------|
| Warhammer-style to-hit tables | Done | `battle_constants.gd:79-83` |
| To-wound tables (Strength vs Defense) | Done | `battle_constants.gd:86-90` |
| Armor save system | Done | `battle_constants.gd:93-94` |
| Flanking damage (1.5x flank, 2.0x rear) | Done | `battle_constants.gd:45-47` |
| Charge bonus with decay | Done | `battle_constants.gd:57-66` |
| Spear vs Cavalry bonus (+50%) | Done | `battle_constants.gd:179` |
| Cavalry vs Ranged bonus (+30%) | Done | `battle_constants.gd:180` |
| Height advantage | Done | `battle_constants.gd:146-155` |
| Brace ability (anti-charge) | Done | `ability_type.gd:61-70` |
| Boids-style flocking | Done | `flocking_behavior.gd` |
| Morale states (Steady→Wavering→Shaken→Broken) | Done | `morale_constants.gd` |

---

## Priority 1: Panic Cascade (Already Identified)

**What SotHR Has:** When a unit routs, nearby friendly units must test or also rout.

**Implementation:** See `combat_balance_recommendations.md` - add `EVENT_FRIENDLY_ROUTED` and cascade logic.

---

## Priority 2: Terrain Type System

**What's Missing:** BP RTS has terrain HEIGHT but not terrain TYPES (forest, road, water).

### Recommended Implementation

**Add TerrainType enum and query system:**

```gdscript
# terrain_types.gd
class_name TerrainTypes
extends RefCounted

enum Type {
    OPEN,       # Default - no modifiers
    FOREST,     # -30% speed (cavalry -50%), +20% defense, blocks LOS
    ROAD,       # +25% speed, no other modifiers
    WATER,      # -50% speed, -20% defense
    MARSH,      # -40% speed, -30% charge impact, cavalry -60%
    HILL,       # -15% speed uphill, height advantage
    ROCKY,      # -20% speed, +10% defense
}

# Speed multipliers by unit type
const SPEED_MODIFIERS := {
    Type.OPEN: { "default": 1.0 },
    Type.FOREST: {
        "default": 0.7,
        "cavalry": 0.5,      # Cavalry struggles in forest
        "artillery": 0.3     # Artillery nearly immobile
    },
    Type.ROAD: { "default": 1.25 },
    Type.WATER: { "default": 0.5 },
    Type.MARSH: {
        "default": 0.6,
        "cavalry": 0.4,
        "artillery": 0.2
    },
    Type.HILL: { "default": 0.85 },  # Uphill penalty
    Type.ROCKY: { "default": 0.8 },
}

# Defense modifiers
const DEFENSE_MODIFIERS := {
    Type.FOREST: 1.2,   # +20% defense in forest
    Type.WATER: 0.8,    # -20% defense in water
    Type.ROCKY: 1.1,    # +10% defense in rocks
}

# Charge impact modifiers
const CHARGE_MODIFIERS := {
    Type.MARSH: 0.7,    # -30% charge impact in marsh
    Type.FOREST: 0.6,   # -40% charge impact in forest
    Type.WATER: 0.5,    # -50% charge impact in water
}
```

**Add terrain query to TerrainHelper:**

```gdscript
# Add to terrain_helper.gd
static func get_terrain_type_at(tree: SceneTree, pos: Vector3) -> int:
    var terrain := get_terrain(tree)
    if terrain and terrain.has_method("get_terrain_type_at"):
        return terrain.get_terrain_type_at(pos)
    return TerrainTypes.Type.OPEN
```

**Apply in Regiment movement:**

```gdscript
# In regiment.gd or regiment_leader.gd
func _get_effective_speed() -> float:
    var base_speed: float = _get_base_speed()

    # Get terrain type at current position
    var terrain_type: int = TerrainHelper.get_terrain_type_at(get_tree(), global_position)

    # Get unit category
    var unit_category: String = "default"
    if data.unit_type == UnitType.Type.CAVALRY:
        unit_category = "cavalry"
    elif data.unit_type == UnitType.Type.ARTILLERY:
        unit_category = "artillery"

    # Apply terrain speed modifier
    var modifiers: Dictionary = TerrainTypes.SPEED_MODIFIERS.get(terrain_type, {})
    var speed_mult: float = modifiers.get(unit_category, modifiers.get("default", 1.0))

    return base_speed * speed_mult
```

---

## Priority 3: Special Rules (Warhammer Psychology)

**What SotHR Has:** Unit special abilities based on Warhammer tabletop.

### Terror/Fear System

Monsters and certain units cause psychological effects:

```gdscript
# Add to regiment_data.gd
@export var causes_fear: bool = false       # -5 morale on engagement
@export var causes_terror: bool = false     # Immediate morale test or flee
@export var immune_to_psychology: bool = false  # Undead, Daemons

# In combat_manager.gd - on engagement
func _apply_psychology_effects(attacker: Regiment, defender: Regiment) -> void:
    if attacker.data.causes_terror and not defender.data.immune_to_psychology:
        # Terror: immediate -20 morale, may cause instant rout
        var terror_event := MoraleEvent.new()
        terror_event.source = MoraleEvent.Source.TERROR
        terror_event.magnitude = -20.0
        defender.unit_morale.apply_event_to_all(terror_event)

    elif attacker.data.causes_fear and not defender.data.immune_to_psychology:
        # Fear: -8 morale on engagement
        var fear_event := MoraleEvent.new()
        fear_event.source = MoraleEvent.Source.FEAR
        fear_event.magnitude = -8.0
        defender.unit_morale.apply_event_to_all(fear_event)
```

### Hatred System

Re-roll failed hits vs hated enemy:

```gdscript
# Add to regiment_data.gd
@export var hates_faction: String = ""  # e.g., "greenskin", "undead"

# In melee_resolver.gd - modify hit roll
func _roll_to_hit(attacker: Regiment, defender: Regiment) -> bool:
    var hit: bool = randf() < _get_hit_chance(attacker, defender)

    # Hatred: re-roll failed hit
    if not hit and attacker.data.hates_faction == defender.data.faction:
        hit = randf() < _get_hit_chance(attacker, defender)

    return hit
```

### Frenzy System

Extra attacks but must charge:

```gdscript
# Add to regiment_data.gd
@export var is_frenzied: bool = false

# Effects:
# - +1 Attack stat while winning combat
# - Must charge enemies in range (impetuous)
# - Cannot disengage voluntarily
# - Loses frenzy if loses combat
```

### Stubborn/Steadfast

Ignore certain morale effects:

```gdscript
# Add to regiment_data.gd
@export var is_stubborn: bool = false   # Re-roll failed morale tests
@export var is_steadfast: bool = false  # Ignore flanking morale penalties

# In unit_morale.gd
func _apply_morale_resistance(event: MoraleEvent) -> MoraleEvent:
    # Steadfast: ignore flanking morale damage
    if owner_regiment.data.is_steadfast:
        if event.source in [MoraleEvent.Source.FLANKED, MoraleEvent.Source.SURROUNDED]:
            return MoraleEvent.new()  # Empty event

    # ... rest of resistance logic
```

---

## Priority 4: Pathfinding Terrain Costs

**Current:** FlockingBehavior uses NavigationAgent3D with basic pathfinding.

**What SotHR Likely Had:** Different terrain costs for different unit types.

### Recommended Implementation

**Add terrain cost layer to NavigationRegion3D:**

```gdscript
# In regiment_leader.gd or a new pathfinding helper
func _configure_navigation_for_unit_type() -> void:
    if not navigation_agent:
        return

    # Set path cost penalties based on unit type
    match data.unit_type:
        UnitType.Type.CAVALRY:
            # Cavalry avoids forest (high cost)
            navigation_agent.path_desired_distance = 2.0
            # Would need custom navigation layers for terrain types

        UnitType.Type.ARTILLERY:
            # Artillery only uses roads/open ground efficiently
            navigation_agent.path_desired_distance = 3.0
```

**Alternative: Influence map for pathfinding:**

```gdscript
# Add to AIAutoload or new PathfindingHelper
func get_terrain_cost(pos: Vector3, unit_type: int) -> float:
    var terrain_type: int = TerrainHelper.get_terrain_type_at(get_tree(), pos)

    # Base costs
    var cost: float = 1.0

    match terrain_type:
        TerrainTypes.Type.FOREST:
            cost = 2.0  # Avoid forest
            if unit_type == UnitType.Type.CAVALRY:
                cost = 4.0  # Cavalry really avoids forest
        TerrainTypes.Type.MARSH:
            cost = 3.0
            if unit_type == UnitType.Type.CAVALRY:
                cost = 5.0
        TerrainTypes.Type.ROAD:
            cost = 0.5  # Prefer roads

    return cost
```

---

## Priority 5: Formation-Based Movement

**What SotHR Had:** Units moved as cohesive blocks, not individuals.

**BP RTS Status:** FlockingBehavior provides this, but could be tighter.

### Tightening Recommendations

```gdscript
# In flocking_behavior.gd - increase cohesion for disciplined units
func calculate_flocking_velocity(desired_velocity: Vector3, delta: float) -> Vector3:
    # ... existing code ...

    # Disciplined units have stronger cohesion (stay in formation)
    var cohesion_mult: float = 1.0
    if regiment.data and regiment.data.personality == RegimentData.Personality.DISCIPLINED:
        cohesion_mult = 2.0  # Double cohesion force

    flocking_force += cohesion * COHESION_WEIGHT * cohesion_mult
```

---

## Implementation Checklist

### Immediate (Can add now)
- [ ] Add `causes_fear`, `causes_terror`, `immune_to_psychology` to RegimentData
- [ ] Add Fear/Terror morale events to MoraleEvent
- [ ] Apply Fear/Terror on engagement in CombatManager
- [ ] Add `hates_faction` to RegimentData for Hatred mechanic

### Short-term (Requires terrain work)
- [ ] Create TerrainTypes class with type enum and modifiers
- [ ] Add `get_terrain_type_at()` to terrain systems
- [ ] Apply terrain speed modifiers in Regiment
- [ ] Apply terrain defense modifiers in MeleeResolver/RangedResolver

### Medium-term (Balance testing needed)
- [ ] Implement panic cascade
- [ ] Add Frenzy mechanic
- [ ] Add Stubborn/Steadfast mechanics
- [ ] Tune terrain costs for pathfinding

---

## Unit Balancing Reference

Based on Warhammer tabletop and SotHR conventions:

### Typical Unit Stats by Type

| Unit Type | Attack | Defense | WS | Armor | Speed | Mass | Special |
|-----------|--------|---------|----|----|-------|------|---------|
| **Peasant Levy** | 6 | 4 | 6 | 1 | 1.75 | 0.8 | Low morale |
| **Line Infantry** | 10 | 10 | 10 | 4 | 1.75 | 1.0 | - |
| **Elite Infantry** | 14 | 12 | 14 | 6 | 1.75 | 1.0 | Disciplined |
| **Spearmen** | 8 | 12 | 8 | 3 | 1.75 | 1.0 | +50% vs Cav |
| **Pikemen** | 8 | 14 | 8 | 4 | 1.5 | 1.0 | +100% vs Cav, Schiltron |
| **Light Cavalry** | 10 | 8 | 10 | 2 | 4.0 | 1.8 | Fast |
| **Heavy Cavalry** | 14 | 12 | 12 | 8 | 3.5 | 2.5 | High charge |
| **Shock Cavalry** | 16 | 10 | 14 | 10 | 3.0 | 3.0 | +200% charge |
| **Archers** | 6 | 6 | 6 | 1 | 1.75 | 0.9 | BS 10 |
| **Crossbowmen** | 8 | 8 | 8 | 3 | 1.5 | 1.0 | BS 12, slow reload |
| **Artillery** | 4 | 4 | 4 | 0 | 0.5 | 0.5 | Crew, immobile |
| **Monster** | 18 | 16 | 16 | 6 | 2.5 | 4.0 | Terror, large |

### Charge Bonus by Unit

| Unit Type | Charge Bonus | Mass | Impact |
|-----------|--------------|------|--------|
| Light Infantry | 2 | 1.0 | Low |
| Heavy Infantry | 4 | 1.0 | Medium |
| Light Cavalry | 8 | 1.8 | Medium |
| Heavy Cavalry | 12 | 2.5 | High |
| Shock Cavalry | 16 | 3.0 | Devastating |
| Monster | 20 | 4.0 | Devastating |

### Morale/Leadership by Type

| Unit Type | Base Morale | Personality | Notes |
|-----------|-------------|-------------|-------|
| Peasants | 40 | NORMAL | Break easily |
| Militia | 50 | NORMAL | Average |
| Regulars | 60 | NORMAL | Solid |
| Veterans | 70 | DISCIPLINED | Hold the line |
| Elite | 80 | DISCIPLINED | Very reliable |
| Fanatics | 60 | FANATIC | Never rout |
| Berserkers | 50 | IMPETUOUS | Charge early |
| Undead | 80 | FANATIC | Immune to psychology |

---

*Based on Shadow of the Horned Rat mechanics and Warhammer tabletop rules*
