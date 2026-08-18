class_name StaminaSystem
extends RefCounted

## Manages unit stamina for movement and abilities.
## Stamina drains during running/charging and recovers when walking/idle.
## Also tracks long-term wear that slows stamina recovery.

# Constants per bible §6.3
const MAX_STAMINA: float = 100.0
const WALK_RECOVERY_RATE: float = 5.0      # Per second while walking
const IDLE_RECOVERY_RATE: float = 10.0     # Per second while idle
const RUN_DRAIN_RATE: float = 8.0          # Per second while running
const CHARGE_DRAIN_RATE: float = 15.0      # Per second while charging

# TotalWarSimulator fatigue thresholds
const WINDED_THRESHOLD: float = 70.0       # Below this = winded
const TIRED_THRESHOLD: float = 40.0        # Below this = tired
const EXHAUSTED_THRESHOLD: float = 10.0    # Below this = exhausted

# TotalWarSimulator fatigue penalties (attack/speed)
const WINDED_COMBAT_PENALTY: float = 0.95  # 5% penalty when winded
const TIRED_COMBAT_PENALTY: float = 0.90   # 10% penalty when tired
const EXHAUSTED_ATTACK_PENALTY: float = 0.80   # 20% attack penalty when exhausted
const EXHAUSTED_DEFENSE_PENALTY: float = 0.85  # 15% defense penalty when exhausted

const WINDED_SPEED_PENALTY: float = 0.95   # 5% slower
const TIRED_SPEED_PENALTY: float = 0.85    # 15% slower
const EXHAUSTED_SPEED_PENALTY: float = 0.5 # 50% speed when exhausted

# === WEAR SYSTEM (Long-term fatigue) ===
const MAX_WEAR: float = 100.0

# Wear accumulation rates
const WEAR_RUN_RATE: float = 2.0       # Running accumulates wear
const WEAR_CHARGE_RATE: float = 4.0    # Charging is very tiring
const WEAR_WALK_RATE: float = 0.5      # Walking is slightly tiring
const WEAR_COMBAT_RATE: float = 1.5    # Fighting is tiring
const WEAR_RECOVERY_RATE: float = 1.0  # Slow recovery when idle

# Wear thresholds
const WEAR_FATIGUED_THRESHOLD: float = 25.0
const WEAR_WORN_THRESHOLD: float = 50.0
const WEAR_DEPLETED_THRESHOLD: float = 75.0

# Recovery rate multipliers based on wear level
const FATIGUED_RECOVERY_MULT: float = 0.75  # 25% slower recovery
const WORN_RECOVERY_MULT: float = 0.50      # 50% slower recovery
const DEPLETED_RECOVERY_MULT: float = 0.25  # 75% slower recovery

# Combat penalties from wear (stack with stamina penalties)
const FATIGUED_COMBAT_PENALTY: float = 0.95  # -5%
const WORN_COMBAT_PENALTY: float = 0.90      # -10%
const DEPLETED_COMBAT_PENALTY: float = 0.85  # -15%

enum MovementMode {
	IDLE,
	WALKING,
	RUNNING,
	CHARGING,
}

enum FatigueState {
	FRESH,      # > WINDED_THRESHOLD
	WINDED,     # TIRED_THRESHOLD to WINDED_THRESHOLD
	TIRED,      # EXHAUSTED_THRESHOLD to TIRED_THRESHOLD
	EXHAUSTED,  # < EXHAUSTED_THRESHOLD
}

enum WearState {
	FRESH,     # 0-25 wear
	FATIGUED,  # 25-50 wear
	WORN,      # 50-75 wear
	DEPLETED,  # 75-100 wear
}

var current_stamina: float = MAX_STAMINA
var movement_mode: MovementMode = MovementMode.IDLE
var is_exhausted: bool = false
var fatigue_state: FatigueState = FatigueState.FRESH

# Wear system state
var current_wear: float = 0.0
var wear_state: WearState = WearState.FRESH
var is_in_combat: bool = false  # Set by regiment when ENGAGING

