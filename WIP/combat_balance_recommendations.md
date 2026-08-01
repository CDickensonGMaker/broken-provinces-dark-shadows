# BP RTS Dark Shadows - Combat Balance Recommendations

## The Problem

**Reported Issue:** "In larger battles I'll have my 5 units fight and kill a few of the enemies and then the whole team's routing and I've won but the battle doesn't even feel like its been fought yet."

**Root Cause:** Morale damage compounds too aggressively, causing units to rout before meaningful combat occurs.

---

## Current Morale Math Analysis

### Starting Conditions
- Soldiers start at **100 morale** (`regiment.gd:767` - all battles start at 100)
- To rout: **50% of soldiers must be BROKEN** (morale < 20)
- Each soldier needs **80 points of morale damage** to break (100 → 20)
- `base_morale` in RegimentData affects recovery cap, not starting value

### How Morale Drops (Current Values)

**One-Time Events:**
| Event | Magnitude | File Reference |
|-------|-----------|----------------|
| Cavalry charge | -12.0 | `morale_constants.gd:34` |
| Flank attack | -8.0 | `morale_constants.gd:36` |
| Rear attack | -15.0 | `morale_constants.gd:37` |
| Infantry charge | -6.0 | `morale_constants.gd:35` |
| Friend killed nearby | -3.0 | `morale_constants.gd:28` |
| Friend killed close | -5.0 | `morale_constants.gd:29` |

**Continuous Modifiers (Per Second @ 4Hz):**
| Condition | Rate | File Reference |
|-----------|------|----------------|
| Flanked | -1.5/s | `morale_constants.gd:51` |
| Surrounded (3+ quadrants) | -2.5/s | `morale_constants.gd:52` |
| Outnumbered | -0.8/s | `morale_constants.gd:53` |
| Under fire | -0.5/s | `morale_constants.gd:54` |

**Combat Tick Pressure (Every 3.5s):**
| Source | Magnitude | File Reference |
|--------|-----------|----------------|
| Base melee pressure | -1.5 | `combat_manager.gd:162` |
| Per casualty | -0.8 | `combat_manager.gd:161` |
| Losing penalty | -2.0 per casualty diff | `combat_manager.gd:163` |

### The Compounding Problem

**Example: Flanking Cavalry Charge**
```
Initial soldier morale: 100

First 3.5 seconds:
  - Cavalry charge event:     -12.0
  - Flank attack event:       -8.0
  - Melee pressure tick:      -1.5
  - 5 casualties @ 0.8 × 1.5 flank: -6.0
  - Flanked continuous (3.5s): -5.25
  - SUBTOTAL:                 -32.75

After one combat tick: 100 - 32.75 = 67.25 (WAVERING)

Next 3.5 seconds:
  - Melee pressure tick:      -1.5
  - 4 more casualties:        -4.8
  - Flanked continuous:       -5.25
  - SUBTOTAL:                 -11.55

After two ticks: 67.25 - 11.55 = 55.7 (WAVERING)
Third tick: 55.7 - 11.55 = 44.15 (WAVERING)
Fourth tick: 44.15 - 11.55 = 32.6 (SHAKEN)
Fifth tick: 32.6 - 11.55 = 21.05 (SHAKEN)
Sixth tick: 21.05 - 11.55 = 9.5 (BROKEN)
```

**Total time to break a flanked soldier: ~21 seconds** (6 ticks × 3.5s)

But if **surrounded** (3+ enemies), add `-2.5/s × 3.5s = -8.75` per tick:
```
Per tick with flanked + surrounded:
  - Melee pressure:           -1.5
  - Casualties (~4):          -4.8
  - Flanked continuous:       -5.25
  - Surrounded continuous:    -8.75
  - SUBTOTAL:                 -20.3 per tick
```
Starting at 100: 100 → 80 → 60 → 40 → 20 (BROKEN in **~14 seconds**)

With **multiple enemy units attacking** (common in "larger battles"), the victim gets:
- **Multiple flank/rear attack events** (-8 to -15 each) - these stack!
- **Surrounded modifier** (-2.5/s)
- **Outnumbered modifier** (-0.8/s)
- **Multiple casualty ticks** compounding
- Initial burst from 3 enemies: `-12 + -8 + -8 = -28` immediate drop

**This is the real problem:** In a 5v1 scenario, the first tick alone can drop morale by **-50 to -60 points** (100 → 40-50 = SHAKEN/WAVERING instantly), and the unit breaks by the second tick.

