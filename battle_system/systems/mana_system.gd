class_name ManaSystem
extends RefCounted

## Manages mana for spellcasting units.
## Slower recovery than stamina per design requirement.
## Mana is used for wizard spells, while stamina is for movement/physical abilities.

# Constants - mana recovers ~3x slower than stamina
const MAX_MANA: float = 100.0
const IDLE_RECOVERY_RATE: float = 3.0      # Much slower than stamina (10.0)
const COMBAT_RECOVERY_RATE: float = 1.5    # Very slow during combat

# Mana thresholds for UI feedback
const LOW_MANA_THRESHOLD: float = 25.0     # Warning state
const CRITICAL_MANA_THRESHOLD: float = 10.0  # Cannot cast most spells

var current_mana: float = MAX_MANA
var is_in_combat: bool = false
var is_low_mana: bool = false

signal mana_changed(new_value: float, max_value: float)
signal mana_depleted()
signal mana_recovered()


func update(delta: float) -> void:
	var old_mana := current_mana

	# Recovery rate depends on combat state
	var rate: float = COMBAT_RECOVERY_RATE if is_in_combat else IDLE_RECOVERY_RATE
	current_mana = minf(current_mana + rate * delta, MAX_MANA)

	# Check low mana state
	var was_low := is_low_mana
	is_low_mana = current_mana < LOW_MANA_THRESHOLD

	if is_low_mana and not was_low:
		mana_depleted.emit()
	elif not is_low_mana and was_low:
		mana_recovered.emit()

	if absf(current_mana - old_mana) > 0.1:
		mana_changed.emit(current_mana, MAX_MANA)


func consume_mana(amount: float) -> bool:
	## Consume mana for a spell. Returns true if successful.
	if current_mana >= amount:
		current_mana -= amount
		mana_changed.emit(current_mana, MAX_MANA)
		return true
	return false


func can_cast(cost: float) -> bool:
	## Check if enough mana to cast a spell.
	return current_mana >= cost


func get_ratio() -> float:
	## Returns mana as 0.0-1.0 ratio for UI bars.
	return current_mana / MAX_MANA


func set_combat_state(in_combat: bool) -> void:
	## Set combat state - affects recovery rate.
	is_in_combat = in_combat


func reset() -> void:
	## Reset mana to full (for new battle).
	current_mana = MAX_MANA
	is_in_combat = false
	is_low_mana = false


func get_recovery_rate() -> float:
	## Returns current recovery rate for debug/UI.
	return COMBAT_RECOVERY_RATE if is_in_combat else IDLE_RECOVERY_RATE


func get_time_to_full() -> float:
	## Returns estimated time to full mana in seconds.
	if current_mana >= MAX_MANA:
		return 0.0
	var rate := get_recovery_rate()
	return (MAX_MANA - current_mana) / rate