# Armor weight multiplier (heavy armor = faster fatigue drain)
# Light (0-3): 1.0x, Medium (4-7): 1.25x, Heavy (8+): 1.5x
var armor_fatigue_multiplier: float = 1.0
## External drain scale, set by the owning regiment from the general's
## army_stamina_mod. 1.0 = normal; below 1.0 = troops tire more slowly.
## army_stamina_mod was a dead export before this — traits promised fatigue
## resistance and nothing read the value.
var drain_multiplier: float = 1.0

signal stamina_changed(new_value: float, max_value: float)
signal exhausted()
signal recovered()
signal wear_changed(new_value: float, max_value: float)
signal wear_state_changed(new_state: WearState)


func update(delta: float) -> void:
	var old_stamina: float = current_stamina

	# Update wear based on movement/combat
	_update_wear(delta)

	# Get recovery multiplier from wear
	var recovery_mult: float = get_wear_recovery_multiplier()

	match movement_mode:
		MovementMode.IDLE:
			current_stamina = minf(current_stamina + IDLE_RECOVERY_RATE * recovery_mult * delta, MAX_STAMINA)
		MovementMode.WALKING:
			current_stamina = minf(current_stamina + WALK_RECOVERY_RATE * recovery_mult * delta, MAX_STAMINA)
		MovementMode.RUNNING:
			# Heavy armor drains stamina faster (Stainless Steel pattern)
			current_stamina = maxf(current_stamina
				- RUN_DRAIN_RATE * armor_fatigue_multiplier * drain_multiplier * delta, 0.0)
		MovementMode.CHARGING:
			# Heavy armor drains stamina faster during charges
			current_stamina = maxf(current_stamina
				- CHARGE_DRAIN_RATE * armor_fatigue_multiplier * drain_multiplier * delta, 0.0)

	# Check for fatigue state change (TotalWarSimulator)
	var _old_state: FatigueState = fatigue_state
	var was_exhausted: bool = is_exhausted

	if current_stamina < EXHAUSTED_THRESHOLD:
		fatigue_state = FatigueState.EXHAUSTED
	elif current_stamina < TIRED_THRESHOLD:
		fatigue_state = FatigueState.TIRED
	elif current_stamina < WINDED_THRESHOLD:
		fatigue_state = FatigueState.WINDED
	else:
		fatigue_state = FatigueState.FRESH

	is_exhausted = fatigue_state == FatigueState.EXHAUSTED

	if is_exhausted and not was_exhausted:
		exhausted.emit()
	elif not is_exhausted and was_exhausted:
		recovered.emit()

	# Emit change signal
	if absf(current_stamina - old_stamina) > 0.1:
		stamina_changed.emit(current_stamina, MAX_STAMINA)


func _update_wear(delta: float) -> void:
	## Updates long-term wear based on movement and combat state.
	var old_state := wear_state
	var old_wear := current_wear

	match movement_mode:
		MovementMode.IDLE:
			# Recover wear slowly when idle
			current_wear = maxf(current_wear - WEAR_RECOVERY_RATE * delta, 0.0)
		MovementMode.WALKING:
			# Walking accumulates slight wear
			current_wear = minf(current_wear + WEAR_WALK_RATE * delta, MAX_WEAR)
		MovementMode.RUNNING:
			# Running accumulates wear
			current_wear = minf(current_wear + WEAR_RUN_RATE * delta, MAX_WEAR)
		MovementMode.CHARGING:
			# Charging accumulates lots of wear
			current_wear = minf(current_wear + WEAR_CHARGE_RATE * delta, MAX_WEAR)

	# Combat adds wear regardless of movement
	if is_in_combat:
		current_wear = minf(current_wear + WEAR_COMBAT_RATE * delta, MAX_WEAR)

	# Update wear state
	if current_wear >= WEAR_DEPLETED_THRESHOLD:
		wear_state = WearState.DEPLETED
	elif current_wear >= WEAR_WORN_THRESHOLD:
		wear_state = WearState.WORN
	elif current_wear >= WEAR_FATIGUED_THRESHOLD:
		wear_state = WearState.FATIGUED
	else:
		wear_state = WearState.FRESH

	# Emit signals
	if wear_state != old_state:
		wear_state_changed.emit(wear_state)
	if absf(current_wear - old_wear) > 0.5:
		wear_changed.emit(current_wear, MAX_WEAR)