**Result:** Enemy units break almost immediately when outnumbered/surrounded because **one-time events stack from multiple attackers**.

---

## Recommendations

### Priority 1: Reduce Continuous Modifier Severity

The continuous modifiers tick at **4Hz** and stack. This is the main culprit.

**Current vs Recommended:**
```gdscript
# morale_constants.gd - CURRENT
const CONTINUOUS_FLANKED: float = -1.5      # -5.25 per 3.5s tick
const CONTINUOUS_SURROUNDED: float = -2.5   # -8.75 per 3.5s tick
const CONTINUOUS_OUTNUMBERED: float = -0.8  # -2.8 per 3.5s tick

# RECOMMENDED - Cut by ~50%
const CONTINUOUS_FLANKED: float = -0.8      # -2.8 per 3.5s tick
const CONTINUOUS_SURROUNDED: float = -1.2   # -4.2 per 3.5s tick
const CONTINUOUS_OUTNUMBERED: float = -0.4  # -1.4 per 3.5s tick
```

**Rationale:** Continuous modifiers should create *pressure* over time, not instant breaks. The one-time events (cavalry charge, flank attack) should be the big hits.

### Priority 2: Reduce One-Time Event Severity

**Current vs Recommended:**
```gdscript
# morale_constants.gd - CURRENT
const EVENT_CAVALRY_CHARGE: float = -12.0
const EVENT_FLANK_ATTACK: float = -8.0
const EVENT_REAR_ATTACK: float = -15.0

# RECOMMENDED - More SotHR-like
const EVENT_CAVALRY_CHARGE: float = -8.0    # Still scary, not devastating
const EVENT_FLANK_ATTACK: float = -5.0      # Significant but survivable
const EVENT_REAR_ATTACK: float = -10.0      # Very bad but not instant
```

### Priority 3: Increase Recovery Rates

Currently recovery is **too slow** to counteract the damage:
```gdscript
# CURRENT
const CONTINUOUS_NATURAL_RECOVERY: float = 0.5    # +0.5/s when safe
const CONTINUOUS_GENERAL_AURA: float = 0.4        # +0.4/s near general
const CONTINUOUS_WINNING: float = 0.3             # +0.3/s when winning

# RECOMMENDED - Double recovery rates
const CONTINUOUS_NATURAL_RECOVERY: float = 1.0    # +1.0/s when safe
const CONTINUOUS_GENERAL_AURA: float = 0.8        # General aura matters more
const CONTINUOUS_WINNING: float = 0.6             # Winning should feel good
```

### Priority 4: Add Morale Inertia (Optional)

Prevent morale from dropping too fast in a single tick:

```gdscript
# In MoraleComponent
const MAX_MORALE_DROP_PER_TICK: float = 15.0  # Can't lose more than 15/tick

func tick(delta: float) -> void:
    var total_change: float = _calculate_total_modifiers() * delta

    # Apply inertia - limit drop rate
    if total_change < -MAX_MORALE_DROP_PER_TICK * delta:
        total_change = -MAX_MORALE_DROP_PER_TICK * delta

    _current_morale = clampf(_current_morale + total_change, 0.0, _get_effective_cap())
```

### Priority 5: Limit Event Stacking (Key Fix!)

The real issue: when 3+ units attack one enemy, **each applies a charge/flank event**. This stacks to -40 to -60 morale in the first second.

**Solution: Add event cooldowns per source type**

```gdscript
# In MoraleComponent
var _event_cooldowns: Dictionary = {}  # {Source: last_time}
const EVENT_COOLDOWN: float = 2.0  # Can only apply same event type every 2s

func apply_event(event: MoraleEvent) -> void:
    var source_key: int = event.source
    var now: float = Time.get_ticks_msec() / 1000.0

    # Check cooldown (skip if recently applied same source)
    if _event_cooldowns.has(source_key):
        if now - _event_cooldowns[source_key] < EVENT_COOLDOWN:
            return  # Skip this event, too recent

    _event_cooldowns[source_key] = now
    # ... rest of event application
```

This prevents: "3 cavalry charges = -36 morale" → instead: "first cavalry charge = -12, others ignored for 2s"

### Priority 6: Buff Disciplined Unit Resistance

Currently `get_morale_resistance_modifier()` reduces damage by 25% for disciplined units. Consider:

