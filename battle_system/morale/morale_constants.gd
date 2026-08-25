class_name MoraleConstants
extends RefCounted

## Centralized tuning values for the per-soldier morale system.
## All morale thresholds, event magnitudes, and timing constants live here.
## Values are hoisted from BattleRules (battle_system/data/battle_rules.tres)
## once via _static_init() — this class is the "const-like" cache other
## systems read, so their 70+ call sites need no changes.

# =============================================================================
# STATE THRESHOLDS
# =============================================================================
## Morale ranges 0-100. State determined by current morale value.
static var STATE_STEADY_MIN: float = 70.0       # 70+ = steady, full effectiveness
static var STATE_WAVERING_MIN: float = 40.0     # 40-70 = wavering, slightly reduced
static var STATE_SHAKEN_MIN: float = 20.0       # 20-40 = shaken, significantly impaired
static var STATE_BROKEN_MIN: float = 0.0        # <20 = broken, flee/cower

# Effectiveness multipliers per state
static var EFFECTIVENESS_STEADY: float = 1.0
static var EFFECTIVENESS_WAVERING: float = 0.9
static var EFFECTIVENESS_SHAKEN: float = 0.75
static var EFFECTIVENESS_BROKEN: float = 0.3

# =============================================================================
# ONE-TIME EVENT MAGNITUDES
# =============================================================================
## Applied once when the event occurs. Negative = morale loss.

# Combat events
static var EVENT_FRIEND_KILLED: float = -3.0           # Nearby ally dies
static var EVENT_FRIEND_KILLED_CLOSE: float = -5.0     # Very close ally dies (<3m)
static var EVENT_OFFICER_KILLED: float = -15.0         # Regiment leader dies
static var EVENT_GENERAL_KILLED: float = -25.0         # Army general dies

# Charge/shock events (reduced to prevent multi-charge stacking instant-breaks)
static var EVENT_CAVALRY_CHARGE: float = -8.0          # Charged by cavalry (was -12)
static var EVENT_INFANTRY_CHARGE: float = -4.0         # Charged by infantry (was -6)
static var EVENT_FLANK_ATTACK: float = -5.0             # Hit from flank (was -8)
static var EVENT_REAR_ATTACK: float = -10.0             # Hit from behind (was -15)
static var EVENT_SUPPRESSION: float = -2.0              # Per sustained-fire burst received (era seam)

# Psychology events (Warhammer-style Fear/Terror)
static var EVENT_FEAR: float = -8.0                     # Fear-causing unit engages
static var EVENT_TERROR: float = -20.0                  # Terror-causing unit engages (may instant-rout)
static var EVENT_FRIENDLY_ROUTED: float = -10.0         # Nearby friendly unit routs (panic cascade)
static var PANIC_CASCADE_RADIUS: float = 20.0           # Range for panic cascade check
static var PANIC_TEST_THRESHOLD: float = 50.0           # Units below this morale must test

# Positive events
static var EVENT_KILL_ENEMY: float = 2.0                # Personally killed an enemy
static var EVENT_ENEMY_ROUTED: float = 5.0               # Nearby enemy unit routs
static var EVENT_VICTORY_CHEER: float = 8.0              # Commander ordered cheer
static var EVENT_REINFORCEMENTS: float = 10.0            # Friendly reinforcements arrive

# =============================================================================
# CONTINUOUS MODIFIERS (per second)
# =============================================================================
## Applied every tick while condition is active.

# Negative continuous (reduced ~50% to prevent instant breaks)
static var CONTINUOUS_FLANKED: float = -0.75             # Being flanked (was -1.5)
static var CONTINUOUS_SURROUNDED: float = -1.25          # Enemies on multiple sides (was -2.5)
static var CONTINUOUS_OUTNUMBERED: float = -0.4          # Significantly outnumbered locally (was -0.8)
static var CONTINUOUS_UNDER_FIRE: float = -0.3           # Taking ranged fire (was -0.5)