func get_wear_recovery_multiplier() -> float:
	## Returns stamina recovery multiplier based on wear level.
	match wear_state:
		WearState.FATIGUED:
			return FATIGUED_RECOVERY_MULT
		WearState.WORN:
			return WORN_RECOVERY_MULT
		WearState.DEPLETED:
			return DEPLETED_RECOVERY_MULT
	return 1.0


func get_wear_combat_modifier() -> float:
	## Returns combat penalty from wear (stacks with stamina penalties).
	match wear_state:
		WearState.FATIGUED:
			return FATIGUED_COMBAT_PENALTY
		WearState.WORN:
			return WORN_COMBAT_PENALTY
		WearState.DEPLETED:
			return DEPLETED_COMBAT_PENALTY
	return 1.0


func set_movement_mode(mode: MovementMode) -> void:
	# Can't run/charge if exhausted
	if is_exhausted and mode in [MovementMode.RUNNING, MovementMode.CHARGING]:
		movement_mode = MovementMode.WALKING
		return
	movement_mode = mode


func can_run() -> bool:
	return not is_exhausted


func can_charge() -> bool:
	return current_stamina >= 20.0  # Need at least 20% to start a charge


func get_speed_modifier() -> float:
	## Returns speed multiplier based on fatigue state (TotalWarSimulator).
	match fatigue_state:
		FatigueState.WINDED:
			return WINDED_SPEED_PENALTY
		FatigueState.TIRED:
			return TIRED_SPEED_PENALTY
		FatigueState.EXHAUSTED:
			return EXHAUSTED_SPEED_PENALTY
	return 1.0


func get_combat_modifier() -> float:
	## Returns attack modifier based on fatigue state (TotalWarSimulator).
	## Note: For exhausted state, this returns attack penalty (0.80).
	## Use get_defense_modifier() for separate defense penalty.
	## Includes wear penalty (stacks multiplicatively).
	var stamina_mod: float = 1.0
	match fatigue_state:
		FatigueState.WINDED:
			stamina_mod = WINDED_COMBAT_PENALTY
		FatigueState.TIRED:
			stamina_mod = TIRED_COMBAT_PENALTY
		FatigueState.EXHAUSTED:
			stamina_mod = EXHAUSTED_ATTACK_PENALTY

	# Stack with wear penalty
	return stamina_mod * get_wear_combat_modifier()


func get_defense_modifier() -> float:
	## Returns defense modifier based on fatigue state (TotalWarSimulator).
	## Only exhausted state has different defense penalty.
	## Includes wear penalty (stacks multiplicatively).
	var stamina_mod: float = 1.0
	match fatigue_state:
		FatigueState.WINDED:
			stamina_mod = WINDED_COMBAT_PENALTY  # Same as attack for winded/tired
		FatigueState.TIRED:
			stamina_mod = TIRED_COMBAT_PENALTY
		FatigueState.EXHAUSTED:
			stamina_mod = EXHAUSTED_DEFENSE_PENALTY

	# Stack with wear penalty
	return stamina_mod * get_wear_combat_modifier()


func consume_stamina(amount: float) -> bool:
	## Consume stamina for an ability. Returns true if successful.
	if current_stamina >= amount:
		current_stamina -= amount
		stamina_changed.emit(current_stamina, MAX_STAMINA)
		return true
	return false


func get_ratio() -> float:
	return current_stamina / MAX_STAMINA


func get_wear_ratio() -> float:
	return current_wear / MAX_WEAR


func reset() -> void:
	current_stamina = MAX_STAMINA
	current_wear = 0.0
	is_exhausted = false
	is_in_combat = false
	wear_state = WearState.FRESH
	fatigue_state = FatigueState.FRESH
	movement_mode = MovementMode.IDLE


func setup_from_regiment_data(regiment_data: RegimentData) -> void:
	## Configure stamina system based on regiment data.
	## Applies armor weight fatigue penalty (Stainless Steel pattern).
	if regiment_data:
		armor_fatigue_multiplier = regiment_data.get_armor_fatigue_multiplier()