```gdscript
# regiment_data.gd - Add personality-based resistance
func get_morale_resistance_modifier() -> float:
    match personality:
        Personality.DISCIPLINED: return 0.7    # 30% reduction (was 25%)
        Personality.FANATIC: return 0.5        # 50% reduction (can't rout anyway)
        Personality.STOIC: return 0.8          # 20% reduction
        Personality.COWARDLY: return 1.3       # 30% MORE damage (weak morale)
        _: return 1.0
```

---

## Combat Pacing Adjustments

### Current Combat Timing
```gdscript
const MELEE_TICK_RATE: float = 3.5           # Attack cycle
const MELEE_DAMAGE_SCALE: float = 7.0        # Compensate for slow ticks
const COMBAT_DAMAGE_MULTIPLIER: float = 0.50 # 50% of calculated damage
```

The 3.5s tick is good for Total War pacing. The damage multiplier is reasonable.

### Recommended: Scale Down Morale Per Casualty

The `MELEE_MORALE_PER_CASUALTY` is applied **per final casualty**, but with damage scaling, this compounds:

```gdscript
# CURRENT
const MELEE_MORALE_PER_CASUALTY: float = 0.8

# RECOMMENDED - Reduce since casualties are already scaled up
const MELEE_MORALE_PER_CASUALTY: float = 0.5
```

---

## Pathfinding Notes

The `FlockingBehavior` system looks solid with:
- Perpendicular avoidance (steer around, not away)
- Side-locking to prevent flickering
- Closing speed anticipation
- Heat avoidance via threat heatmap

**No immediate changes needed** - but if units are getting stuck:

1. Check `SEPARATION_RADIUS: 8.0` - might need to increase for larger battles
2. Check `PATH_FOLLOWING_WEIGHT: 2.0` vs `SEPARATION_WEIGHT: 1.2` - path might override separation too much

---

## AI Logic Notes

The Commander/General AI architecture is sophisticated. For battle pacing:

### Consider: AI Retreat Threshold

Check if AI retreats too early in `commander_ai.gd`:

```gdscript
# If this threshold is too high, AI retreats before real combat
const RETREAT_MORALE_THRESHOLD: float = 35.0  # Check current value

# Maybe raise to 25.0 so AI fights longer
```

### Consider: AI Engagement Duration

If AI disengages too quickly, battles feel short. Check:
- `evaluate_disengage()` thresholds
- `is_losing_badly()` calculations
- Minimum engagement time before considering retreat

---

## Quick Test Values

For immediate testing, try these values in `morale_constants.gd`:

```gdscript
# === QUICK TEST VALUES ===
# Halve continuous penalties
const CONTINUOUS_FLANKED: float = -0.75
const CONTINUOUS_SURROUNDED: float = -1.25
const CONTINUOUS_OUTNUMBERED: float = -0.4

# Reduce shock events
const EVENT_CAVALRY_CHARGE: float = -8.0
const EVENT_FLANK_ATTACK: float = -5.0
const EVENT_REAR_ATTACK: float = -10.0

# Boost recovery
const CONTINUOUS_NATURAL_RECOVERY: float = 1.0
const CONTINUOUS_GENERAL_AURA: float = 0.8
const CONTINUOUS_WINNING: float = 0.6
const CONTINUOUS_NEARBY_ALLIES: float = 0.5  # Nearby allies help more
```

And in `combat_manager.gd`:

```gdscript
# Reduce morale pressure per casualty
const MELEE_MORALE_PER_CASUALTY: float = 0.5  # Was 0.8
const MELEE_MORALE_LOSING_PENALTY: float = 1.0  # Was 2.0
```

---

## Summary Table

| Change | Current | Recommended | Impact |
|--------|---------|-------------|--------|
| **Event cooldown** | None | 2.0s per source type | **BIGGEST FIX** - prevents multi-charge stacking |
| CONTINUOUS_FLANKED | -1.5/s | -0.75/s | Flanked units last longer |
| CONTINUOUS_SURROUNDED | -2.5/s | -1.25/s | Surrounded isn't instant death |
| EVENT_CAVALRY_CHARGE | -12.0 | -8.0 | Charges still scary, not devastating |
| EVENT_FLANK_ATTACK | -8.0 | -5.0 | Flanking matters, doesn't insta-break |
| CONTINUOUS_NATURAL_RECOVERY | +0.5/s | +1.0/s | Units can recover if given space |
| MELEE_MORALE_PER_CASUALTY | -0.8 | -0.5 | Casualties matter less individually |
| MELEE_MORALE_LOSING_PENALTY | -2.0 | -1.0 | Losing side has more fight |