# Positive continuous (boosted to make general presence and winning matter more)
static var CONTINUOUS_GENERAL_AURA: float = 0.8          # Near friendly general (was 0.4)
static var CONTINUOUS_OFFICER_AURA: float = 0.4          # Near regiment leader (was 0.2)
static var CONTINUOUS_WINNING: float = 0.6                # Winning the current engagement (was 0.3)
static var CONTINUOUS_HIGH_GROUND: float = 0.3            # On elevated terrain (was 0.15)
static var CONTINUOUS_NEARBY_ALLIES: float = 0.5          # +0.5/sec per nearby ally (was 0.3)
static var NEARBY_ALLIES_RADIUS: float = 15.0             # Check radius for nearby allies
static var NEARBY_ALLIES_MAX_BONUS: int = 3               # Max allies that provide bonus

# Territory modifiers (DEI-inspired)
static var CONTINUOUS_FRIENDLY_TERRITORY: float = 0.2    # +10% morale in friendly territory
static var CONTINUOUS_ENEMY_TERRITORY: float = -0.2       # -10% morale in enemy territory

# Unit type morale modifiers (DEI-inspired)
static var UNIT_TYPE_HEAVY_INFANTRY_SAVE: float = 0.05    # +5% morale save for heavy infantry
static var UNIT_TYPE_RANGED_MELEE_PENALTY: float = -0.15  # -15% morale when ranged in melee
static var UNIT_TYPE_CAVALRY_MORALE_BONUS: float = 0.1    # +10% morale for cavalry (mobile, can flee)
static var UNIT_TYPE_ARTILLERY_VULNERABLE: float = -0.2   # -20% morale when artillery in melee

# Recovery (doubled to allow units to stabilize if given breathing room)
static var CONTINUOUS_NATURAL_RECOVERY: float = 1.0       # Base recovery when safe (was 0.5)
static var CONTINUOUS_RALLY_RECOVERY: float = 2.5          # Recovery during active rally (was 1.5)

# =============================================================================
# RALLY CONDITIONS
# =============================================================================
static var RALLY_SAFETY_TIME: float = 5.0                # Seconds of safety before rally
static var RALLY_MORALE_THRESHOLD: float = 30.0           # Min morale to attempt rally
static var RALLY_SUCCESS_THRESHOLD: float = 40.0          # Morale needed to complete rally
static var RALLY_DISTANCE_FROM_ENEMY: float = 20.0        # Min distance from enemies

# =============================================================================
# UNIT-LEVEL THRESHOLDS
# =============================================================================
static var UNIT_ROUT_BROKEN_RATIO: float = 0.5            # 50%+ soldiers broken = unit routs
static var UNIT_RALLY_BROKEN_RATIO: float = 0.25          # <25% broken = unit can rally
static var UNIT_SHATTERED_RATIO: float = 0.8              # 80%+ broken = unit shattered (no rally)

# =============================================================================
# CRUMBLE (undead — §C2 of the 2026-08-24 roster decree)
# =============================================================================
## A regiment whose data has crumbles=true and can_rout()=false does not flee
## when the rout threshold is breached — it melts where it stands, taking
## standing casualties on every morale-check tick. The general's aura raises
## soldier morale (fewer broken → lower broken ratio), which slows or stops the
## melt with zero extra code: decapitation is the designed counterplay.
static var CRUMBLE_SOLDIERS_PER_TICK: int = 1              # Casualties per broken step, per morale-check tick
static var CRUMBLE_BROKEN_STEP: float = 0.25                # Each 25% broken above UNIT_ROUT_BROKEN_RATIO adds a step