---

## Expected Result

With these changes:

**Before (Current):**
- 5 units charge 1 enemy: Enemy breaks in **~3-7 seconds** (event stacking)
- Flanked unit: Breaks in **~14-21 seconds**
- Surrounded unit: Breaks in **~10-14 seconds**
- Battles feel like "one flank and everyone routs"

**After (Recommended):**
- 5 units charge 1 enemy: Enemy breaks in **~20-30 seconds** (event cooldown)
- Flanked unit: Breaks in **~35-45 seconds**
- Surrounded unit: Breaks in **~25-35 seconds**
- Battles feel like sustained combat with eventual morale collapse

The goal is to shift from "first good flank wins instantly" to "flanking creates sustained pressure that eventually breaks the enemy."

**Key Insight:** The event cooldown system is the biggest fix. Without it, 5 cavalry charges apply -60 morale instantly. With a 2-second cooldown per source type, only the first -12 applies immediately, and the rest are spread over time.

---

## Unit Stats Reference

Current default values in `regiment_data.gd`:

| Stat | Default | Description |
|------|---------|-------------|
| attack | 10 | Base attack value |
| defense | 10 | Base defense value |
| weapon_skill | 10 | Melee accuracy |
| ballistic_skill | 0 | Ranged accuracy (0 = melee only) |
| strength | 3 | Damage per hit |
| armor | 0 | Armor value (also affects fatigue) |
| base_morale | 60.0 | Recovery ceiling (not starting value) |
| morale_save | 5 | Resistance to morale damage |
| charge_bonus | 6 | Attack bonus on charge |
| mass | 1.0 | Impact damage (cavalry=2.0-3.0) |

### Personality Modifiers

| Personality | Attack | Defense | Morale Resist | Special |
|-------------|--------|---------|---------------|---------|
| NORMAL | 1.0x | 1.0x | 1.0x | Standard |
| DISCIPLINED | 1.0x | 1.0x | 0.75x (25% less damage) | Won't pursue, harder to break |
| IMPETUOUS | 1.1x | 0.9x | 1.0x | May charge without orders |
| FANATIC | 1.1x | 0.8x | 1.0x | **Cannot rout** |

### Stat Balancing Notes

1. **Morale Save Not Used:** The `morale_save` stat exists but isn't actively referenced in morale calculations. Consider integrating it:
   ```gdscript
   # In MoraleComponent or UnitMorale
   var morale_resistance: float = 1.0 - (float(regiment.data.morale_save) / 100.0)
   event.magnitude *= morale_resistance  # morale_save 5 = 5% reduction
   ```

2. **Armor/Fatigue Link:** Heavier armor drains stamina faster (1.0x/1.25x/1.5x). Good for balance.

3. **Hero Trait Weakness:** Heroes take 25% more damage vs their weakness type. Good asymmetric balance.

4. **Suggested Unit Templates:**

   **Elite Infantry (Empire Greatswords):**
   ```gdscript
   attack = 14, defense = 12, armor = 6
   personality = DISCIPLINED
   charge_bonus = 4
   ```

   **Expendable Horde (Skaven Clanrats):**
   ```gdscript
   attack = 6, defense = 5, armor = 1
   max_soldiers = 60
   base_morale = 40.0  # Low recovery cap
   ```

   **Shock Cavalry (Empire Reiksguard):**
   ```gdscript
   attack = 12, defense = 10, armor = 8
   mass = 2.5
   charge_bonus = 12
   walk_speed = 3.0, charge_speed = 8.0
   ```

---

## Implementation Checklist

- [ ] **Add event cooldowns** in `MoraleComponent` (Priority 5 - key fix)
- [ ] Edit `morale_constants.gd` - reduce continuous modifiers
- [ ] Edit `morale_constants.gd` - reduce event magnitudes
- [ ] Edit `morale_constants.gd` - increase recovery rates
- [ ] Edit `combat_manager.gd` - reduce per-casualty morale
- [ ] Test 1v1 regiment battle (baseline timing)
- [ ] Test 5v1 regiment battle (should NOT insta-break now)
- [ ] Test flanking scenario (should take longer to break)
- [ ] Test surrounded scenario (should take longer to break)
- [ ] Verify battles feel "fought" before routing occurs

---

*Generated from BP RTS Dark Shadows code analysis - May 2025*