# =============================================================================
# DISTANCE THRESHOLDS
# =============================================================================
static var FRIEND_KILLED_RADIUS: float = 8.0               # Radius for friend death morale hit
static var FRIEND_KILLED_CLOSE_RADIUS: float = 3.0          # Close friend death (stronger hit)
static var GENERAL_AURA_RADIUS: float = 25.0                # General morale aura range
static var OFFICER_AURA_RADIUS: float = 10.0                # Regiment leader aura range
static var ENEMY_ROUT_BONUS_RADIUS: float = 15.0            # Range to receive enemy rout bonus

# =============================================================================
# TICK RATES
# =============================================================================
static var MORALE_TICK_RATE: float = 0.25                   # 4 Hz morale updates
static var AURA_TICK_RATE: float = 1.0                        # 1 Hz aura recalculation

# =============================================================================
# BATTLE RULES HOIST
# =============================================================================
## Runs once when this class is loaded, after the static var initializers
## above — overwrites each default with the BattleRules value (same number
## today; a .tres edit is what makes it diverge going forward).
static func _static_init() -> void:
	STATE_STEADY_MIN = BattleRules.rule_or(&"morale.state_steady_min", STATE_STEADY_MIN)
	STATE_WAVERING_MIN = BattleRules.rule_or(&"morale.state_wavering_min", STATE_WAVERING_MIN)
	STATE_SHAKEN_MIN = BattleRules.rule_or(&"morale.state_shaken_min", STATE_SHAKEN_MIN)
	STATE_BROKEN_MIN = BattleRules.rule_or(&"morale.state_broken_min", STATE_BROKEN_MIN)

	EFFECTIVENESS_STEADY = BattleRules.rule_or(&"morale.effectiveness_steady", EFFECTIVENESS_STEADY)
	EFFECTIVENESS_WAVERING = BattleRules.rule_or(&"morale.effectiveness_wavering", EFFECTIVENESS_WAVERING)
	EFFECTIVENESS_SHAKEN = BattleRules.rule_or(&"morale.effectiveness_shaken", EFFECTIVENESS_SHAKEN)
	EFFECTIVENESS_BROKEN = BattleRules.rule_or(&"morale.effectiveness_broken", EFFECTIVENESS_BROKEN)

	EVENT_FRIEND_KILLED = BattleRules.rule_or(&"morale.event_friend_killed", EVENT_FRIEND_KILLED)
	EVENT_FRIEND_KILLED_CLOSE = BattleRules.rule_or(&"morale.event_friend_killed_close", EVENT_FRIEND_KILLED_CLOSE)
	EVENT_OFFICER_KILLED = BattleRules.rule_or(&"morale.event_officer_killed", EVENT_OFFICER_KILLED)
	EVENT_GENERAL_KILLED = BattleRules.rule_or(&"morale.event_general_killed", EVENT_GENERAL_KILLED)

	EVENT_CAVALRY_CHARGE = BattleRules.rule_or(&"morale.event_cavalry_charge", EVENT_CAVALRY_CHARGE)
	EVENT_INFANTRY_CHARGE = BattleRules.rule_or(&"morale.event_infantry_charge", EVENT_INFANTRY_CHARGE)
	EVENT_FLANK_ATTACK = BattleRules.rule_or(&"morale.event_flank_attack", EVENT_FLANK_ATTACK)
	EVENT_REAR_ATTACK = BattleRules.rule_or(&"morale.event_rear_attack", EVENT_REAR_ATTACK)
	EVENT_SUPPRESSION = BattleRules.rule_or(&"morale.event_suppression", EVENT_SUPPRESSION)

	EVENT_FEAR = BattleRules.rule_or(&"morale.event_fear", EVENT_FEAR)
	EVENT_TERROR = BattleRules.rule_or(&"morale.event_terror", EVENT_TERROR)
	EVENT_FRIENDLY_ROUTED = BattleRules.rule_or(&"morale.event_friendly_routed", EVENT_FRIENDLY_ROUTED)
	PANIC_CASCADE_RADIUS = BattleRules.rule_or(&"morale.panic_cascade_radius", PANIC_CASCADE_RADIUS)
	PANIC_TEST_THRESHOLD = BattleRules.rule_or(&"morale.panic_test_threshold", PANIC_TEST_THRESHOLD)

	EVENT_KILL_ENEMY = BattleRules.rule_or(&"morale.event_kill_enemy", EVENT_KILL_ENEMY)
	EVENT_ENEMY_ROUTED = BattleRules.rule_or(&"morale.event_enemy_routed", EVENT_ENEMY_ROUTED)
	EVENT_VICTORY_CHEER = BattleRules.rule_or(&"morale.event_victory_cheer", EVENT_VICTORY_CHEER)
	EVENT_REINFORCEMENTS = BattleRules.rule_or(&"morale.event_reinforcements", EVENT_REINFORCEMENTS)

	CONTINUOUS_FLANKED = BattleRules.rule_or(&"morale.continuous_flanked", CONTINUOUS_FLANKED)
	CONTINUOUS_SURROUNDED = BattleRules.rule_or(&"morale.continuous_surrounded", CONTINUOUS_SURROUNDED)
	CONTINUOUS_OUTNUMBERED = BattleRules.rule_or(&"morale.continuous_outnumbered", CONTINUOUS_OUTNUMBERED)
	CONTINUOUS_UNDER_FIRE = BattleRules.rule_or(&"morale.continuous_under_fire", CONTINUOUS_UNDER_FIRE)

	CONTINUOUS_GENERAL_AURA = BattleRules.rule_or(&"morale.continuous_general_aura", CONTINUOUS_GENERAL_AURA)
	CONTINUOUS_OFFICER_AURA = BattleRules.rule_or(&"morale.continuous_officer_aura", CONTINUOUS_OFFICER_AURA)
	CONTINUOUS_WINNING = BattleRules.rule_or(&"morale.continuous_winning", CONTINUOUS_WINNING)
	CONTINUOUS_HIGH_GROUND = BattleRules.rule_or(&"morale.continuous_high_ground", CONTINUOUS_HIGH_GROUND)
	CONTINUOUS_NEARBY_ALLIES = BattleRules.rule_or(&"morale.continuous_nearby_allies", CONTINUOUS_NEARBY_ALLIES)
	NEARBY_ALLIES_RADIUS = BattleRules.rule_or(&"morale.nearby_allies_radius", NEARBY_ALLIES_RADIUS)
	NEARBY_ALLIES_MAX_BONUS = int(BattleRules.rule_or(&"morale.nearby_allies_max_bonus", float(NEARBY_ALLIES_MAX_BONUS)))

	CONTINUOUS_FRIENDLY_TERRITORY = BattleRules.rule_or(&"morale.continuous_friendly_territory", CONTINUOUS_FRIENDLY_TERRITORY)
	CONTINUOUS_ENEMY_TERRITORY = BattleRules.rule_or(&"morale.continuous_enemy_territory", CONTINUOUS_ENEMY_TERRITORY)

	UNIT_TYPE_HEAVY_INFANTRY_SAVE = BattleRules.rule_or(&"morale.unit_type_heavy_infantry_save", UNIT_TYPE_HEAVY_INFANTRY_SAVE)
	UNIT_TYPE_RANGED_MELEE_PENALTY = BattleRules.rule_or(&"morale.unit_type_ranged_melee_penalty", UNIT_TYPE_RANGED_MELEE_PENALTY)
	UNIT_TYPE_CAVALRY_MORALE_BONUS = BattleRules.rule_or(&"morale.unit_type_cavalry_morale_bonus", UNIT_TYPE_CAVALRY_MORALE_BONUS)
	UNIT_TYPE_ARTILLERY_VULNERABLE = BattleRules.rule_or(&"morale.unit_type_artillery_vulnerable", UNIT_TYPE_ARTILLERY_VULNERABLE)

	CONTINUOUS_NATURAL_RECOVERY = BattleRules.rule_or(&"morale.continuous_natural_recovery", CONTINUOUS_NATURAL_RECOVERY)
	CONTINUOUS_RALLY_RECOVERY = BattleRules.rule_or(&"morale.continuous_rally_recovery", CONTINUOUS_RALLY_RECOVERY)

	RALLY_SAFETY_TIME = BattleRules.rule_or(&"morale.rally_safety_time", RALLY_SAFETY_TIME)
	RALLY_MORALE_THRESHOLD = BattleRules.rule_or(&"morale.rally_morale_threshold", RALLY_MORALE_THRESHOLD)
	RALLY_SUCCESS_THRESHOLD = BattleRules.rule_or(&"morale.rally_success_threshold", RALLY_SUCCESS_THRESHOLD)
	RALLY_DISTANCE_FROM_ENEMY = BattleRules.rule_or(&"morale.rally_distance_from_enemy", RALLY_DISTANCE_FROM_ENEMY)

	UNIT_ROUT_BROKEN_RATIO = BattleRules.rule_or(&"morale.unit_rout_broken_ratio", UNIT_ROUT_BROKEN_RATIO)
	UNIT_RALLY_BROKEN_RATIO = BattleRules.rule_or(&"morale.unit_rally_broken_ratio", UNIT_RALLY_BROKEN_RATIO)
	UNIT_SHATTERED_RATIO = BattleRules.rule_or(&"morale.unit_shattered_ratio", UNIT_SHATTERED_RATIO)

	CRUMBLE_SOLDIERS_PER_TICK = int(BattleRules.rule_or(&"morale.crumble_soldiers_per_tick", float(CRUMBLE_SOLDIERS_PER_TICK)))
	CRUMBLE_BROKEN_STEP = BattleRules.rule_or(&"morale.crumble_broken_step", CRUMBLE_BROKEN_STEP)

	FRIEND_KILLED_RADIUS = BattleRules.rule_or(&"morale.friend_killed_radius", FRIEND_KILLED_RADIUS)
	FRIEND_KILLED_CLOSE_RADIUS = BattleRules.rule_or(&"morale.friend_killed_close_radius", FRIEND_KILLED_CLOSE_RADIUS)
	GENERAL_AURA_RADIUS = BattleRules.rule_or(&"morale.general_aura_radius", GENERAL_AURA_RADIUS)
	OFFICER_AURA_RADIUS = BattleRules.rule_or(&"morale.officer_aura_radius", OFFICER_AURA_RADIUS)
	ENEMY_ROUT_BONUS_RADIUS = BattleRules.rule_or(&"morale.enemy_rout_bonus_radius", ENEMY_ROUT_BONUS_RADIUS)

	MORALE_TICK_RATE = BattleRules.rule_or(&"morale.tick_rate", MORALE_TICK_RATE)
	AURA_TICK_RATE = BattleRules.rule_or(&"morale.aura_tick_rate", AURA_TICK_RATE)

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

static func get_state_from_morale(morale: float) -> int:
	## Returns MoraleState enum value based on morale value.
	## Uses MoraleEvent.State enum (0=STEADY, 1=WAVERING, 2=SHAKEN, 3=BROKEN)
	if morale >= STATE_STEADY_MIN:
		return 0  # STEADY
	elif morale >= STATE_WAVERING_MIN:
		return 1  # WAVERING
	elif morale >= STATE_SHAKEN_MIN:
		return 2  # SHAKEN
	else:
		return 3  # BROKEN


static func get_effectiveness_for_state(state: int) -> float:
	## Returns combat effectiveness multiplier for given state.
	match state:
		0: return EFFECTIVENESS_STEADY
		1: return EFFECTIVENESS_WAVERING
		2: return EFFECTIVENESS_SHAKEN
		3: return EFFECTIVENESS_BROKEN
		_: return EFFECTIVENESS_STEADY
